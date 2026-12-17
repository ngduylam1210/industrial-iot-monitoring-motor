import json
from pathlib import Path
import sys
from threading import Event
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motor_cloud import CloudSync

ENV = {"SUPABASE_SYNC_ENABLED": "true", "SUPABASE_URL": "https://example.supabase.co",
       "SUPABASE_SERVICE_ROLE_KEY": "server-only"}


def test_disabled_and_missing_credentials_never_enqueue_or_start():
    for env in ({}, {"SUPABASE_SYNC_ENABLED": "true"}, {**ENV, "SUPABASE_URL": "https://[broken"}, {**ENV, "SUPABASE_URL": "http://unsafe"}, {**ENV, "SUPABASE_SYNC_ENABLED": "false"}):
        cloud = CloudSync(env)
        cloud.start()
        cloud.publish("telemetry", {"rpm": 1})
        assert cloud.queue.empty() and cloud.thread is None


def test_queue_is_bounded_and_overflow_never_waits():
    cloud = CloudSync(ENV)
    start = time.monotonic()
    for i in range(2100):
        cloud.publish("telemetry", {"ms": i})
    assert cloud.queue.qsize() == 2000 and cloud.dropped == 100
    assert time.monotonic() - start < 1
    assert "server-only" not in json.dumps(cloud.status())


def test_slow_http_never_blocks_producer_or_shutdown():
    entered, release = Event(), Event()
    def slow(table, rows):
        entered.set()
        release.wait(3)
    cloud = CloudSync(ENV, slow)
    cloud.start()
    cloud.publish("telemetry", {"rpm": -12})
    assert entered.wait(2)
    start = time.monotonic()
    cloud.publish("audit", {"action": "halt"})
    cloud.close()
    assert time.monotonic() - start < 0.6
    release.set()
    cloud.thread.join(2)


def test_failed_upload_retries_same_ids_then_recovers():
    calls, success = [], Event()
    def send(table, rows):
        calls.append((table, rows))
        if len(calls) == 1:
            raise OSError("offline")
        success.set()
    cloud = CloudSync(ENV, send)
    cloud.start()
    cloud.publish("telemetry", {"rpm": -20, "quality": "OK"})
    try:
        assert success.wait(4)
        assert calls[0] == calls[1]
        assert cloud.failures == 1
        assert calls[1][1][0]["payload"]["rpm"] == -20
    finally:
        cloud.close()


def test_batches_route_telemetry_and_audit_separately():
    calls, complete = [], Event()
    def send(table, rows):
        calls.append((table, rows))
        if len(calls) == 2:
            complete.set()
    cloud = CloudSync(ENV, send)
    cloud.publish("telemetry", {"quality": "SENSOR_FAULT"})
    cloud.publish("audit", {"actor": "operator", "result": "Denied"})
    cloud.start()
    try:
        assert complete.wait(2)
        assert {table for table, _ in calls} == {"iot_telemetry", "iot_audit"}
        assert "rpm" not in calls[0][1][0]["payload"]
    finally:
        cloud.close()
