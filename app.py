"""
Neon Research Lab - Streamlit front-end for the multi-agent research pipeline.

Run with:  streamlit run app.py
Needs:     GROQ_API_KEY and TAVILY_API_KEY in your environment or a .env file
"""
import io
import os
import re
import time
from datetime import datetime
from xml.sax.saxutils import escape

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Neon Research Lab",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# THEME
# ----------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@300;400;500;600&display=swap');

:root{
  --bg:#05050a; --panel:#0c0c16; --panel2:#11111f; --line:#1f2037;
  --cyan:#00f0ff; --pink:#ff2bd6; --green:#39ff14; --text:#e8f1ff; --muted:#7f8aa8;
}
html, body, [class*="css"], .stApp { font-family:'Inter',sans-serif; color:var(--text); }
.stApp{
  background:
    radial-gradient(900px 500px at 12% -5%, rgba(0,240,255,.10), transparent 60%),
    radial-gradient(800px 500px at 95% 5%, rgba(255,43,214,.09), transparent 60%),
    var(--bg);
}
#MainMenu, footer {visibility:hidden;}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:2.2rem; max-width:1150px;}

/* hero */
.hero{text-align:center; margin:.5rem 0 1.6rem;}
.hero h1{
  font-family:'Orbitron',sans-serif; font-weight:800; font-size:3rem; letter-spacing:.06em; margin:0;
  background:linear-gradient(90deg,var(--cyan),var(--pink));
  -webkit-background-clip:text; background-clip:text; color:transparent;
  filter:drop-shadow(0 0 18px rgba(0,240,255,.45));
}
.hero p{color:var(--muted); margin:.5rem 0 0; font-size:1.02rem; letter-spacing:.04em;}

/* input */
[data-testid="stTextInput"] input{
  background:var(--panel); color:var(--text); border:1px solid var(--line); border-radius:14px;
  padding:.95rem 1.1rem; font-size:1.05rem; transition:all .25s ease;
}
[data-testid="stTextInput"] input:focus{
  border-color:var(--cyan); box-shadow:0 0 0 1px var(--cyan), 0 0 24px rgba(0,240,255,.35);
}
[data-testid="stTextInput"] label{display:none;}

