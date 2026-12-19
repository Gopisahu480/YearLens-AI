
import json
import os
from copy import deepcopy
from services.performance import SessionCache, fingerprint, file_key, monthly_summary
import hashlib
from services.security import MAX_FILES, MAX_RECORDS, redact_contacts, contains_contacts, allowed_file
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
from services.evidence import validate_evidence, cited_records
from services.workflow import reset_workflow, accept_analysis, accept_plan
from services.dashboard import workflow_status

load_dotenv()

st.set_page_config(
    page_title="YearLens AI",
    page_icon="📊",
    layout="wide"
)


st.title("📊 YearLens AI")
st.caption("Reflect. Understand. Improve. | Evidence-based annual reflection powered by Gemini")
st.markdown("Upload your year, explore patterns, challenge conclusions, and build a realistic plan.")

for cache_name, capacity in [('parse_cache', 2), ('dashboard_cache', 2), ('evidence_cache', 32), ('ai_cache', 8)]:
    if cache_name not in st.session_state:
        st.session_state[cache_name] = SessionCache(capacity)


def evidence_report(text, records):
    key = (fingerprint(text), fingerprint(records))
    return st.session_state.evidence_cache.get(key, lambda: validate_evidence(text, records))


def ask_ai(prompt, records):
    """Display safe service errors in the UI."""
    try:
        key = fingerprint([os.getenv('GEMINI_MODEL', 'gemini-2.5-flash'), prompt, records])
        def compute():
            result = generate_response(prompt, records)
            if result:
                report = evidence_report(result, records)
                if report.invalid_ids or report.invalid_ranges:
                    return None
            return result
        result = st.session_state.ai_cache.get(key, compute)
        if not result:
            st.warning("No usable AI response. Retry the request.")
            return None
        if result:
            report = evidence_report(result, records)
            if report.invalid_ids or report.invalid_ranges:
                st.warning("Response withheld: it references unavailable evidence. Please retry.")
                return None
        return result
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))
        return None


def show_evidence(text, source_records):
    """Expose citation coverage and original records without extra API calls."""
    report = evidence_report(text, source_records)
    with st.expander("Evidence check & source explorer"):
        a, b, c = st.columns(3)
        a.metric("Valid cited IDs", len(report.valid_ids))
        b.metric("Cited text lines", f"{report.cited_blocks}/{report.total_blocks}")
        c.metric("Uncertainty keyword lines", report.uncertainty_blocks)
        st.caption("Citation checks verify IDs, not factual accuracy. Line coverage is a heuristic, not a quality score.")
        if report.invalid_ids or report.invalid_ranges:
            st.warning("Unavailable evidence references detected.")
        if not report.valid_ids:
            st.info("No source IDs cited. Review the answer before relying on it.")
        else:
            st.dataframe(pd.DataFrame(cited_records(report, source_records)))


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

notes = st.sidebar.text_area("Enter journal notes", max_chars=20000)

st.sidebar.caption(
    "Private records are excluded from sharing. "
    "Full analysis sends selected data to Gemini."
)

consent = st.sidebar.checkbox(
    "I agree to send analysis data to Gemini"
)

if not consent:
    st.sidebar.info("Enable consent to use AI features. The dashboard works without AI.")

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

    if len(uploads) > MAX_FILES:
        st.warning(f"Only the first {MAX_FILES} files are processed.")
    for file in uploads[:MAX_FILES]:
        if allowed_file(file.name, file.size):
            valid_files.append((file.name, file.getvalue()))
        else:
            st.warning(f"{file.name} exceeds 2 MB")

    loaded, errors = deepcopy(st.session_state.parse_cache.get(file_key(valid_files), lambda: load_data(valid_files)))
    records.extend(loaded)
    for error in errors:
        st.warning(error)

if notes.strip():
    records.extend([
        {"activity": line, "source": "Journal"}
        for line in notes.splitlines()
        if line.strip()
    ])

if len(records) > MAX_RECORDS:
    st.warning(f"Only the first {MAX_RECORDS} records are used.")
records = records[:MAX_RECORDS]

for i, record in enumerate(records):
    record["evidence_id"] = f"E{i+1:03d}"

if not records:
    st.info("Upload data or enable demo dataset.")
    st.stop()

df = pd.DataFrame(records)

# Reset old analysis when data changes
signature = hashlib.sha256(json.dumps(records, default=str, sort_keys=True).encode()).hexdigest()

if st.session_state.get("signature") != signature:
    st.session_state.signature = signature
    reset_workflow(st.session_state)
    for name in ("dashboard_cache", "evidence_cache", "ai_cache"):
        st.session_state[name].items.clear()

