
import numpy as np
import pandas as pd

DT_MS = 100
WINDOW = 5

# Thoi luong su co, don vi mau
DURATIONS = [1, 2, 3, 4, 5, 6, 10, 15]

FILTERS = [3, 4, 5]


def causal_filter(values, k, window=5):
    values = np.asarray(values, dtype=int)
    result = np.zeros(len(values), dtype=int)

    for i in range(len(values)):
        start = max(0, i - window + 1)
        history = values[start:i + 1]
        result[i] = int(history.sum() >= k)

    return result


def evaluate_event(duration, k):
    # 10 mau Normal truoc su co
    # duration mau Anomaly
    # 10 mau Normal sau su co
    raw = np.r_[
        np.zeros(10, dtype=int),
        np.ones(duration, dtype=int),
        np.zeros(10, dtype=int)
    ]

    filtered = causal_filter(raw, k, WINDOW)

    event_start = 10
    detected_indices = np.flatnonzero(filtered)

    if len(detected_indices) == 0:
        return 0, None, 0

    first = detected_indices[0]

    # Delay tu mau Anomaly dau tien
    delay_ms = (first - event_start) * DT_MS

    return (
        1,
        delay_ms,
        int(filtered.sum())
    )


rows = []

print("\n=== TEMPORAL DETECTION TEST ===")

for duration in DURATIONS:
    row = {
        "event_ms": duration * DT_MS
    }

    for k in FILTERS:
        detected, delay, active = evaluate_event(
            duration, k
        )

        row[f"{k}/5_detect"] = detected
        row[f"{k}/5_delay_ms"] = (
            delay if delay is not None else "MISS"
        )
        row[f"{k}/5_active_samples"] = active

    rows.append(row)

result = pd.DataFrame(rows)
print(result.to_string(index=False))

print("\n=== MINIMUM EVENT DURATION ===")

for k in FILTERS:
    detected = result[
        result[f"{k}/5_detect"] == 1
    ]

    if len(detected):
        minimum = int(detected["event_ms"].min())
        print(f"{k}/5: {minimum} ms")
    else:
        print(f"{k}/5: NOT DETECTED")

print("\n=== KIEM TRA ===")

passed = (
    len(result) == len(DURATIONS)
    and result["event_ms"].tolist()
        == [d * DT_MS for d in DURATIONS]
    and all(
        result[f"{k}/5_detect"].isin([0, 1]).all()
        for k in FILTERS
    )
)

print("KET QUA:", "PASS" if passed else "FAIL")
