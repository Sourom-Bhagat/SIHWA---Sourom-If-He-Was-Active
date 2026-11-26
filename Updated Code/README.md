# SIHWA: Sourom If He Was Active

An AI-powered data analytics co-pilot built with **Streamlit** and **Google Gemini**. Upload CSV/Excel data, ask questions in natural language (text or voice), and get executive-grade insights, interactive charts, and downloadable Word reports — all powered by a multi-pass LLM pipeline.

## Architecture

```
app.py                          ← Streamlit UI orchestrator (~180 lines)
src/
├── config.py                   ← Personas, constants, CSS
├── data/
│   ├── pii_sanitizer.py        ← PII detection & stripping
│   ├── merger.py               ← Multi-file smart merging
│   └── profiler.py             ← Column scoring & schema extraction
├── transformation/
│   └── engine.py               ← Pandas query, time bucketing, aggregation
├── llm/
│   ├── client.py               ← Gemini API client factory
│   ├── prompts.py              ← All prompt templates
│   └── pipeline.py             ← 5-pass orchestration (Router → Architect → Validator → Critic → Writer)
├── visualization/
│   └── charts.py               ← Plotly chart dispatch & theming
├── reports/
│   └── docx_exporter.py        ← Word report generation
└── utils/
    ├── session.py              ← Chat history & session state management
    └── audio.py                ← Voice transcription via Gemini
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set API Key (pick one method)

**Option A — Environment variable:**
```bash
export GEMINI_API_KEY=your_key_here
```

**Option B — Streamlit secrets:**
Create `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "your_key_here"
```

**Option C — Paste in sidebar:** (recommended)
Enter it directly in the app's sidebar input.

### 3. Run the App
```bash
streamlit run app.py
```

## Features

| Feature | Description |
|---|---|
| **Multi-file Ingestion** | Upload multiple CSV/Excel files; auto-merged with cardinality checks |
| **PII Sanitization** | Heuristic + regex detection removes emails, phones, SSNs, etc. |
| **Persona Routing** | Auto-selects Marketing, Sales, Finance, Operations, or General lens |
| **Self-Correcting Pipeline** | Critic pass detects bad filters and retries automatically |
| **Voice Input** | Ask questions via microphone; transcribed by Gemini |
| **Interactive Charts** | Bar, line, scatter, pie, funnel, treemap, waterfall, heatmap, bubble, dual-axis |
| **Word Export** | Download a formatted `.docx` report with chart, summary, and data table |
| **Chat History** | Persistent session memory across questions (last 50 turns) |

## License

MIT
