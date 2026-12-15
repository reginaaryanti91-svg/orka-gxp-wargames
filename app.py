import os
import re
from google import genai
from google.genai import types
import streamlit as st

# 1. Page Configuration
st.set_page_config(
    page_title="GxP Compliance War Room",
    page_icon="🛡️",
    layout="wide",
)

TABLES = [f"Table {i}" for i in range(1, 11)]


# Shared room state across the app instance for live multi-table viewing
@st.cache_resource
def get_room_state():
  return {
      t: {
          "messages": [],
          "score": None,
          "outcome": "Not Scored Yet",
      }
      for t in TABLES
  }


room_state = get_room_state()


def extract_score(text: str):
  match = re.search(r"Total Score:\*\*\s*(\d{1,3})\s*/\s*100", text, re.IGNORECASE)
  if not match:
    match = re.search(r"\b(\d{1,3})\s*/\s*100\b", text)
  if match:
    val = int(match.group(1))
    return max(0, min(100, val))
  return None


def extract_outcome(text: str):
  match = re.search(r"Audit Outcome:\*\*\s*(.+)", text)
  if match:
    return match.group(1).strip()
  return "Scored"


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

    # Sidebar: Select active table & view mode
    with st.sidebar:
      st.header("Table & Session Controls")
      selected_table = st.selectbox("Select Table to View / Play:", TABLES)
      view_mode = st.radio(
          "View Mode:",
          ["Table War Room", "Live All-Tables Dashboard"],
      )

      active_data = room_state[selected_table]
      has_user_defense = any(
          m["role"] == "user" for m in active_data["messages"]
      )

      st.divider()
      trigger_score = st.button(
          f"📊 Score {selected_table} (0–100)",
          type="primary",
          disabled=not has_user_defense,
      )
      if not has_user_defense:
        st.caption(f"⚠️ {selected_table} needs a response to unlock scoring.")

      if st.button(f"🔄 Reset {selected_table}"):
        room_state[selected_table] = {
            "messages": [],
            "score": None,
            "outcome": "Not Scored Yet",
        }
        st.rerun()

      if st.button("🗑️ Reset All 10 Tables"):
        for t in TABLES:
          room_state[t] = {
              "messages": [],
              "score": None,
              "outcome": "Not Scored Yet",
          }
        st.rerun()

      st.divider()
      st.markdown("""**Scoring Criteria (100 Pts):**
- **25 pts:** Containment & Safety
- **25 pts:** Risk-Based Logic (CSA/ALCOA+)
- **25 pts:** CAPA & Remediation
- **25 pts:** QA & Human Governance""")

    if view_mode == "Live All-Tables Dashboard":
      st.subheader("📊 Live Scores & Submissions Across All Tables")

      leaderboard_rows = []
      for t in TABLES:
        t_data = room_state[t]
        user_turns = sum(
            1 for m in t_data["messages"] if m["role"] == "user"
        )
        last_input = next(
            (m["content"] for m in reversed(t_data["messages"]) if m["role"] == "user"),
            "—",
        )
        leaderboard_rows.append({
            "Table": t,
            "Score (0–100)": t_data["score"] if t_data["score"] is not None else "Pending",
            "Outcome": t_data["outcome"],
            "Submissions": user_turns,
            "Latest Response": last_input[:90] + ("..." if len(last_input) > 90 else ""),
        })

      st.dataframe(leaderboard_rows, use_container_width=True, hide_index=True)

      inspect_table = st.selectbox(
          "Inspect Full Transcript & Score for Table:", TABLES, index=TABLES.index(selected_table)
      )
      inspected = room_state[inspect_table]
      st.markdown(f"### Transcript: {inspect_table}")
      if inspected["score"] is not None:
        st.metric(label=f"{inspect_table} Latest Score", value=f"{inspected['score']} / 100")
      if not inspected["messages"]:
        st.info(f"No responses submitted yet for {inspect_table}.")
      else:
        for msg in inspected["messages"]:
          with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    else:
      # Table War Room View
      col1, col2 = st.columns([3, 1])
      with col1:
        st.subheader(f"Active Workspace: {selected_table}")
      with col2:
        current_score_display = (
            f"{active_data['score']} / 100"
            if active_data["score"] is not None
            else "Pending"
        )
        st.metric("Current Score", current_score_display)

      for msg in active_data["messages"]:
        with st.chat_message(msg["role"]):
          st.markdown(msg["content"])

      user_prompt = st.chat_input(
          f"[{selected_table}] Present your strategy or remediation plan to Inspector Carissa..."
      )

      if trigger_score and has_user_defense:
        user_prompt = (
            f"Inspector Carissa, {selected_table} has concluded our defense. Please"
            " provide our official 0–100 audit assessment score and breakdown"
            " based on the standardized rubric."
        )

      if user_prompt:
        active_data["messages"].append({"role": "user", "content": user_prompt})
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
                for m in active_data["messages"]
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
            active_data["messages"].append(
                {"role": "assistant", "content": full_response}
            )

            parsed_score = extract_score(full_response)
            if parsed_score is not None:
              active_data["score"] = parsed_score
              active_data["outcome"] = extract_outcome(full_response)

            if not has_user_defense or parsed_score is not None:
              st.rerun()
          except Exception as e:
            st.error(f"Audit Connection Error: {e}")

  except Exception as e:
    st.error(f"Initialization Error: {e}")
else:
  st.warning("Please enter your Gemini API Key to activate the war room.")
