# Very simple schema inference: collects fields and types from sample docs
def infer_schema(docs):
    schema = {"type": "object", "properties": {}}
    for d in docs:
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            t = type(v).__name__
            if k not in schema["properties"]:
                schema["properties"][k] = {"types": set()}
            schema["properties"][k]["types"].add(t)
    # convert sets to lists
    for k in list(schema["properties"].keys()):
        schema["properties"][k]["types"] = list(schema["properties"][k]["types"])
    return schema
