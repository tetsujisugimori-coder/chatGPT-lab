#!/usr/bin/env python3
"""UAB6 AF–AG: bounded, in-memory SQLite lab and fixed Python comparison."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import argparse
import json
import math
from pathlib import Path
import re
import sqlite3
import time

DATA = (("A", "承認済みA", 7), ("B", "保留B", 11), ("C", "承認済みC", 4))
HEADERS = ("id", "label", "value")
FUNCTIONS = frozenset(("abs","avg","coalesce","count","length","lower","max","min","round","sum","upper"))
LIMIT = 4096
MAX_ROWS = 30


class StudyError(Exception):
    pass


def _connect():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE items(id TEXT PRIMARY KEY, label TEXT NOT NULL, value INTEGER NOT NULL)")
    db.executemany("INSERT INTO items VALUES (?, ?, ?)", DATA)
    db.commit()
    db.execute("PRAGMA query_only=ON")
    db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, LIMIT + len("EXPLAIN QUERY PLAN "))
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 64 * 1024)
    db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 40)
    db.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 4)
    db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 12)
    db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    db.setlimit(sqlite3.SQLITE_LIMIT_VDBE_OP, 3000)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA temp_store=MEMORY")
    def authorize(action, x, y, database, source):
        if source is not None:
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ and x == "items" and ((database == "main" and y in HEADERS) or (database in ("main", None) and y == "")):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and (y or "").lower() in FUNCTIONS:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    db.set_authorizer(authorize)
    return db


def _bounded(db, seconds=0.15):
    deadline = time.monotonic() + seconds
    budget = 80
    def interrupt():
        nonlocal budget
        budget -= 1
        return int(budget < 0 or time.monotonic() >= deadline)
    db.set_progress_handler(interrupt, 100)
    return deadline


def run_sql(sql):
    if not isinstance(sql, str) or not sql or "\0" in sql or len(sql.encode("utf-8")) > LIMIT:
        raise StudyError("SQLはUTF-8で4096バイト以内です。")
    if not re.match(r"\s*SELECT\b", sql, re.IGNORECASE):
        raise StudyError("先頭をSELECTとする単一の読取文だけを実行します。")
    db = _connect()
    try:
        deadline = _bounded(db)
        plan_cur = db.execute("EXPLAIN QUERY PLAN " + sql)
        plan = [row[3] for row in plan_cur.fetchmany(MAX_ROWS + 1)]
        cur = db.execute(sql)
        columns = [col[0] for col in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
        if any(isinstance(cell, bytes) or isinstance(cell, float) and not math.isfinite(cell) for row in rows for cell in row):
            raise StudyError("表示できない値です。有限数、文字列またはNULLを使用してください。")
        if time.monotonic() >= deadline:
            raise StudyError("時間上限で中止しました。")
        return {"kind":"sqlite","sqlite_version":sqlite3.sqlite_version,"columns":columns,
                "rows":rows[:MAX_ROWS],"plan":plan[:MAX_ROWS],"plan_truncated":len(plan)>MAX_ROWS,
                "row_count":min(len(rows),MAX_ROWS),"truncated":len(rows)>MAX_ROWS,
                "row_scope":"returned result rows only; aggregates do not identify contributing rows",
                "plan_scope":"EXPLAIN QUERY PLAN; strategy, not executed input-row evidence"}
    except (sqlite3.Error, OverflowError, MemoryError) as error:
        message = "単一SELECT・列名・許可関数・処理上限を確認してください。"
        if getattr(error,"sqlite_errorcode",None)==sqlite3.SQLITE_INTERRUPT:
            message = "実行時間または処理量の上限で中止しました。"
        raise StudyError(message) from None
    finally:
        db.close()


def validate_ids(ids):
    if not isinstance(ids,list) or not 1 <= len(ids) <= len(DATA):
        raise StudyError("A、B、Cから1〜3件を選んでください。")
    if any(not isinstance(i,str) or i not in ("A","B","C") for i in ids) or len(set(ids))!=len(ids):
        raise StudyError("選択にはA、B、Cだけを重複なしで指定してください。")
    return tuple(sorted(ids))


def run_python(ids):
    ids = validate_ids(ids)
    rows = [dict(zip(HEADERS,r)) for r in DATA if r[0] in ids]
    return {"kind":"python","selected_rows":rows,"total":sum(r["value"] for r in rows),
            "execution":"actual Python selection and sum; no user program evaluation"}


def run_compare(ids):
    ids = validate_ids(ids)
    marks = ",".join("?" for _ in ids)
    details = "SELECT id,label,value FROM items WHERE id IN ("+marks+") ORDER BY id"
    sum_sql = "SELECT SUM(value) FROM items WHERE id IN ("+marks+")"
    db = _connect()
    try:
        _bounded(db)
        plan = [r[3] for r in db.execute("EXPLAIN QUERY PLAN "+sum_sql,ids)]
        rows = [dict(zip(HEADERS,r)) for r in db.execute(details,ids)]
        total = db.execute(sum_sql,ids).fetchone()[0]
    finally:
        db.close()
    python = run_python(list(ids))
    return {"kind":"comparison","sqlite":{"selected_rows":rows,"total":total,"plan":plan,
            "row_scope":"rows returned by separate SELECT with the same bound IDs; not a trace",
            "detail_sql":details,"aggregate_sql":sum_sql,"parameters":ids},
            "python":python,"row_sets_equal":rows==python["selected_rows"],"totals_equal":total==python["total"]}


def _json_pairs(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise StudyError("JSONの重複キーは受け付けません。")
        result[key]=value
    return result


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(4)
    def log_message(self, *_):
        pass
    def send_bytes(self,status,data,kind):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)
    def send_json(self, status, value):
        self.send_bytes(status,json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8"),"application/json; charset=utf-8")
    def local(self):
        port=self.server.server_port
        return self.headers.get_all("Host") in ([f"127.0.0.1:{port}"], [f"localhost:{port}"])
    def do_GET(self):
        if not self.local():
            return self.send_json(403,{"error":"ループバック専用です。"})
        if self.path == "/api/meta":
            return self.send_json(200,{"mode":"offline-synthetic-real-sqlite-and-python","dataset":DATA,"columns":HEADERS,
                                      "sqlite_version":sqlite3.sqlite_version,"max_rows":MAX_ROWS})
        item=self.server.static.get(self.path)
        if item:
            return self.send_bytes(200,*item)
        self.send_json(404,{"error":"対象がありません。"})
    def do_POST(self):
        if not self.local() or self.headers.get("Origin") not in (None,"http://"+self.headers.get("Host","")):
            return self.send_json(403,{"error":"ループバックの同一オリジン専用です。"})
        op={"/api/sql":("sql",run_sql),"/api/python":("ids",run_python),"/api/compare":("ids",run_compare)}.get(self.path)
        if not op:
            return self.send_json(404,{"error":"対象がありません。"})
        try:
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding") is not None:
                raise StudyError("Content-Type: application/json が必要です。")
            sizes=self.headers.get_all("Content-Length") or []
            if len(sizes)!=1 or not sizes[0].isascii() or not sizes[0].isdigit() or len(sizes[0])>4 or not 0<int(sizes[0])<=6500:
                raise StudyError("要求サイズが範囲外です。")
            n=int(sizes[0])
            data=self.rfile.read(n)
            if len(data)!=n:
                raise StudyError("要求本体が不足しています。")
            payload=json.loads(data.decode("utf-8"),object_pairs_hook=_json_pairs)
            if not isinstance(payload,dict) or set(payload)!={op[0]}:
                raise StudyError("入力フィールドが不正です。")
            value=op[1](payload[op[0]])
            self.send_json(200,value)
        except (ValueError, UnicodeError, RecursionError, StudyError) as error:
            self.send_json(400,{"error":str(error) if isinstance(error,StudyError) else "有効なUTF-8 JSONを指定してください。"})


def make_server(port):
    here=Path(__file__).resolve().parent
    static={"/":(here.joinpath("index.html").read_bytes(),"text/html; charset=utf-8"),
            "/app.js":(here.joinpath("app.js").read_bytes(),"text/javascript; charset=utf-8"),
            "/style.css":(here.joinpath("style.css").read_bytes(),"text/css; charset=utf-8")}
    server=HTTPServer(("127.0.0.1",port),Handler)
    server.static=static
    return server


if __name__=="__main__":
    ap=argparse.ArgumentParser(description="UAB6 SQLite/Python local research lab")
    ap.add_argument("--port",type=int,default=8765)
    a=ap.parse_args()
    with make_server(a.port) as s:
        print(f"UAB6: http://127.0.0.1:{s.server_port}/  (Ctrl+C to stop)",flush=True)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass
