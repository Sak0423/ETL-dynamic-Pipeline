import streamlit as st
import requests, json, os

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.title("ETL Auraverse — Upload")

st.write("Upload a JSON file or paste JSON text to send to the ingest endpoint.")

uploaded = st.file_uploader("Upload JSON file", type=["json"])
text_input = st.text_area("Or paste JSON text here")

if st.button("Send to /ingest"):
    payload = None
    files = None
    headers = {}
    if uploaded is not None:
        files = {"file": uploaded.getvalue()}
        resp = requests.post(f"{API_URL}/ingest", files={"file": uploaded.getvalue()})
    else:
        text = text_input.strip()
        try:
            payload = json.loads(text)
        except Exception as e:
            st.error("Invalid JSON: " + str(e))
            payload = None
        if payload is not None:
            resp = requests.post(f"{API_URL}/ingest", json=payload)
    if resp is not None:
        st.write("Response:")
        try:
            st.json(resp.json())
        except Exception:
            st.text(resp.text)
