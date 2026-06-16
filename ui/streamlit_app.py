import streamlit as st
import requests
import json
import os
from datetime import datetime

# Page Configuration
st.set_page_config(
    page_title="Prescription Audit Desk",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration Variables
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Custom Styling Elements
st.markdown("""
    <style>
    .reportview-container { background: #fdfdfd; }
    .stButton>button { width: 100%; border-radius: 4px; }
    .status-badge { padding: 6px 12px; border-radius: 4px; font-weight: bold; text-align: center; }
    </style>
""", unsafe_allow_html=True)

# Main Title App Header
st.title("📋 Prescription Verification & Audit Desk")
st.caption("Human-in-the-Loop Clinical Verification Pipeline Linked to FastAPI")
st.markdown("---")

# Sidebar Workspace Control Module
with st.sidebar:
    st.header("Pipeline Control Centre")
    workspace_mode = st.radio(
        "Select Operation Mode",
        ["Inbound Upload Desk", "Pending Review Queue", "System Data Export"]
    )
    
    st.markdown("---")
    st.subheader("System Topology Connection Status")
    try:
        # Ping check
        health_check = requests.get(f"{API_BASE_URL}/records", timeout=2)
        if health_check.status_code == 200:
            st.success("FastAPI Core Node: ONLINE")
    except requests.exceptions.ConnectionError:
        st.error("FastAPI Core Node: OFFLINE\nPlease check your backend server on port 8000.")

# ==========================================
# MODE 1: INBOUND UPLOAD DESK
# ==========================================
if workspace_mode == "Inbound Upload Desk":
    st.subheader("Ingest New Document Image")
    st.markdown("Submit a scanned or handwritten prescription to run the complete automated ingestion sequence.")
    
    uploaded_file = st.file_uploader(
        "Upload Prescription File Target", 
        type=["jpg", "jpeg", "png", "pdf"],
        help="Supports JPG, PNG formats processed via the OpenCV and EasyOCR layer."
    )
    
    if uploaded_file is not None:
        # Local rendering columns
        img_col, extraction_col = st.columns([1, 1])
        
        with img_col:
            st.image(uploaded_file, caption="Inbound Image Target Blueprint", use_container_width=True)
            
        with extraction_col:
            st.markdown("#### Automated Ingestion Automation Pipeline")
            st.info("Triggering this action runs Preprocessing, Text Extraction, and Structural LLM parsing via a single transactional pass (`POST /process`).")
            
            if st.button("⚡ Execute Pipeline Extraction Cycle", type="primary"):
                with st.spinner("Processing document assets across engine pipelines..."):
                    try:
                        # Prepare payload multi-part parameters
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        
                        # Post raw file payload into unified pipeline router
                        response = requests.post(f"{API_BASE_URL}/process", files=files)
                        
                        if response.status_code == 200:
                            st.success("Pipeline Analysis Complete. Record successfully persisted into local DB database.")
                            structured_output = response.json()
                            
                            st.markdown("### Structural Extracted Output Results")
                            st.json(structured_output)
                        else:
                            st.error(f"Ingestion Pipeline Fault: {response.status_code} - {response.text}")
                    except Exception as err:
                        st.error(f"Connection Framework Transport Exception: {str(err)}")

# ==========================================
# MODE 2: PENDING REVIEW QUEUE
# ==========================================
elif workspace_mode == "Pending Review Queue":
    st.subheader("Human Validation & Inspection Workspace")
    st.markdown("Audit structured outputs against unstructured raw source context fields.")
    
    try:
        # Fetch operational data from the microservice tracking system
        records_response = requests.get(f"{API_BASE_URL}/records")
        if records_response.status_code == 200:
            all_records = records_response.json()
            
            if not all_records:
                st.info("Zero clinical prescription records found inside the tracking repository storage database.")
            else:
                # Group records by operational selection index identifiers
                record_options = {f"ID: {rec['id']} | File: {os.path.basename(rec['source_file'])} | Status: {rec['review_status'].upper()}": rec for rec in all_records}
                selected_key = st.selectbox("Select Active Record Target for Human Inspection", list(record_options.keys()))
                
                active_record = record_options[selected_key]
                st.markdown("---")
                
                # Visual UI Splitting Pattern for Audit Inspection
                view_col_left, view_col_right = st.columns([1, 1])
                
                with view_col_left:
                    st.markdown("#### Unstructured Data Sources")
                    
                    # Tabular view options for raw analysis layers
                    src_tab1, src_tab2 = st.tabs(["Extracted OCR Plaintext", "File Reference Location"])
                    with src_tab1:
                        st.text_area(
                            "Raw Extracted Text Frame", 
                            value=active_record.get("ocr_text", "No text captured."), 
                            height=350, 
                            disabled=True
                        )
                    with src_tab2:
                        st.code(f"System Backend Path Reference:\n{active_record.get('source_file')}", language="text")
                
                with view_col_right:
                    st.markdown("#### Schema Transformation Verification Workspace")
                    
                    # Load current runtime configuration payload data safely
                    extracted_payload = active_record.get("extracted_json", {})
                    if isinstance(extracted_payload, str):
                        try:
                            extracted_payload = json.loads(extracted_payload)
                        except:
                            pass
                    
                    # Human Field Modifications Form Control Layout
                    with st.form("audit_verification_form"):
                        st.markdown("**Structured Values Verification Schema**")
                        
                        patient_field = st.text_input("Patient Identity Target", value=extracted_payload.get("patient_name", "") or "")
                        prescriber_field = st.text_input("Prescriber/Clinician Identity Target", value=extracted_payload.get("prescriber_name", "") or "")
                        date_field = st.text_input("Prescription Issue Date (YYYY-MM-DD)", value=extracted_payload.get("prescription_date", "") or "")
                        
                        st.markdown("**Medications Collection Set Array Payload**")
                        meds_list = extracted_payload.get("medications", [])
                        st.caption(f"Count of structural medication nodes identified: {len(meds_list)}")
                        
                        # Render structured array codeblock directly for detailed tracking adjustments
                        edited_meds_raw = st.text_area(
                            "Edit Medications Array (Raw JSON Block)", 
                            value=json.dumps(meds_list, indent=2), 
                            height=180
                        )
                        
                        st.markdown("---")
                        st.markdown("**Human Verification Control Sign-off**")
                        reviewer_notes_input = st.text_area(
                            "Audit Notes / Exceptions Journal Logging", 
                            value=active_record.get("reviewer_notes", "") or "",
                            placeholder="Add clear feedback about handwriting clarity, adjustments made, or structural formatting failures here..."
                        )
                        
                        # Selection controls for updating statuses
                        action_status = st.selectbox(
                            "Set Review Lifecycle Stage Status Action",
                            ["approved", "edited", "rejected", "pending"],
                            index=["approved", "edited", "rejected", "pending"].index(active_record.get("review_status", "pending"))
                        )
                        
                        submit_audit_action = st.form_submit_button("💾 Commit Verification Status Decisions", type="primary")
                        
                        if submit_audit_action:
                            try:
                                # Reconstruct modified inner properties data payloads correctly
                                parsed_meds = json.loads(edited_meds_raw)
                                
                                # Package parameters cleanly matching the backend ReviewRequest schema contracts
                                review_request_body = {
                                    "status": action_status,
                                    "reviewer_notes": f"[Edits applied via Desk Node UI] {reviewer_notes_input}".strip() if action_status == "edited" else reviewer_notes_input
                                }
                                
                                # Issue the structural router network request
                                put_url = f"{API_BASE_URL}/review/{active_record['id']}"
                                update_response = requests.put(put_url, json=review_request_body)
                                
                                if update_response.status_code == 200:
                                    st.success(f"Audit decision state updated to [{action_status.upper()}] successfully.")
                                    st.rerun()
                                else:
                                    st.error(f"Failed backend submission update: {update_response.status_code} - {update_response.text}")
                            except json.JSONDecodeError:
                                st.error("Improper Medications JSON formatting layout identified. Re-check the structural syntax configuration blocks before saving changes.")
                            except Exception as ex:
                                st.error(f"Execution handling error: {str(ex)}")
        else:
            st.error("Failed communication channel extraction with target database tracking services.")
    except Exception as general_error:
        st.error(f"System failed connectivity test actions: {str(general_error)}")

# ==========================================
# MODE 3: SYSTEM DATA EXPORT
# ==========================================
elif workspace_mode == "System Data Export":
    st.subheader("Data Warehousing & Evaluation Metrics Exports")
    st.markdown("Export human-verified prescription records into standardization target documents for ground-truth comparison evaluation tasks.")
    
    export_json_col, export_csv_col = st.columns(2)
    
    with export_json_col:
        st.markdown("#### Structured JSON Collection Store")
        st.caption("Exports complete nested structures including runtime processing metrics and multi-item lists.")
        if st.button("📥 Trigger Full JSON Data Store Export"):
            try:
                json_export_call = requests.get(f"{API_BASE_URL}/export/json")
                if json_export_call.status_code == 200:
                    st.success("JSON extraction configuration completed successfully.")
                    st.json(json_export_call.json())
                else:
                    st.error("Failed generation process tasks across backend configuration systems.")
            except Exception as e:
                st.error(f"System failure handling processing loop events: {str(e)}")
                
    with export_csv_col:
        st.markdown("#### Flattened Transformed CSV Record Output")
        st.caption("Flattens primary record configurations to enable statistical distribution dashboard evaluations.")
        if st.button("📥 Trigger Flattened CSV Data Store Export"):
            try:
                csv_export_call = requests.get(f"{API_BASE_URL}/export/csv")
                if csv_export_call.status_code == 200:
                    st.success("CSV extraction data file generated on local system workspace nodes.")
                    st.json(csv_export_call.json())
                else:
                    st.error("Failed validation target generation processes.")
            except Exception as e:
                st.error(f"System error capturing export parameters: {str(e)}")