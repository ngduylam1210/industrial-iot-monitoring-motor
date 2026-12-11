# ORG-001: locate the shared layout helper from any working directory.
from pathlib import Path as _LayoutPath
import sys as _layout_sys
_layout_root = next(p for p in _LayoutPath(__file__).resolve().parents
                    if (p / "project_state.yaml").is_file())
_layout_sys.path.insert(0, str(_layout_root / "current" / "tools"))
from project_layout import (data_directory as _data_directory,
                            model_directory as _model_directory,
                            raw_directory as _raw_directory,
                            resolve_data_path as _resolve_data,
                            resolve_model_path as _resolve_model)


import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import joblib

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
    ConfusionMatrixDisplay,
)

# ========= ĐƯỜNG DẪN =========
ROOT = Path(__file__).resolve().parents[2]

DATA = _LayoutPath(_resolve_data(ROOT / "data" / "datamain" / "test_data.csv", version='v4'))
MODEL = _LayoutPath(_resolve_model(ROOT / "models" / "active" / "isolation_forest_v4.pkl", version='v4'))
SCALER = _LayoutPath(_resolve_model(ROOT / "models" / "active" / "scaler_v4.pkl", version='v4'))

OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# ========= ĐỌC VÀ KIỂM TRA =========
for path in [DATA, MODEL, SCALER]:
    if not path.exists():
        raise FileNotFoundError(path)

df = pd.read_csv(_resolve_data(DATA, version='v4'))
features = ["mV", "mA", "mW", "rpm"]

required = features + ["label"]
if not set(required).issubset(df.columns):
    raise ValueError("Dataset thiếu cột bắt buộc")

df = df.copy()
for col in required:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.replace([np.inf, -np.inf], np.nan)
df = df.dropna(subset=required)
df = df[df["label"].isin([0, 1])]

X = df[features].to_numpy()
y = df["label"].to_numpy(dtype=int)

model = joblib.load(_resolve_model(MODEL, version='v4'))
scaler = joblib.load(_resolve_model(SCALER, version='v4'))

X_scaled = scaler.transform(X)
scores = model.decision_function(X_scaled)

# Hai ngưỡng đang nghiên cứu
thresholds = {
    "V4 - Ngưỡng 0": 0.0,
    "V4 - Ngưỡng -0.0613": -0.0613,
}

# ========= HÌNH 4.5: CONFUSION MATRIX =========
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

for ax, (name, threshold) in zip(axes, thresholds.items()):
    pred = (scores < threshold).astype(int)

    cm = confusion_matrix(y, pred, labels=[0, 1])

    disp = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=["Normal", "Anomaly"]
    )

    disp.plot(
        ax=ax,
        cmap="Blues",
        colorbar=False,
        values_format="d"
    )
    ax.set_title(name)

fig.suptitle("Confusion Matrix - Isolation Forest V4")
fig.tight_layout()
fig.savefig(
    OUT / "confusion_matrix_v4.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)

# ========= HÌNH 4.6: METRICS =========
rows = []

for name, threshold in thresholds.items():
    pred = (scores < threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y, pred, labels=[0, 1]
    ).ravel()

    rows.append({
        "Threshold": name,
        "Precision": precision_score(
            y, pred, zero_division=0
        ),
        "Recall": recall_score(
            y, pred, zero_division=0
        ),
        "F1-score": f1_score(
            y, pred, zero_division=0
        ),
        "FPR": fp / (fp + tn) if fp + tn else np.nan,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "TP": tp,
    })

metrics = pd.DataFrame(rows)
print("\nKẾT QUẢ ĐÁNH GIÁ V4:")
print(metrics.to_string(index=False))

names = metrics["Threshold"].tolist()
x = np.arange(len(names))
width = 0.19

fig, ax = plt.subplots(figsize=(10, 6))

for i, metric in enumerate(
    ["Precision", "Recall", "F1-score", "FPR"]
):
    ax.bar(
        x + (i - 1.5) * width,
        metrics[metric].to_numpy(),
        width,
        label=metric
    )

ax.set_xticks(x)
ax.set_xticklabels(names)
ax.set_ylim(0, 1.08)
ax.set_ylabel("Giá trị chỉ số")
ax.set_title("Các chỉ số đánh giá Isolation Forest V4")
ax.legend()
ax.grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig(
    OUT / "ml_metrics_v4.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)

# ========= HÌNH 4.7: ANOMALY SCORE =========
fig, ax = plt.subplots(figsize=(10, 6))

ax.hist(
    scores[y == 0],
    bins=65,
    alpha=0.55,
    label="Normal",
    color="#2563EB"
)

ax.hist(
    scores[y == 1],
    bins=65,
    alpha=0.55,
    label="Anomaly",
    color="#DC2626"
)

ax.axvline(
    0,
    color="#16A34A",
    linestyle="--",
    linewidth=2,
    label="Threshold = 0"
)

ax.axvline(
    -0.0613,
    color="#7C3AED",
    linestyle=":",
    linewidth=2,
    label="Threshold = -0.0613"
)

ax.set_xlabel("Isolation Forest decision_function")
ax.set_ylabel("Số lượng mẫu")
ax.set_title("Phân bố Anomaly Score - V4")
ax.legend()
ax.grid(alpha=0.2)

fig.tight_layout()
fig.savefig(
    OUT / "anomaly_score_distribution_v4.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)

# ========= XUẤT BẢNG SỐ LIỆU =========
metrics.to_csv(
    OUT / "ml_metrics_v4.csv",
    index=False
)

print(f"\nĐã xuất biểu đồ và bảng số liệu tại: {OUT}")
print("Đánh giá hoàn tất trên tập kiểm định đa kịch bản datamain/test_data.csv.")
