import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Headless backend to allow seamless script and server execution
import matplotlib.pyplot as plt
from scipy.signal import find_peaks


# ============================================================
# 0. DIRECTORY SETUP
# ============================================================
# Ensure output directory exists before saving files
os.makedirs("Output", exist_ok=True)


# ============================================================
# 1. LOAD DATA
# ============================================================
# Load the raw dataset
df = pd.read_csv("Data/greencell_data.csv")

print("\n===== FIRST 5 ROWS =====")
print(df.head())

print("\n===== DATA SHAPE =====")
print(df.shape)

print("\n===== DATA INFORMATION =====")
df.info()

print("\n===== SUMMARY STATISTICS =====")
print(df.describe())


# ============================================================
# 2. PREPARE TIMESTAMPS & SORT
# ============================================================
# Parse Timestamp column into datetime objects
df["Timestamp"] = pd.to_datetime(
    df["Timestamp"],
    format="%d-%m-%Y %H:%M"
)

# Ensure chronological ordering
df = df.sort_values("Timestamp").reset_index(drop=True)

print("\n===== DATA AFTER SORTING =====")
print(df.head())


# ============================================================
# 3. ORIGINAL VOLTAGE GRAPH
# ============================================================
plt.figure(figsize=(14, 6))

plt.plot(
    df["Timestamp"],
    df["Values"],
    label="Original Voltage",
    color="#1f77b4",
    linewidth=1.2
)

plt.xlabel("Timestamp", fontsize=12)
plt.ylabel("Voltage (%)", fontsize=12)
plt.title("GreenCell Battery Voltage vs Timestamp", fontsize=14, fontweight="bold")
plt.legend(loc="upper right")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()

plt.savefig("Output/original_voltage.png", dpi=300)
plt.close()
print("\nSaved: Output/original_voltage.png")


# ============================================================
# 4. 5-DAY MOVING AVERAGE (TIME-BASED)
# ============================================================
# Because timestamps represent irregular calendar time, a true 5-day
# moving average must use a time-offset window ('5D' = 120 hours)
# rather than a fixed row count.
df_indexed = df.set_index("Timestamp").copy()
df["5_day_MA"] = df_indexed["Values"].rolling("5D").mean().values


# ============================================================
# 5. VOLTAGE GRAPH WITH 5-DAY MOVING AVERAGE
# ============================================================
plt.figure(figsize=(14, 6))

plt.plot(
    df["Timestamp"],
    df["Values"],
    label="Original Voltage",
    color="#1f77b4",
    alpha=0.45,
    linewidth=1.0
)

plt.plot(
    df["Timestamp"],
    df["5_day_MA"],
    label="5-Day Moving Average",
    color="#d62728",
    linewidth=2.2
)

plt.xlabel("Timestamp", fontsize=12)
plt.ylabel("Voltage (%)", fontsize=12)
plt.title("Voltage with 5-Day Time-Based Moving Average", fontsize=14, fontweight="bold")
plt.legend(loc="upper right")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()

plt.savefig("Output/voltage_with_5day_MA.png", dpi=300)
plt.close()
print("Saved: Output/voltage_with_5day_MA.png")


# ============================================================
# 6. FIND LOCAL PEAKS
# ============================================================
# prominence=10 ensures we isolate true battery charge peaks (>=10% rise)
peaks, _ = find_peaks(
    df["Values"].values,
    prominence=10
)

peak_data = df.iloc[peaks][["Timestamp", "Values", "5_day_MA"]].copy()

print(f"\n===== LOCAL PEAKS (Total Found: {len(peak_data)}) =====")
print(peak_data.head(10))

peak_data.to_csv("Output/peaks.csv", index=False)
print("Saved: Output/peaks.csv")


# ============================================================
# 7. FIND LOCAL LOWS
# ============================================================
# Finding peaks on the inverted signal gives local minima (troughs)
lows, _ = find_peaks(
    -df["Values"].values,
    prominence=10
)

low_data = df.iloc[lows][["Timestamp", "Values", "5_day_MA"]].copy()

print(f"\n===== LOCAL LOWS (Total Found: {len(low_data)}) =====")
print(low_data.head(10))

low_data.to_csv("Output/lows.csv", index=False)
print("Saved: Output/lows.csv")


# ============================================================
# 8. FIND VOLTAGE BELOW 20
# ============================================================
# Filter instances where voltage is strictly less than 20
below_20 = df[df["Values"] < 20][["Timestamp", "Values", "5_day_MA"]].copy()

print(f"\n===== VOLTAGE BELOW 20 (Total Instances: {len(below_20)}) =====")
if below_20.empty:
    print(f"Notice: No readings found below 20 (Dataset minimum voltage is {df['Values'].min()}).")
else:
    print(below_20)

below_20.to_csv("Output/below_20.csv", index=False)
print("Saved: Output/below_20.csv")


