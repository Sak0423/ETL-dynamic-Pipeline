# Very basic transformer: casts numeric strings to numbers if possible, pass-through otherwise
def transform_doc(doc: dict):
    out = {}
    for k, v in doc.items():
        if isinstance(v, str):
            # try int
            try:
                out[k] = int(v)
                continue
            except Exception:
                pass
            try:
                out[k] = float(v)
                continue
            except Exception:
                pass
        out[k] = v
    return out
