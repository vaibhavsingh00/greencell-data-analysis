import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------
st.set_page_config(
    page_title="GreenCell Battery Analysis",
    page_icon="🔋",
    layout="wide"
)

# ---------------------------------------------------------
# TITLE
# ---------------------------------------------------------
st.title("🔋 GreenCell Battery Voltage Analysis")
st.markdown(
    "Python-based data visualization and manipulation of GreenCell telemetry data."
)

# ---------------------------------------------------------
# LOAD DATA
# ---------------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv("Data/greencell_data.csv")

    df["Timestamp"] = pd.to_datetime(
        df["Timestamp"],
        format="%d-%m-%Y %H:%M"
    )

    df = df.sort_values("Timestamp").reset_index(drop=True)

    return df


df = load_data()

# ---------------------------------------------------------
# 5-DAY MOVING AVERAGE
# ---------------------------------------------------------
df_indexed = df.set_index("Timestamp")

df["5_day_MA"] = (
    df_indexed["Values"]
    .rolling("5D")
    .mean()
    .values
)

# ---------------------------------------------------------
# KEY METRICS
# ---------------------------------------------------------
st.subheader("📊 Dataset Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Records",
    f"{len(df):,}"
)

col2.metric(
    "Minimum Voltage",
    f"{df['Values'].min()} V"
)

col3.metric(
    "Maximum Voltage",
    f"{df['Values'].max()} V"
)

col4.metric(
    "Average Voltage",
    f"{df['Values'].mean():.2f} V"
)

# ---------------------------------------------------------
# ORIGINAL VOLTAGE + MOVING AVERAGE
# ---------------------------------------------------------
st.subheader("📈 Voltage vs Timestamp")

fig, ax = plt.subplots(figsize=(14, 6))

ax.plot(
    df["Timestamp"],
    df["Values"],
    label="Original Voltage",
    alpha=0.45,
    linewidth=1
)

ax.plot(
    df["Timestamp"],
    df["5_day_MA"],
    label="5-Day Moving Average",
    linewidth=2
)

ax.set_xlabel("Timestamp")
ax.set_ylabel("Voltage")
ax.set_title("GreenCell Battery Voltage with 5-Day Moving Average")
ax.legend()
ax.grid(True)

st.pyplot(fig)

# ---------------------------------------------------------
# LOAD ANALYSIS RESULTS
# ---------------------------------------------------------
st.subheader("🔍 Analysis Results")

# Peaks
try:
    peaks = pd.read_csv("Output/peaks.csv")

    st.markdown("### 🔺 Local Peaks")
    st.write(f"Total local peaks detected: **{len(peaks)}**")
    st.dataframe(
        peaks,
        use_container_width=True
    )

except Exception as e:
    st.error(f"Could not load peaks.csv: {e}")


# Lows
try:
    lows = pd.read_csv("Output/lows.csv")

    st.markdown("### 🔻 Local Lows")
    st.write(f"Total local lows detected: **{len(lows)}**")
    st.dataframe(
        lows,
        use_container_width=True
    )

except Exception as e:
    st.error(f"Could not load lows.csv: {e}")


# Below 20
try:
    below_20 = pd.read_csv("Output/below_20.csv")

    st.markdown("### ⚠️ Voltage Below 20")

    if below_20.empty:
        st.success(
            "No readings were found below 20 V."
        )
    else:
        st.write(
            f"Total readings below 20 V: **{len(below_20)}**"
        )
        st.dataframe(
            below_20,
            use_container_width=True
        )

except Exception as e:
    st.error(f"Could not load below_20.csv: {e}")


# Downward acceleration
try:
    acceleration = pd.read_csv(
        "Output/downward_slope_acceleration.csv"
    )

    st.markdown(
        "### 📉 Downward Slope Acceleration"
    )

    st.write(
        f"Total downward acceleration instances: "
        f"**{len(acceleration):,}**"
    )

    st.dataframe(
        acceleration,
        use_container_width=True
    )

except Exception as e:
    st.error(
        f"Could not load downward acceleration file: {e}"
    )

# ---------------------------------------------------------
# OUTPUT CHARTS
# ---------------------------------------------------------
st.subheader("🖼️ Generated Analysis Charts")

try:
    st.image(
        "Output/original_voltage.png",
        caption="Original Voltage vs Timestamp"
    )
except:
    pass

try:
    st.image(
        "Output/voltage_with_5day_MA.png",
        caption="Voltage with 5-Day Moving Average"
    )
except:
    pass

try:
    st.image(
        "Output/downward_slope_acceleration.png",
        caption="Downward Slope Acceleration"
    )
except:
    pass

# ---------------------------------------------------------
# RAW DATA
# ---------------------------------------------------------
with st.expander("📋 View Raw Dataset"):
    st.dataframe(
        df,
        use_container_width=True
    )

# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------
st.divider()

st.caption(
    "GreenCell Battery Voltage Analysis | "
    "Python • Pandas • NumPy • Matplotlib • SciPy • Streamlit"
)