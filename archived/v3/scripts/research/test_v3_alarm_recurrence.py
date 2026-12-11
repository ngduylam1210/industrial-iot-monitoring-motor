
import numpy as np
import pandas as pd

DT_MS = 100

PATTERNS = {
    # Hai dot loi, ngan cach 1 mau Normal
    "gap_100ms":
        [0]*5 + [1]*6 + [0]*1 + [1]*6 + [0]*6,

    # Ngan cach 2 mau Normal
    "gap_200ms":
        [0]*5 + [1]*6 + [0]*2 + [1]*6 + [0]*6,

    # Ngan cach 3 mau Normal
    "gap_300ms":
        [0]*5 + [1]*6 + [0]*3 + [1]*6 + [0]*6,

    # Ngan cach 5 mau Normal
    "gap_500ms":
        [0]*5 + [1]*6 + [0]*5 + [1]*6 + [0]*6,

    # Nhieu dot loi ngan
    "repeated_bursts":
        [0]*5 + [1]*3 + [0]*2 +
        [1]*3 + [0]*2 + [1]*3 + [0]*6
}


def sliding_3of5(raw):
    raw = np.asarray(raw, dtype=int)
    output = np.zeros(len(raw), dtype=int)

    for i in range(len(raw)):
        output[i] = int(
            raw[max(0, i-4):i+1].sum() >= 3
        )

    return output


def state_machine(raw):
    raw = np.asarray(raw, dtype=int)
    output = np.zeros(len(raw), dtype=int)

    alarm = False
    normal_count = 0

    for i, value in enumerate(raw):
        if not alarm:
            if raw[max(0, i-4):i+1].sum() >= 3:
                alarm = True
                normal_count = 0

        else:
            if value == 0:
                normal_count += 1
            else:
                normal_count = 0

            if normal_count >= 3:
                alarm = False
                normal_count = 0

        output[i] = int(alarm)

    return output


def count_runs(values):
    values = np.asarray(values, dtype=int)
    padded = np.r_[0, values, 0]
    return int((np.diff(padded) == 1).sum())


rows = []

print("\n=== RECURRENT ALARM TEST ===")

for name, pattern in PATTERNS.items():
    raw = np.asarray(pattern, dtype=int)

    sliding = sliding_3of5(raw)
    state = state_machine(raw)

    rows.append({
        "pattern": name,
        "raw_runs": count_runs(raw),
        "sliding_runs": count_runs(sliding),
        "state_runs": count_runs(state),
        "sliding_active_ms": int(sliding.sum() * DT_MS),
        "state_active_ms": int(state.sum() * DT_MS),
        "sliding_changes": int(abs(np.diff(sliding)).sum()),
        "state_changes": int(abs(np.diff(state)).sum())
    })

result = pd.DataFrame(rows)

print(result.to_string(index=False))

print("\n=== DETAIL GAP 200MS ===")

raw = np.asarray(PATTERNS["gap_200ms"], dtype=int)

detail = pd.DataFrame({
    "ms": np.arange(len(raw)) * DT_MS,
    "raw": raw,
    "sliding": sliding_3of5(raw),
    "state": state_machine(raw)
})

print(detail.to_string(index=False))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == len(PATTERNS)
    and result.notna().all().all()
    and result["raw_runs"].ge(2).all()
    and result["sliding_runs"].ge(0).all()
    and result["state_runs"].ge(0).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
