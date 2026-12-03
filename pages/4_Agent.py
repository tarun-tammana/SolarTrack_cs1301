
# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import requests
import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.messages import ToolCallPart, ToolReturnPart

st.set_page_config(
    page_title="SolarTrack | AI Agent",
    layout="wide"
)

st.title("SolarTrack AI Agent")

st.write(
    "Ask questions about solar radiation, "
    "forecasts, and any solar energy questions you may have in different cities."
)


CITIES = {
    "atlanta": (33.7490, -84.3880),
    "minneapolis": (44.9778, -93.2650),
    "austin": (30.2672, -97.7431),
    "phoenix": (33.4484, -112.0740)
}
@st.cache_data(ttl=1800)
def get_weather_data(city: str, days: int) -> list[dict]:
    """Retrieve hourly weather data from Open-Meteo."""

    city_name = city.strip().lower().split(",")[0]

    if city_name not in CITIES:
        raise ValueError(
            "City not supported. Choose Atlanta, "
            "Minneapolis, Austin, or Phoenix."
        )

    if days < 1 or days > 7:
        raise ValueError("Days must be between 1 and 7.")

    latitude, longitude = CITIES[city_name]

    url = "https://api.open-meteo.com/v1/forecast"

    parameters = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "shortwave_radiation,"
            "temperature_2m,"
            "cloud_cover"
        ),
        "forecast_days": days,
        "timezone": "auto"
    }

    response = requests.get(
        url,
        params=parameters,
        timeout=20
    )

    response.raise_for_status()

    hourly = response.json()["hourly"]

    weather = []

    for i in range(len(hourly["time"])):

        radiation = hourly["shortwave_radiation"][i]
        temperature = hourly["temperature_2m"][i]
        clouds = hourly["cloud_cover"][i]

        if any(
            value is None
            for value in (radiation, temperature, clouds)
        ):
            continue

        weather.append({
            "time": hourly["time"][i],
            "date": hourly["time"][i][:10],
            "radiation": float(radiation),
            "temperature": float(temperature),
            "cloud_cover": float(clouds)
        })

    if not weather:
        raise ValueError("No weather data was returned.")

    return weather

def get_city_forecast(city: str, day_offset: int = 0) -> dict:
    """get city's hourly weather forecast
        arguments:
        city: Name of the city to check.
        day_offset: 0 for today, 1 for tomorrow, etc.   
        returns:
        Hourly radiation, temperature, and cloud cover.
    """
    try:
        if day_offset < 0 or day_offset > 6:
            return {"error": "Choose a day between 0 and 6."}

        weather = get_weather_data(city, day_offset + 1)

        dates = []

        for hour in weather:
            date = hour["date"]

            if date not in dates:
                dates.append(date)

        if day_offset >= len(dates):
            return {"error": "That date is not available."}

        selected_date = dates[day_offset]

        hourly_data = []

        for hour in weather:
            if hour["date"] == selected_date:
                hourly_data.append(hour)

        return {
            "city": city,
            "date": selected_date,
            "hourly_data": hourly_data
        }

    except Exception as error:
        return {"error": type(error).__name__ + ": " + str(error)}

def calculate_daily_solar_energy(city: str, days: int = 3) -> dict:
    """calculate incoming solar energy for a city
        arguments:
        city: Name of the city to check.
        days: Number of forecast days, from 1 to 7.
        returns:
        Daily solar energy and total energy in kWh/m².
    """
    try:
        if days < 1 or days > 7:
            return {"error": "Choose between 1 and 7 days."}

        weather = get_weather_data(city, days)

        daily_energy = {}

        for hour in weather:
            date = hour["date"]
            radiation = hour["radiation"]

            if date not in daily_energy:
                daily_energy[date] = 0

            if radiation > 0:
                daily_energy[date] += radiation / 1000

        total_energy = 0

        for date in daily_energy:
            total_energy += daily_energy[date]

            daily_energy[date] = round(
                daily_energy[date], 2
            )

        return {
            "city": city,
            "daily_energy_kwh_m2": daily_energy,
            "total_energy_kwh_m2": round(total_energy, 2)
        }

    except Exception as error:
        return {"error": type(error).__name__ + ": " + str(error)}

# ai helped w/ this
def compare_cities(
    city1: str,
    city2: str,
    days: int = 3
) -> dict:


    first = calculate_daily_solar_energy(city1, days)
    second = calculate_daily_solar_energy(city2, days)

    if "error" in first:
        return first

    if "error" in second:
        return second

    energy1 = first["total_energy_kwh_m2"]
    energy2 = second["total_energy_kwh_m2"]

    if energy1 > energy2:
        winner = city1
    elif energy2 > energy1:
        winner = city2
    else:
        winner = "Tie"

    difference = round(abs(energy1 - energy2), 2)

    return {
        "first_city": city1,
        "second_city": city2,
        "first_energy_kwh_m2": energy1,
        "second_energy_kwh_m2": energy2,
        "higher_energy_city": winner,
        "difference_kwh_m2": difference
    }

