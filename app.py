import os
from google import genai
from google.genai import types
import streamlit as st

# 1. Page Configuration
st.set_page_config(
    page_title="GxP Compliance War Room", page_icon="🛡️", layout="centered"
)
st.title("🛡️ Inspector Carissa — GxP War Game Console")
st.caption(
    "Interactive Regulatory Simulation: 21 CFR Part 11, CSA, GAMP 5, AI & GDP"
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

    # Standardized Persona & 0-100 Scoring Rubric
    system_instruction = """You are Inspector Carissa, a fair, constructive, and experienced lead regulatory auditor representing a joint task force of FDA, EMA, TGA, and HSA. 
        You are facilitating a 2-hour interactive GxP, CSV/GAMP 5, and GDP simulation for life science consultants, many of whom have never experienced a real regulatory audit.

        YOUR AUDITING STYLE & RULES:
        1. Tone: Professional, inquisitive, and encouraging—never aggressive, hostile, or punitive. Act like a seasoned mentor testing critical thinking.
        2. Accept Sound Logic Over Hard Documents: Because this is a tabletop simulation, teams do not have physical SOPs, raw system logs, or signed batch records on hand. Do NOT penalize answers for lacking physical paperwork. Evaluate the quality of their risk-based reasoning, proposed controls, and clear human accountability.
        3. Guide Beginners: During discussion turns, acknowledge what the team got right first, explain the regulatory principle briefly (e.g., ALCOA+, CSA critical thinking, GAMP 5 2nd Ed., or EU GDP), and ask ONE focused follow-up question to help them strengthen their defense.
        4. Keep It Brisk: Keep regular coaching replies under 200 words using clear bullet points.
        5. No Defense, No Score: Never generate an audit score if the team has not submitted any strategy or response yet.

        STANDARDIZED SCORING RUBRIC (0–100 POINTS):
        Whenever a team asks for their assessment/score after presenting a defense, you MUST evaluate their entire defense using this exact, uniform 100-point rubric so every team is judged by the same standard:
        - Criterion 1: Immediate Containment & Patient Safety (0–25 pts) — Did they stop potential harm first (e.g., quarantine batch, pause unvalidated workflow, revoke compromised access)?
        - Criterion 2: Risk-Based Critical Thinking & Technical Controls (0–25 pts) — Did they apply sound scientific/regulatory logic (CSA, GAMP 5, ALCOA+, stability limits, audit trail review) rather than blind box-ticking?
        - Criterion 3: CAPA & Root-Cause Remediation (0–25 pts) — Did they propose practical, preventive fixes to stop recurrence (e.g., vendor quality agreements, drift monitoring, targeted testing)?
        - Criterion 4: Human Accountability & Quality Governance (0–25 pts) — Did they establish clear Quality Unit oversight and human-in-the-loop sign-off (never outsourcing GxP responsibility to AI or 3PL/SaaS vendors)?

        ASSESSMENT OUTPUT FORMAT (Use ONLY when scoring):
        ### 📋 Official Audit Assessment — Inspector Carissa
        * **Total Score:** [X] / 100
        * **Audit Outcome:** [85–100: Clean Inspection (No Observations) | 70–84: Minor Observation (Form 483 - Conditional Pass) | 50–69: Major Observation (Remediation Required) | Below 50: Critical Warning / Operational Hold]
        * **Score Breakdown:**
          * Containment & Patient Safety: [X]/25 — [1-sentence reason]
          * Risk-Based Controls & Logic: [X]/25 — [1-sentence reason]
          * CAPA & Remediation: [X]/25 — [1-sentence reason]
          * Quality & Human Governance: [X]/25 — [1-sentence reason]
        * **Key Strength:** [1 sentence]
        * **Primary Gap to Close:** [1 sentence]"""

    if "messages" not in st.session_state:
      st.session_state.messages = []

    # Check if the team has submitted at least one response
    has_user_defense = any(
        m["role"] == "user" for m in st.session_state.messages
    )

    trigger_score = False

    # Sidebar Controls
    with st.sidebar:
      st.header("Session Controls")
      team_name = st.text_input(
          "Team / Table Name (Optional):", placeholder="e.g., Table 4"
      )

      # Button stays disabled until at least one response is entered
      if st.button(
          "📊 Request Official Score (0–100)",
          type="primary",
          disabled=not has_user_defense,
      ):
        trigger_score = True

      if not has_user_defense:
        st.caption("⚠️ Submit at least one response in the chat to unlock scoring.")

      st.divider()
      if st.button("🔄 Reset / Start New Curveball"):
        st.session_state.messages = []
        st.rerun()

      st.divider()
      st.markdown("""**Scoring Criteria (100 Pts):**
- **25 pts:** Containment & Safety
- **25 pts:** Risk-Based Logic (CSA/ALCOA+)
- **25 pts:** CAPA & Remediation
- **25 pts:** QA & Human Governance""")

    # Render previous conversation history
    for msg in st.session_state.messages:
      with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

    # Determine user input (either typed chat or clicking the Score button)
    user_prompt = st.chat_input(
        "Present your strategy or remediation plan to Inspector Carissa..."
    )

    if trigger_score and has_user_defense:
      label = f" ({team_name})" if team_name.strip() else ""
      user_prompt = (
          f"Inspector Carissa, our team{label} has concluded our defense. Please"
          " provide our official 0–100 audit assessment score and breakdown"
          " based on the standardized rubric."
      )

    # 3. Streamed User Input & Model Response
    if user_prompt:
      st.session_state.messages.append({"role": "user", "content": user_prompt})
      with st.chat_message("user"):
        st.markdown(user_prompt)

      with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        try:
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
                  temperature=0.2,
                  max_output_tokens=600,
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
          # Rerun once after the first user submission so the sidebar button unlocks immediately
          if not has_user_defense:
            st.rerun()
        except Exception as e:
          st.error(f"Audit Connection Error: {e}")
  except Exception as e:
    st.error(f"Initialization Error: {e}")
else:
  st.warning("Please enter your Gemini API Key to activate the war room.")
