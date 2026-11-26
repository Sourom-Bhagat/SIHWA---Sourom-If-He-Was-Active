# ── MODULE 1: CONFIGURATION & CONSTANTS ─────────────────────────────────────────

PERSONA_CONFIGS = {
    "marketing": {
        "architect_role": "You are a Lead Marketing Data Architect mapping natural language to Pandas code.",
        "writer_role": "You are a CMO-level Marketing Analyst.",
        "architect_extra": """
            === MARKETING ANALYTICAL LENS ===
            - Dual Metrics: Use Chart_Y2_Axis for relationships (e.g., Spend vs Conversions).
            - Segmentation: Use Chart_Color_Dimension to break down metrics by Channel, Region, or Campaign.
            - Advanced Charts: Prefer 'funnel' for conversion stages, 'waterfall' for additive metrics, 'bubble' for 3D relationships, 'dual_axis' for Y1 vs Y2.
        """,
        "writer_extra": """
            === MARKETING REPORTING RULES ===
            1. Clearly highlight top/bottom performing segments.
            2. Extract anomalies (e.g., Sudden drop in CTR, unusual CAC spike).
        """,
    },
    "sales": {
        "architect_role": "You are a Lead Sales Data Architect mapping natural language to Pandas code.",
        "writer_role": "You are a VP of Sales Operations Analyst.",
        "architect_extra": """
            === SALES ANALYTICAL LENS ===
            - Dual Metrics: Use Chart_Y2_Axis for Pipeline vs Win Rate.
            - Segmentation: Use Chart_Color_Dimension to break down by Rep, Territory, or Product.
            - Advanced Charts: Prefer 'funnel' for pipeline velocity, 'treemap' for territory breakdown.
        """,
        "writer_extra": """
            === SALES REPORTING RULES ===
            1. Highlight bottlenecks in the sales process and quota risks.
            2. Extract anomalies (e.g., large deals stalled, unusual win rate drops).
        """,
    },
    "finance": {
        "architect_role": "You are a Lead Financial Data Architect mapping natural language to Pandas code.",
        "writer_role": "You are a CFO-level Financial Analyst.",
        "architect_extra": """
            === FINANCE ANALYTICAL LENS ===
            - Dual Metrics: Use Chart_Y2_Axis for Revenue vs Margin.
            - Segmentation: Use Chart_Color_Dimension to break down by Department, Cost Center, or Asset Class.
            - Advanced Charts: Prefer 'waterfall' for P&L statements, 'line' for trend analysis.
        """,
        "writer_extra": """
            === FINANCE REPORTING RULES ===
            1. Focus on profitability, variance to budget, and cash flow impacts.
            2. Extract anomalies (e.g., sudden cost spikes, margin erosion).
        """,
    },
    "operations": {
        "architect_role": "You are a Lead Operations Data Architect mapping natural language to Pandas code.",
        "writer_role": "You are a COO-level Operations Analyst.",
        "architect_extra": """
            === OPERATIONS ANALYTICAL LENS ===
            - Dual Metrics: Use Chart_Y2_Axis for Throughput vs Error Rate.
            - Segmentation: Use Chart_Color_Dimension to break down by Shift, Facility, or Vendor.
            - Advanced Charts: Prefer 'scatter' for correlation, 'bar' for capacity utilization.
        """,
        "writer_extra": """
            === OPERATIONS REPORTING RULES ===
            1. Highlight efficiency gains, bottlenecks, and utilization rates.
            2. Extract anomalies (e.g., unexpected downtime, defect spikes).
        """,
    },
    "general": {
        "architect_role": "You are a Lead Data Architect mapping natural language to Pandas code.",
        "writer_role": "You are a Senior Data Analyst.",
        "architect_extra": "Map the query logically using standard data visualization principles.",
        "writer_extra": "Provide a clear, objective summary of the data.",
    }
}

LOG_PATH = 'sihwa_session_log.json'

PERIOD_FORMATS = {
    "day": ("%Y-%m-%d", None),
    "week": ("%Y-W%W", None),
    "month": ("%Y-%m", "M"),
    "quarter": (None, "Q"),
    "year": ("%Y", "A"),
}

VERCEL_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
    html, body, [class*="css"]  { font-family: 'Inter', sans-serif !important; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; background-color: transparent; border-bottom: 1px solid #333; padding-bottom: 4px; }
    .stTabs [data-baseweb="tab"] { background-color: transparent; border: none; color: #888; font-weight: 500; font-size: 14px; padding: 8px 12px; transition: color 0.15s ease; cursor: pointer; }
    .stTabs [data-baseweb="tab"]:hover { color: #EDEDED; }
    .stTabs [aria-selected="true"] { color: #EDEDED !important; background-color: transparent !important; }
    .stTabs [data-baseweb="tab-highlight"] { background-color: #EDEDED; height: 2px; }
    .stButton button[kind="primary"] { background-color: #EDEDED !important; color: #000 !important; border: 1px solid #EDEDED !important; border-radius: 6px !important; font-weight: 600 !important; transition: background 0.2s ease, transform 0.1s ease !important; cursor: pointer; }
    .stButton button[kind="primary"]:hover { background-color: #CCC !important; border-color: #CCC !important; }
    .stTextInput input, .stTextArea textarea, .stSelectbox > div > div { background-color: #000 !important; border: 1px solid #333 !important; color: #EDEDED !important; border-radius: 6px !important; transition: border-color 0.2s ease !important; }
    .stTextInput input:focus, .stTextArea textarea:focus, .stSelectbox > div > div:focus { border-color: #888 !important; box-shadow: none !important; }
    .stCodeBlock { background-color: #0A0A0A !important; border: 1px solid #333 !important; border-radius: 6px !important; }
    .chat-bubble { padding: 10px; border-radius: 8px; margin-bottom: 10px; background-color: #1E1E1E; }
    .chat-user { border-left: 4px solid #EDEDED; }
    .chat-assistant { border-left: 4px solid #4CAF50; }
</style>
"""
