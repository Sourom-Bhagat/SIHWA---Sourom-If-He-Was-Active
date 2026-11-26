import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_chart(agg_df, chart_type, chart_x, y_col, color_col=None, y2_col=None, agg_method="sum"):
    """
    Constructs the appropriate Plotly figure based on the chart type.
    Returns a go.Figure or None if axes are invalid.
    """
    if chart_x not in agg_df.columns or y_col not in agg_df.columns:
        return None

    c_color = color_col if color_col and color_col in agg_df.columns else None

    chart_dispatch = {
        "funnel": lambda: px.funnel(agg_df, x=y_col, y=chart_x, color=c_color),
        "treemap": lambda: px.treemap(agg_df, path=[chart_x], values=y_col, color=c_color),
        "waterfall": lambda: go.Figure(go.Waterfall(x=agg_df[chart_x], y=agg_df[y_col])),
        "bubble": lambda: px.scatter(agg_df, x=chart_x, y=y_col, size=y2_col if y2_col and y2_col in agg_df.columns else None, color=c_color),
        "heatmap": lambda: px.density_heatmap(agg_df, x=chart_x, y=c_color, z=y_col, histfunc=agg_method) if c_color else px.bar(agg_df, x=chart_x, y=y_col),
        "pie": lambda: px.pie(agg_df, names=chart_x, values=y_col),
        "histogram": lambda: px.histogram(agg_df, x=chart_x, color=c_color),
        "line": lambda: px.line(agg_df, x=chart_x, y=y_col, color=c_color),
        "scatter": lambda: px.scatter(agg_df, x=chart_x, y=y_col, color=c_color),
        "bar": lambda: px.bar(agg_df, x=chart_x, y=y_col, color=c_color),
    }

    if chart_type == "dual_axis" and y2_col and y2_col in agg_df.columns:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(x=agg_df[chart_x], y=agg_df[y_col], name=y_col), secondary_y=False)
        fig.add_trace(go.Scatter(x=agg_df[chart_x], y=agg_df[y2_col], name=y2_col, mode='lines+markers'), secondary_y=True)
    else:
        fig = chart_dispatch.get(chart_type, chart_dispatch["bar"])()

    return fig


def apply_dark_theme(fig):
    """Applies the Vercel-style dark theme for Streamlit display."""
    fig.update_layout(
        paper_bgcolor="#000000", plot_bgcolor="#000000",
        font=dict(family="Inter, sans-serif", color="#888888", size=12),
        margin=dict(l=20, r=20, t=40, b=20),
        title_font=dict(color="#EDEDED", size=16),
        legend_font=dict(color="#888888"),
    )
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#222222', zerolinecolor='#333333', tickcolor='#333333')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#222222', zerolinecolor='#333333', tickcolor='#333333')
    return fig


def apply_light_theme(fig):
    """Applies a clean light theme for Word/PDF document export."""
    export_fig = go.Figure(fig)
    export_fig.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Arial, sans-serif", color="#000000", size=12),
        title_font=dict(color="#000000", size=16),
        legend_font=dict(color="#000000"),
    )
    export_fig.update_xaxes(showgrid=True, gridcolor='#E5E5E5', zerolinecolor='#E5E5E5', tickcolor='#000000')
    export_fig.update_yaxes(showgrid=True, gridcolor='#E5E5E5', zerolinecolor='#E5E5E5', tickcolor='#000000')
    return export_fig
