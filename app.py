"""Backtest Pro server: serves the UI and stores datasets/state as plain JSON files under data/."""
import json, os, re, uuid
from datetime import datetime, timezone
from io import BytesIO

import pandas as pd
from flask import Flask, request, jsonify, render_template, send_file

app = Flask(__name__, static_folder="static", template_folder="templates")
NAV = [("home", "Home", "/", "home"), ("workspace", "Workspace", "/workspace", "chart"), ("data", "Data", "/data", "data"),
       ("journal", "Journal", "/journal", "book"), ("analytics", "Analytics", "/analytics", "bars"), ("settings", "Settings", "/settings", "sliders")]
_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICONS = {k: _ICON % v for k, v in {
    "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
    "chart": '<path d="M8 3v3M8 14v4M16 6v3M16 17v3"/><rect x="5.5" y="6" width="5" height="8" rx="1"/><rect x="13.5" y="9" width="5" height="8" rx="1"/>',
    "data": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "book": '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3V4z"/><path d="M9 8h6M9 12h6"/>',
    "bars": '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
    "sliders": '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    "heart": '<path d="M20.8 5.6a5 5 0 0 0-7.1 0L12 7.3l-1.7-1.7a5 5 0 0 0-7.1 7.1l1.7 1.7L12 21l7.1-6.6 1.7-1.7a5 5 0 0 0 0-7.1z"/>',
    "chevron": '<path d="M15 6l-6 6 6 6"/>'}.items()}
app.config["MAX_CONTENT_LENGTH"] = 300 * 1024 * 1024  # reject oversized uploads
DATA = "data"
REPO = os.environ.get("BTP_REPO_URL", "https://github.com/YOUR_USERNAME/backtest-pro")  # set this to your repository
VERSION = "1.1.0"
ID = re.compile(r"^[a-f0-9]{12}$")
EDITABLE = {"notes", "mist", "strat", "q"}  # journal fields that can be patched


def path(*p):
    os.makedirs(os.path.join(DATA, "ds"), exist_ok=True)
    return os.path.join(DATA, *p)


def read(p, default):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write(p, obj):
    with open(p, "w") as f:
        json.dump(obj, f)


def first(cols, *keys):
    for k in keys:
        for c in cols:
            if c.startswith(k):
                return c


def parse_csv(f, offset_h, dayfirst):
    df = pd.read_csv(f, sep=None, engine="python")
    df.columns = [str(c).strip().lower().strip("<>") for c in df.columns]
    cols = list(df.columns)
    d = first(cols, "date", "datetime", "timestamp", "time")
    if d is None:
        raise ValueError("No date/time column found. Found: %s" % cols)
    tcol = "time" if "time" in cols and d != "time" else None
    s = df[d].astype(str) + (" " + df[tcol].astype(str) if tcol else "")
    ts = pd.to_datetime(s, dayfirst=dayfirst, errors="coerce")
    o, h, l, c = (first(cols, k) for k in ("open", "high", "low", "close"))
    v = first(cols, "vol", "tick")
    if None in (o, h, l, c):
        raise ValueError("Need Open, High, Low, Close columns. Found: %s" % cols)
    out = pd.DataFrame({
        "t": (ts - pd.Timestamp(0)).dt.total_seconds() - offset_h * 3600,
        "o": pd.to_numeric(df[o], errors="coerce"), "h": pd.to_numeric(df[h], errors="coerce"),
        "l": pd.to_numeric(df[l], errors="coerce"), "c": pd.to_numeric(df[c], errors="coerce"),
        "v": pd.to_numeric(df[v], errors="coerce").fillna(0) if v else 0.0})
    n_raw = len(out)
    out = out.dropna()
    invalid = n_raw - len(out)
    bad = int((out.h < out.l).sum())
    out = out[out.h >= out.l]
    n0 = len(out)
    out = out.sort_values("t").drop_duplicates("t", keep="last")
    dt = out.t.diff().dropna()
    step = dt.median() if len(dt) else 60
    gaps = int(((dt > step * 1.5) & (dt < 172800)).sum())
    return out, {"invalid": invalid, "badOhlc": bad, "dup": n0 - len(out), "gaps": gaps}


