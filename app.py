"""
app.py — Streamlit Web UI for NexusMind: Autonomous Intelligence Engine
An interactive, high-performance dashboard for multi-agent deep research workflows.

Upgraded Features:
  • Local Persistent Storage Array (workspace_history/) — auto-saved JSON cache layer
  • Session-persisted run history (sidebar) — revisit any past report instantly
  • Research depth selector (Quick / Standard / Deep) that tunes agent prompts
  • Quick-start topic chips
  • Live per-step timers + total run duration
  • Stat strip: word count, est. read time, sources found, run time
  • Tabbed results (Report / Critique / Sources / Raw Data)
  • Auto-extracted, deduped source links with one-click open
  • Download buttons (Markdown report, full bundle with critique)
  • Retry button wired directly into the error state
"""

import os
import re
import sys
import time
import json
import traceback
from datetime import datetime
import streamlit as st

# --- Import the orchestrator pipeline ---------------------------------------
try:
    from pipeline import run_research_pipeline  # noqa: F401
except Exception as e:
    run_research_pipeline = None
    _import_error = e

# =============================================================================
# PERSISTENT LOCAL FILE CACHE SETUP
# =============================================================================
HISTORY_DIR = "workspace_history"
if not os.path.exists(HISTORY_DIR):
    os.makedirs(HISTORY_DIR)

