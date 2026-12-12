"""Shared pagination for COQL offsets and numbered CRM search pages."""

import json


def collect_pages(fetch, page_size, limit=None, *, require_complete=False):
    rows = []
    seen = set()
    page = 1
    while True:
        size = page_size if limit is None else min(page_size, limit - len(rows))
        result = fetch(page, len(rows), size)
        if not isinstance(result, dict):
            return {"error": "Invalid CRM response"}
        if "error" in result or result.get("status") in ("failure", "error"):
            return {"error": result.get("error") or result.get("message") or "CRM request failed"}
        payload = result.get("data")
        envelope = payload if isinstance(payload, dict) else result
        data = envelope.get("data")
        if data is None and "message" in envelope and not require_complete:
            data = []
        info = envelope.get("info", result.get("info", {}))
        if not isinstance(data, list) or not isinstance(info, dict):
            return {"error": "Invalid CRM page"}
        more = info.get("more_records")
        if "more_records" in info and not isinstance(more, bool):
            return {"error": "Invalid CRM more_records flag"}
        if more is None and require_complete:
            return {"error": "Missing more_records flag, cannot verify completeness"}
        if not data and more:
            return {"error": "CRM pagination did not advance"}
        if not all(isinstance(row, dict) for row in data):
            return {"error": "Invalid CRM record"}
        key = tuple(sorted(json.dumps(row.get("id", row), sort_keys=True) for row in data))
        if key in seen:
            return {"error": "CRM returned a repeated page"}
        seen.add(key)
        rows.extend(data[:size])
        if len(data) > size:
            if limit is None or len(rows) < limit:
                return {"error": "CRM exceeded requested page size"}
            more = True
        if not more or len(rows) == limit:
            return {"data": rows, "info": {"count": len(rows), "more_records": more}}
        page += 1
