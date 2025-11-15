# etl/storage.py
import os, json
from datetime import datetime

ROOT = os.path.join(os.getcwd(), "store")
RAW_DIR = os.path.join(ROOT, "raw")
RECORDS_DIR = os.path.join(ROOT, "records")
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(RECORDS_DIR, exist_ok=True)

def write_raw(file_id: str, meta: dict, content_bytes: bytes):
    path = os.path.join(RAW_DIR, f"{file_id}.bin")
    with open(path, "wb") as f:
        f.write(content_bytes)
    # also save meta
    with open(os.path.join(RAW_DIR, f"{file_id}.meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return path

def write_records(source_id: str, file_id: str, schema_id: str, fragments: dict):
    # flatten fragments into list of record dicts and save under records/<source_id>/
    target = os.path.join(RECORDS_DIR, source_id)
    os.makedirs(target, exist_ok=True)
    out = []
    # JSON fragments first
    for j in fragments.get("json_fragments", []):
        r = dict(j)
        r["_file_id"] = file_id
        r["_schema_id"] = schema_id
        out.append(r)
    # CSV fragments
    for c in fragments.get("csv_fragments", []):
        r = dict(c)
        r["_file_id"] = file_id
        r["_schema_id"] = schema_id
        out.append(r)
    # HTML tables
    for t in fragments.get("html_tables", []):
        r = dict(t)
        r["_file_id"] = file_id
        r["_schema_id"] = schema_id
        out.append(r)
    # kv pairs as single dict
    if fragments.get("kv_pairs"):
        kv = {k: v for k, v in fragments["kv_pairs"]}
        kv["_file_id"] = file_id
        kv["_schema_id"] = schema_id
        out.append(kv)
    # raw_text
    if fragments.get("raw_text"):
        r = {"_text": fragments.get("raw_text")[:200], "_file_id": file_id, "_schema_id": schema_id}
        out.append(r)
    # store combined file
    path = os.path.join(target, f"{file_id}.records.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    # also append to aggregated index file for quick retrieval
    index_path = os.path.join(target, "index.json")
    existing = []
    if os.path.exists(index_path):
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except:
            existing = []
    existing.extend(out)
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2)
    return len(out)

def load_records_for_source(source_id: str, schema_id: str = None):
    idx = os.path.join(RECORDS_DIR, source_id, "index.json")
    if not os.path.exists(idx):
        return None
    with open(idx, "r", encoding="utf-8") as f:
        arr = json.load(f)
    if schema_id:
        arr = [r for r in arr if r.get("_schema_id") == schema_id]
    return arr