@app.after_request
def security_headers(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Cache-Control"] = "no-cache"  # always pick up the latest files after an update
    return r


def page(name):
    title = next(label for key, label, _, _ in NAV if key == name)
    return render_template(name + ".html", page=name, nav=NAV, icons=ICONS, title=title, repo=REPO, version=VERSION)


@app.route("/")
def home():
    return page("home")


@app.route("/workspace")
def workspace():
    return page("workspace")


@app.route("/data")
def data_page():
    return page("data")


@app.route("/journal")
def journal_page():
    return page("journal")


@app.route("/analytics")
def analytics_page():
    return page("analytics")


@app.route("/settings")
def settings_page():
    return page("settings")


@app.post("/api/csv")
def upload():
    f = request.files.get("file")
    if f is None:
        return jsonify(error="No file uploaded"), 400
    raw = f.read()
    try:
        df, info = parse_csv(BytesIO(raw), float(request.form.get("offset", 0) or 0), request.form.get("dayfirst") == "1")
        if len(df) < 10:
            raise ValueError("Fewer than 10 valid rows were found")
    except Exception as e:
        return jsonify(error="Could not read this CSV: %s" % e), 400
    i = uuid.uuid4().hex[:12]
    step = float(df.t.diff().dropna().median()) if len(df) > 1 else 60
    sym = (request.form.get("sym") or "SYMBOL")[:20]
    meta = {"id": i, "sym": sym, "file": os.path.basename(f.filename or "upload.csv")[:80], "size": len(raw), "n": len(df),
            "from": float(df.t.iloc[0]), "to": float(df.t.iloc[-1]), "step": step,
            "at": datetime.now(timezone.utc).isoformat()}
    data = {"id": i, "sym": sym, "info": info, "dup": info["dup"], **{k: df[k].tolist() for k in "tohlcv"}}
    write(path("ds", i + ".json"), data)
    write(path("index.json"), index() + [meta])
    return jsonify(data)


def index():
    return read(path("index.json"), [])


@app.get("/api/datasets")
def datasets():
    return jsonify(index())


@app.get("/api/datasets/<i>")
def dataset(i):
    p = path("ds", i + ".json")
    if not ID.match(i) or not os.path.exists(p):
        return jsonify(error="Dataset not found"), 404
    return send_file(p)


@app.delete("/api/datasets/<i>")
def delete(i):
    if not ID.match(i):
        return jsonify(error="Dataset not found"), 404
    for suffix in (".json", ".state.json"):
        try:
            os.remove(path("ds", i + suffix))
        except OSError:
            pass
    write(path("index.json"), [m for m in index() if m["id"] != i])
    return jsonify(ok=1)


@app.route("/api/state/<i>", methods=["GET", "POST"])
def state(i):
    if not ID.match(i):
        return jsonify(error="Dataset not found"), 404
    p = path("ds", i + ".state.json")
    if request.method == "POST":
        write(p, request.get_json(silent=True) or {})
        return jsonify(ok=1)
    return jsonify(read(p, {}))


@app.get("/api/trades")
def all_trades():
    out = []
    for m in index():
        for t in read(path("ds", m["id"] + ".state.json"), {}).get("trades", []):
            t.setdefault("ds", m["id"]); t.setdefault("sym", m["sym"])
            out.append(t)
    return jsonify(out)


@app.patch("/api/trade/<i>/<tid>")
def patch_trade(i, tid):
    if not ID.match(i):
        return jsonify(error="Dataset not found"), 404
    p = path("ds", i + ".state.json")
    st = read(p, {})
    for t in st.get("trades", []):
        if str(t.get("id")) == tid:
            t.update({k: str(v)[:5000] for k, v in (request.get_json(silent=True) or {}).items() if k in EDITABLE})
            write(p, st)
            return jsonify(ok=1)
    return jsonify(error="Trade not found"), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
