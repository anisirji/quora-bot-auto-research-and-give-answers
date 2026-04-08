import os
import subprocess
import streamlit as st
from db import init_db, get_session, Entry
from poster import _check_cooldown, _get_last_post_time

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

init_db()

st.set_page_config(page_title="Quora Bot - Viraluxx", layout="wide")
st.title("Quora Question Extractor & Reply Dashboard")

session = get_session()
entries = session.query(Entry).order_by(Entry.id.desc()).all()

# ── Stats row ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
total = len(entries)
pending = sum(1 for e in entries if e.status == "pending")
answered = sum(1 for e in entries if e.status == "answered")
posted = sum(1 for e in entries if e.status == "posted")

col1.metric("Total Questions", total)
col2.metric("Pending", pending)
col3.metric("Answered", answered)
col4.metric("Posted", posted)

# ── Cooldown status ──────────────────────────────────────────────────────────
last = _get_last_post_time()
if last:
    ok, mins_left = _check_cooldown()
    if ok:
        st.success("Cooldown clear — ready to post.")
    else:
        st.warning(f"Next post available in {mins_left:.0f} minutes.")

st.divider()

# ── Action Buttons ───────────────────────────────────────────────────────────
st.subheader("Actions")
btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)


def run_command(cmd, timeout=120):
    """Run a main.py command and return the result."""
    try:
        result = subprocess.run(
            ["python3", "main.py"] + cmd,
            capture_output=True, text=True, timeout=timeout,
            cwd=PROJECT_DIR,
        )
        return result
    except subprocess.TimeoutExpired:
        return None


with btn_col1:
    if st.button("Extract Questions", use_container_width=True):
        with st.spinner("Extracting questions from Quora..."):
            result = run_command(["extract"], timeout=120)
        if result and result.returncode == 0:
            st.success("Extraction complete!")
            st.code(result.stdout, language=None)
        else:
            st.error("Extraction failed.")
            if result:
                st.code(result.stderr or result.stdout, language=None)

with btn_col2:
    if st.button("Generate Answers", use_container_width=True):
        with st.spinner("Generating AI answers for pending questions..."):
            result = run_command(["generate"], timeout=600)
        if result and result.returncode == 0:
            st.success("Answer generation complete!")
            st.code(result.stdout, language=None)
        else:
            st.error("Generation failed.")
            if result:
                st.code(result.stderr or result.stdout, language=None)

with btn_col3:
    if st.button("Post One Answer", use_container_width=True):
        with st.spinner("Posting answer to Quora..."):
            result = run_command(["post"], timeout=180)
        if result and result.returncode == 0:
            st.success("Post complete!")
            st.code(result.stdout, language=None)
        else:
            st.error("Posting failed.")
            if result:
                st.code(result.stderr or result.stdout, language=None)

with btn_col4:
    if st.button("Full Pipeline", use_container_width=True):
        with st.spinner("Running full pipeline (extract + generate + post)..."):
            result = run_command(["run"], timeout=900)
        if result and result.returncode == 0:
            st.success("Pipeline complete!")
            st.code(result.stdout, language=None)
        else:
            st.error("Pipeline failed.")
            if result:
                st.code(result.stderr or result.stdout, language=None)

st.divider()

# ── Filter ───────────────────────────────────────────────────────────────────
status_filter = st.selectbox("Filter by status", ["All", "pending", "answered", "posted", "failed"])

if status_filter != "All":
    entries = [e for e in entries if e.status == status_filter]

# ── Table ────────────────────────────────────────────────────────────────────
if not entries:
    st.info("No entries found. Click **Extract Questions** above to get started.")
else:
    for e in entries:
        status_emoji = {"pending": "🟡", "answered": "🔵", "posted": "🟢", "failed": "🔴"}.get(e.status, "⚪")

        with st.expander(f"{status_emoji} **{e.question_title[:80]}** — {e.status.upper()}", expanded=False):
            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown(f"**Question:** [{e.question_url[:60]}...]({e.question_url})")
            with col_b:
                if e.answer_url:
                    st.markdown(f"**Answer:** [{e.answer_url[:60]}...]({e.answer_url})")
                else:
                    st.markdown("**Answer:** _not posted yet_")

            if e.account_used:
                st.caption(f"Posted by: {e.account_used} | {e.posted_at}")

            if e.answer_text:
                st.markdown("---")
                st.markdown(e.answer_text)

session.close()
