# Lab 3: Chatbot page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# A chatbot built with Pydantic AI (see the Pydantic AI pages on Canvas).
# It should:
#   - use a Pydantic AI Agent with instructions that fit your project's theme (no tools yet)
#   - use Streamlit's chat elements: st.chat_message and st.chat_input
#   - remember the conversation (message_history, saved in st.session_state)
#   - use try/except so an error shows a message instead of crashing the page
#   - stay on theme, without using any API or external data
#
# Your Gemini API key goes in .streamlit/secrets.toml as GOOGLE_API_KEY.


import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

st.set_page_config(
    page_title="SolarTrack | Chatbot",
    layout="wide"
)

st.title("SolarTrack AI")
st.subheader("Solar Energy Assistant")

st.write(
    "Ask me about solar panels, photovoltaic technology, "
    "renewable energy, and how weather affects sunlight."
)

try:
    api_key = st.secrets.get("GOOGLE_API_KEY", "")
except Exception:
    api_key = ""

if not api_key or api_key.startswith("PASTE_"):
    st.warning(
        "Please configure GOOGLE_API_KEY in "
        ".streamlit/secrets.toml to use the chatbot."
    )
    st.stop()

model = GoogleModel(
    "gemini-3.5-flash-lite",
    provider=GoogleProvider(api_key=api_key)
)

agent = Agent(
    model,
    instructions=(
        "You are SolarTrack AI, a friendly and knowledgeable "
        "solar energy assistant. Explain solar panels, "
        "photovoltaic cells, renewable energy, solar radiation, "
        "cloud cover, and weather effects in simple language. "
        "Keep responses clear and relatively concise. "
        "Stay focused on solar energy and related engineering "
        "topics. You do not have tools or access to live "
        "weather forecasts. Never invent current weather "
        "measurements. Remember details from the conversation "
        "and answer follow-up questions naturally."
    )
)

if "solar_chat_messages" not in st.session_state:
    st.session_state.solar_chat_messages = []

if "solar_ai_history" not in st.session_state:
    st.session_state.solar_ai_history = []

if st.button("🗑️ Clear Chat"):
    st.session_state.solar_chat_messages = []
    st.session_state.solar_ai_history = []
    st.rerun()

for message in st.session_state.solar_chat_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_prompt = st.chat_input(
    "Ask a question about solar energy..."
)

if user_prompt and user_prompt.strip():

    user_prompt = user_prompt.strip()

    st.session_state.solar_chat_messages.append({
        "role": "user",
        "content": user_prompt
    })

    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):

        try:
            with st.spinner("SolarTrack AI is thinking..."):

                result = agent.run_sync(
                    user_prompt,
                    message_history=st.session_state.solar_ai_history
                )

            assistant_response = str(result.output)

            st.markdown(assistant_response)

            st.session_state.solar_chat_messages.append({
                "role": "assistant",
                "content": assistant_response
            })

            st.session_state.solar_ai_history = (
                result.all_messages()
            )

        except Exception as error:
            st.error(
                "Sorry, I couldn't generate a response. "
                "Please try again."
            )

            st.caption(
                f"Technical details: {error}"
            )
