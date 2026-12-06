import io
import pytest
from app import app, parse_csv


def csv(rows, header="Date,Time,Open,High,Low,Close,Volume"):
    return io.BytesIO((header + "\n" + "\n".join(rows) + "\n").encode())


def test_parses_date_time_columns_and_offset():
    df, info = parse_csv(csv(["2024.01.02,10:00,1.1,1.2,1.0,1.15,5", "2024.01.02,10:05,1.15,1.2,1.1,1.12,5"]), 2, False)
    assert df.t.iloc[0] == 1704189600 - 2 * 3600  # 2024-01-02 10:00 UTC minus broker UTC+2
    assert info == {"invalid": 0, "badOhlc": 0, "dup": 0, "gaps": 0}


def test_sorts_dedupes_and_counts_bad_rows():
    rows = ["2024-01-02,10:05,1,2,0.5,1.5,1", "2024-01-02,10:00,1,2,0.5,1.5,1", "2024-01-02,10:00,1,2,0.5,1.6,1",
            "2024-01-02,10:10,1,0.5,2,1.5,1", "2024-01-02,10:15,x,2,1,1.5,1"]
    df, info = parse_csv(csv(rows), 0, False)
    assert list(df.t.diff().dropna()) == [300.0] and info["dup"] == 1
    assert info["badOhlc"] == 1 and info["invalid"] == 1 and df.c.iloc[0] == 1.6  # last duplicate wins


def test_dayfirst_and_gap_detection():
    df, info = parse_csv(csv(["02/03/2024,10:00,1,2,0.5,1,1", "02/03/2024,10:05,1,2,0.5,1,1", "02/03/2024,10:30,1,2,0.5,1,1"]), 0, True)
    assert df.t.iloc[0] == 1709373600 and info["gaps"] == 1


def test_missing_columns_raises():
    with pytest.raises(ValueError):
        parse_csv(csv(["1,2"], header="Date,Foo"), 0, False)


def test_dataset_lifecycle_journal_and_validation(tmp_path, monkeypatch):
    import app as a
    monkeypatch.setattr(a, "DATA", str(tmp_path))
    c = app.test_client()
    rows = ["2024-01-02,10:%02d,1,2,0.5,1.5,1" % m for m in range(0, 15)]
    up = c.post("/api/csv", data={"file": (csv(rows), "eur.csv"), "sym": "EURUSD"})
    assert up.status_code == 200
    i = up.get_json()["id"]
    meta = c.get("/api/datasets").get_json()
    assert meta[0]["n"] == 15 and meta[0]["file"] == "eur.csv" and meta[0]["step"] == 60 and meta[0]["size"] > 0
    assert len(c.get("/api/datasets/" + i).get_json()["t"]) == 15
    trade = {"id": 7, "st": "closed", "pnl": 10, "notes": "", "evil": 1}
    assert c.post("/api/state/" + i, json={"trades": [trade]}).status_code == 200
    assert c.get("/api/trades").get_json()[0]["sym"] == "EURUSD"
    assert c.patch("/api/trade/%s/7" % i, json={"notes": "good entry", "pnl": 999, "evil": 2}).status_code == 200
    t = c.get("/api/trades").get_json()[0]
    assert t["notes"] == "good entry" and t["pnl"] == 10 and t["evil"] == 1  # only journal fields are editable
    assert c.get("/api/datasets/..%2fsecret").status_code == 404 and c.get("/api/state/not-an-id").status_code == 404
    assert c.delete("/api/datasets/" + i).status_code == 200 and c.get("/api/datasets").get_json() == []


def test_empty_and_tiny_files_are_rejected(tmp_path, monkeypatch):
    import app as a
    monkeypatch.setattr(a, "DATA", str(tmp_path))
    c = app.test_client()
    bad = c.post("/api/csv", data={"file": (io.BytesIO(b""), "e.csv")})
    assert bad.status_code == 400 and "Could not read" in bad.get_json()["error"]
    assert c.post("/api/csv", data={"file": (csv(["2024-01-02,10:00,1,2,0.5,1,1"]), "t.csv")}).status_code == 400