# Initialize new state fields for existing sessions.
for key, default in {"corrections": [], "analysis_version": 0, "plan_version": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ---------------- PRIVACY ----------------

private_ids = st.sidebar.multiselect(
    "Mark records as private",
    df["evidence_id"].tolist(),
    key=f"privacy_{signature}"
)

public_records = filter_public_records(records, private_ids)

if st.session_state.get("private_ids") != private_ids:
    st.session_state.private_ids = private_ids
    st.session_state.story = ""
    st.session_state.ai_cache.items.clear()
    st.session_state.evidence_cache.items.clear()

# ---------------- DASHBOARD ----------------

status = workflow_status(st.session_state)
a, b, c = st.columns(3)
a.caption(f"Analysis: {status['analysis']}")
b.caption(f"Action plan: {status['plan']}")
c.caption(f"Share story: {status['story']}")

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
    st.caption("Charts summarize available dated records only; missing values are not evidence of inactivity.")

    summary = st.session_state.dashboard_cache.get(signature, lambda: monthly_summary(df))
    if not summary.empty:
        for column in summary.columns:
            st.subheader(column)
            if column == 'Mean reported stress':
                st.caption('Self-reported values, not a clinical assessment.')
                st.line_chart(summary[column])
            else:
                st.bar_chart(summary[column])
        st.subheader("Monthly values (chart data alternative)")
        st.dataframe(summary.reset_index(), use_container_width=True)
        st.text(summary.to_string())
    else:
        st.info("No valid dated records for monthly charts.")

    st.subheader("Source Evidence")
    st.dataframe(df, use_container_width=True)

# ---------------- AI ANALYSIS ----------------

with tab2:
    st.subheader("Evidence-Based Year Analysis")

    if st.button("Analyze My Year", disabled=not consent):

        with st.spinner("Analyzing your year..."):
            result = ask_ai(analysis_prompt(st.session_state.corrections), records)

            if result:
                accept_analysis(st.session_state, result)

    if st.session_state.analysis:
        st.caption(f"Analysis version {st.session_state.analysis_version} · {len(st.session_state.corrections)} accepted clarifications")
        with st.expander("Accepted user feedback history"):
            for item in st.session_state.corrections:
                st.text(item)
            if not st.session_state.corrections:
                st.caption("No accepted corrections yet.")
        st.markdown(st.session_state.analysis)
        show_evidence(st.session_state.analysis, records)

        correction = st.text_area(
            "Challenge or correct an AI conclusion", max_chars=4000
        )

        if st.button(
            "Revise Analysis",
            disabled=not consent or not correction.strip()
        ):
            result = ask_ai(
                revision_prompt(st.session_state.analysis, correction), records)

            if result:
                accept_analysis(st.session_state, result, correction)
                st.rerun()

# ---------------- AI CHAT ----------------

with tab3:
    st.subheader("Ask Questions About Your Year")
    st.caption("Chat uses current analysis and accepted feedback. To update conclusions, use Revise Analysis in the AI Analysis tab. Chat history resets after a successful analysis update.")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                show_evidence(message["content"], records)

    question = st.chat_input(
        "Which month was most demanding?",
        max_chars=2000,
        disabled=not consent
    )

    if question:
        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        st.session_state.messages = st.session_state.messages[-20:]

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = ask_ai(
                    chat_prompt(st.session_state.messages[:-1], question,
                                st.session_state.analysis, st.session_state.corrections), records)

                if answer:
                    st.markdown(answer)
                    show_evidence(answer, records)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })
                    st.session_state.messages = st.session_state.messages[-20:]

# ---------------- ACTION PLAN ----------------

with tab4:
    st.subheader("Your Next-Year Action Plan")

    if st.button("Generate Action Plan", disabled=not consent):

        with st.spinner("Creating personalized goals..."):
            result = ask_ai(
                plan_prompt(st.session_state.analysis, st.session_state.corrections), records)

            if result:
                accept_plan(st.session_state, result)

    if st.session_state.plan and st.session_state.plan_version == st.session_state.analysis_version:
        st.caption(f"Based on analysis version {st.session_state.plan_version} (0 means source records only).")
        st.markdown(st.session_state.plan)
        show_evidence(st.session_state.plan, records)

        st.download_button(
            "Download Action Plan",
            st.session_state.plan,
            "action_plan.md"
        )

# ---------------- SHARE STORY ----------------

with tab5:
    st.subheader("Privacy-Filtered Year in Review")

    st.info(
        f"{len(private_ids)} private records excluded."
    )

    st.caption("Review the public records before generating.")

    st.dataframe(pd.DataFrame(redact_contacts(public_records)))

    if st.button(
        "Generate Shareable Story",
        disabled=not consent or not public_records
    ):

        with st.spinner("Creating your story..."):
            result = ask_ai(story_prompt(), redact_contacts(public_records))
            if result and contains_contacts(result):
                st.warning("Story withheld: possible contact details detected. Please retry.")
                result = None

            if result:
                st.session_state.story = result

    if st.session_state.story:
        st.markdown(st.session_state.story)
        show_evidence(st.session_state.story, redact_contacts(public_records))

        st.warning("Review for sensitive details before sharing.")
        reviewed = st.checkbox("I reviewed this story for sensitive details", key="story_review_" + hashlib.sha256(st.session_state.story.encode()).hexdigest())

        st.download_button(
            "Download Year-in-Review Story",
            st.session_state.story,
            "year_in_review.md",
            disabled=not reviewed
        )

with st.sidebar.expander("Performance and cache controls"):
    for name in ('parse_cache', 'dashboard_cache', 'evidence_cache', 'ai_cache'):
        cache = st.session_state[name]
        st.text(f"{name}: {cache.hits} hits, {cache.misses} misses")
        st.caption(f"Compute time: {cache.compute_seconds:.3f} seconds")
    if st.button("Clear caches / request fresh AI output"):
        for name in ('parse_cache', 'dashboard_cache', 'evidence_cache', 'ai_cache'):
            st.session_state[name].items.clear()
        st.rerun()

st.divider()
st.caption("YearLens AI | PromptWars | Powered by Gemini")
