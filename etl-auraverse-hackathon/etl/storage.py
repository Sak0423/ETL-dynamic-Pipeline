import os, json
RAW_DIR = os.path.join(os.getcwd(), "raw")
os.makedirs(RAW_DIR, exist_ok=True)

def write_raw(job_id: str, payload):
    path = os.path.join(RAW_DIR, f"{job_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path
