"""A small TikiAPI REST client for the remake scripts: the key from TIKIAPI_KEY (never printed), uploads, price
estimates, orders that are recorded before they are polled, and downloads. Standard library only."""
import json
import mimetypes
import os
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("TIKIAPI_BASE_URL", "https://api.tikiapi.com/v1").rstrip("/")
FINAL = {"succeeded", "failed", "canceled", "cancelled"}


def _key():
    k = os.environ.get("TIKIAPI_KEY")
    if not k:
        raise SystemExit("Set TIKIAPI_KEY in the environment (a key from tikiapi.com/dashboard/keys); never paste it in chat.")
    return k


def call(method, path, body=None, raw=None, ctype="application/json", headers=None, timeout=300):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = {"authorization": f"Bearer {_key()}", "accept": "application/json", **(headers or {})}
    if data is not None:
        h["content-type"] = ctype
    req = urllib.request.Request(f"{BASE}{path}", data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path}: HTTP {e.code} {e.read()[:600].decode(errors='replace')}")


def upload(path):
    """A local file → a link the API accepts (kept 48 h)."""
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return call("POST", "/uploads", raw=open(path, "rb").read(), ctype=ctype)["url"]


def estimate(body):
    return call("POST", "/generations/estimate", body)


def order(body, record):
    """Place one order. Its id is appended to `record` (a .jsonl file) at once, so a lost answer is resumed, never re-ordered."""
    gen = call("POST", "/generations", body, headers={"idempotency-key": str(uuid.uuid4())})
    with open(record, "a", encoding="utf-8") as f:
        f.write(json.dumps({"id": gen["id"], "model": body.get("model"), "at": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")
    return gen


def wait(gen_id, every=15, say=print):
    last = None
    while True:
        try:
            gen = call("GET", f"/generations/{gen_id}")
        except SystemExit as e:  # a blip is not a failure: the order lives on
            say(f"{gen_id}: poll failed ({str(e)[:80]}), retrying")
            time.sleep(every)
            continue
        if gen["status"] != last:
            say(f"{gen_id}: {gen['status']}")
            last = gen["status"]
        if gen["status"] in FINAL:
            return gen
        time.sleep(every)


def download(gen, out):
    url = gen["outputs"][0]["url"]
    with urllib.request.urlopen(url, timeout=300) as r, open(out, "wb") as f:
        f.write(r.read())
    return out


def generate(body, out, record, say=print):
    """Order, wait, save the first output to `out`. Returns the finished order."""
    gen = order(body, record)
    say(f"ordered {gen['id']} ({body.get('model')})")
    gen = wait(gen["id"], say=say)
    if gen["status"] != "succeeded":
        raise SystemExit(f"order {gen['id']} {gen['status']}: {json.dumps(gen.get('error'))[:400]}")
    download(gen, out)
    return gen
