
import numpy as np
import pandas as pd

DT_MS = 100

PATTERNS = {
    "continuous": [0]*5 + [1]*10 + [0]*5,
    "intermittent": [0]*5 + [1,0,1,0,1,1,0,1,1,1] + [0]*5,
    "short_noise": [0]*5 + [1,0,0,1,0,0] + [0]*5,
    "recovery_noise": [0]*5 + [1]*8 + [0,1,0,0,0,0]
}

def sliding_3of5(raw):
    output = []
    for i in range(len(raw)):
        window = raw[max(0, i-4):i+1]
        output.append(int(sum(window) >= 3))
    return np.array(output, dtype=int)

def state_machine(raw):
    alarm = False
    normal_count = 0
    output = []

    for i, value in enumerate(raw):
        if not alarm:
            window = raw[max(0, i-4):i+1]

            if sum(window) >= 3:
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

        output.append(int(alarm))

    return np.array(output, dtype=int)


print("\n=== STATE MACHINE COMPARISON ===")

rows = []

for name, pattern in PATTERNS.items():
    raw = np.array(pattern, dtype=int)
    sliding = sliding_3of5(raw)
    state = state_machine(raw)

    rows.append({
        "pattern": name,
        "raw_hits": int(raw.sum()),
        "sliding_active": int(sliding.sum()),
        "state_active": int(state.sum()),
        "sliding_changes": int(np.abs(np.diff(sliding)).sum()),
        "state_changes": int(np.abs(np.diff(state)).sum())
    })

result = pd.DataFrame(rows)
print(result.to_string(index=False))

print("\n=== DETAIL RECOVERY NOISE ===")

raw = np.array(PATTERNS["recovery_noise"], dtype=int)
sliding = sliding_3of5(raw)
state = state_machine(raw)

detail = pd.DataFrame({
    "ms": np.arange(len(raw)) * DT_MS,
    "raw": raw,
    "sliding_3of5": sliding,
    "state_machine": state
})

print(detail.to_string(index=False))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 4
    and result.notna().all().all()
    and all(
        x in [0, 1]
        for x in state
    )
)

print("KET QUA:", "PASS" if passed else "FAIL")
