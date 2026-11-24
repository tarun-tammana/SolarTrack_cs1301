
import streamlit as st

st.set_page_config(
    page_title="SolarTrack | Home",
    layout="wide"
)

st.title("SolarTrack")
st.subheader("Solar Energy & Weather Explorer")

st.write(
    "Look into how solar radiation, temperature, and clouds "
    "change throughout the day in different U.S. cities. "
    "SolarTrack uses real weather forecasts to make "
    "solar-energy concepts easier to understand."
)

st.header("CS 1301 — Web Development Lab 3")

st.write("Team Tari")
st.write("Section C")
st.write("Tarun Tammana and Aryav Patel")

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("Solar Dashboard")
    st.write(
        "Choose a city, a forecast length, and a "
        "temperature unit. Look at live solar radiation, "
        "temperature, cloud cover, and Python-calculated "
        "daily solar energy."
    )

with right:
    st.subheader("Solar Chatbot")
    st.write(
        "Ask an educational Gemini-powered assistant/chatbot "
        "about solar panels, weather, photovoltaics, "
        "and renewable electricity."
    )

st.info(
    "Use the sidebar to open Solar Dashboard "
    "or Solar Chatbot."
)

