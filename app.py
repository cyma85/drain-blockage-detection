# app.py
# AICT PBL: Electricity Wastage Checker (Campus)
# Features:
# - Report electricity wastage with description, location, optional GPS
# - Upload photo or document (jpg/png/pdf/docx)
# - Admin panel to review, update status, and add notes
# - CSV export

import streamlit as st
import pandas as pd
import datetime
import os
from PIL import Image
import base64

# ---------- Config ----------
st.set_page_config(page_title="Electricity Wastage Checker", layout="wide")
APP_TITLE = "AICT — PBL: Electricity Wastage Checker"
DATA_DIR = "reports_data"
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
CSV_PATH = os.path.join(DATA_DIR, "reports.csv")

os.makedirs(UPLOADS_DIR, exist_ok=True)

# ---------- Helpers ----------
def init_state():
    if "reports" not in st.session_state:
        st.session_state.reports = []
    if "next_id" not in st.session_state:
        st.session_state.next_id = 1

def save_upload(uploaded_file, report_id):
    if uploaded_file is None:
        return ""
    ext = os.path.splitext(uploaded_file.name)[1]
    safe_name = f"report_{report_id}{ext}"
    path = os.path.join(UPLOADS_DIR, safe_name)
    with open(path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return path

def add_report(name, description, location, lat, lon, uploaded_file):
    rid = st.session_state.next_id
    timestamp = datetime.datetime.utcnow().isoformat()
    file_path = save_upload(uploaded_file, rid)
    rec = {
        "id": rid,
        "timestamp": timestamp,
        "reporter_name": name or "Anonymous",
        "description": description,
        "location_text": location,
        "latitude": lat if lat != "" else None,
        "longitude": lon if lon != "" else None,
        "file_path": file_path,
        "status": "Open",
        "admin_note": ""
    }
    st.session_state.reports.append(rec)
    st.session_state.next_id += 1
    persist_reports_to_csv()
    return rec

def persist_reports_to_csv():
    if st.session_state.reports:
        df = pd.DataFrame(st.session_state.reports)
        df.to_csv(CSV_PATH, index=False)

def load_reports_from_csv():
    if os.path.exists(CSV_PATH):
        try:
            df = pd.read_csv(CSV_PATH)
            records = df.where(pd.notnull(df), None).to_dict(orient="records")
            st.session_state.reports = records
            maxid = max((r.get("id") or 0) for r in records) if records else 0
            st.session_state.next_id = maxid + 1
        except Exception as e:
            st.warning(f"Could not load CSV: {e}")

def download_link_csv(df, filename="reports_export.csv"):
    csv = df.to_csv(index=False)
    b64 = base64.b64encode(csv.encode()).decode()
    return f'<a href="data:file/csv;base64,{b64}" download="{filename}">Download CSV</a>'

def show_file(path, width=300):
    if path and os.path.exists(path):
        ext = os.path.splitext(path)[1].lower()
        if ext in [".jpg", ".jpeg", ".png"]:
            img = Image.open(path)
            st.image(img, width=width)
        else:
            st.write(f"File saved: {path}")

# ---------- Initialize ----------
init_state()
if not st.session_state.reports:
    load_reports_from_csv()

# ---------- UI ----------
st.title(APP_TITLE)
st.write("Report electricity wastage on campus — lights, fans, AC left on, etc. Upload photos or documents as evidence.")

col_left, col_right = st.columns([2, 1])

with col_left:
    st.header("Submit a report")
    with st.form("report_form", clear_on_submit=True):
        name = st.text_input("Your name (optional)")
        desc = st.text_area("Description of electricity wastage", height=100)
        location_text = st.text_input("Location / building / room")
        st.write("Optional: GPS coordinates for map")
        lat = st.text_input("Latitude")
        lon = st.text_input("Longitude")
        uploaded_file = st.file_uploader("Upload image, CSV, PDF, or Word file (optional)", type=["jpg","jpeg","png","csv","pdf","docx"])
        submit = st.form_submit_button("Submit Report")
        if submit:
            if not desc.strip() and not uploaded_file:
                st.error("Please provide a description or upload a file.")
            else:
                rec = add_report(name.strip(), desc.strip(), location_text.strip(), lat.strip(), lon.strip(), uploaded_file)
                st.success(f"Report submitted — ID: {rec['id']}")

    st.markdown("---")
    st.header("Reports Map (requires lat/lon)")
    df_map = pd.DataFrame([
        {"lat": float(r["latitude"]), "lon": float(r["longitude"])}
        for r in st.session_state.reports if r.get("latitude") not in (None,"") and r.get("longitude") not in (None,"")
    ])
    if not df_map.empty:
        st.map(df_map)
    else:
        st.info("No reports with coordinates yet.")

    st.markdown("---")
    st.header("All reports")
    if st.session_state.reports:
        df_all = pd.DataFrame(st.session_state.reports)
        st.dataframe(df_all[["id","timestamp","reporter_name","location_text","description","status"]].sort_values("timestamp", ascending=False))
    else:
        st.write("No reports yet.")

with col_right:
    st.header("Admin Panel")
    st.write("Review, update status, add notes")
    if st.button("Reload reports from CSV"):
        load_reports_from_csv()
        st.success("Reloaded.")

    ids = [r["id"] for r in st.session_state.reports] if st.session_state.reports else []
    selection = st.selectbox("Select report ID", options=["-- choose --"] + ids)
    if selection != "-- choose --" and selection is not None:
        report = next((r for r in st.session_state.reports if r["id"] == selection), None)
        if report:
            st.write(f"**ID:** {report['id']}  •  **Status:** {report['status']}")
            st.write(f"**Reporter:** {report['reporter_name']}")
            st.write(f"**Timestamp (UTC):** {report['timestamp']}")
            st.write(f"**Location:** {report['location_text']}")
            st.write("**Description:**")
            st.write(report["description"])
            if report.get("file_path"):
                st.write("**Uploaded file:**")
                show_file(report.get("file_path"))
            note = st.text_area("Admin note", value=report.get("admin_note",""))
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("Mark In Progress", key=f"inprog_{report['id']}"):
                    report["status"] = "In Progress"
                    report["admin_note"] = note
                    persist_reports_to_csv()
                    st.success("Marked In Progress")
            with col_b:
                if st.button("Mark Resolved", key=f"res_{report['id']}"):
                    report["status"] = "Resolved"
                    report["admin_note"] = note
                    report["resolved_at"] = datetime.datetime.utcnow().isoformat()
                    persist_reports_to_csv()
                    st.success("Marked Resolved")
    else:
        st.write("Select a report to view.")

    st.markdown("---")
    st.header("Export CSV")
    if st.session_state.reports:
        df_export = pd.DataFrame(st.session_state.reports)
        st.markdown(download_link_csv(df_export, "electricity_wastage_reports.csv"), unsafe_allow_html=True)
        if st.button("Save CSV to disk"):
            persist_reports_to_csv()
            st.success(f"Saved {len(st.session_state.reports)} records to disk.")

st.markdown("---")
st.caption("Demo PBL app for BEE First Semester AICT. Extend with authentication or cloud storage in production.")
