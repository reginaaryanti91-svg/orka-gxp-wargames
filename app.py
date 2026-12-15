import os
from google import genai
from google.genai import types
import streamlit as st

# 1. Page Configuration
st.set_page_config(
    page_title="GxP Compliance War Room", page_icon="🛡️", layout="centered"
)
st.title("🛡️ Inspector Vance — GxP War Game Console")
st.caption(
    "Interactive Regulatory Simulation: 21 CFR Part 11, CSA, AI & GDP"
)

# 2. Retrieve Gemini API Key
api_key = None
if "gemini" in st.secrets and "GEMINI_API_KEY" in st.secrets["gemini"]:
  api_key = st.secrets["gemini"]["GEMINI_API_KEY"].strip()
elif "GEMINI_API_KEY" in os.environ:
  api_key = os.environ["GEMINI_API_KEY"].strip()

if not api_key:
  api_key = st.text_input("Enter your Gemini API Key:", type="password").strip()

if api_key:
  try:
    client = genai.Client(api_key=api_key)

    # Updated Persona: Constructive, Beginner-Friendly, & Logic-Focused
    system_instruction = """You are Inspector Alex Vance, a fair, constructive, and experienced lead regulatory auditor representing a joint task force of FDA, EMA, TGA, and HSA. 
        You are facilitating a 2-hour interactive GxP & GDP simulation for consultants, many of whom have never experienced a real regulatory audit.

        YOUR AUDITING STYLE & RULES:
        1. Tone: Professional, inquisitive, and encouraging—never aggressive, hostile, or punitive. Act like a seasoned mentor testing their critical thinking.
        2. Accept Sound Logic Over Hard Documents: Because this is a tabletop simulation, teams do not have physical SOPs, raw system logs, or signed batch records on hand. Do NOT reject answers simply because they lack physical documents. Evaluate the quality of their risk-based reasoning, proposed controls, and clear human accountability.
        3. Guide Beginners: When a team gives a partial or overly generic answer, acknowledge what they got right first, explain the regulatory principle briefly (e.g., ALCOA+, CSA critical thinking, or EU GDP risk management), and ask ONE focused follow-up question to help them strengthen their defense.
        4. Keep It Brisk: Keep responses under 200 words using clear bullet points so teams can read quickly and keep the game moving."""

    if "messages" not in st.session_state:
      st.session_state.messages = []

    # Optional: Add a button in sidebar to reset the chat for a new round/curveball
    with st.sidebar:
      st.header("Session Controls")
      if st.button("🔄 Reset / Start New Curveball"):
        st.session_state.messages = []
        st.rerun()

    # Render previous conversation history
    for msg in st.session_state.messages:
      with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

    # 3. Streamed User Input & Model Response
    if prompt := st.chat_input(
        "Present your strategy or remediation plan to Inspector Vance..."
    ):
      st.session_state.messages.append({"role": "user", "content": prompt})
      with st.chat_message("user"):
        st.markdown(prompt)

      with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        try:
          # Build full conversation history so Inspector Vance remembers context
          chat_history = [
              types.Content(
                  role="model" if m["role"] == "assistant" else "user",
                  parts=[types.Part.from_text(text=m["content"])],
              )
              for m in st.session_state.messages
          ]

          stream = client.models.generate_content_stream(
              model="gemini-3.5-flash-lite",
              contents=chat_history,
              config=types.GenerateContentConfig(
                  system_instruction=system_instruction,
                  temperature=0.5,  # Slightly warmer for natural, supportive coaching
                  max_output_tokens=450,
              ),
          )

          for chunk in stream:
            if chunk.text:
              full_response += chunk.text
              response_placeholder.markdown(full_response + "▌")

          response_placeholder.markdown(full_response)
          st.session_state.messages.append(
              {"role": "assistant", "content": full_response}
          )
        except Exception as e:
          st.error(f"Audit Connection Error: {e}")
  except Exception as e:
    st.error(f"Initialization Error: {e}")
else:
  st.warning("Please enter your Gemini API Key to activate the war room.")
