
"""
Secure lab app.
Local learning only. Listens on 127.0.0.1.

Mirrors the search in My Security Manager (GET /api/entries?q=)
but uses parameterized SQL to prevent SQL injection.
"""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DB_PATH = Path(__file__).resolve().parent / "lab.db"
HOST, PORT = "127.0.0.1", 8200


def init_db() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as con:
        con.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                username TEXT,
                password_hash TEXT
            );

            CREATE TABLE entries (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                site_name TEXT,
                username TEXT,
                password_ciphertext BLOB
            );

            INSERT INTO users VALUES
                (1, 'alice', '$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaC1hbGljZQ'),
                (2, 'bob', '$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaC1ib2I');

            INSERT INTO entries VALUES
                (1, 1, 'Bank', 'alice', x'00'),
                (2, 1, 'GitHub', 'alice@example.com', x'00'),
                (3, 2, 'Email', 'bob@example.com', x'00');
            """
        )


def search_entries(q: str):
    # SECURE: parameterized SQL prevents SQL injection.
    sql = """
        SELECT id, site_name, username
        FROM entries
        WHERE user_id = ? AND site_name LIKE ?
    """

    params = (1, f"%{q}%")

    try:
        with sqlite3.connect(DB_PATH) as con:
            rows = con.execute(sql, params).fetchall()

        return 200, {
            "query": q,
            "rows": rows
        }

    except sqlite3.Error:
        # Avoid exposing internal database errors.
        return 500, {"error": "Database operation failed"}


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        url = urlparse(self.path)

        if url.path != "/search":
            self._send(404, {"detail": "not found"})
            return

        q = parse_qs(url.query).get("q", [""])[0]

        status, body = search_entries(q)
        self._send(status, body)

    def _send(self, status, body):
        data = json.dumps(body, default=str).encode()

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print("[lab]", fmt % args)


if __name__ == "__main__":
    init_db()

    print(
        f"Secure SQLi lab running at "
        f"http://{HOST}:{PORT}/search?q=... (Ctrl+C to stop)"
    )

    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
