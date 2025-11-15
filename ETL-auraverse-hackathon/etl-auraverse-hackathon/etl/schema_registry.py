# etl/schema_registry.py
import os, json, datetime, hashlib, traceback
from etl.schema_infer import infer_schema

def _nowz():
    return datetime.datetime.utcnow().isoformat() + "Z"

class SchemaRegistry:
    def __init__(self, storage_root="store"):
        self.root = storage_root
        self.schemas_dir = os.path.join(self.root, "schemas")
        os.makedirs(self.schemas_dir, exist_ok=True)

    def _source_dir(self, source_id):
        if not source_id:
            source_id = "default"
        d = os.path.join(self.schemas_dir, source_id)
        os.makedirs(d, exist_ok=True)
        return d

    def _latest_schema_path(self, source_id):
        d = self._source_dir(source_id)
        files = sorted([f for f in os.listdir(d) if f.endswith(".json")])
        return os.path.join(d, files[-1]) if files else None

    def get_latest_schema(self, source_id):
        p = self._latest_schema_path(source_id)
        if not p:
            return None
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            # corrupted file -> ignore
            return None

    def get_schema_history(self, source_id):
        d = self._source_dir(source_id)
        items = []
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                try:
                    with open(os.path.join(d,f),"r",encoding="utf-8") as fh:
                        items.append(json.load(fh))
                except Exception:
                    # skip corrupted entries
                    continue
        return items

    def compute_diff(self, old, new):
        # safe extraction of properties lists
        try:
            old_fields = old.get("fields", []) if isinstance(old, dict) else []
        except Exception:
            old_fields = []
        try:
            new_fields = new.get("fields", []) if isinstance(new, dict) else []
        except Exception:
            new_fields = []

        old_props = {}
        for p in old_fields:
            try:
                name = p.get("name") if isinstance(p, dict) else None
                if name:
                    old_props[name] = p
            except Exception:
                continue

        new_props = {}
        for p in new_fields:
            try:
                name = p.get("name") if isinstance(p, dict) else None
                if name:
                    new_props[name] = p
            except Exception:
                continue

        added = [k for k in new_props if k not in old_props]
        removed = [k for k in old_props if k not in new_props]
        type_changes = []
        for k in new_props:
            if k in old_props:
                old_t = old_props[k].get("type")
                new_t = new_props[k].get("type")
                if old_t != new_t:
                    type_changes.append({"field": k, "old": old_t, "new": new_t})
        return {"added": added, "removed": removed, "type_changes": type_changes}

    def register_schema_for_source(self, source_id, sample_docs, file_id=None):
        """
        Infer schema from sample_docs and store schema metadata safely.

        Returns: (schema_id, doc, diff)
        """
        # ensure sample_docs is a list
        if not sample_docs:
            sample_docs = []
        if not isinstance(sample_docs, list):
            sample_docs = [sample_docs]

        # Ensure we pass only dicts to infer_schema
        safe_docs = [d for d in sample_docs if isinstance(d, dict)]
        try:
            schema = infer_schema(safe_docs)
        except Exception as e:
            # if infer fails, fallback to empty schema
            schema = {"type": "object", "properties": {}}

        # make sure schema has expected shape
        if not isinstance(schema, dict):
            schema = {"type": "object", "properties": {}}
        properties = schema.get("properties", {}) or {}

        schema_id = f"schema_{hashlib.sha1(json.dumps(properties, sort_keys=True).encode()).hexdigest()[:8]}"
        generated_at = _nowz()

        doc = {
            "schema_id": schema_id,
            "generated_at": generated_at,
            "compatible_dbs": ["postgresql", "mongodb"],
            "fields": [],
            "primary_key_candidates": [],
            "migration_notes": "",
        }

        # convert infer output to field list defensively
        for k, v in (properties.items() if isinstance(properties, dict) else []):
            try:
                types = v.get("types", []) if isinstance(v, dict) else []
                example = v.get("example") if isinstance(v, dict) else None
                chosen = self._choose_type(types)
                nullable = False
                if isinstance(types, list) and any(t in ("NoneType", "None") for t in types):
                    nullable = True
                doc["fields"].append({
                    "name": k,
                    "path": f"$.{k}",
                    "type": chosen,
                    "nullable": nullable,
                    "example_value": example,
                    "confidence": round(0.8 + 0.05 * min(len(types) if isinstance(types, list) else 0, 4), 2)
                })
            except Exception:
                # skip malformed property entries
                continue

        # compute diff with previous schema if possible
        prev = self.get_latest_schema(source_id)
        diff = self.compute_diff(prev, doc)

        # add migration note if changed
        if diff.get("added") or diff.get("removed") or diff.get("type_changes"):
            doc["migration_notes"] = f"Diff detected: +{len(diff.get('added',[]))} -{len(diff.get('removed',[]))} changes"

        # store the schema
        try:
            p = os.path.join(self._source_dir(source_id), f"{generated_at}__{schema_id}.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=2)
        except Exception as e:
            # if writing fails, include traceback in returned doc (but do not raise)
            doc["storage_error"] = str(e)
            doc["storage_traceback"] = traceback.format_exc()

        return schema_id, doc, diff

    def _choose_type(self, types_list):
        # robust mapping for type names
        try:
            if not types_list:
                return "string"
            # normalize type names to lowercase strings
            norm = ",".join([str(t).lower() for t in types_list])
            if "int" in norm and "float" not in norm:
                return "integer"
            if "float" in norm or "double" in norm or "decimal" in norm:
                return "decimal"
            if "bool" in norm:
                return "boolean"
        except Exception:
            pass
        return "string"