def save_to_local_disk(entry):
    """Saves the complete state dict directly to disk to survive session resets."""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_topic = "".join(c for c in entry["topic"] if c.isalnum() or c in (' ', '_', '-')).rstrip().replace(' ', '_')
        filename = f"{timestamp}_{safe_topic[:40]}.json"
        filepath = os.path.join(HISTORY_DIR, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(entry, f, indent=4, ensure_ascii=False)
    except Exception as io_err:
        st.toast(f"⚠️ Storage Write Interrupted: {str(io_err)}")

def load_disk_archive():
    """Scans and retrieves all JSON tracking files cached inside the history directory."""
    records = []
    if os.path.exists(HISTORY_DIR):
        for file in os.listdir(HISTORY_DIR):
            if file.endswith(".json"):
                try:
                    with open(os.path.join(HISTORY_DIR, file), "r", encoding="utf-8") as f:
                        records.append(json.load(f))
                except:
                    pass
    # Sort chronological - newest first
    records.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return records

# =============================================================================
# PAGE CONFIGURATION (Premium Wide Layout)
# =============================================================================
st.set_page_config(
    page_title="NexusMind Engine",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =============================================================================
# NEON CYBERPUNK CSS STYLING
# =============================================================================
st.markdown(
    """
    <style>
        .stApp { background-color: #0d1117; }

        .brand-title {
            font-size: 3rem;
            font-weight: 900;
            margin-bottom: 0px;
            background: linear-gradient(135deg, #00f2fe 0%, #4facfe 50%, #9b51e0 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            text-shadow: 0px 0px 20px rgba(0, 242, 254, 0.15);
        }
        .brand-subtitle {
            color: #8b949e;
            font-size: 1.15rem;
            margin-top: 5px;
            margin-bottom: 1.5rem;
            font-weight: 400;
        }

        .nexus-card {
            background: linear-gradient(145deg, rgba(22, 27, 34, 0.9), rgba(13, 17, 23, 0.95));
            border: 1px solid rgba(0, 242, 254, 0.2);
            border-radius: 16px;
            padding: 2rem;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
            backdrop-filter: blur(8px);
            margin-bottom: 1.5rem;
        }

        .score-container { display: flex; align-items: center; margin-bottom: 1rem; }
        .score-badge {
            font-size: 1.4rem;
            font-weight: 800;
            padding: 0.4rem 1.2rem;
            border-radius: 10px;
            background: linear-gradient(135deg, #00f2fe, #9b51e0);
            color: #ffffff;
            box-shadow: 0 0 15px rgba(0, 242, 254, 0.4);
            letter-spacing: 0.5px;
        }

        div.stButton > button {
            border: 1px solid rgba(0, 242, 254, 0.4) !important;
            border-radius: 12px !important;
            background: linear-gradient(135deg, #1f2937, #111827) !important;
            color: #00f2fe !important;
            font-weight: 700 !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2) !important;
        }
        div.stButton > button:hover {
            border: 1px solid #00f2fe !important;
            box-shadow: 0 0 15px rgba(0, 242, 254, 0.5) !important;
            color: #ffffff !important;
            transform: translateY(-1px);
        }

        div.stDownloadButton > button {
            border: 1px solid rgba(155, 81, 224, 0.5) !important;
            border-radius: 12px !important;
            background: linear-gradient(135deg, #1f2937, #111827) !important;
            color: #c792ea !important;
            font-weight: 700 !important;
        }

        .chip-row { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.6rem; }

        .stat-box {
            background: rgba(255,255,255,0.03);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 12px;
            padding: 0.8rem 1rem;
            text-align: center;
        }
        .stat-box .stat-val { font-size: 1.4rem; font-weight: 800; color: #00f2fe; }
        .stat-box .stat-label { font-size: 0.78rem; color: #8b949e; text-transform: uppercase; letter-spacing: 0.05em; }

        .source-link {
            display: block;
            font-size: 0.85rem;
            padding: 0.45rem 0.7rem;
            margin-bottom: 0.4rem;
            border-radius: 8px;
            background: rgba(0, 242, 254, 0.06);
            border: 1px solid rgba(0, 242, 254, 0.15);
            color: #4facfe !important;
            text-decoration: none;
            word-break: break-all;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# =============================================================================
# HARD DISK ARCHIVE SYNC LAYER
# =============================================================================
disk_history = load_disk_archive()

if "active_result" not in st.session_state:
    st.session_state.active_result = disk_history[0] if disk_history else None
if "topic_input" not in st.session_state:
    st.session_state.topic_input = ""

DEPTH_PROMPTS = {
    "⚡ Quick Scan": "Find a quick overview with 2-3 reliable sources about: {topic}",
    "📊 Standard": "Find recent, reliable and detailed information about: {topic}",
    "🔬 Deep Dive": "Conduct an exhaustive, multi-angle investigation with as many "
                    "high-quality, recent, and authoritative sources as possible about: {topic}",
}

QUICK_TOPICS = [
    "Solid-state battery milestones for commercial aviation",
    "Agentic AI in enterprise workflows 2026",
    "India's semiconductor manufacturing push",
    "Quantum-resistant cryptography adoption",
]


def extract_sources(*texts):
    """Pull and dedupe URLs from any number of raw text blobs, preserving order."""
    url_pattern = re.compile(r"https?://[^\s\)\]\"'>]+")
    seen, ordered = set(), []
    for text in texts:
        for url in url_pattern.findall(str(text)):
            cleaned = url.rstrip(".,;:")
            if cleaned not in seen:
                seen.add(cleaned)
                ordered.append(cleaned)
    return ordered


def word_count_and_read_time(text):
    words = len(str(text).split())
    minutes = max(1, round(words / 200))
    return words, minutes


# =============================================================================
# SIDEBAR CONTROLS & LOCAL DATABASE VISUALIZER
# =============================================================================
with st.sidebar:
    st.markdown("### 🧬 NexusMind Core")
    st.caption("Version 2.6 • File-System Vault Active")
    st.markdown("---")

    venv_active = sys.prefix != sys.base_prefix
    st.markdown("**Compute Environment Status**")
    if venv_active:
        st.success("🔒 Isolated Virtual Env: Active")
    else:
        st.error("🔓 Global Env (Isolated .venv Recommended)")

    env_loaded = os.path.exists(".env")
    st.markdown("**Credential Layer**")
    if env_loaded:
        st.success("🔑 Token Registry (.env): Secure")
    else:
        st.warning("⚠️ Credentials (.env): Missing")

    st.markdown("---")
    st.markdown("### 🎚️ Research Depth")
    depth = st.select_slider(
        "Investigation intensity",
        options=list(DEPTH_PROMPTS.keys()),
        value="📊 Standard",
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("### 🗺️ Graph Node Architecture")
    st.markdown(
        """
        <div style='font-size:0.9rem; color:#c9d1d9; line-height:1.6;'>
        ⚡ <b>1. Search Node</b> — Deep web scanning<br>
        📖 <b>2. Reader Node</b> — Raw DOM parsing & scraping<br>
        ✍️ <b>3. Synthesis Node</b> — Multidimensional report construction<br>
        🧐 <b>4. Evaluation Node</b> — Strict analytical critique<br>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    
    # Persistent Hard-Disk Cache Log Stream
    st.markdown(f"### 🕓 Local Storage Vault ({len(disk_history)})")
    if not disk_history:
        st.caption("_No reports cached on disk history directory._")
    else:
        for idx, entry in enumerate(disk_history):
            label = f"📝 {entry['topic'][:26]}{'…' if len(entry['topic']) > 26 else ''}"
            
            # Button maps to trigger session re-renders
            if st.button(label, key=f"disk_hist_{idx}", use_container_width=True):
                st.session_state.active_result = entry
                st.rerun()
            st.caption(f"{entry['timestamp']} • {entry['duration']:.1f}s")

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🗑️ Wipe Local Storage Directory", use_container_width=True, type="secondary"):
            for file in os.listdir(HISTORY_DIR):
                if file.endswith(".json"):
                    os.remove(os.path.join(HISTORY_DIR, file))
            st.session_state.active_result = None
            st.rerun()

    if run_research_pipeline is None:
        st.markdown("---")
        st.error(f"⚠️ Structural Pipeline Unloaded:\n{_import_error}")

# =============================================================================
# APPLICATION HEADER
# =============================================================================
st.markdown('<h1 class="brand-title">🧬 NexusMind Engine</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="brand-subtitle">High-throughput multi-agent orchestration architecture for '
    'autonomous deep-web research and structured intelligence mapping.</p>',
    unsafe_allow_html=True,
)

# =============================================================================
# QUICK-START TOPIC CHIPS
# =============================================================================
chip_cols = st.columns(len(QUICK_TOPICS))
for col, qtopic in zip(chip_cols, QUICK_TOPICS):
    with col:
        if st.button(qtopic, key=f"chip_{qtopic}", use_container_width=True):
            st.session_state.topic_input = qtopic
            st.rerun()

# =============================================================================
# INTERACTIVE CONTROL LAYER
# =============================================================================
col_input, col_button = st.columns([4, 1], vertical_alignment="bottom")

with col_input:
    topic = st.text_input(
        "Research Target",
        placeholder="Enter search core matrix...",
        label_visibility="collapsed",
        key="topic_input",
    )

with col_button:
    run_clicked = st.button("🛰️ Initialize Engine Run", use_container_width=True)

st.markdown("<br>", unsafe_allow_html=True)

# =============================================================================
# CRITIC PARSING UTILITY
# =============================================================================
def parse_critic_feedback(feedback_text):
    lines = str(feedback_text).split("\n")
    score_val, strengths, improvements, verdict = "N/A", [], [], ""
    current_section = None

    for line in lines:
        line_strip = line.strip()
        if not line_strip: continue
        if "Score:" in line: score_val = line.split("Score:")[-1].strip()
        elif "Strengths:" in line: current_section = "strengths"
        elif "Areas to Improve:" in line or "Weaknesses:" in line: current_section = "improvements"
        elif "Verdict:" in line or "One line verdict:" in line:
            current_section = "verdict"
            verdict = line.split(":")[-1].strip()
        elif line_strip.startswith("-") or line_strip.startswith("*"):
            clean_item = line_strip.lstrip("-* ").strip()
            if current_section == "strengths": strengths.append(clean_item)
            elif current_section == "improvements": improvements.append(clean_item)
        else:
            if current_section == "verdict": verdict += " " + line_strip

    return score_val, strengths, improvements, verdict


def render_critic_card(feedback_text):
    score_val, strengths, improvements, verdict = parse_critic_feedback(feedback_text)

    st.markdown(f'<div class="score-container"><span class="score-badge">🏆 Quality Rating: {score_val}</span></div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### ✅ Verified Strengths")
        for s in strengths if strengths else ["_No explicit strengths structured._"]: st.markdown(f"🔹 {s}")
    with c2:
        st.markdown("#### 🛠️ Optimization Vectors")
        for i in improvements if improvements else ["_No clear adjustments discovered._"]: st.markdown(f"🔸 {i}")
    if verdict:
        st.markdown("---")
        st.markdown(f"**🔬 Analytical Verdict:** {verdict}")


def render_result(entry):
    words, read_min = word_count_and_read_time(entry["report"])

    s1, s2, s3, s4 = st.columns(4)
    for col, val, label in [(s1, f"{words:,}", "WORDS"), (s2, f"~{read_min} min", "READ TIME"), (s3, f"{len(entry['sources'])}", "SOURCES FOUND"), (s4, f"{entry['duration']:.1f}s", "RUN DURATION")]:
        with col:
            st.markdown(f'<div class="stat-box"><div class="stat-val">{val}</div><div class="stat-label">{label}</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    tab_report, tab_critique, tab_sources, tab_raw = st.tabs(["📄 Report", "🧐 Critique", "🔗 Sources", "🛠️ Raw Data"])

    with tab_report:
        st.markdown('<div class="nexus-card">', unsafe_allow_html=True)
        st.markdown(entry["report"])
        st.markdown("</div>", unsafe_allow_html=True)

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                "⬇️ Download Report (.md)",
                data=entry["report"],
                file_name=f"nexusmind_report_{entry['topic'][:30].replace(' ', '_')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with dl2:
            bundle = (
                f"# NexusMind Research Bundle\n\n**Topic:** {entry['topic']}\n**Generated:** {entry['timestamp']}\n\n"
                f"---\n\n## Report\n\n{entry['report']}\n\n---\n\n## Critic Feedback\n\n{entry['feedback']}\n\n"
                f"---\n\n## Sources\n\n" + "\n".join(f"- {u}" for u in entry["sources"])
            )
            st.download_button(
                "⬇️ Download Full Bundle (.md)",
                data=bundle,
                file_name=f"nexusmind_bundle_{entry['topic'][:30].replace(' ', '_')}.md",
                mime="text/markdown",
                use_container_width=True,
            )

    with tab_critique:
        st.markdown('<div class="nexus-card" style="border-color: rgba(155, 81, 224, 0.45);">', unsafe_allow_html=True)
        render_critic_card(entry["feedback"])
        st.markdown("</div>", unsafe_allow_html=True)

    with tab_sources:
        if entry["sources"]:
            st.caption(f"{len(entry['sources'])} unique source link(s) auto-extracted from agent output.")
            for url in entry["sources"]:
                st.markdown(f'<a class="source-link" href="{url}" target="_blank">🔗 {url}</a>', unsafe_allow_html=True)
        else:
            st.info("No explicit URLs were detected in the agent output.")

    with tab_raw:
        st.text_area("🔍 Raw Search Signals", value=str(entry["search_results"]), height=220, disabled=True)
        st.text_area("📖 Raw Scraped Text Matrix", value=str(entry["scraped_content"]), height=220, disabled=True)

# =============================================================================
# GRAPH NODE PIPELINE EXECUTION
# =============================================================================
if run_clicked:
    if run_research_pipeline is None:
        st.error("System Core Error: pipeline.py could not be compiled.")
    elif not topic.strip():
        st.warning("⚡ Operational Input Matrix Blank. Please specify an investigation topic.")
    else:
        state = {}
        run_start = time.time()
        try:
            with st.status("🔮 Synchronizing Quantum Agent Framework...", expanded=True) as status:
                from agents import build_search_agent, build_reader_agent, writer_chain, critic_chain

                # --- NODE 1: SEARCH ---
                status.update(label="🕵️‍♂️ Node [1/4]: Deploying Search Agents across Web Fabrics...")
                st.toast("🛰️ Search Node active... Querying public endpoints.")
                t0 = time.time()
                search_agent = build_search_agent()
                search_prompt = DEPTH_PROMPTS[depth].format(topic=topic)
                search_result = search_agent.invoke({"messages": [("user", search_prompt)]})
                state["search_results"] = search_result["messages"][-1].content
                st.markdown(f"🌐 **Search Node Complete** in `{time.time() - t0:.1f}s` — extracted links.")
                time.sleep(3)

                # --- NODE 2: READER ---
                status.update(label="📖 Node [2/4]: Initializing Reader Scraping Core (DOM Extraction)...")
                st.toast("⚡ Scraping target websites for deeper plain text context.")
                t0 = time.time()
                reader_agent = build_reader_agent()
                reader_result = reader_agent.invoke({"messages": [("user", f"Review these search results about '{topic}'. Find the actual URLs inside it, use your scrape_url tool on them, and return the raw text.\n\nSearch Context:\n{str(state['search_results'])[:2000]}")]})
                state["scraped_content"] = reader_result["messages"][-1].content if isinstance(reader_result, dict) else str(reader_result)
                st.markdown(f"📄 **Reader Node Complete** in `{time.time() - t0:.1f}s` — parsed DOM to text.")
                time.sleep(3)

                # --- NODE 3: SYNTHESIS ---
                status.update(label="✍️ Node [3/4]: Executing Technical Synthesis Chains...")
                st.toast("📝 Compiling knowledge charts into unified Markdown script.")
                t0 = time.time()
                research_combined = f"--- DISCOVERED LINKS ---\n{state['search_results']}\n\n--- BACKGROUND CONTEXT ---\n{state['scraped_content']}"
                state["report"] = writer_chain.invoke({"topic": topic, "research": research_combined})
                st.markdown(f"📊 **Synthesis Node Complete** in `{time.time() - t0:.1f}s` — layout compiled.")
                time.sleep(2)

                # --- NODE 4: CRITIQUE ---
                status.update(label="🧐 Node [4/4]: Initializing Peer Evaluation Layer...")
                st.toast("🔎 Running verification protocols.")
                t0 = time.time()
                state["feedback"] = critic_chain.invoke({"report": state["report"]})
                st.markdown(f"🛡️ **Evaluation Node Complete** in `{time.time() - t0:.1f}s` — feedback locked.")
                status.update(label="🚀 NexusMind Matrix Run Complete!", state="complete", expanded=False)

            duration = time.time() - run_start
            sources = extract_sources(state["search_results"], state["scraped_content"])

            result_entry = {
                "topic": topic,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "depth": depth,
                "report": state["report"],
                "feedback": state["feedback"],
                "search_results": state["search_results"],
                "scraped_content": state["scraped_content"],
                "sources": sources,
                "duration": duration,
            }
            
            # FILE WRITER TRIGGER (Saves data instantly to workspace_history/ dir)
            save_to_local_disk(result_entry)
            
            st.session_state.active_result = result_entry
            st.balloons()
            st.rerun()

        except Exception as e:
            err_text = str(e)
            st.markdown("<br>", unsafe_allow_html=True)
            if "429" in err_text or "RESOURCE_EXHAUSTED" in err_text or "rate limit" in err_text.lower():
                st.error("🚦 **Network Threshold Breached:** The Gemini API free-tier quota has been temporarily exhausted. Wait roughly 60 seconds, then retry.")
            else:
                st.error(f"❌ Structural Fault Intercepted:\n\n`{err_text}`")

            if st.button("🔁 Retry Engine Run"):
                st.rerun()
            with st.expander("Show Traceback Stack"):
                st.code(traceback.format_exc())

# =============================================================================
# RESULT RENDERING LAYER
# =============================================================================
if st.session_state.active_result:
    st.markdown("---")
    entry = st.session_state.active_result
    st.markdown(f"### 🧠 Intelligence Dossier — *{entry['topic']}*")
    st.caption(f"Generated {entry['timestamp']} • Depth: {entry.get('depth', 'N/A')}")
    render_result(entry)
else:
    st.markdown(
        """
        <div style='text-align: center; padding: 4rem 2rem; background: rgba(22, 27, 34, 0.4); border: 1px dashed rgba(0, 242, 254, 0.15); border-radius: 20px; margin-top: 2rem;'>
            <span style='font-size: 3.5rem;'>🛰️</span>
            <h3 style='color: #ffffff; font-weight: 700; margin-top: 1rem;'>System Idle • Core Array Standing By</h3>
            <p style='color: #8b949e;'>NexusMind is awaiting target allocation. Pick a quick-start chip or write down a new query matrix to start.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )