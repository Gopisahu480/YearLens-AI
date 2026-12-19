
import json
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from services.gemini_service import ask_ai as generate_response
from services.data_loader import load_data
from services.demo_data import sample
from services.privacy import filter_public_records
from services.analyzer import analysis_prompt, revision_prompt
from services.chat_service import chat_prompt
from services.planner import plan_prompt
from services.story_generator import story_prompt

load_dotenv()

st.set_page_config(
    page_title="YearLens AI",
    page_icon="📊",
    layout="wide"
)


st.title("📊 YearLens AI")
st.caption("Reflect. Understand. Improve.")

def ask_ai(prompt, records):
    """Display safe service errors in the UI."""
    try:
        return generate_response(prompt, records)
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))
        return None


# ---------------- SIDEBAR ----------------

st.sidebar.header("📁 Your Data")

demo = st.sidebar.checkbox(
    "Use synthetic demo dataset",
    value=True
)

uploads = st.sidebar.file_uploader(
    "Upload CSV, TXT or Calendar",
    type=["csv", "txt", "ics"],
    accept_multiple_files=True
)

notes = st.sidebar.text_area("Enter journal notes")

st.sidebar.caption(
    "Private records are excluded from sharing. "
    "Full analysis sends selected data to Gemini."
)

consent = st.sidebar.checkbox(
    "I agree to send analysis data to Gemini"
)

records = []

if demo:
    records = pd.DataFrame(
        sample,
        columns=[
            "date", "category", "activity",
            "hours", "stress"
        ]
    ).to_dict("records")

if uploads:
    valid_files = []

    for file in uploads:
        if file.size <= 2 * 1024 * 1024:
            valid_files.append((file.name, file.getvalue()))
        else:
            st.warning(f"{file.name} exceeds 2 MB")

    loaded, errors = load_data(valid_files)
    records.extend(loaded)
    for error in errors:
        st.warning(error)

if notes.strip():
    records.extend([
        {"activity": line, "source": "Journal"}
        for line in notes.splitlines()
        if line.strip()
    ])

records = records[:500]

for i, record in enumerate(records):
    record["evidence_id"] = f"E{i+1:03d}"

if not records:
    st.info("Upload data or enable demo dataset.")
    st.stop()

df = pd.DataFrame(records)

# Reset old analysis when data changes
signature = json.dumps(records, default=str, sort_keys=True)

if st.session_state.get("signature") != signature:
    st.session_state.signature = signature
    st.session_state.analysis = ""
    st.session_state.plan = ""
    st.session_state.story = ""
    st.session_state.messages = []

# ---------------- PRIVACY ----------------

private_ids = st.sidebar.multiselect(
    "Mark records as private",
    df["evidence_id"].tolist(),
    key=f"privacy_{hash(signature)}"
)

public_records = filter_public_records(records, private_ids)

if st.session_state.get("private_ids") != private_ids:
    st.session_state.private_ids = private_ids
    st.session_state.story = ""

# ---------------- DASHBOARD ----------------

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Records", len(records))
c2.metric("Public Records", len(public_records))
c3.metric("Private Records", len(private_ids))
c4.metric("Data Sources", df.get(
    "source", pd.Series(["Demo"])
).fillna("Demo").nunique())

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Overview",
    "🧠 AI Analysis",
    "💬 AI Chat",
    "🎯 Next Year Plan",
    "🔒 Share Story"
])

# ---------------- OVERVIEW ----------------

with tab1:
    st.subheader("Your Year at a Glance")

    if "date" in df.columns:
        chart = df.copy()

        chart["month"] = pd.to_datetime(
            chart["date"],
            errors="coerce",
            utc=True
        ).dt.strftime("%Y-%m")

        st.bar_chart(
            chart.groupby("month").size()
        )

        if "hours" in chart.columns:
            chart["hours"] = pd.to_numeric(
                chart["hours"], errors="coerce"
            )

            st.subheader("Monthly Workload")
            st.bar_chart(
                chart.groupby("month")["hours"].sum(min_count=1)
            )

        if "stress" in chart.columns:
            chart["stress"] = pd.to_numeric(
                chart["stress"], errors="coerce"
            )

            st.subheader("Reported Stress Trends")
            st.line_chart(
                chart.groupby("month")["stress"].mean()
            )

    st.subheader("Source Evidence")
    st.dataframe(df, use_container_width=True)

# ---------------- AI ANALYSIS ----------------

with tab2:
    st.subheader("Evidence-Based Year Analysis")

    if st.button("Analyze My Year", disabled=not consent):

        with st.spinner("Analyzing your year..."):
            result = ask_ai(analysis_prompt(), records)

            if result:
                st.session_state.analysis = result

    if st.session_state.analysis:
        st.markdown(st.session_state.analysis)

        correction = st.text_area(
            "Challenge or correct an AI conclusion"
        )

        if st.button(
            "Revise Analysis",
            disabled=not consent or not correction.strip()
        ):
            result = ask_ai(
                revision_prompt(st.session_state.analysis, correction), records)

            if result:
                st.session_state.analysis = result
                st.session_state.plan = ""
                st.rerun()

# ---------------- AI CHAT ----------------

with tab3:
    st.subheader("Ask Questions About Your Year")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "Which month was most demanding?",
        disabled=not consent
    )

    if question:
        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = ask_ai(
                    chat_prompt(st.session_state.messages, question), records)

                if answer:
                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

# ---------------- ACTION PLAN ----------------

with tab4:
    st.subheader("Your Next-Year Action Plan")

    if st.button("Generate Action Plan", disabled=not consent):

        with st.spinner("Creating personalized goals..."):
            result = ask_ai(
                plan_prompt(st.session_state.analysis), records)

            if result:
                st.session_state.plan = result

    if st.session_state.plan:
        st.markdown(st.session_state.plan)

        st.download_button(
            "Download Action Plan",
            st.session_state.plan,
            "action_plan.md"
        )

# ---------------- SHARE STORY ----------------

with tab5:
    st.subheader("Privacy-Safe Year in Review")

    st.info(
        f"{len(private_ids)} private records excluded."
    )

    st.caption("Review the public records before generating.")

    st.dataframe(pd.DataFrame(public_records))

    if st.button(
        "Generate Shareable Story",
        disabled=not consent or not public_records
    ):

        with st.spinner("Creating your story..."):
            result = ask_ai(story_prompt(), public_records)

            if result:
                st.session_state.story = result

    if st.session_state.story:
        st.markdown(st.session_state.story)

        st.warning("Review for sensitive details before sharing.")

        st.download_button(
            "Download Year-in-Review Story",
            st.session_state.story,
            "year_in_review.md"
        )

st.divider()
st.caption("YearLens AI | PromptWars | Powered by Gemini")
