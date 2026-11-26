import json


def build_router_prompt(query, columns):
    """Builds the persona routing prompt."""
    return f"""Determine if query is best answered by "marketing", "sales", "finance", "operations", or "general". 
        Query: "{query}". Columns: {columns}. 
        Return JSON: {{"persona": "selected_persona"}}"""


def build_architect_prompt(persona_cfg, past_context_str, query, schema_context, temporal_context, overrides):
    """Builds the architecture/code-mapping prompt."""
    return f"""
                {persona_cfg["architect_role"]} {persona_cfg["architect_extra"]}
                Past Conversation Context: {past_context_str}
                Current Query: "{query}"
                Schema Context: {json.dumps(schema_context)}
                Temporal Context: {temporal_context}
                Overrides: {overrides}

                Task: Map query to Pandas code. 
                Chart Types: bar, line, scatter, pie, histogram, funnel, waterfall, heatmap, treemap, bubble, dual_axis.
                CRITICAL: If a column name has spaces, you MUST wrap it in backticks in the Filter_Query (e.g., `Product Name` == 'Snacks').
                
                Return JSON ONLY:
                {{
                    "Filter_Query": "query string or empty",
                    "Relevant_Columns": ["col1"],
                    "Chart_X_Axis": "col_name",
                    "Chart_Y_Axis": "col_name",
                    "Chart_Y2_Axis": "col_name (optional)",
                    "Chart_Color_Dimension": "col_name (optional)",
                    "Chart_Title": "Text",
                    "Chart_Type": "bar",
                    "Aggregation_Method": "sum",
                    "Time_Grouping": "none|day|week|month|quarter|year",
                    "DAX_Commands": [ {{"Measure_Name": "name", "DAX_Code": "code", "Explanation": "text"}} ]
                }}
                """


def build_validator_prompt(filter_query, columns):
    """Builds the filter query validation prompt."""
    return f"""Validate for pandas .query(): `{filter_query}`. Columns: {columns}. Return JSON: {{"is_valid": true, "corrected_query": "..."}}"""


def build_critic_prompt(query, filter_query, row_count, sample_str):
    """Builds the critic self-correction prompt."""
    return f"""
                    User asked: "{query}"
                    Filter applied: "{filter_query}"
                    Result: {row_count} rows. Sample: {sample_str}
                    Does the result look correct? If the filter seems wrong or overly restrictive,
                    return a corrected Filter_Query. 
                    Return JSON: {{"looks_correct": true, "corrected_query": "..."}}
                    """


def build_writer_prompt(persona_cfg, query, ground_truth_data):
    """Builds the insights writer prompt."""
    return f"""
                {persona_cfg["writer_role"]} Answer using ONLY Ground Truth Data.
                {persona_cfg["writer_extra"]}
                Query: "{query}"
                Ground Truth: {ground_truth_data}

                Return JSON:
                {{
                    "Executive_Summary": ["Direct Answer", "Bullet 1"],
                    "Anomalies": ["Outlier 1", "Outlier 2"],
                    "Situation": "text", "Complication": "text", "Resolution": "text"
                }}
                """
