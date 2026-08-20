# GreenCell Battery Voltage Analysis

This is my submission for the Python data visualization/manipulation assessment. It takes the GreenCell telemetry dataset (`greencell_data.csv`) and works through all the required parts — plotting, a 5-day moving average, peak/low detection, the sub-20V check, plus both bonus questions (downward slope acceleration and hosting).

Everything runs from a single script, `analysis.py`. It prints its progress to the console and writes all charts/CSVs to an `Output/` folder.

## Files

```
Data/greencell_data.csv          - input data (21,919 rows)
analysis.py                      - the full script
requirements.txt
Output/
  original_voltage.png           - raw voltage vs time
  voltage_with_5day_MA.png       - same, with 5-day MA overlaid
  peaks.csv                      - local peaks
  lows.csv                       - local lows
  below_20.csv                   - readings under 20 (see below, it's empty)
  downward_slope_acceleration.csv
```

## Running it

```bash
pip install -r requirements.txt
python analysis.py
```

Needs Python 3.9+. No special setup beyond pandas/numpy/matplotlib/scipy.

## How I approached each part

**Loading the data.** Straightforward `pd.read_csv`, then parse `Timestamp` with `%d-%m-%Y %H:%M` and sort chronologically. One thing worth flagging: the column is called `Values` and ranges from 25 to 100. The assessment brief calls this "Voltage," but honestly that range looks a lot more like a State-of-Charge percentage than an actual pack/cell voltage (real EV pack voltage would be in the hundreds, or 3-4V per cell). I kept the "Voltage" naming throughout since that's what the brief asked for, but wanted to note the discrepancy rather than pretend I didn't notice it.

**Plot (1a).** Just voltage vs timestamp, matplotlib, matches what I had in Excel — same repeating charge/discharge sawtooth pattern across the ~7 days of data.

**5-day moving average (1b).** I used a time-based rolling window — `.rolling('5D')` on a DatetimeIndex — rather than a fixed row count. The reason: readings aren't evenly spaced (some minutes have 2-3 rows, some have none), so a row-count window like `.rolling(N)` wouldn't actually represent 5 calendar days. With the time-based window, the MA is basically unstable/expanding for the first ~day and a half, then flattens out around 67 (which lines up with the overall mean of the dataset) once there's enough history to average over full charge/discharge cycles.

**Peaks and lows (1c).** Used `scipy.signal.find_peaks` on the voltage array (and on the negated array for lows), with `prominence=10` so it only catches genuine cycle turning points and ignores small noise/plateau wiggles. That gave 29 peaks and 36 lows, saved to `peaks.csv` / `lows.csv`.

**Below 20V (1d).** Filtered `df[df['Values'] < 20]`. This comes back empty — the dataset's actual minimum is 25V, so there are zero instances. `below_20.csv` still gets written, just with headers and no rows, so it's clear the check ran rather than silently failing.

**Bonus — downward slope acceleration (2).** This one took the most thought. A few notes on the method:
- Multiple rows can share the same minute timestamp, so I first aggregate to 1-minute resolution (mean of `Values` per minute) — otherwise you can get `dt = 0` between consecutive rows and the slope blows up.
- Slope is `dV/dt` in volts/minute. "Accelerating downward" means slope is negative *and* getting more negative (i.e. the second derivative, `slope.diff()`, is also negative) — the voltage isn't just dropping, it's dropping faster than it was a minute ago.
- I split the series into 21 individual discharge cycles (peak → next low, found with `find_peaks` again) and ran the acceleration check within each cycle separately, rather than across the whole dataset. Otherwise the diff at the "low → next peak" boundary (a huge upward jump) would get misread as a downward event.
- Full list of ~1,252 acceleration instances → `downward_slope_acceleration.csv`. Console output also prints one summary row per cycle showing where the acceleration was steepest.

**Bonus — hosting (3).** For something this size I wouldn't spin up a dedicated server — I'd just push the repo to GitHub as-is with the `Output/` results committed, since the point is reviewing the analysis, not running a live app. If an interactive version was wanted, wrapping `analysis.py` into a small Streamlit app and deploying it on Streamlit Community Cloud (free, no server management) would be the least painful route. Render/Railway would make more sense if this needed to run as a scheduled job instead of an on-demand dashboard.

## A couple of things I'd flag if this were a real dataset

- 21 discharge cycles over 7 days works out to roughly 3/day, each dropping from ~100 to somewhere in the 25-65 range before recharging — a fairly aggressive duty cycle if this is really voltage/SOC and not something derived (like signal strength or a normalized sensor value).
- Some cycles bottom out much lower than others (25 vs 60), so the "5-day MA flattens to the mean" behavior is really an artifact of the cycles being fairly regular, not necessarily something I'd expect to hold if usage patterns changed later in the data.

## Results summary

| Metric | Value |
|---|---|
| Total records | 21,919 |
| Time span | 26 Jun 06:17 → 3 Jul 10:30 (~7.2 days) |
| Voltage range | 25 – 100 |
| Mean / median | 67.33 / 68.0 |
| Local peaks | 29 |
| Local lows | 36 |
| Readings below 20 | 0 |
| Discharge cycles identified | 21 |
| Downward acceleration instances | 1,252 |