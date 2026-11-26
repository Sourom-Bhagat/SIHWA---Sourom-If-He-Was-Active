import re
import pandas as pd
import streamlit as st


PII_KEYWORDS = ['email', 'phone', 'mobile', 'address', 'zip', 'postcode', 'ssn', 'dob', 'birth', 'passport', 'salary', 'ip_address', 'nhs', 'tax_id']
PII_ID_SUFFIXES = ('_uid', '_uuid', '_first', '_last', '_full', '_card')
SAFE_SUFFIXES = ('_segment', '_type', '_tier', '_group', '_category', '_class', '_label', '_flag', '_status', '_region', '_zone', '_level', '_name')

_email_pattern = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
_phone_pattern = re.compile(r'^\+?1?\d{9,15}$')


@st.cache_data
def strip_pii(df):
    """Removes PII columns using heuristics and Regex to ensure data safety."""

    def is_pii(col: str) -> bool:
        c = col.lower()
        if any(c.endswith(s) for s in SAFE_SUFFIXES): return False
        if any(c.endswith(s) for s in PII_ID_SUFFIXES): return True
        if any(kw in c for kw in PII_KEYWORDS): return True

        sample = df[col].dropna().head(10).astype(str)
        if sample.empty: return False

        try:
            if sample.apply(lambda x: bool(_email_pattern.match(x))).any(): return True
            clean_phones = sample.apply(lambda x: x.replace('-','').replace(' ','').replace('(','').replace(')',''))
            if clean_phones.apply(lambda x: bool(_phone_pattern.match(x))).any() and pd.api.types.is_string_dtype(df[col]):
                return True
        except Exception:
            pass

        return False

    return df.drop(columns=[c for c in df.columns if is_pii(c)], errors='ignore')
