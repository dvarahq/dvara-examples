"""A small MCP server with one tool, run_query, over a sample SQLite database of orders.

Only the Python standard library. The tool can only read: the database file is opened read-only, and SQLite refuses
every action but reading. To use your own data, replace this server with one for your database, with a login that can
only read, and keep the server name "warehouse" and the tool name "run_query".
"""
import datetime
import http.server
import json
import random
import sqlite3
import time

NAME = "warehouse"
DATABASE = "/tmp/warehouse.db"
MAX_ROWS = 200
MAX_SECONDS = 5
TOOL = {
    "name": "run_query",
    "description": "Runs one read-only SQL query (SQLite) and returns its rows as JSON. Tables: "
                   "customers(id, name, country), "
                   "orders(id, customer_id, placed_on DATE as YYYY-MM-DD, status, total_eur). "
                   "date('now') is today. At most 200 rows are returned.",
    "inputSchema": {"type": "object", "properties": {"sql": {"type": "string", "description": "One SELECT query"}},
                    "required": ["sql"], "additionalProperties": False},
}
READS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def prepare():
    """Makes the sample data: 40 customers and 600 orders over the last 60 days."""
    chance, today = random.Random(7), datetime.date.today()
    with sqlite3.connect(DATABASE) as db:
        db.executescript("DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS customers;"
                         "CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, country TEXT);"
                         "CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),"
                         " placed_on DATE, status TEXT, total_eur REAL);")
        db.executemany("INSERT INTO customers VALUES (?, ?, ?)",
                       [(i, f"Customer {i}", chance.choice(["DE", "FR", "IN", "NL", "US"])) for i in range(1, 41)])
        db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                       [(1000 + i, chance.randint(1, 40),
                         (today - datetime.timedelta(days=chance.randint(0, 59))).isoformat(),
                         chance.choice(["shipped", "shipped", "delivered", "delivered", "returned", "open"]),
                         round(chance.uniform(8, 400), 2)) for i in range(600)])


def run(arguments):
    sql, stop = arguments["sql"], time.monotonic() + MAX_SECONDS
    db = sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)
    try:
        db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in READS else sqlite3.SQLITE_DENY)
        db.set_progress_handler(lambda: time.monotonic() > stop, 10_000)
        cursor = db.execute(sql)
        if cursor.description is None:
            raise ValueError("only a query that returns rows is allowed")
        columns, rows = [column[0] for column in cursor.description], cursor.fetchmany(MAX_ROWS + 1)
        return json.dumps({"columns": columns, "rows": rows[:MAX_ROWS], "truncated": len(rows) > MAX_ROWS})
    finally:
        db.close()


def reply(message):
    """One JSON-RPC message of the Model Context Protocol; None for a notification."""
    method, params = message.get("method"), message.get("params") or {}
    if "id" not in message:
        return None
    if method == "initialize":
        result = {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                  "serverInfo": {"name": NAME, "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call" and params.get("name") == TOOL["name"]:
        try:
            text, failed = run(params.get("arguments") or {}), False
        except Exception as problem:  # the agent reads the reason and may try again
            text, failed = f"{type(problem).__name__}: {problem}", True
        result = {"content": [{"type": "text", "text": text}], "isError": failed}
    else:
        return {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": "not supported"}}
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if size > 1_000_000:
            return self.send(413)
        try:
            answer = reply(json.loads(self.rfile.read(size)))
        except (ValueError, AttributeError):
            return self.send(400)
        return self.send(202) if answer is None else self.send(200, json.dumps(answer).encode())

    def do_GET(self):
        self.send(405)

    def do_DELETE(self):
        self.send(405)

    def send(self, status, body=b""):
        self.send_response(status)
        if body:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *arguments):
        pass


if __name__ == "__main__":
    prepare()
    http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