/* buttons */
.stButton > button, [data-testid="stFormSubmitButton"] button, .stDownloadButton > button{
  background:linear-gradient(135deg, rgba(0,240,255,.12), rgba(255,43,214,.12));
  color:var(--text); border:1px solid var(--cyan); border-radius:12px; font-weight:600;
  padding:.7rem 1.4rem; transition:all .25s ease; box-shadow:0 0 14px rgba(0,240,255,.18);
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] button:hover, .stDownloadButton > button:hover{
  border-color:var(--pink); color:#fff; transform:translateY(-1px);
  box-shadow:0 0 26px rgba(255,43,214,.45), 0 0 10px rgba(0,240,255,.4);
}
[data-testid="stFormSubmitButton"] button{width:100%;}
.stDownloadButton > button{
  background:linear-gradient(135deg,var(--cyan),var(--pink)); color:#05050a; border:none; font-weight:700;
  box-shadow:0 0 22px rgba(0,240,255,.4); width:100%;
}
.stDownloadButton > button:hover{color:#05050a; box-shadow:0 0 30px rgba(255,43,214,.6);}
[data-testid="stForm"]{border:none; padding:0; background:transparent;}

/* chips (example topics) */
.chips .stButton > button{
  background:var(--panel); border:1px solid var(--line); color:var(--muted); box-shadow:none;
  font-size:.82rem; padding:.35rem .8rem; border-radius:999px; font-weight:500;
}
.chips .stButton > button:hover{color:var(--cyan); border-color:var(--cyan); box-shadow:0 0 14px rgba(0,240,255,.35);}

/* pipeline tracker */
.tracker{display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:1.2rem 0 .4rem;}
.step{
  background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:16px 18px;
  transition:all .35s ease; position:relative; overflow:hidden;
}
.step .num{font-family:'Orbitron',sans-serif; font-size:.78rem; color:var(--muted); letter-spacing:.15em;}
.step .name{font-weight:600; font-size:1.08rem; margin-top:4px;}
.step .desc{font-size:.8rem; color:var(--muted); margin-top:2px;}
.step.active{border-color:var(--cyan); box-shadow:0 0 26px rgba(0,240,255,.35), inset 0 0 22px rgba(0,240,255,.08);
  animation:pulse 1.4s ease-in-out infinite;}
.step.active .num{color:var(--cyan);}
.step.active::after{
  content:""; position:absolute; left:0; bottom:0; height:3px; width:40%;
  background:linear-gradient(90deg,transparent,var(--cyan),transparent); animation:sweep 1.2s linear infinite;
}
.step.done{border-color:rgba(57,255,20,.55); box-shadow:0 0 16px rgba(57,255,20,.18);}
.step.done .num{color:var(--green);}
.step.done .name::after{content:"  ✓"; color:var(--green);}
@keyframes pulse{50%{box-shadow:0 0 38px rgba(0,240,255,.55), inset 0 0 26px rgba(0,240,255,.12);}}
@keyframes sweep{from{left:-40%;} to{left:100%;}}
.feed{color:var(--muted); font-size:.88rem; text-align:center; min-height:1.4rem; letter-spacing:.03em;}

/* stat tiles */
.stats{display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:1.2rem 0;}
.tile{background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:14px 18px;}
.tile b{display:block; font-family:'Orbitron',sans-serif; font-size:1.5rem; color:var(--cyan);
  text-shadow:0 0 14px rgba(0,240,255,.5);}
.tile span{color:var(--muted); font-size:.8rem; letter-spacing:.08em; text-transform:uppercase;}

/* tabs */
.stTabs [data-baseweb="tab-list"]{gap:6px; border-bottom:1px solid var(--line);}
.stTabs button[data-baseweb="tab"]{
  background:transparent; color:var(--muted); border-radius:10px 10px 0 0; padding:.6rem 1.2rem; font-weight:500;
}
.stTabs button[aria-selected="true"]{color:var(--cyan); text-shadow:0 0 12px rgba(0,240,255,.6);}
.stTabs [data-baseweb="tab-highlight"]{background:linear-gradient(90deg,var(--cyan),var(--pink)); height:3px;}

/* bordered containers = report cards */
[data-testid="stVerticalBlockBorderWrapper"]{
  background:var(--panel); border:1px solid var(--line) !important; border-radius:18px;
}
.stMarkdown h1,.stMarkdown h2,.stMarkdown h3{font-family:'Inter',sans-serif; font-weight:600;}
.stMarkdown h2{color:var(--cyan); text-shadow:0 0 14px rgba(0,240,255,.35); margin-top:1.4rem;}
.stMarkdown h3{color:var(--pink);}
.stMarkdown a{color:var(--cyan); text-decoration:none; border-bottom:1px dashed rgba(0,240,255,.5);}
.stMarkdown a:hover{color:var(--pink); border-color:var(--pink);}
.stMarkdown code{background:#16162a; color:var(--green); border-radius:6px;}
.stMarkdown p, .stMarkdown li{line-height:1.7;}

/* source cards */
.src{display:block; background:var(--panel2); border:1px solid var(--line); border-radius:12px;
  padding:12px 16px; margin-bottom:10px; transition:all .25s ease; text-decoration:none !important; border-bottom:1px solid var(--line) !important;}
.src:hover{border-color:var(--cyan); box-shadow:0 0 18px rgba(0,240,255,.3); transform:translateX(4px);}
.src .host{color:var(--pink); font-size:.75rem; letter-spacing:.1em; text-transform:uppercase;}
.src .url{color:var(--cyan); font-size:.88rem; word-break:break-all;}

/* score ring */
.ringwrap{display:flex; align-items:center; gap:22px; margin-bottom:1rem;}
.ring{width:112px; height:112px; border-radius:50%; display:grid; place-items:center; flex:none;
  background:conic-gradient(var(--green) calc(var(--p)*1%), #1a1a2a 0); box-shadow:0 0 28px rgba(57,255,20,.3);}
.ring span{width:88px; height:88px; border-radius:50%; background:var(--bg); display:grid; place-items:center;
  font-family:'Orbitron',sans-serif; font-size:1.6rem; color:var(--green);}
.ring small{font-size:.7rem; color:var(--muted);}

/* misc widgets */
[data-testid="stCheckbox"] label{color:var(--muted);}
[data-testid="stExpander"]{background:var(--panel); border:1px solid var(--line); border-radius:12px;}
hr{border-color:var(--line);}
@media(max-width:800px){.tracker,.stats{grid-template-columns:repeat(2,1fr);} .hero h1{font-size:2rem;}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
STEPS = [
    ("01", "Search", "Finding fresh sources"),
    ("02", "Read", "Scraping top pages"),
    ("03", "Write", "Drafting the report"),
    ("04", "Critic", "Reviewing quality"),
]
EXAMPLES = [
    "Solid-state batteries in 2026",
    "Impact of AI on drug discovery",
    "Future of nuclear fusion energy",
    "India's semiconductor mission",
]


def to_text(content) -> str:
    """Agent messages can be a str or a list of content blocks - normalise to str."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                parts.append(block.get("text", ""))
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def render_tracker(ph, states, feed=""):
    cards = ""
    for (num, name, desc), state in zip(STEPS, states):
        cards += (
            f'<div class="step {state}"><div class="num">STEP {num}</div>'
            f'<div class="name">{name}</div><div class="desc">{desc}</div></div>'
        )
    ph.markdown(
        f'<div class="tracker">{cards}</div><div class="feed">{feed}</div>',
        unsafe_allow_html=True,
    )


def extract_sources(*texts):
    seen, out = set(), []
    for t in texts:
        for u in re.findall(r"https?://[^\s<>\")\]]+", t or ""):
            u = u.rstrip(".,;:)")
            if u not in seen:
                seen.add(u)
                out.append(u)
    return out


def parse_score(feedback: str):
    m = re.search(r"Score:\s*\**\s*(\d+(?:\.\d+)?)\s*/\s*10", feedback or "")
    return float(m.group(1)) if m else None


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:50] or "research"


# ----------------------------------------------------------------------------
# PIPELINE (same 4 steps as pipeline.py, but reports progress to the UI)
# ----------------------------------------------------------------------------
def run_pipeline(topic: str, tracker_ph):
    from agents import build_reader_agent, build_search_agent, critic_chain, writer_chain

    state = {"topic": topic}
    t0 = time.time()

    render_tracker(tracker_ph, ["active", "idle", "idle", "idle"], "Search agent is querying the web...")
    search_agent = build_search_agent()
    res = search_agent.invoke(
        {"messages": [("user", f"Find recent,reliable and detailed information about: {topic}")]}
    )
    state["search_results"] = to_text(res["messages"][-1].content)

    render_tracker(tracker_ph, ["done", "active", "idle", "idle"], "Reader agent is scraping the best sources...")
    reader_agent = build_reader_agent()
    res = reader_agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"Based on the following search results about '{topic}', "
                    f"pick the most relevant url and scrape it for deeper content.\n\n"
                    f"Search Results:\n{state['search_results'][:3000]}",
                )
            ]
        }
    )
    state["scraped_content"] = to_text(res["messages"][-1].content)

    render_tracker(tracker_ph, ["done", "done", "active", "idle"], "Writer is combining everything into a report...")
    combined = (
        f"SEARCH RESULTS: \n {state['search_results']} \n\n"
        f"DETAILED SCRAPED CONTENT : \n {state['scraped_content']} \n\n"
    )
    state["report"] = writer_chain.invoke({"topic": topic, "research": combined})

    render_tracker(tracker_ph, ["done", "done", "done", "active"], "Critic is reviewing the report...")
    state["feedback"] = critic_chain.invoke({"report": state["report"]})

    render_tracker(tracker_ph, ["done"] * 4, "Research complete.")
    state["elapsed"] = time.time() - t0
    state["sources"] = extract_sources(state["search_results"], state["report"])
    state["created"] = datetime.now().strftime("%d %b %Y, %H:%M")
    return state


# ----------------------------------------------------------------------------
# PDF EXPORT (reportlab, pure python - no system dependencies)
# ----------------------------------------------------------------------------
_REPL = {
    "→": "->", "←": "<-", "≥": ">=", "≤": "<=", "×": "x", "•": "-", "“": '"', "”": '"',
    "‘": "'", "’": "'", "–": "-", "—": "-", "…": "...", "\u00a0": " ", "≈": "~", "−": "-",
}


def _clean(t: str) -> str:
    for k, v in _REPL.items():
        t = t.replace(k, v)
    # built-in PDF fonts only cover Latin-1/cp1252; drop emoji and other glyphs
    return t.encode("cp1252", "ignore").decode("cp1252")


def _inline(s: str, link_color: str) -> str:
    s = escape(_clean(s))
    s = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        lambda m: f'<link href="{m.group(2)}" color="{link_color}">{m.group(1)}</link>',
        s,
    )

    def bare(m):
        url = m.group(1)
        trail = ""
        while url and url[-1] in ".,;:":
            trail = url[-1] + trail
            url = url[:-1]
        return f'<link href="{url}" color="{link_color}">{url}</link>{trail}'

    s = re.sub(r'(?<!["\'>=])(https?://[^\s<)\]]+)', bare, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", s)
    s = re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', s)
    return s


def build_pdf(topic, report, feedback, sources, dark=True, include_critic=True) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

    if dark:
        bg, fg, h1c, h2c, h3c, link, muted = "#05050a", "#e8f1ff", "#00f0ff", "#00f0ff", "#ff2bd6", "#00f0ff", "#7f8aa8"
    else:
        bg, fg, h1c, h2c, h3c, link, muted = "#ffffff", "#1a1a1a", "#006b75", "#006b75", "#a3157f", "#0a58ca", "#666666"

    def S(name, **kw):
        base = dict(fontName="Helvetica", fontSize=10.5, leading=15.5, textColor=colors.HexColor(fg), alignment=TA_LEFT)
        base.update(kw)
        return ParagraphStyle(name, **base)

    title = S("t", fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=colors.HexColor(h1c), spaceAfter=4)
    meta = S("m", fontSize=9, textColor=colors.HexColor(muted), spaceAfter=8)
    h1 = S("h1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=colors.HexColor(h1c), spaceBefore=14, spaceAfter=6)
    h2 = S("h2", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=colors.HexColor(h2c), spaceBefore=12, spaceAfter=5)
    h3 = S("h3", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=colors.HexColor(h3c), spaceBefore=8, spaceAfter=3)
    body = S("b", spaceAfter=5)
    bullet = S("bl", leftIndent=16, bulletIndent=4, spaceAfter=3)
    src_style = S("s", fontSize=9.5, leading=13, leftIndent=14, bulletIndent=2, spaceAfter=3)

    def para(text, style, link_color=link, **kw):
        try:
            return Paragraph(_inline(text, link_color), style, **kw)
        except Exception:
            plain = escape(re.sub(r"[*`]|\[([^\]]+)\]\([^)]+\)", r"\1", _clean(text)))
            return Paragraph(plain, style, **kw)

    def md_to_flowables(md: str):
        out = []
        for raw in md.splitlines():
            line = raw.rstrip()
            st_ = line.strip()
            if not st_:
                out.append(Spacer(1, 3))
                continue
            if re.fullmatch(r"[-*_]{3,}", st_):
                out.append(HRFlowable(width="100%", color=colors.HexColor(muted), thickness=0.5, spaceBefore=4, spaceAfter=4))
                continue
            if re.fullmatch(r"\|?[\s:|-]+\|?", st_) and "-" in st_:
                continue  # markdown table separator row
            m = re.match(r"^(#{1,6})\s+(.*)", st_)
            if m:
                lvl = len(m.group(1))
                out.append(para(m.group(2), h1 if lvl == 1 else h2 if lvl == 2 else h3))
                continue
            m = re.match(r"^[-*+•]\s+(.*)", st_)
            if m:
                indent = (len(line) - len(line.lstrip())) // 2
                style = ParagraphStyle("bi", parent=bullet, leftIndent=16 + 12 * indent, bulletIndent=4 + 12 * indent)
                out.append(para(m.group(1), style, bulletText="•"))
                continue
            m = re.match(r"^(\d+)[.)]\s+(.*)", st_)
            if m:
                out.append(para(m.group(2), bullet, bulletText=f"{m.group(1)}."))
                continue
            if st_.startswith("|"):
                cells = [c.strip() for c in st_.strip("|").split("|")]
                out.append(para("  |  ".join(cells), body))
                continue
            out.append(para(st_, body))
        return out

    def page_bg(canvas, doc):
        canvas.saveState()
        w, h = A4
        if dark:
            canvas.setFillColor(colors.HexColor(bg))
            canvas.rect(0, 0, w, h, stroke=0, fill=1)
            canvas.setFillColor(colors.HexColor("#00f0ff"))
            canvas.rect(0, h - 3 * mm, w * 0.6, 3 * mm, stroke=0, fill=1)
            canvas.setFillColor(colors.HexColor("#ff2bd6"))
            canvas.rect(w * 0.6, h - 3 * mm, w * 0.4, 3 * mm, stroke=0, fill=1)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(muted))
        canvas.drawString(18 * mm, 10 * mm, "Neon Research Lab")
        canvas.drawRightString(w - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
        title=f"Research: {topic}", author="Neon Research Lab",
    )
    story = [
        para(topic, title),
        para(f"Research report  |  Generated {datetime.now().strftime('%d %b %Y, %H:%M')}", meta),
        HRFlowable(width="100%", color=colors.HexColor(h1c), thickness=1.2, spaceAfter=8),
    ]
    story += md_to_flowables(report)

    if sources:
        story.append(para("All Sources", h1))
        for u in sources:
            story.append(para(u, src_style, bulletText="•"))

    if include_critic and feedback:
        story.append(para("Critic Review", h1))
        story += md_to_flowables(feedback)

    doc.build(story, onFirstPage=page_bg, onLaterPages=page_bg)
    return buf.getvalue()


# ----------------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------------
st.markdown(
    '<div class="hero"><h1>NEON RESEARCH LAB</h1>'
    "<p>Four AI agents · search → read → write → critique</p></div>",
    unsafe_allow_html=True,
)

missing = [k for k in ("GROQ_API_KEY", "TAVILY_API_KEY") if not os.getenv(k)]
if missing:
    st.error(f"Missing API key(s): {', '.join(missing)}. Add them to a `.env` file next to app.py and restart.")
    st.stop()

if "topic" not in st.session_state:
    st.session_state.topic = ""
if "result" not in st.session_state:
    st.session_state.result = None


def set_topic(t):
    st.session_state.topic = t


with st.form("research_form", clear_on_submit=False):
    c1, c2 = st.columns([5, 1.2], vertical_alignment="center")
    with c1:
        topic = st.text_input(
            "Topic", key="topic", placeholder="Enter a research topic, e.g. “Future of quantum computing”",
            label_visibility="collapsed",
        )
    with c2:
        run = st.form_submit_button("⚡ Research")

st.markdown('<div class="chips">', unsafe_allow_html=True)
chip_cols = st.columns(len(EXAMPLES))
for col, ex in zip(chip_cols, EXAMPLES):
    col.button(ex, key=f"chip_{ex}", on_click=set_topic, args=(ex,), use_container_width=True)
st.markdown("</div>", unsafe_allow_html=True)

tracker_ph = st.empty()

if run:
    if not topic.strip():
        st.warning("Type a topic first.")
    else:
        st.session_state.result = None
        try:
            st.session_state.result = run_pipeline(topic.strip(), tracker_ph)
        except Exception as e:
            tracker_ph.empty()
            st.error(f"The pipeline failed: {e}")
            with st.expander("Details"):
                st.exception(e)

res = st.session_state.result

if res:
    if not run:
        render_tracker(tracker_ph, ["done"] * 4, "Research complete.")

    score = parse_score(res["feedback"])
    words = len(res["report"].split())
    st.markdown(
        '<div class="stats">'
        f'<div class="tile"><b>{res["elapsed"]:.0f}s</b><span>Time taken</span></div>'
        f'<div class="tile"><b>{len(res["sources"])}</b><span>Sources found</span></div>'
        f'<div class="tile"><b>{words}</b><span>Words</span></div>'
        f'<div class="tile"><b>{f"{score:g}/10" if score is not None else "-"}</b><span>Critic score</span></div>'
        "</div>",
        unsafe_allow_html=True,
    )

    # ---- PDF download ----
    o1, o2, o3 = st.columns([1.2, 1.2, 1.6], vertical_alignment="center")
    with o1:
        dark_pdf = st.checkbox("Dark neon PDF", value=True, help="Untick for a print-friendly white PDF")
    with o2:
        with_critic = st.checkbox("Include critic review", value=True)
    try:
        pdf_bytes = build_pdf(
            res["topic"], res["report"], res["feedback"], res["sources"], dark=dark_pdf, include_critic=with_critic
        )
        with o3:
            st.download_button(
                "⬇ Download PDF",
                data=pdf_bytes,
                file_name=f"{slugify(res['topic'])}.pdf",
                mime="application/pdf",
            )
    except Exception as e:
        o3.error(f"Could not build PDF: {e}")

    # ---- Full research on the page ----
    tab_report, tab_sources, tab_raw, tab_critic = st.tabs(["📄 Report", "🔗 Sources", "🧪 Raw research", "🧐 Critic"])

    with tab_report:
        with st.container(border=True):
            st.markdown(f"## {res['topic']}")
            st.caption(f"Generated {res['created']}")
            st.markdown(res["report"])

    with tab_sources:
        if res["sources"]:
            html = ""
            for u in res["sources"]:
                host = re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
                html += f'<a class="src" href="{u}" target="_blank"><div class="host">{host}</div><div class="url">{u}</div></a>'
            st.markdown(html, unsafe_allow_html=True)
        else:
            st.info("No URLs were found in the research.")

    with tab_raw:
        with st.expander("Search agent output", expanded=True):
            st.markdown(res["search_results"])
        with st.expander("Reader agent output (scraped content)", expanded=True):
            st.markdown(res["scraped_content"])

    with tab_critic:
        with st.container(border=True):
            if score is not None:
                st.markdown(
                    f'<div class="ringwrap"><div class="ring" style="--p:{score * 10}"><span>{score:g}'
                    f'<small>/10</small></span></div><div><b>Critic verdict</b><br>'
                    f'<span style="color:var(--muted)">Independent review of the report above</span></div></div>',
                    unsafe_allow_html=True,
                )
            st.markdown(res["feedback"])
