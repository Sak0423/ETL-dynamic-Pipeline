# etl/parser.py
import re, json
from bs4 import BeautifulSoup
import io, csv

def try_parse_json(text):
    try:
        return json.loads(text)
    except:
        return None

def extract_json_fragments(text):
    # naive: look for {...} blocks and try to json.loads them
    fragments = []
    # find braces blocks - simple regex (may be imperfect but works for many cases)
    candidates = re.findall(r"\{(?:[^{}]|(?R))*\}", text, re.DOTALL) if False else re.findall(r"\{[\s\S]*?\}", text)
    # fallback scanning lines too (smaller fragments)
    for c in candidates:
        obj = try_parse_json(c)
        if obj is not None:
            fragments.append(obj)
    # also try to parse the whole text
    full = try_parse_json(text)
    if full:
        fragments.insert(0, full)
    return fragments

def extract_html_tables(text):
    tables = []
    try:
        soup = BeautifulSoup(text, "html.parser")
        for table in soup.find_all("table"):
            headers = []
            # header
            thead = table.find("thead")
            if thead:
                headers = [th.get_text(strip=True) for th in thead.find_all("th")]
            rows = []
            for tr in table.find_all("tr"):
                cols = [td.get_text(strip=True) for td in tr.find_all(["td","th"])]
                if cols:
                    rows.append(cols)
            # convert rows with headers
            if headers and rows:
                for r in rows[1:] if len(rows) > 1 else rows:
                    obj = {}
                    for i, h in enumerate(headers):
                        if i < len(r): obj[h] = r[i]
                    tables.append(obj)
            else:
                # try guess header from first row
                if rows and len(rows) >= 1 and len(rows[0]) > 1:
                    hdr = rows[0]
                    for r in rows[1:]:
                        obj = {}
                        for i, h in enumerate(hdr):
                            if i < len(r): obj[h] = r[i]
                        tables.append(obj)
    except Exception:
        pass
    return tables

def extract_kv_pairs(text):
    kv = []
    lines = text.splitlines()
    for line in lines:
        if ":" in line:
            parts = line.split(":", 1)
            key = parts[0].strip()
            val = parts[1].strip()
            if key and val:
                kv.append((key, val))
    return kv

def extract_csv_fragments(text):
    fragments = []
    lines = [ln for ln in text.splitlines() if ln.strip()]
    for i in range(len(lines)):
        # take a small block
        block = "\n".join(lines[i:i+6])
        if "," in block:
            # try to parse as csv
            try:
                reader = csv.reader(io.StringIO(block))
                rows = list(reader)
                if len(rows) >= 1 and len(rows[0]) > 1:
                    headers = rows[0]
                    for row in rows[1:]:
                        obj = {}
                        for j, h in enumerate(headers):
                            obj[h.strip()] = row[j].strip() if j < len(row) else ""
                        fragments.append(obj)
            except Exception:
                pass
    return fragments

def extract_fragments_from_bytes(b: bytes, filename: str = None, mimetype: str = None):
    text = None
    try:
        text = b.decode("utf-8", errors="ignore")
    except:
        text = str(b)
    result = {}
    # If PDF, we flag OCR requirement (do not attempt heavy OCR here)
    if filename and filename.lower().endswith(".pdf"):
        result["raw_text"] = text[:1000]
        result["note"] = "pdf_detected_no_ocr"
        # we still try to find fragments in decoded text
    # JSON fragments
    jsons = extract_json_fragments(text)
    result["json_fragments"] = jsons
    # HTML tables
    html_tables = extract_html_tables(text)
    result["html_tables"] = html_tables
    # CSV fragments
    csvs = extract_csv_fragments(text)
    result["csv_fragments"] = csvs
    # KV pairs
    kv = extract_kv_pairs(text)
    result["kv_pairs"] = kv
    # Raw text (truncated)
    result["raw_text"] = text[:5000]
    return result
