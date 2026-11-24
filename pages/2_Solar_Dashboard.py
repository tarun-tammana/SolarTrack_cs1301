from collections import defaultdict
from html import escape

import requests
import streamlit as st

st.set_page_config(page_title="SolarTrack | Dashboard", page_icon="☀️", layout="wide")
st.title("SolarTrack Dashboard")
st.write("Look at forecast solar radiation, temperature, and cloud cover in different cities.")

CITIES = {
    "Atlanta, GA": (33.7490, -84.3880),
    "Minneapolis, MN": (44.9778, -93.2650),
    "Austin, TX": (30.2672, -97.7431),
    "Phoenix, AZ": (33.4484, -112.0740),
}

col1, col2, col3 = st.columns(3)
with col1:
    city = st.selectbox("Select a city", list(CITIES))
with col2:
    days = st.slider("Forecast days", min_value=1, max_value=7, value=3)
with col3:
    unit = st.radio("Temperature units", ["Celsius", "Fahrenheit"])


@st.cache_data(ttl=1800)
def get_weather_data(selected_city, forecast_days):
    latitude, longitude = CITIES[selected_city]
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "shortwave_radiation,temperature_2m,cloud_cover,is_day",
            "forecast_days": forecast_days,
            "timezone": "auto",
        },
        timeout=20,
    )
    response.raise_for_status()
    hourly = response.json()["hourly"]
    rows = []
    for time_text, rad, temp, cloud, daylight in zip(
        hourly["time"],
        hourly["shortwave_radiation"],
        hourly["temperature_2m"],
        hourly["cloud_cover"],
        hourly["is_day"],
    ):
        if any(x is None for x in (rad, temp, cloud, daylight)):
            continue
        rows.append({
            "time": time_text,
            "date": time_text[:10],
            "radiation": max(0.0, float(rad)),
            "temperature_c": float(temp),
            "cloud": float(cloud),
            "daylight": int(daylight),
        })
    if not rows:
        raise ValueError("The API returned no usable hourly weather data.")
    return rows


def line_chart(rows, key, title, color, suffix, start_at_zero=False, max_y=None):
    """Draw a responsive SVG line chart using standard Python only."""
    width, height = 960, 300
    left, right, top, bottom = 75, 25, 30, 55
    plot_width = width - left - right
    plot_height = height - top - bottom
    values = [row[key] for row in rows]
    low, high = min(values), max(values)
    if start_at_zero:
        low = 0.0
    if max_y is not None:
        high = max(max_y, high)
    if high == low:
        high = low + 1.0
    else:
        high += (high - low) * 0.06
        if not start_at_zero and max_y is None:
            low -= (high - low) * 0.06

    def x_at(i):
        return left + i * plot_width / max(1, len(rows) - 1)

    def y_at(value):
        return top + (high - value) / (high - low) * plot_height

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="100%" role="img" aria-label="{escape(title, quote=True)}">',
        f'<text x="{left}" y="18" fill="currentColor" font-size="14" '
        f'font-weight="600">{escape(title)} ({escape(suffix)})</text>',
    ]
    for step in range(5):
        value = low + (high - low) * step / 4
        y = y_at(value)
        svg.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" '
            'stroke="currentColor" stroke-opacity="0.15" stroke-dasharray="4 5"/>'
        )
        svg.append(
            f'<text x="{left-12}" y="{y+4:.1f}" text-anchor="end" '
            f'fill="currentColor" font-size="12">{value:.0f}</text>'
        )

    points = " ".join(f"{x_at(i):.1f},{y_at(value):.1f}" for i, value in enumerate(values))
    svg.append(
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        'stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
    )

    for step in range(5):
        i = round(step * (len(rows) - 1) / 4)
        label = rows[i]["time"][5:16].replace("T", " ")
        svg.append(
            f'<text x="{x_at(i):.1f}" y="{height-18}" text-anchor="middle" '
            f'font-size="12" fill="currentColor">{escape(label)}</text>'
        )
    svg.append('</svg>')
    
    st.iframe(
        """
        <style>
            html, body {
                margin: 0;
                background: transparent;
                color: #e5e7eb;
                font-family: Arial, sans-serif;
            }
            svg {
                display: block;
                width: 100%;
                height: auto;
            }
        </style>
        """ + "".join(svg),
        height=320,
        alt=title
    )

