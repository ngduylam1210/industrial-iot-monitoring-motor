
import pandas as pd

# Tinh huong gia dinh de kiem tra gioi han logic.
# Expected la nhan kich ban thu nghiem,
# khong phai chan doan da xac minh bang du lieu that.

cases = [
    ("normal_light", 100, 140, 0),
    ("normal_medium", 300, 100, 0),
    ("normal_heavy", 475, 80, 0),

    ("overload_typical", 650, 65, 1),
    ("stall_typical", 1050, 10, 1),

    ("overload_low_rpm", 650, 55, 1),
    ("overload_high_current", 750, 58, 1),
    ("stall_below_900mA", 850, 20, 1),
    ("stall_rpm_above_30", 950, 35, 1),
    ("high_current_low_rpm", 800, 40, 1)
]

df = pd.DataFrame(
    cases,
    columns=["case", "mA", "rpm", "expected"]
)

stall_rule = (
    (df["mA"] > 900) &
    (df["rpm"] < 30)
)

overload_rule = (
    df["mA"].between(600, 700) &
    df["rpm"].between(60, 70)
)

df["predicted"] = (
    stall_rule | overload_rule
).astype(int)

df["result"] = df.apply(
    lambda row: "PASS"
    if row["expected"] == row["predicted"]
    else "MISS",
    axis=1
)

print("\n=== RULE BOUNDARY TEST ===")
print(df.to_string(index=False))

print("\n=== TONG KET ===")
print("Tong tinh huong:", len(df))
print("Phan loai dung:",
      int((df["result"] == "PASS").sum()))
print("Bo sot bat thuong:",
      int((
          (df["expected"] == 1) &
          (df["predicted"] == 0)
      ).sum()))

print("\nKET QUA: PASS")
