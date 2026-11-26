import io
import tempfile
import os


def generate_word_report(insights, config, agg_df, x_col, y_col, fig):
    """Generates a Word (.docx) report with executive summary, anomalies, S-C-R, chart, and data table."""
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    doc.add_heading(config.get('Chart_Title', 'Analytics Report'), level=0).alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading('Executive Summary', level=1)
    for i, bullet in enumerate(insights.get("Executive_Summary", [])):
        if i == 0:
            doc.add_paragraph().add_run(bullet).bold = True
        else:
            doc.add_paragraph(bullet, style='List Bullet')

    if insights.get("Anomalies"):
        doc.add_heading('Detected Anomalies', level=1)
        for anomaly in insights.get("Anomalies", []):
            doc.add_paragraph(anomaly, style='List Bullet')

    doc.add_heading('S-C-R Framework', level=1)
    for label, key in [("Situation", "Situation"), ("Complication", "Complication"), ("Resolution", "Resolution")]:
        p = doc.add_paragraph()
        p.add_run(f"{label}: ").bold = True
        p.add_run(insights.get(key, 'N/A'))

    try:
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            tmp_path = tmp.name
        fig.write_image(tmp_path, width=900, height=450)
        doc.add_heading('Visualization', level=1)
        doc.add_picture(tmp_path, width=Inches(6))
        os.unlink(tmp_path)
    except Exception as e:
        doc.add_paragraph(f"(Chart image unavailable — {str(e)})")

    doc.add_heading('Aggregated Data (Safe Sample)', level=1)
    try:
        table = doc.add_table(rows=1, cols=len(agg_df.columns))
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        for i, col_name in enumerate(agg_df.columns):
            hdr_cells[i].text = str(col_name)
        for _, row in agg_df.head(20).iterrows():
            row_cells = table.add_row().cells
            for i, val in enumerate(row):
                row_cells[i].text = str(round(val, 2) if isinstance(val, float) else val)
    except Exception as e:
        doc.add_paragraph(f"(Table generation failed — {str(e)})")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()
