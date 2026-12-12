import uuid
import time
import requests
import streamlit as st

# ==========================================================
# CONFIG
# ==========================================================

API_URL = "http://localhost:8000/api/chat"

st.set_page_config(
    page_title="AI Travel Agent",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================================
# STYLING
# ==========================================================

st.markdown(
    """
<style>

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
}

pre {
    border-radius: 12px !important;
    padding: 1rem !important;
}

code {
    font-size: 14px !important;
}

table {
    width: 100% !important;
}

h1, h2, h3 {
    margin-top: 1rem !important;
}

div[data-testid="stChatMessage"] {
    padding-top: 0.5rem;
    padding-bottom: 0.5rem;
}

.user-badge {
    font-size: 14px;
    font-weight: 600;
}

.session-box {
    padding: 10px;
    border-radius: 10px;
    background-color: rgba(128,128,128,0.1);
    margin-bottom: 15px;
}

</style>
""",
    unsafe_allow_html=True,
)

# ==========================================================
# SESSION STATE
# ==========================================================

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.title("🚆 AI Travel Agent")

    st.markdown(
        f"""
<div class="session-box">

**Session ID**

`{st.session_state.session_id}`

</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("---")

    st.markdown(
        """
### Example Questions

- Check live status of flight AI864
- Air India hand baggage weight limit
- Denied boarding compensation rules
- What is train 22225?
- Show route of train 11301
- Live status of train 22225
"""
    )

    st.markdown("---")

    if st.button(
        "🆕 New Chat",
        use_container_width=True,
    ):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()

# ==========================================================
# HEADER
# ==========================================================

st.title("🚆✈️ TrackMind AI Travel Assistant")

st.caption(
    "Powered by FastAPI, LangGraph, Gemini, Playwright, Aviationstack & Air India Policy RAG"
)

# ==========================================================
# DISPLAY CHAT HISTORY
# ==========================================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(
            message["content"],
            unsafe_allow_html=False,
        )

# ==========================================================
# USER INPUT
# ==========================================================

prompt = st.chat_input(
    "Ask about trains, flights (e.g. AI864), airport codes, or Air India policies..."
)

# ==========================================================
# SEND MESSAGE
# ==========================================================

if prompt:

    # --------------------------
    # Display User Message
    # --------------------------

    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    # --------------------------
    # Display Assistant Message
    # --------------------------

    with st.chat_message("assistant"):

        response_placeholder = st.empty()

        with st.spinner("Thinking..."):

            try:

                payload = {
                    "message": prompt,
                    "session_id": st.session_state.session_id,
                }

                response = requests.post(
                    API_URL,
                    json=payload,
                    timeout=300,
                )

                response.raise_for_status()

                data = response.json()

                assistant_response = str(
                    data.get(
                        "response",
                        "No response received.",
                    )
                )

                # -----------------------------------
                # STREAMING EFFECT
                # -----------------------------------

                streamed_text = ""

                for word in assistant_response.split():

                    streamed_text += word + " "

                    response_placeholder.markdown(
                        streamed_text,
                        unsafe_allow_html=False,
                    )

                    time.sleep(0.01)

                # Final render
                response_placeholder.markdown(
                    assistant_response,
                    unsafe_allow_html=False,
                )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": assistant_response,
                    }
                )

            except requests.exceptions.Timeout:

                error_message = """
                    ### Request Timed Out

                    The backend took too long to respond.

                    Possible reasons:

                    - Live train scraping is running
                    - Railway website is slow
                    - Network issue
                    - Agent is processing a large response
                """

                response_placeholder.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )

            except requests.exceptions.ConnectionError:

                error_message = """
                ### Backend Not Reachable

                Could not connect to FastAPI server.

                Make sure FastAPI is running:

                ```bash
                uvicorn app.main:app --reload
                """

                response_placeholder.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )

            except Exception as e:
                error_message = f"""Error
                    {str(e)}
                """
                response_placeholder.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )
            