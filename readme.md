# ⚡ Neon Research Lab

A multi-agent AI research system with a neon-and-black Streamlit interface.
Give it a topic and four AI steps **search the web → read the best pages → write a report → critique it**.
The whole research is shown on the page and can be downloaded as a PDF.

---

## Table of contents
1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Project structure](#project-structure)
4. [Setup and run](#setup-and-run)
5. [How it works](#how-it-works)
6. [File-by-file reference](#file-by-file-reference)
7. [Streamlit app internals](#streamlit-app-internals)
8. [PDF export internals](#pdf-export-internals)
9. [Customisation cheat-sheet](#customisation-cheat-sheet)
10. [Troubleshooting](#troubleshooting)
11. [Known limitations and ideas](#known-limitations-and-ideas)

---

## Features
- Four-step pipeline: **Search agent → Reader agent → Writer chain → Critic chain**
- Live progress tracker (cards pulse while active, turn green when done)
- Full research shown on the page in tabs: Report, Sources, Raw research, Critic
- Critic score shown as a ring, plus stat tiles (time, sources, words, score)
- One-click **PDF download** (dark neon or print-friendly white, critic review optional)
- Neon cyan / magenta / green on black theme, with example-topic chips
- A command-line runner (`pipeline.py`) for use without the UI

## Tech stack

| Layer | Tool |
|---|---|
| UI | Streamlit + custom CSS |
| LLM | `openai/gpt-oss-120b` served by Groq (`langchain-groq`) |
| Agents | LangChain `create_agent` (needs `langchain>=1.0`) |
| Web search | Tavily (`tavily-python`) |
| Scraping | `requests` + BeautifulSoup |
| PDF | ReportLab (pure Python, no system packages) |
| Config | `python-dotenv` |

## Project structure

```
project/
├── app.py                 # Streamlit UI + PDF export
├── agents.py              # LLM, 2 agents, 2 chains (prompts live here)
├── tools.py               # web_search and scrape_url tools
├── pipeline.py            # CLI version of the 4-step workflow
├── requirements.txt
├── .env                   # your API keys (never commit this)
└──── config.toml          # dark theme colours
```

## Setup and run

```bash
# 1. (optional) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. create .env in the project root
GROQ_API_KEY=your_groq_key
TAVILY_API_KEY=your_tavily_key

# 4a. run the web app
streamlit run app.py

# 4b. or run in the terminal
python pipeline.py
```

Get keys at [console.groq.com](https://console.groq.com) and [tavily.com](https://tavily.com).

---

## How it works

### 1. High-level workflow

```mermaid
flowchart TD
    A([User enters a topic]) --> B[Step 1: Search agent]
    B -->|titles, URLs, snippets| C[Step 2: Reader agent]
    C -->|scraped page text| D[Step 3: Writer chain]
    B -->|search results| D
    D -->|full report| E[Step 4: Critic chain]
    E --> F([Report + critic review + sources])
    F --> G[Shown on page]
    F --> H[Downloadable PDF]
```

### 2. Who calls what (sequence)

```mermaid
sequenceDiagram
    participant U as User
    participant App as app.py
    participant S as Search agent
    participant T as Tavily API
    participant R as Reader agent
    participant W as Web page
    participant Wr as Writer chain
    participant C as Critic chain

    U->>App: Topic + click Research
    App->>S: "Find recent, reliable info about topic"
    S->>T: web_search(query) -> 5 results
    T-->>S: titles, URLs, snippets
    S-->>App: search_results
    App->>R: search_results (first 3000 chars)
    R->>W: scrape_url(best URL) -> first 4000 chars
    W-->>R: clean text
    R-->>App: scraped_content
    App->>Wr: topic + search_results + scraped_content
    Wr-->>App: report (markdown)
    App->>C: report
    C-->>App: Score, Strengths, Areas to Improve, Verdict
    App-->>U: Tabs + PDF download button
```

### 3. Inside each step

| Step | Type | Tools | Input | Output (state key) |
|---|---|---|---|---|
| 1 Search | Agent | `web_search` | topic | `search_results` |
| 2 Reader | Agent | `scrape_url` | search results text | `scraped_content` |
| 3 Writer | Chain (prompt → LLM → parser) | none | topic + both of the above | `report` |
| 4 Critic | Chain | none | report | `feedback` |

An **agent** decides by itself when to call tools. A **chain** is a fixed prompt → LLM → string pipeline with no tools.

### 4. Streamlit app flow

```mermaid
flowchart TD
    A[Page loads] --> B{API keys in env?}
    B -->|no| X[Show error and stop]
    B -->|yes| C[Show form and example chips]
    C --> D{Research clicked?}
    D -->|no| E{Result in session_state?}
    D -->|yes| F[run_pipeline - updates tracker per step]
    F -->|success| G[Save result in session_state.result]
    F -->|exception| H[Show error + details expander]
    E -->|yes| I[Render stats, PDF controls, tabs]
    E -->|no| C
    G --> I
    I --> J[build_pdf on every rerun]
    J --> K[Download button]
```

Results live in `st.session_state.result`, so clicking the download button or toggling a checkbox does not wipe the report.

### 5. PDF generation flow

```mermaid
flowchart LR
    A[report markdown] --> B[md_to_flowables]
    B --> C{line type}
    C -->|# ## ###| D[Heading styles]
    C -->|- or 1.| E[Bullet paragraphs]
    C -->|table row| F[Plain text row]
    C -->|text| G[Body paragraph]
    D & E & F & G --> H[_inline: bold, italic, code, links]
    H --> I[ReportLab SimpleDocTemplate]
    I --> J[page_bg: black background and footer]
    J --> K[(PDF bytes)]
    K --> L[st.download_button]
```

---

## File-by-file reference

### `agents.py`
- `llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0, reasoning_format="parsed")`: the single model shared by everything.
- `build_search_agent()`: agent with the `web_search` tool. Its system prompt forces it to keep the **exact raw URLs** in its answer (the reader and the Sources list depend on that).
- `build_reader_agent()`: agent with the `scrape_url` tool. It is told to scrape the top 1-2 URLs and never ask the user for one.
- `writer_chain`: prompt → LLM → `StrOutputParser`. Report structure: Introduction, Key Findings (min 3), Conclusion, Sources.
- `critic_chain`: returns an exact format: `Score: X/10`, Strengths, Areas to Improve, One line verdict. **The app parses `Score: X/10` with a regex**, so keep that line if you edit the prompt.
- Note: `ChatGoogleGenerativeAI` is imported but unused and can be removed.

### `tools.py`
- `web_search(query)`: Tavily, `max_results=5`, returns `Title / URL / Snippet` blocks (snippet cut to 300 chars) joined by `----`.
- `scrape_url(url)`: GET with 8 s timeout and a browser User-Agent, strips `script/style/nav/footer`, returns the first **4000** characters of text. Errors come back as a string (`"Could not scrape URL: ..."`) rather than raising, so the agent keeps going.

### `pipeline.py`
Terminal version of the same four steps. It prints each stage and returns a dict with `search_results`, `scraped_content`, `report`, `feedback`. Note it passes only `search_results[:1000]` to the reader, whereas the app passes 3000.

### `app.py`
See below.

---

## Streamlit app internals

| Section in `app.py` | Purpose |
|---|---|
| `CSS` | All styling (colours are CSS variables at the top: `--cyan`, `--pink`, `--green`, `--bg`) |
| `STEPS`, `EXAMPLES` | Tracker card labels and the example-topic chips |
| `to_text()` | Normalises agent output (string or list of content blocks) to a string |
| `render_tracker()` | Draws the 4 step cards; states are `idle`, `active`, `done` |
| `extract_sources()` | Regex-collects unique URLs from the search results and report |
| `parse_score()` | Pulls `X` out of `Score: X/10` from the critic output |
| `run_pipeline()` | The 4-step workflow, updating the tracker between steps; returns the result dict |
| `build_pdf()` | Markdown → ReportLab PDF bytes |
| UI block (bottom) | Form, chips, tracker placeholder, stats tiles, PDF controls, tabs |

**Result dict** (`st.session_state.result`):

```python
{
  "topic", "search_results", "scraped_content",
  "report", "feedback",
  "elapsed", "sources", "created"
}
```

## PDF export internals
- Uses built-in PDF fonts (Helvetica/Courier), which only cover Latin-1/cp1252. `_clean()` swaps common symbols (arrows, smart quotes, dashes) and **drops emoji** or other unsupported characters. For full Unicode, register a TTF font such as DejaVu Sans with ReportLab.
- Supports headings (`#`–`######`), bullets (with one nesting level), numbered lists, bold, italic, inline code, markdown links, bare URLs, horizontal rules. Markdown tables are flattened into `a | b` rows.
- If a paragraph's markup breaks ReportLab, it falls back to plain text instead of crashing.
- Dark mode paints a black page plus a cyan/magenta strip in `page_bg`; white mode skips that.

---

## Customisation cheat-sheet

| I want to... | Change this |
|---|---|
| Use a different model | `llm = ChatGroq(model=...)` in `agents.py` |
| Change report structure or tone | `witer_prompt` in `agents.py` |
| Change what the critic judges | `critic_prompt` (keep the `Score: X/10` line) |
| Get more or fewer search results | `max_results=5` in `web_search` |
| Read more of each page | `[:4000]` in `scrape_url` |
| Scrape more than one page | Edit the reader prompt and `pipeline` message in `run_pipeline` to pass more URLs |
| Change the colours | CSS variables in `CSS` (`app.py`), and the `dark` colour tuple in `build_pdf`; `.streamlit/config.toml` for Streamlit's own widgets |
| Add or change example topics | `EXAMPLES` in `app.py` |
| Add a pipeline step | Add it in `run_pipeline`, add an entry to `STEPS`, and extend the `states` lists passed to `render_tracker` |
| Rename the app | `st.set_page_config(page_title=...)`, hero `<h1>`, PDF footer in `page_bg` |

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `ImportError: cannot import name 'create_agent'` | `langchain` is older than 1.0. Run `pip install -U langchain` |
| "Missing API key(s)" in the app | `.env` not in the folder you launched from, or wrong variable names |
| Reader output says "Could not scrape URL" | Site blocks bots, needs JavaScript, or timed out. Try another topic; consider a Tavily extract or a headless browser |
| Report has no/weak sources | The search agent dropped URLs; check the Raw research tab |
| Critic score shows `-` | The critic didn't use the exact `Score: X/10` format |
| PDF is missing some characters | They are outside Latin-1; see PDF internals |
| Slow runs | Four sequential LLM stages plus scraping, so 30-90 s is typical |
| Groq rate-limit or reasoning errors | Wait and retry, or switch the model in `agents.py` |

## Known limitations and ideas
- The reader agent scrapes only the top 1-2 pages and keeps 4000 characters each, so deep reports are limited by that.
- Steps run sequentially; the writer cannot ask for more research if it finds gaps.
- No caching, so the same topic is researched again each time.
- No fact-checking beyond the critic's opinion.

Ideas to extend: loop the critic's feedback back into the writer for a revision pass; add multi-page scraping; cache by topic; export to DOCX or Markdown; add a history sidebar; stream the report as it is written.

---

*Keep your `.env` out of version control: add `.env` to `.gitignore`.*