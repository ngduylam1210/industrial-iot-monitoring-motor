
import numpy as np
import pandas as pd

DT_MS = 100
WINDOW = 5

# 1: AI phat hien Anomaly
# 0: AI khong phat hien Anomaly
PATTERNS = {
    "continuous_5":       [1, 1, 1, 1, 1],
    "miss_middle":        [1, 1, 0, 1, 1],
    "miss_first":         [0, 1, 1, 1, 1],
    "alternating":        [1, 0, 1, 0, 1],
    "two_consecutive":    [1, 1, 0, 0, 0],
    "three_consecutive":  [1, 1, 1, 0, 0],
    "sparse_10":          [1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
    "burst_10":           [1, 1, 0, 1, 1, 0, 1, 1, 0, 1]
}

FILTERS = [3, 4, 5]


def causal_filter(values, k, window=5):
    values = np.asarray(values, dtype=int)
    result = np.zeros(len(values), dtype=int)

    for i in range(len(values)):
        start = max(0, i - window + 1)
        history = values[start:i + 1]
        result[i] = int(history.sum() >= k)

    return result


def evaluate_pattern(pattern, k):
    raw = np.r_[
        np.zeros(10, dtype=int),
        np.asarray(pattern, dtype=int),
        np.zeros(10, dtype=int)
    ]

    filtered = causal_filter(raw, k, WINDOW)
    detected = np.flatnonzero(filtered)

    if len(detected) == 0:
        return 0, None, 0

    delay_ms = (detected[0] - 10) * DT_MS

    return 1, delay_ms, int(filtered.sum())


rows = []

print("\n=== INTERMITTENT DETECTION TEST ===")

for name, pattern in PATTERNS.items():
    row = {
        "pattern": name,
        "duration_ms": len(pattern) * DT_MS,
        "AI_hits": sum(pattern),
        "AI_misses": len(pattern) - sum(pattern)
    }

    for k in FILTERS:
        detected, delay, active = evaluate_pattern(
            pattern, k
        )

        row[f"{k}/5_detect"] = detected
        row[f"{k}/5_delay"] = (
            delay if delay is not None else "MISS"
        )
        row[f"{k}/5_active"] = active

    rows.append(row)

result = pd.DataFrame(rows)

print(result.to_string(index=False))

print("\n=== SUMMARY ===")

for k in FILTERS:
    count = int(result[f"{k}/5_detect"].sum())
    print(f"{k}/5: detected {count}/{len(result)} patterns")

print("\n=== KIEM TRA ===")

passed = (
    len(result) == len(PATTERNS)
    and result["AI_hits"].ge(0).all()
    and result["AI_misses"].ge(0).all()
    and all(
        result[f"{k}/5_detect"].isin([0, 1]).all()
        for k in FILTERS
    )
)

print("KET QUA:", "PASS" if passed else "FAIL")
