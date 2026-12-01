"""Independent, offline request lab. Python 3.11+, standard library only."""
import argparse
import json
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

KINDS = {"summary", "retry-demo", "fail-demo"}


class Conflict(ValueError):
    pass


def validate(payload):
    if not isinstance(payload, dict) or set(payload) != {"title", "kind"}:
        raise ValueError("Use apenas title e kind")
    if not isinstance(payload["title"], str) or not 1 <= len(payload["title"].strip()) <= 100:
        raise ValueError("Título deve ter 1 a 100 caracteres")
    if not isinstance(payload["kind"], str) or payload["kind"] not in KINDS:
        raise ValueError("Serviço não permitido")
    return {"title": payload["title"].strip(), "kind": payload["kind"]}


class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
              id TEXT PRIMARY KEY, request_key TEXT UNIQUE NOT NULL,
              original TEXT NOT NULL, title TEXT NOT NULL, kind TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'pending', version INTEGER NOT NULL DEFAULT 1,
              attempts INTEGER NOT NULL DEFAULT 0, due REAL NOT NULL DEFAULT 0,
              result TEXT, error TEXT);
            CREATE TABLE IF NOT EXISTS events (
              sequence INTEGER PRIMARY KEY, job_id TEXT NOT NULL,
              state TEXT NOT NULL, occurred REAL NOT NULL);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def event(db, job_id, state):
        db.execute("INSERT INTO events(job_id,state,occurred) VALUES(?,?,?)",
                   (job_id, state, time.time()))

    def create(self, key, payload):
        payload = validate(payload)
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key):
            raise ValueError("Idempotency-Key inválida")
        canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT * FROM jobs WHERE request_key=?", (key,)).fetchone()
            if previous:
                if previous["original"] != canonical:
                    raise Conflict("Chave já usada com outro conteúdo")
                return self.public(previous), False
            job_id = str(uuid.uuid4())
            db.execute("INSERT INTO jobs(id,request_key,original,title,kind) VALUES(?,?,?,?,?)",
                       (job_id, key, canonical, payload["title"], payload["kind"]))
            self.event(db, job_id, "pending")
            return self.public(db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()), True

    @staticmethod
    def public(row):
        return {k: row[k] for k in ("id", "title", "kind", "status", "version", "attempts", "result", "error")}

    def get(self, job_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            return self.public(row)

    def list(self):
        with self.connect() as db:
            return [self.public(x) for x in db.execute("SELECT * FROM jobs WHERE status!='deleted' ORDER BY rowid")]

    def change(self, job_id, version, payload=None):
        if type(version) is not int or version < 1:
            raise ValueError("version deve ser inteiro positivo")
        if payload is not None:
            payload = validate(payload)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            if row["version"] != version or row["status"] != "pending" or row["attempts"]:
                raise Conflict("Registro alterado ou já processado; atualize a tela")
            if payload is None:
                db.execute("UPDATE jobs SET status='deleted',version=version+1 WHERE id=?", (job_id,))
                self.event(db, job_id, "deleted")
            else:
                db.execute("UPDATE jobs SET title=?,kind=?,version=version+1 WHERE id=?",
                           (payload["title"], payload["kind"], job_id))
                self.event(db, job_id, "edited")
        return self.get(job_id)

    def process_one(self, now=None, max_attempts=3):
        """One atomic local computation. No network side effects inside this transaction."""
        now = time.time() if now is None else now
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jobs WHERE status IN ('pending','retry') AND due<=? ORDER BY rowid LIMIT 1", (now,)).fetchone()
            if row is None:
                return None
            attempts = row["attempts"] + 1
            failed = row["kind"] == "fail-demo" or (row["kind"] == "retry-demo" and attempts == 1)
            status = ("dead" if attempts >= max_attempts else "retry") if failed else "succeeded"
            result = None if failed else json.dumps({"synthetic": True, "service": "summary", "units": 42})
            db.execute("UPDATE jobs SET status=?,attempts=?,due=?,result=?,error=?,version=version+1 WHERE id=?",
                       (status, attempts, now + 2 ** attempts, result, "synthetic_failure" if failed else None, row["id"]))
            self.event(db, row["id"], status)
            return row["id"]

    def export(self):
        # Selected fields only. No titles or identifiers in the analytical dataset.
        return [{"kind": j["kind"], "status": j["status"], "attempts": j["attempts"], "synthetic": True}
                for j in self.list()]


def handler(store):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # No payload logging.

        def reply(self, status, value, **headers):
            body = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for key, val in headers.items():
                self.send_header(key.replace("_", "-"), val)
            self.end_headers()
            self.wfile.write(body)

        def dispatch(self):
            try:
                expected = f"127.0.0.1:{self.server.server_port}"
                if self.headers.get("Host") != expected:
                    self.reply(403, {"error": "Use o endereço local informado"})
                    return
                origin = self.headers.get("Origin")
                if origin and origin != "http://" + expected:
                    self.reply(403, {"error": "Origem não permitida"})
                    return
                path = urlsplit(self.path).path
                if self.command == "GET":
                    if path in ("/", "/app.js", "/style.css"):
                        name = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css"}[path]
                        body = (Path(__file__).parent / "web" / name).read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", {"index.html": "text/html; charset=utf-8", "app.js": "text/javascript", "style.css": "text/css"}[name])
                        self.send_header("Content-Length", str(len(body)))
                        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
                        self.end_headers()
                        self.wfile.write(body)
                    elif path == "/api/requests":
                        self.reply(200, store.list())
                    elif path == "/api/export":
                        self.reply(200, store.export())
                    elif re.fullmatch(r"/api/requests/[a-f0-9-]{36}", path):
                        self.reply(200, store.get(path.rsplit("/", 1)[1]))
                    else:
                        self.reply(404, {"error": "Não encontrado"})
                    return
                if self.headers.get("Content-Type") != "application/json":
                    self.reply(415, {"error": "Use application/json"})
                    return
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 4096:
                    self.reply(413, {"error": "Corpo inválido ou acima de 4 KB"})
                    return
                data = json.loads(self.rfile.read(size))
                if self.command == "POST" and path == "/api/requests":
                    job, created = store.create(self.headers.get("Idempotency-Key"), data)
                    self.reply(202 if created else 200, job, Location="/api/requests/" + job["id"], Retry_After="2")
                elif self.command == "POST" and path == "/api/worker":
                    if data != {}:
                        raise ValueError("Worker recebe objeto vazio")
                    self.reply(200, {"processed": store.process_one()})
                elif self.command in ("PATCH", "DELETE") and re.fullmatch(r"/api/requests/[a-f0-9-]{36}", path):
                    if not isinstance(data, dict) or set(data) != ({"version", "payload"} if self.command == "PATCH" else {"version"}):
                        raise ValueError("Contrato de alteração inválido")
                    if self.command == "PATCH" and data["payload"] is None:
                        raise ValueError("payload obrigatório")
                    self.reply(200, store.change(path.rsplit("/", 1)[1], data["version"], data.get("payload")))
                else:
                    self.reply(404, {"error": "Não encontrado"})
            except Conflict as exc:
                self.reply(409, {"error": str(exc)})
            except KeyError:
                self.reply(404, {"error": "Não encontrado"})
            except (ValueError, UnicodeError):
                self.reply(400, {"error": "Dados inválidos; confira o contrato"})

        do_GET = do_POST = do_PATCH = do_DELETE = dispatch
    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="lab.sqlite")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), handler(Store(args.db)))
    print(f"Demo sintética: http://127.0.0.1:{args.port} — Ctrl+C para sair", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
