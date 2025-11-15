# Minimal parser: if input is list -> return list of dicts, if single dict -> wrap
def parse_payload(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return [payload]
    # fallback: return single wrapped dict
    return [{"_raw": str(payload)}]
