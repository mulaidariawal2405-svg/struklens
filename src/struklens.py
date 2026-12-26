#!/usr/bin/env python3
"""StrukLens: photo of a receipt or food label -> checked structured record.

VisionPsy2-850M does the seeing. This module does the trusting:
deterministic validation, arithmetic re-checks, expiry ranking, and
explicit uncertainty flags, so a small on-device model can be used
for an everyday task without silently inventing numbers.
Pure standard library. The model is reached through a local
llama.cpp server (OpenAI-compatible) or any compatible endpoint.
"""
import base64
import json
import re
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path

PROMPT = """Read this image of a shopping receipt or food label.
Reply with ONLY a JSON object, no other text, in exactly this shape:
{"store": string or null,
 "items": [{"name": string, "qty": number, "price": number or null,
            "expiry": "YYYY-MM-DD" or null, "uncertain": true or false}],
 "total": number or null, "currency": string or null}
Rules: copy numbers exactly as printed. "qty" is how many units were
bought, never a weight or size like 500g, use 1 for a single labelled
product. If a value is blurry, cut off,
or you are guessing, set it to null and set "uncertain": true for that
item. Never invent a price, date, or item that is not visible."""

MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".webp": "image/webp"}


def image_data_uri(path):
    p = Path(path)
    mime = MIME.get(p.suffix.lower())
    if mime is None:
        raise ValueError(f"unsupported image type: {p.suffix}")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def ask_model(image_path, endpoint="http://127.0.0.1:8080/v1/chat/completions",
              model="qvac/VisionPsy2-850M-GGUF", timeout=600):
    """One VisionPsy2 call through a local llama.cpp server."""
    body = {
        "model": model,
        "temperature": 0,
        "messages": [{"role": "user", "content": [
            {"type": "image_url",
             "image_url": {"url": image_data_uri(image_path)}},
            {"type": "text", "text": PROMPT},
        ]}],
    }
    req = urllib.request.Request(
        endpoint, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"]


def parse_model_json(text):
    """Extract the JSON object even if the model wraps it in prose/fences."""
    if not isinstance(text, str):
        raise ValueError("model answer is not text")
    cleaned = re.sub(r"```(?:json)?", "", text)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model answer")
    return json.loads(cleaned[start:end + 1])


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def validate(record, today=None):
    """Deterministic checks. Returns (clean_record, corrections, warnings).

    Corrections are values we recompute ourselves. Warnings are things
    a human should look at. Nothing is silently overwritten: the raw
    model record is kept by the caller.
    """
    today = today or date.today()
    corrections, warnings = [], []
    items = []
    for raw in record.get("items") or []:
        if not isinstance(raw, dict) or not raw.get("name"):
            warnings.append(f"dropped item without a name: {raw!r}")
            continue
        item = {
            "name": str(raw["name"]).strip(),
            "qty": _num(raw.get("qty")) or 1,
            "price": _num(raw.get("price")),
            "expiry": None,
            "uncertain": bool(raw.get("uncertain")),
        }
        exp = raw.get("expiry")
        if exp:
            try:
                item["expiry"] = datetime.strptime(
                    str(exp), "%Y-%m-%d").date().isoformat()
            except ValueError:
                item["uncertain"] = True
                warnings.append(
                    f"{item['name']}: unreadable expiry {exp!r}, marked uncertain")
        if item["price"] is None:
            item["uncertain"] = True
            warnings.append(f"{item['name']}: no readable price")
        if item["price"] is not None and item["price"] < 0:
            item["uncertain"] = True
            warnings.append(f"{item['name']}: negative price {item['price']}")
        items.append(item)

    known = [i for i in items if i["price"] is not None]
    computed = round(sum(i["qty"] * i["price"] for i in known), 2)
    total = _num(record.get("total"))
    if total is not None and known and abs(computed - total) > 0.01:
        if len(known) == len(items) and not (
                computed > 10 * max(total, 1)
                and any(i["qty"] > 100 for i in items)):
            corrections.append(
                f"total corrected {total} -> {computed} (sum of items)")
            total = computed
        elif len(known) == len(items):
            # A wild mismatch usually means a misread quantity, e.g. a
            # 500g label read as qty 500. Keep the printed total and flag.
            for i in items:
                if i["qty"] > 100:
                    i["uncertain"] = True
            warnings.append(
                f"items sum {computed} is far from printed total {total}, "
                "likely a misread quantity, total kept as printed")
        else:
            warnings.append(
                f"printed total {total} does not match readable items "
                f"sum {computed}, some prices unreadable, total kept as printed")
    elif total is None and known and len(known) == len(items):
        corrections.append(f"total filled from items: {computed}")
        total = computed

    def expiry_rank(i):
        if not i["expiry"]:
            return (2, "")
        return (0 if i["expiry"] < today.isoformat() else 1, i["expiry"])

    for i in items:
        if i["expiry"] and i["expiry"] < today.isoformat():
            warnings.append(f"{i['name']}: expired {i['expiry']}")
    items.sort(key=expiry_rank)

    clean = {
        "store": record.get("store"),
        "items": items,
        "total": total,
        "currency": record.get("currency"),
        "use_first": [i["name"] for i in items if i["expiry"]][:3],
        "needs_human_check": [i["name"] for i in items if i["uncertain"]],
    }
    return clean, corrections, warnings


def run(image_path, endpoint="http://127.0.0.1:8080/v1/chat/completions",
        raw_answer=None, today=None):
    raw_text = raw_answer if raw_answer is not None else ask_model(
        image_path, endpoint=endpoint)
    record = parse_model_json(raw_text)
    clean, corrections, warnings = validate(record, today=today)
    return {"image": str(image_path), "raw_model_answer": raw_text,
            "result": clean, "corrections": corrections,
            "warnings": warnings}


def main(argv):
    if len(argv) < 2:
        print("usage: struklens.py IMAGE [--endpoint URL] [--raw-file FILE]")
        return 2
    image, endpoint, raw = argv[1], "http://127.0.0.1:8080/v1/chat/completions", None
    it = iter(argv[2:])
    for a in it:
        if a == "--endpoint":
            endpoint = next(it)
        elif a == "--raw-file":
            raw = Path(next(it)).read_text()
    print(json.dumps(run(image, endpoint, raw), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
