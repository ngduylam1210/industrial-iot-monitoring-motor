"""Optional bounded, best-effort Supabase delivery; never owns USB or auth state."""
from datetime import datetime, timezone
import json
import os
from queue import Queue, Empty, Full
from threading import Event, Thread
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
import uuid


class CloudSync:
    def __init__(self, env=None, transport=None):
        env = os.environ if env is None else env
        self.url = env.get("SUPABASE_URL", "").rstrip("/")
        self.key = env.get("SUPABASE_SERVICE_ROLE_KEY") or env.get("SUPABASE_ANON_KEY", "")
        try:
            parsed = urlsplit(self.url)
            valid_url = parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.query and not parsed.fragment
        except ValueError:
            valid_url = False
        self.enabled = env.get("SUPABASE_SYNC_ENABLED", "false").lower() == "true" and bool(self.key) and valid_url
        self.device = env.get("SUPABASE_DEVICE_ID", "iot-monitoring-pc")
        self.queue = Queue(maxsize=2000)
        self.stop = Event()
        self.transport = transport or self._post
        self.dropped = 0
        self.failures = 0
        self.last_sync = None
        self.thread = None

    def publish(self, kind, payload):
        if not self.enabled:
            return
        row = {"id": str(uuid.uuid4()), "device_id": self.device,
               "received_at": datetime.now(timezone.utc).isoformat(), "payload": dict(payload)}
        try:
            self.queue.put_nowait((kind, row))
        except Full:
            self.dropped += 1

    def status(self):
        return {"enabled": self.enabled, "queued": self.queue.qsize(), "dropped": self.dropped,
                "failures": self.failures, "last_sync": self.last_sync}

    def start(self):
        if self.enabled:
            self.thread = Thread(target=self._run, daemon=True, name="supabase-sync")
            self.thread.start()

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=0.2)

    def _post(self, table, rows):
        request = Request(self.url + "/rest/v1/" + table + "?on_conflict=id",
                          data=json.dumps(rows, allow_nan=False).encode(), method="POST",
                          headers={"apikey": self.key, "Authorization": "Bearer " + self.key,
                                   "Content-Type": "application/json", "Prefer": "resolution=ignore-duplicates,return=minimal"})
        with urlopen(request, timeout=5) as response:
            response.read(1024)

    def _run(self):
        batch = []
        delay = 1
        while not self.stop.is_set():
            if not batch:
                try:
                    batch.append(self.queue.get(timeout=0.5))
                except Empty:
                    continue
                self.stop.wait(0.3)
                while len(batch) < 100:
                    try:
                        batch.append(self.queue.get_nowait())
                    except Empty:
                        break
            try:
                for kind in ("telemetry", "audit"):
                    rows = [row for category, row in batch if category == kind]
                    if rows:
                        self.transport("iot_" + kind, rows)
                self.last_sync = datetime.now(timezone.utc).isoformat()
                batch = []
                delay = 1
            except Exception:
                # Retain this bounded batch; idempotent UUID upserts prevent duplicates.
                self.failures += 1
                self.stop.wait(delay)
                delay = min(delay * 2, 30)
