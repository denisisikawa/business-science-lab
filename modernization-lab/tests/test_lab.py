import json
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import Store, Conflict, handler
from graph_adapter import read_synthetic_items, Throttled

PAYLOAD = {"title": "Capacidade fictícia", "kind": "summary"}


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "lab.sqlite")

    def tearDown(self):
        self.tmp.cleanup()

    def test_crud_version_and_audit(self):
        job, created = self.store.create("one", PAYLOAD)
        self.assertTrue(created)
        edited = self.store.change(job["id"], 1, {**PAYLOAD, "title": "Outro título fictício"})
        self.assertEqual(edited["version"], 2)
        with self.assertRaises(Conflict):
            self.store.change(job["id"], 1)
        self.store.change(job["id"], 2)
        self.assertEqual(self.store.list(), [])
        replay, created = self.store.create("one", PAYLOAD)
        self.assertFalse(created)
        self.assertEqual(replay["status"], "deleted")
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 3)

    def test_concurrent_submission_deduplicates(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.store.create("same", PAYLOAD), range(8)))
        self.assertEqual(sum(created for _, created in results), 1)
        self.assertEqual(len({job["id"] for job, _ in results}), 1)
        with self.assertRaises(Conflict):
            self.store.create("same", {**PAYLOAD, "title": "Different"})

    def test_retry_due_success_and_no_repeat_effect(self):
        job, _ = self.store.create("retry", {**PAYLOAD, "kind": "retry-demo"})
        self.store.process_one(now=100)
        self.assertEqual(self.store.get(job["id"])["status"], "retry")
        self.assertIsNone(self.store.process_one(now=101))
        self.store.process_one(now=102)
        self.assertEqual(self.store.get(job["id"])["status"], "succeeded")
        self.assertIsNone(self.store.process_one(now=1000))
        self.assertNotIn("title", self.store.export()[0])
        self.assertEqual(self.store.export()[0]["attempts"], 2)
        with self.assertRaises(Conflict):
            self.store.change(job["id"], 3, PAYLOAD)

    def test_dead_after_three_failures_and_restart(self):
        job, _ = self.store.create("fail", {**PAYLOAD, "kind": "fail-demo"})
        for now in (100, 102, 106):
            self.store.process_one(now=now)
        reopened = Store(self.store.path)
        self.assertEqual(reopened.get(job["id"])["status"], "dead")
        self.assertIsNone(reopened.process_one(now=10000))

    def test_two_workers_do_not_process_same_job(self):
        job, _ = self.store.create("workers", PAYLOAD)
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(lambda _: self.store.process_one(), range(2)))
        self.assertEqual(result.count(job["id"]), 1)
        self.assertEqual(self.store.get(job["id"])["attempts"], 1)

    def test_rejects_invalid_contract(self):
        for payload in ({}, [], {**PAYLOAD, "token": "fake"}, {**PAYLOAD, "title": " "}, {**PAYLOAD, "kind": "send-anything"}):
            with self.assertRaises(ValueError):
                self.store.create("bad", payload)
        with self.assertRaises(ValueError):
            self.store.create("bad key", PAYLOAD)


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server = HTTPServer(("127.0.0.1", 0), handler(Store(Path(self.tmp.name) / "api.sqlite")))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()

    def call(self, path, method="GET", data=None, **headers):
        req = Request(self.base + path, method=method,
                      data=json.dumps(data).encode() if data is not None else None,
                      headers={"Content-Type": "application/json", **headers})
        try:
            response = urlopen(req, timeout=3)
        except HTTPError as exc:
            response = exc
        with response:
            return response.status, response.headers, json.loads(response.read())

    def test_accept_poll_conflict_delete(self):
        status, headers, job = self.call("/api/requests", "POST", PAYLOAD, **{"Idempotency-Key": "http"})
        self.assertEqual(status, 202)
        self.assertEqual(headers["Retry-After"], "2")
        self.assertEqual(self.call(headers["Location"])[2]["status"], "pending")
        path = headers["Location"]
        self.assertEqual(self.call(path, "PATCH", {"version": 1, "payload": {**PAYLOAD, "title": "Edited"}})[0], 200)
        self.assertEqual(self.call(path, "DELETE", {"version": 1})[0], 409)
        self.assertEqual(self.call(path, "DELETE", {"version": 2})[0], 200)
        self.assertEqual(self.call("/api/requests")[2], [])

    def test_worker_export_and_bad_requests(self):
        self.call("/api/requests", "POST", PAYLOAD, **{"Idempotency-Key": "work"})
        self.assertEqual(self.call("/api/worker", "POST", {})[0], 200)
        self.assertEqual(self.call("/api/export")[2][0]["status"], "succeeded")
        self.assertEqual(self.call("/api/requests", "POST", PAYLOAD)[0], 400)
        self.assertEqual(self.call("/api/requests", "POST", PAYLOAD, Origin="https://external.invalid")[0], 403)
        self.assertEqual(self.call("/api/requests", "POST", PAYLOAD, **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("/api/requests", "POST", {"title": "x" * 5000})[0], 413)
        self.assertEqual(self.call("/unknown")[0], 404)


class GraphTests(unittest.TestCase):
    def test_pagination_mapping_and_data_minimization(self):
        calls = []
        def transport(url):
            calls.append(url)
            item = {"fields": {"Synthetic": True, "Status": "succeeded", "Attempts": 1, "Title": "not exported"}}
            data = {"value": [item]}
            if len(calls) == 1:
                data["@odata.nextLink"] = "https://graph.microsoft.com/v1.0/next"
            return 200, {}, data
        rows = read_synthetic_items("site", "list", transport)
        self.assertEqual(len(rows), 2)
        self.assertNotIn("Title", rows[0])

    def test_throttle_and_permissions(self):
        with self.assertRaises(Throttled) as ctx:
            read_synthetic_items("s", "l", lambda _: (429, {"Retry-After": "12"}, {}))
        self.assertEqual(ctx.exception.retry_after, "12")
        with self.assertRaises(RuntimeError):
            read_synthetic_items("s", "l", lambda _: (403, {}, {}))

    def test_rejects_external_pagination_and_non_synthetic(self):
        for data in ({"value": [], "@odata.nextLink": "https://external.invalid/token"},
                     {"value": [{"fields": {"Synthetic": False}}]}):
            with self.assertRaises(ValueError):
                read_synthetic_items("s", "l", lambda _: (200, {}, data))
        with self.assertRaises(ValueError):
            read_synthetic_items("s", "l", lambda _: (200, {}, {"value": [], "@odata.nextLink": "https://graph.microsoft.com/v1.0/next"}), max_pages=1)


if __name__ == "__main__":
    unittest.main()
