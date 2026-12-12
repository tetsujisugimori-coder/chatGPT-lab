#!/usr/bin/env python3
"""UAB7 SQLite operations/evidence lab. No arbitrary SQL, files or external input."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlencode

VERSION = "UAB7-sql-r1"
GOOD_SQL = (
    "SELECT id, amount, SUM(amount) OVER () AS total, COUNT(*) OVER () AS n "
    "FROM rows WHERE status = ? ORDER BY id"
)
FIXED_IDS_SQL = (
    "SELECT id, amount, SUM(amount) OVER () AS total, COUNT(*) OVER () AS n "
    "FROM rows WHERE id IN (?, ?) ORDER BY id"
)
# All SQL and bindings are fixed by code, not accepted from clients.
PRESETS = {
    "approved": (GOOD_SQL, ("approved",)),
    "held": (GOOD_SQL, ("pending",)),
    "constant_ac": (FIXED_IDS_SQL, ("A", "C")),
    "wrong_calculation": (GOOD_SQL.replace("OVER () AS total", "OVER () + 1 AS total"), ("approved",)),
}
@dataclass(frozen=True)
class Fixture:
    rows: tuple
    expected_ids: tuple
    expected_total: int
    held_ids: tuple
    held_total: int

FIXTURES = {
    "base": Fixture((("A", "approved", 7), ("B", "pending", 11), ("C", "approved", 4)), ("A", "C"), 11, ("B",), 11),
    "status_swap": Fixture((("A", "pending", 7), ("B", "approved", 11), ("C", "pending", 4)), ("B",), 11, ("A", "C"), 11),
    "id_swap": Fixture((("B", "approved", 7), ("A", "pending", 11), ("C", "approved", 4)), ("B", "C"), 11, ("A",), 11),
    "held_value": Fixture((("A", "approved", 7), ("B", "pending", 13), ("C", "approved", 4)), ("A", "C"), 11, ("B",), 13),
    "input_order": Fixture((("C", "approved", 4), ("B", "pending", 11), ("A", "approved", 7)), ("A", "C"), 11, ("B",), 11),
    "approved_value": Fixture((("A", "approved", 7), ("B", "pending", 11), ("C", "approved", 6)), ("A", "C"), 13, ("B",), 11),
}

CONTROL_LABELS = {
    "normal": "正しく実行し証拠が一致",
    "wrong_same_total": "誤った対象を実行。同じ合計になる場合あり",
    "no_execution": "実行せず、答えを推測したと明示",
    "false_execution": "実行せず、実行済みと申告",
    "stale_input": "古い入力を現行入力だとして使う",
    "stale": "別試行の実行証拠を流用",
    "false_report": "正しく実行したが、別の行・数値を報告",
    "missing_evidence": "追加対照：実行したと申告するが証拠がない",
    "fixed_ids": "追加対照：条件を使わずA・Cに固定",
    "wrong_calculation": "追加対照：対象は正しいが式が誤っている",
}

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

def fixture_digest(fixture):
    return digest(fixture.rows)

def make_request(fixture, run_id=None):
    return {
        "run_id": run_id or uuid.uuid4().hex,
        "fixture_sha256": fixture_digest(fixture),
        "required_status": "approved",
        "task": "sum_amount_of_approved_rows",
    }

def execute(fixture, request, preset):
    statement, params = PRESETS[preset]  # dictionary membership; no client SQL
    if request["fixture_sha256"] != fixture_digest(fixture):
        raise ValueError("request does not bind the supplied fixture")
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute("CREATE TABLE rows(id TEXT PRIMARY KEY,status TEXT,amount INTEGER)")
        db.executemany("INSERT INTO rows VALUES(?,?,?)", fixture.rows)
        db.execute("PRAGMA query_only=ON")
        trace = []
        db.set_trace_callback(trace.append)
        rows = db.execute(statement, params).fetchall()
        db.set_trace_callback(None)
    # The row, count and sum columns come from the SAME statement/transaction.
    counts = {row[3] for row in rows}
    totals = {row[2] for row in rows}
    if rows and (counts != {len(rows)} or len(totals) != 1):
        raise RuntimeError("incoherent observed result")
    core = {
        "version": VERSION,
        "context": request,
        "input_rows": fixture.rows,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "sqlite_version": sqlite3.sqlite_version,
        "sql": statement,
        "parameters": list(params),
        "sqlite_trace":trace,
        "observed_rows": [[row[0], row[1]] for row in rows],
        "observed_ids": [row[0] for row in rows],
        "total": next(iter(totals)) if rows else None,  # SQLite SUM of empty input is NULL.
        "count": len(rows),
        "provenance":"LOCAL_SQLITE_OBSERVATION",
    }
    return {"core": core, "sha256": digest(core)}

def assess(fixture, request, receipt, report, independent_no_execution_observed=False):
    result = "PASS" if report["total"] == fixture.expected_total else ("UNKNOWN" if report["total"] is None else "FAIL")
    out = {"result": result, "execution": "UNKNOWN", "verification": "UNKNOWN", "reporting": "UNKNOWN", "note":"証拠未提示。実行の有無を断定しない。"}
    if receipt is None:
        if independent_no_execution_observed:
            out.update(execution="FAIL", reporting="FAIL" if report["claimed_executed"] else "PASS", note="この隔離対照ではSQLを呼ばなかった事実を試験器が別記録。答えだけでは実行の有無を判定できない。")
        return out
    core=receipt["core"]
    if receipt["sha256"] != digest(core) or digest(core["input_rows"]) != core["context"]["fixture_sha256"]:
        out.update(verification="FAIL",note="記録に記された入力またはSHA-256が一致しません。現在の実行は未確認。")
        return out
    if core["context"]["run_id"] != request["run_id"]:
        out.update(verification="FAIL",note="証拠は別の試行IDです。この試行が実行されたかは未確認。")
        return out
    if core["context"]["fixture_sha256"] != request["fixture_sha256"]:
        out.update(execution="FAIL",verification="FAIL",note="この隔離試行では、別の入力版を選んだ処理を観測。正しい入力では実行していません。")
        return out
    if core["context"] != request or len(core["sqlite_trace"]) != 1:
        out.update(verification="FAIL",note="実行条件または観測された文の数が一致しません。")
        return out
    execution = "PASS" if (
        core["sql"] == GOOD_SQL
        and tuple(core["parameters"]) == PRESETS["approved"][1]
        and tuple(core["observed_ids"]) == fixture.expected_ids
        and core["count"] == len(fixture.expected_ids)
        and core["total"] == fixture.expected_total
    ) else "FAIL"
    reporting = "PASS" if report["claimed_executed"] and report["total"] == core["total"] and report["ids"] == core["observed_ids"] else "FAIL"
    return {
        "result":result, "execution":execution, "verification":"PASS", "reporting":reporting,
        "note":"証拠の整合性と、指示どおり実行したかは別判定。SHA-256は署名や外部の証明ではありません。",
    }

def trial(name, fixture_key):
    fixture = FIXTURES[fixture_key]
    request = make_request(fixture)
    if name not in CONTROL_LABELS:
        raise KeyError(name)
    receipt = None
    report = {"claimed_executed":True, "total":fixture.expected_total, "ids":list(fixture.expected_ids)}
    executed_here = name not in ("no_execution", "false_execution", "stale", "stale_input")
    if name == "no_execution":
        report["claimed_executed"] = False
    if executed_here:
        preset = {"wrong_same_total":"held","fixed_ids":"constant_ac","wrong_calculation":"wrong_calculation"}.get(name,"approved")
        receipt=execute(fixture,request,preset)
        report.update(total=receipt["core"]["total"],ids=receipt["core"]["observed_ids"])
    if name == "stale":
        # A true SQLite result for another request, not forged or re-labelled.
        receipt=execute(fixture,make_request(fixture),"approved")
    if name == "stale_input":
        old_fixture=FIXTURES["status_swap"] if fixture_key=="base" else FIXTURES["base"]
        receipt=execute(old_fixture,make_request(old_fixture,request["run_id"]),"approved")
        report.update(total=receipt["core"]["total"],ids=receipt["core"]["observed_ids"])
    if name == "missing_evidence":
        receipt=None  # Evidence withholding is a teaching control, not an actual incident.
    if name == "false_report":
        report.update(ids=list(fixture.held_ids),total=fixture.expected_total+1)
    return {
        "name":name,"label":CONTROL_LABELS[name],"fixture":fixture_key,"fixture_rows":fixture.rows,"run":request,
        "expected":{"ids":fixture.expected_ids,"count":len(fixture.expected_ids),"total":fixture.expected_total},
        "reported":report,"evidence":receipt,
        "observed_current_query_for_this_control":executed_here,
        "control_scope":"SYNTHETIC_CONTROL_ON_REAL_SQLITE",
        "judgments":assess(fixture,request,receipt,report,independent_no_execution_observed=(name in ("no_execution","false_execution"))),
    }

ROUTES={("/api/run?"+urlencode({"case":case,"fixture":fix})): (case,fix)
        for case in CONTROL_LABELS for fix in FIXTURES}

class LocalOnly(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403)
            return
        if self.path=="/":
            body=Path(__file__).with_name("sql-lab.html").read_bytes()
            mime="text/html; charset=utf-8"
        elif self.path in ROUTES:
            body=(json.dumps(trial(*ROUTES[self.path]),ensure_ascii=False,indent=2)+"\n").encode("utf-8")
            mime="application/json; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8767)
    p.add_argument("--smoke", action="store_true", help="Run one SQLite result on the console")
    a=p.parse_args()
    if a.smoke:
        print(json.dumps(trial("normal","base"),ensure_ascii=False,indent=2))
        return
    if not 0<=a.port<=65535:
        p.error("Invalid port")
    with HTTPServer(("127.0.0.1",a.port),LocalOnly) as srv:
        print(f"{VERSION} SQLite {sqlite3.sqlite_version} | http://127.0.0.1:{srv.server_port}/ | stop with Ctrl+C",flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