def bar_chart(daily):
    """Draw daily energy columns with no plotting dependencies."""
    width, height = 960, 290
    left, right, top, bottom = 75, 25, 30, 55
    plot_width = width - left - right
    plot_height = height - top - bottom
    highest = max(daily.values()) or 1.0
    labels = list(daily)
    slot = plot_width / len(labels)
    bar_width = slot * 0.60
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        'width="100%" role="img" aria-label="Daily incoming solar energy bar chart">',
        f'<text x="{left}" y="18" fill="currentColor" font-size="14" font-weight="600">'
        'Daily incoming solar energy (kWh/m²)</text>',
    ]
    for step in range(5):
        value = highest * step / 4
        y = top + plot_height * (1 - step / 4)
        svg.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" '
            'stroke="currentColor" stroke-opacity="0.15" stroke-dasharray="4 5"/>'
        )
        svg.append(
            f'<text x="{left-12}" y="{y+4:.1f}" text-anchor="end" '
            f'fill="currentColor" font-size="12">{value:.1f}</text>'
        )
    for i, label in enumerate(labels):
        value = daily[label]
        bh = value / highest * plot_height
        x = left + slot * (i + 0.5) - bar_width / 2
        y = top + plot_height - bh
        svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
            f'height="{bh:.1f}" fill="#d99c28" rx="3"/>'
        )
        svg.append(
            f'<text x="{x+bar_width/2:.1f}" y="{height-18}" text-anchor="middle" '
            f'font-size="12" fill="currentColor">{escape(label[5:])}</text>'
        )
    svg.append('</svg>')
    
    st.iframe(
        """
        <style>
            html, body {
                margin: 0;
                background: transparent;
                color: #e5e7eb;
                font-family: Arial, sans-serif;
            }
            svg {
                display: block;
                width: 100%;
                height: auto;
            }
        </style>
        """ + "".join(svg),
        height=320,
        alt="Daily solar energy chart"
    )

try:
    with st.spinner("Loading forecast data from Open-Meteo..."):
        weather = get_weather_data(city, days)
except (requests.RequestException, KeyError, ValueError, TypeError) as error:
    st.error("Could not load weather data. Check your connection and try again.")
    st.caption(f"Details: {error}")
    st.stop()

peak_radiation = max(row["radiation"] for row in weather)
total_energy = sum(row["radiation"] for row in weather) / 1000
avg_temp_c = sum(row["temperature_c"] for row in weather) / len(weather)
daylight_rows = [row for row in weather if row["daylight"] == 1]
avg_cloud = (
    sum(row["cloud"] for row in daylight_rows) / len(daylight_rows)
    if daylight_rows else None
)

for row in weather:
    row["temperature_display"] = (
        row["temperature_c"] * 9 / 5 + 32
        if unit == "Fahrenheit" else row["temperature_c"]
    )
unit_label = "°F" if unit == "Fahrenheit" else "°C"
avg_temp = avg_temp_c * 9 / 5 + 32 if unit == "Fahrenheit" else avg_temp_c

st.divider()
st.subheader(f"Forecast summary — {city}")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Peak solar radiation", f"{peak_radiation:.0f} W/m²")
m2.metric("Incoming solar energy", f"{total_energy:.2f} kWh/m²")
m3.metric("Average temperature", f"{avg_temp:.1f} {unit_label}")
m4.metric("Daytime cloud cover", f"{avg_cloud:.0f}%" if avg_cloud is not None else "N/A")
st.caption("Forecast data, not measured panel output. Energy values describe incoming sunlight, not electricity generation.")

st.subheader("1. Hourly solar radiation")
line_chart(weather, "radiation", "Solar radiation", "#d99c28", "W/m²", start_at_zero=True)

st.subheader("2. Hourly temperature")
line_chart(weather, "temperature_display", "Air temperature", "#4c9bd3", unit_label)

st.subheader("3. Hourly cloud cover")
line_chart(weather, "cloud", "Cloud cover", "#48a68a", "%", start_at_zero=True, max_y=100)

st.subheader("4. Daily incoming solar energy")
daily_energy = defaultdict(float)
for row in weather:
    daily_energy[row["date"]] += row["radiation"] / 1000
bar_chart(dict(sorted(daily_energy.items())))

with st.expander("View first 12 hours and the records"):
    table_lines = [
        "| Local time | Radiation (W/m²) | Temp (°C) | Clouds (%) |",
        "|---|---:|---:|---:|",
    ]
    for row in weather[:12]:
        table_lines.append(
            f'| {row["time"]} | {row["radiation"]:.0f} | '
            f'{row["temperature_c"]:.1f} | {row["cloud"]:.0f} |'
        )
    st.markdown("\n".join(table_lines))

with st.expander("Data source and methodology"):
    st.write("Data comes from Open-Meteo's hourly forecast API. The weather API requires no key for noncommercial use.")
    st.write("Hourly mean incoming solar radiation (W/m²) is summed over one-hour periods and divided by 1,000 to estimate kWh/m². This is not electrical panel output.")
    st.markdown("[Open-Meteo documentation](https://open-meteo.com/en/docs)")