# ai helped w/ this
def find_best_solar_hours(
    city: str,
    day_offset: int = 1,
    top_n: int = 3
) -> dict:

    result = get_city_forecast(city, day_offset)

    if "error" in result:
        return result

    hours = result["hourly_data"]

    sorted_hours = sorted(
        hours,
        key=lambda row: row["radiation"],
        reverse=True
    )

    top_n = max(1, min(top_n, 10))

    best_hours = sorted_hours[:top_n]

    return {
        "city": city,
        "date": result["date"],
        "best_hours": [
            {
                "time": row["time"],
                "radiation_w_m2": row["radiation"]
            }
            for row in best_hours
        ]
    }

try:
    api_key = st.secrets.get("GOOGLE_API_KEY", "")
except Exception:
    api_key = ""

if not api_key or api_key.startswith("PASTE_"):

    st.warning(
        "Please configure GOOGLE_API_KEY "
        "in .streamlit/secrets.toml."
    )

    st.stop()

model = GoogleModel(
    "gemini-3.5-flash-lite",
    provider=GoogleProvider(api_key=api_key)
)

agent = Agent(
    model,

    tools=[
        get_city_forecast,
        calculate_daily_solar_energy,
        compare_cities,
        find_best_solar_hours
    ],

    instructions=(
        "You are SolarTrack, an AI assistant "
        "specializing in solar energy and weather. "
        "You help users understand solar radiation, "
        "temperature, cloud cover, and available "
        "solar energy in different cities. "
        "You have four tools that take/retrieve and "
        "analyze real Open-Meteo weather data. "
        "Use your tools whenever users ask about "
        "specific cities, dates, solar energy values, "
        "or weather forecasts. "
        "Supported cities are Atlanta, Minneapolis, "
        "Austin, and Phoenix. "
        "Day offset 0 means today and 1 means tomorrow. "
        "Never invent exact forecast measurements. "
        "Remember previous messages and answer "
        "follow-up questions naturally. "
        "Explain results clearly and concisely. "
        "Always distinguish incoming solar energy "
        "from actual electricity generated by panels. "
        "For every question asking about actual weather forecasts, "
        "solar radiation values, or energy calculations, "
        "you must call the appropriate Python tool first. "
        "If a tool returns an error, clearly explain that "
        "the requested information could not be retrieved. "
        "Never invent weather measurements, energy totals, "
        "temperatures, or city comparisons. "
        "Only report numerical forecast data returned "
        "successfully by your tools. "
    )
)

if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []

if "agent_history" not in st.session_state:
    st.session_state.agent_history = []

if st.button("Clear Agent Chat"):

    st.session_state.agent_messages = []

    st.session_state.agent_history = []

    st.rerun()

def display_tool_activity(events: list) -> None:
    if not events:
        return

    with st.expander("Tools Used and results"):

        for event in events:

            st.write(event["description"])

            st.write(event["details"])

            st.divider()

for message in st.session_state.agent_messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("events"):
            display_tool_activity(message["events"])

prompt = st.chat_input(
    "Ask about solar forecasts, energy, or cities..."
)
if prompt and prompt.strip():

    prompt = prompt.strip()

    st.session_state.agent_messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        try:

            with st.spinner(
                "SolarTrack is looking into your question..."
            ):

                result = agent.run_sync(
                    prompt,
                    message_history=st.session_state.agent_history
                )

            answer = str(result.output)

            st.markdown(answer)
            events = []

            for message in result.new_messages():

                for part in message.parts:

                    if isinstance(part, ToolCallPart):

                        events.append({
                            "description": (
                                f"Called tool: {part.tool_name}"
                            ),
                            "details": str(part.args)
                        })

                    elif isinstance(part, ToolReturnPart):

                        events.append({
                            "description": (
                                f"Result from: {part.tool_name}"
                            ),
                            "details": str(part.content)
                        })


            display_tool_activity(events)
            st.session_state.agent_messages.append({
                "role": "assistant",
                "content": answer,
                "events": events
            })
            st.session_state.agent_history = (
                result.all_messages()
            )
        except Exception as error:

            st.error(
                "Sorry the agent could not complete "
                "your request. Please try again"
            )

            st.caption(f"Technical details: {error}")
