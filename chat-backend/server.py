"""Local two-person chat prototype. Run with Python 3.10 or newer."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "index.html" if (ROOT / "index.html").exists() else ROOT.parent / "index.html"


def create_server(port=8765, database=None):
    db_path = str(database or ROOT / "messages.sqlite3")
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL
        )""")

    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, data, content_type="application/json; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def json_response(self, status, value):
            self.respond(status, json.dumps(value).encode())

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/":
                self.respond(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/messages":
                try:
                    after = max(0, int(parse_qs(url.query).get("after", ["0"])[0]))
                except ValueError:
                    self.json_response(400, {"error": "Invalid message cursor"})
                    return
                with closing(sqlite3.connect(db_path)) as db:
                    db.row_factory = sqlite3.Row
                    rows = db.execute(
                        "SELECT * FROM messages WHERE id > ? ORDER BY id LIMIT 500", (after,)
                    ).fetchall()
                self.json_response(200, [dict(row) for row in rows])
            else:
                self.json_response(404, {"error": "Not found"})

        def do_POST(self):
            if urlsplit(self.path).path != "/messages":
                self.json_response(404, {"error": "Not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 32768:
                    raise ValueError()
                payload = json.loads(self.rfile.read(length))
                sender = payload["sender"].strip()
                body = payload["body"].strip()
                if not 1 <= len(sender) <= 50 or not 1 <= len(body) <= 4000:
                    raise ValueError()
            except (ValueError, TypeError, KeyError, AttributeError):
                self.json_response(400, {"error": "Enter a name and a message of up to 4000 characters"})
                return
            created = datetime.now(timezone.utc).isoformat()
            with closing(sqlite3.connect(db_path)) as db, db:
                cursor = db.execute(
                    "INSERT INTO messages (sender, body, created_at) VALUES (?, ?, ?)",
                    (sender, body, created),
                )
                message_id = cursor.lastrowid
            self.json_response(201, {
                "id": message_id, "sender": sender, "body": body, "created_at": created
            })

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    server = create_server()
    print("Local chat: http://127.0.0.1:8765", flush=True)
    print("Open two tabs and set a different name in each.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