# ============================================================
# 9. BONUS: DOWNWARD SLOPE ACCELERATION PER CYCLE
# ============================================================
# To compute mathematically valid physical derivatives (dV/dt) and avoid
# division-by-zero from duplicate minute rows, we aggregate to 1-minute
# resolution before computing slopes.
df_minute = df.groupby("Timestamp", as_index=False)["Values"].mean()
df_minute = df_minute.sort_values("Timestamp").reset_index(drop=True)

# Time difference in minutes (dt >= 1.0 min)
df_minute["dt_min"] = (
    df_minute["Timestamp"]
    .diff()
    .dt.total_seconds()
    .div(60.0)
)
df_minute["voltage_diff"] = df_minute["Values"].diff()
df_minute["slope"] = df_minute["voltage_diff"] / df_minute["dt_min"]
df_minute["slope_change"] = df_minute["slope"].diff()

# Segment time series into individual downward cycles (from Peak to Low)
cycle_peaks, _ = find_peaks(df_minute["Values"].values, prominence=10, distance=30)
cycle_lows, _ = find_peaks(-df_minute["Values"].values, prominence=10, distance=30)

acceleration_records = []
cycle_summary_records = []

for c_num, p_idx in enumerate(cycle_peaks, 1):
    # Find the corresponding low for this peak
    following_lows = [l_idx for l_idx in cycle_lows if l_idx > p_idx]
    if not following_lows:
        continue
    l_idx = following_lows[0]

    cycle_df = df_minute.iloc[p_idx:l_idx + 1].copy()

    # Downward acceleration criteria:
    # 1. Slope < 0 (voltage decreasing)
    # 2. Slope Change < 0 (rate of decrease accelerating)
    cycle_acc = cycle_df[
        (cycle_df["slope"] < 0) &
        (cycle_df["slope_change"] < 0)
    ].copy()

    if not cycle_acc.empty:
        cycle_acc["Cycle"] = c_num
        for _, row in cycle_acc.iterrows():
            acceleration_records.append({
                "Cycle": c_num,
                "Timestamp": row["Timestamp"],
                "Voltage": row["Values"],
                "Slope": row["slope"],
                "Slope_Change": row["slope_change"]
            })

        # Maximum downward acceleration inflection point for this cycle
        max_acc_row = cycle_acc.loc[cycle_acc["slope_change"].idxmin()]
        cycle_summary_records.append({
            "Cycle": c_num,
            "Peak_Time": df_minute.loc[p_idx, "Timestamp"],
            "Peak_Voltage": df_minute.loc[p_idx, "Values"],
            "Low_Time": df_minute.loc[l_idx, "Timestamp"],
            "Low_Voltage": df_minute.loc[l_idx, "Values"],
            "Acceleration_Points_Count": len(cycle_acc),
            "Max_Acceleration_Timestamp": max_acc_row["Timestamp"],
            "Max_Acceleration_Voltage": max_acc_row["Values"],
            "Max_Acceleration_Slope": round(max_acc_row["slope"], 4),
            "Max_Acceleration_SlopeChange": round(max_acc_row["slope_change"], 4)
        })

acceleration_data = pd.DataFrame(acceleration_records)
cycle_summary_df = pd.DataFrame(cycle_summary_records)

# Save downward acceleration instances
acceleration_data.to_csv("Output/downward_slope_acceleration.csv", index=False)
print("Saved: Output/downward_slope_acceleration.csv")

print("\n===== BONUS: DOWNWARD SLOPE ACCELERATION SUMMARY =====")
print(f"Total downward cycles identified: {len(cycle_summary_df)}")
print(f"Total downward acceleration instances recorded: {len(acceleration_data)}")

print("\n===== CYCLE-WISE PRIMARY ACCELERATION INFLECTION POINTS =====")
print(cycle_summary_df[[
    "Cycle", "Peak_Time", "Low_Time",
    "Max_Acceleration_Timestamp", "Max_Acceleration_Voltage",
    "Max_Acceleration_Slope", "Max_Acceleration_SlopeChange"
]].to_string(index=False))


# ============================================================
# 10. FINAL PROJECT SUMMARY
# ============================================================
print("\n=======================================================")
print("                    FINAL SUMMARY                      ")
print("=======================================================")
print(f"Total raw records:                     {len(df)}")
print(f"Minimum voltage:                       {df['Values'].min()} V")
print(f"Maximum voltage:                       {df['Values'].max()} V")
print(f"Average voltage:                       {df['Values'].mean():.2f} V")
print(f"Number of local peaks detected:        {len(peak_data)}")
print(f"Number of local lows detected:         {len(low_data)}")
print(f"Number of readings below 20 V:         {len(below_20)}")
print(f"Identified downward discharge cycles:  {len(cycle_summary_df)}")
print(f"Total downward acceleration points:    {len(acceleration_data)}")
print("=======================================================")
print("\nAnalysis completed successfully!")