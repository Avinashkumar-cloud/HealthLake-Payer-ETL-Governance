import re
from difflib import get_close_matches
from typing import List, Optional, Tuple

import pandas as pd


def _clean_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _find_best_column(query: str, columns: List[str]) -> Optional[str]:
    if not columns:
        return None
    cleaned_query = _clean_text(query)
    col_map = {col: _clean_text(col) for col in columns}

    for col, cleaned_col in col_map.items():
        if cleaned_col and cleaned_col in cleaned_query:
            return col

    query_tokens = cleaned_query.split()
    for col, cleaned_col in col_map.items():
        col_tokens = cleaned_col.split()
        if col_tokens and all(token in query_tokens for token in col_tokens):
            return col

    matches = get_close_matches(cleaned_query, list(col_map.values()), n=1, cutoff=0.6)
    if matches:
        matched_clean = matches[0]
        for original, cleaned in col_map.items():
            if cleaned == matched_clean:
                return original
    return None


def _find_two_numeric_columns(query: str, numeric_cols: List[str]) -> Tuple[Optional[str], Optional[str]]:
    cleaned_query = _clean_text(query)
    found = []
    for col in numeric_cols:
        if _clean_text(col) in cleaned_query:
            found.append(col)
    if len(found) >= 2:
        return found[0], found[1]
    if len(numeric_cols) >= 2:
        return numeric_cols[0], numeric_cols[1]
    return None, None


def _extract_number(query: str, default: int = 5) -> int:
    match = re.search(r"\b(\d+)\b", query)
    if not match:
        return default
    return max(1, int(match.group(1)))


def _extract_all_numbers(query: str) -> List[int]:
    return [int(x) for x in re.findall(r"\b(\d+)\b", query)]


def _table_markdown(df: pd.DataFrame, limit: int = 50) -> str:
    if df.empty:
        return "No rows available."
    preview = df.head(limit)
    suffix = ""
    if len(df) > limit:
        suffix = f"\n\nShowing first **{limit}** of **{len(df):,}** rows."
    return preview.to_markdown(index=False) + suffix


def search_report(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower().strip()
    if not any(k in q for k in ["find ", "search ", "contains ", "look for "]):
        return None

    term = query
    for prefix in ["find ", "search ", "contains ", "look for "]:
        if q.startswith(prefix):
            term = query[len(prefix):].strip()
            break

    term = term.strip().strip("'").strip('"')
    if not term:
        return "Provide a search term. Example: `find john`"

    mask = pd.Series(False, index=df.index)
    for col in df.columns:
        as_text = df[col].astype(str).str.lower()
        mask = mask | as_text.str.contains(term.lower(), na=False)

    matched = df[mask]
    if matched.empty:
        return f"No rows found containing `{term}`."

    return (
        f"### Search Results for `{term}`\n\n"
        f"- Matching rows: **{len(matched):,}**\n\n"
        + _table_markdown(matched, limit=50)
    )


def sql_query_report(df: pd.DataFrame, query: str) -> Optional[str]:
    lowered = query.lower().strip()
    if not (lowered.startswith("sql:") or lowered.startswith("query:")):
        return None

    sql = query.split(":", 1)[1].strip()
    if not sql:
        return "Provide a SQL query after `sql:`. Example: `sql: select * from data limit 20`"

    try:
        import duckdb
    except Exception:
        return "SQL mode requires `duckdb`. Install dependencies with `pip install -r requirements.txt`."

    try:
        con = duckdb.connect(database=":memory:")
        con.register("data", df)
        result_df = con.execute(sql).fetchdf()
        return f"### SQL Result\n\nQuery: `{sql}`\n\n" + _table_markdown(result_df, limit=100)
    except Exception as exc:
        return f"SQL execution failed: {exc}"


def dataset_overview(df: pd.DataFrame) -> str:
    missing = int(df.isna().sum().sum())
    duplicates = int(df.duplicated().sum())
    numeric_cols = len(df.select_dtypes(include="number").columns)
    categorical_cols = len(df.select_dtypes(exclude="number").columns)
    return (
        "### Dataset Overview\n"
        f"- Rows: **{df.shape[0]:,}**\n"
        f"- Columns: **{df.shape[1]}**\n"
        f"- Numeric columns: **{numeric_cols}**\n"
        f"- Categorical columns: **{categorical_cols}**\n"
        f"- Missing values: **{missing:,}**\n"
        f"- Duplicate rows: **{duplicates:,}**"
    )


def numeric_summary(df: pd.DataFrame) -> str:
    numeric = df.select_dtypes(include="number")
    if numeric.empty:
        return "No numeric columns found."
    return "### Numeric Summary\n\n" + numeric.describe().T.round(3).head(20).to_markdown()


def missing_values(df: pd.DataFrame) -> str:
    missing = df.isna().sum().sort_values(ascending=False)
    missing = missing[missing > 0]
    if missing.empty:
        return "No missing values in this dataset."
    report = pd.DataFrame(
        {
            "column": missing.index,
            "missing_count": missing.values,
            "missing_percent": ((missing.values / len(df)) * 100).round(2),
        }
    )
    return "### Missing Values Report\n\n" + report.head(25).to_markdown(index=False)


def schema_report(df: pd.DataFrame) -> str:
    schema = pd.DataFrame({"column": df.columns, "dtype": df.dtypes.astype(str)})
    return "### Column Schema\n\n" + schema.to_markdown(index=False)


def top_categories(df: pd.DataFrame, top_n: int = 10) -> str:
    categorical = df.select_dtypes(exclude="number")
    if categorical.empty:
        return "No categorical columns available."
    col = categorical.columns[0]
    counts = df[col].astype(str).value_counts().head(top_n)
    out = pd.DataFrame({"category": counts.index, "count": counts.values})
    return f"### Top {top_n} Categories in `{col}`\n\n" + out.to_markdown(index=False)


def metric_for_column(df: pd.DataFrame, query: str) -> Optional[str]:
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if not numeric_cols:
        return None

    metric_map = {
        "mean": ["mean", "average", "avg"],
        "median": ["median"],
        "sum": ["sum", "total"],
        "min": ["min", "minimum", "lowest"],
        "max": ["max", "maximum", "highest"],
        "std": ["std", "standard deviation"],
        "variance": ["variance", "var"],
    }

    selected_metric = None
    q = query.lower()
    for metric, keys in metric_map.items():
        if any(k in q for k in keys):
            selected_metric = metric
            break
    if not selected_metric:
        return None

    col = _find_best_column(query, numeric_cols)
    if col:
        series = df[col].dropna()
        if series.empty:
            return f"`{col}` has no valid numeric values."
        value = getattr(series, selected_metric)()
        return f"### {selected_metric.title()} of `{col}`\n\n**{value:,.4f}**"

    values = []
    for c in numeric_cols[:15]:
        series = df[c].dropna()
        if not series.empty:
            values.append((c, getattr(series, selected_metric)()))
    if not values:
        return "No valid numeric values found."
    out = pd.DataFrame(values, columns=["column", selected_metric]).round(4)
    return f"### {selected_metric.title()} by Numeric Column\n\n" + out.to_markdown(index=False)


def unique_count_report(df: pd.DataFrame, query: str) -> Optional[str]:
    if not any(k in query.lower() for k in ["unique", "distinct"]):
        return None
    col = _find_best_column(query, df.columns.tolist())
    if col:
        unique_count = int(df[col].nunique(dropna=True))
        return f"### Unique Count for `{col}`\n\n**{unique_count:,}** distinct values"
    counts = df.nunique(dropna=True).sort_values(ascending=False).head(20)
    out = pd.DataFrame({"column": counts.index, "unique_count": counts.values})
    return "### Top Columns by Unique Values\n\n" + out.to_markdown(index=False)


def correlation_report(df: pd.DataFrame, query: str) -> Optional[str]:
    if "correlation" not in query.lower() and "correlate" not in query.lower():
        return None
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if len(numeric_cols) < 2:
        return "Need at least two numeric columns for correlation."

    col1, col2 = _find_two_numeric_columns(query, numeric_cols)
    if col1 and col2:
        corr_val = df[[col1, col2]].corr().iloc[0, 1]
        return f"### Correlation\n\nCorrelation between `{col1}` and `{col2}` = **{corr_val:.4f}**"

    corr = df[numeric_cols].corr().round(3)
    return "### Correlation Matrix (Numeric Columns)\n\n" + corr.to_markdown()


def grouped_aggregation(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower()
    if " by " not in q:
        return None

    agg_metric = None
    if any(k in q for k in ["average", "avg", "mean"]):
        agg_metric = "mean"
    elif "sum" in q or "total" in q:
        agg_metric = "sum"
    elif "count" in q:
        agg_metric = "count"
    elif "median" in q:
        agg_metric = "median"
    if not agg_metric:
        return None

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()
    if not numeric_cols or not cat_cols:
        return None

    target_col = _find_best_column(query, numeric_cols)
    group_col = _find_best_column(query.split(" by ", 1)[1], cat_cols) if " by " in q else None

    if not target_col:
        target_col = numeric_cols[0]
    if not group_col:
        group_col = cat_cols[0]

    grouped = (
        df.groupby(group_col, dropna=False)[target_col]
        .agg(agg_metric)
        .sort_values(ascending=False)
        .head(20)
        .reset_index()
    )
    grouped.columns = [group_col, f"{agg_metric}_{target_col}"]
    return (
        f"### {agg_metric.title()} of `{target_col}` by `{group_col}`\n\n"
        + grouped.to_markdown(index=False)
    )


def top_bottom_report(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower()
    if not any(k in q for k in ["top", "bottom", "highest", "lowest"]):
        return None

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if not numeric_cols:
        return None
    col = _find_best_column(query, numeric_cols)
    if not col:
        return None

    n = _extract_number(query, default=10)
    is_bottom = any(k in q for k in ["bottom", "lowest"])
    sorted_df = df.sort_values(col, ascending=is_bottom)
    title = "Bottom" if is_bottom else "Top"
    return f"### {title} {n} rows by `{col}`\n\n" + _table_markdown(sorted_df.head(n), limit=n)


def duplicate_rows_report(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower()
    if "duplicate" not in q:
        return None
    dup = df[df.duplicated(keep=False)]
    if dup.empty:
        return "### Duplicate Rows\n\nNo duplicate rows found."
    return (
        "### Duplicate Rows\n\n"
        f"- Duplicate row count: **{len(dup):,}**\n\n"
        + _table_markdown(dup, limit=50)
    )


def quantile_report(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower()
    if not any(k in q for k in ["percentile", "quantile", "p90", "p95", "p50"]):
        return None
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if not numeric_cols:
        return "No numeric columns found for quantiles."

    col = _find_best_column(query, numeric_cols)
    perc_match = re.search(r"(\d{1,2})\s*(?:th)?\s*percentile|p(\d{2})", q)
    p = 0.5
    if perc_match:
        p_text = perc_match.group(1) or perc_match.group(2)
        if p_text:
            p = min(max(int(p_text) / 100.0, 0.0), 1.0)

    if col:
        val = df[col].dropna().quantile(p)
        return f"### Quantile\n\n`{int(p*100)}th percentile` of `{col}` = **{val:,.4f}**"

    qdf = df[numeric_cols].quantile([0.25, 0.5, 0.75, p]).T.round(4).reset_index()
    qdf.columns = ["column", "q25", "q50", "q75", f"q{int(p*100)}"]
    return "### Quantile Summary\n\n" + qdf.head(20).to_markdown(index=False)


def date_report(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower()
    if not any(k in q for k in ["date", "month", "year", "trend", "time series"]):
        return None

    possible = []
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            possible.append(col)
        elif any(k in col.lower() for k in ["date", "time", "month", "year"]):
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().sum() > 0:
                possible.append(col)
    if not possible:
        return None

    col = _find_best_column(query, possible) or possible[0]
    parsed = pd.to_datetime(df[col], errors="coerce")
    valid = parsed.dropna()
    if valid.empty:
        return f"No valid datetime values found in `{col}`."

    out = (
        df.assign(_dt=parsed)
        .dropna(subset=["_dt"])
        .assign(_month=lambda x: x["_dt"].dt.to_period("M").astype(str))
        .groupby("_month", dropna=False)
        .size()
        .reset_index(name="row_count")
        .sort_values("_month")
    )
    return (
        f"### Date Range and Monthly Trend for `{col}`\n\n"
        f"- Min date: **{valid.min()}**\n"
        f"- Max date: **{valid.max()}**\n\n"
        + _table_markdown(out, limit=36)
    )


def filter_rows_report(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower()
    if not any(k in q for k in ["where", "filter"]):
        return None

    pattern = r"([a-zA-Z0-9_ ]+)\s*(>=|<=|>|<|=)\s*([0-9]+(?:\.[0-9]+)?)"
    match = re.search(pattern, query)
    if match:
        raw_col, op, raw_val = match.groups()
        col = _find_best_column(raw_col, df.columns.tolist())
        if not col:
            return None
        if not pd.api.types.is_numeric_dtype(df[col]):
            return f"`{col}` is not numeric, so numeric filtering cannot be applied."

        value = float(raw_val)
        if op == ">":
            filtered = df[df[col] > value]
        elif op == "<":
            filtered = df[df[col] < value]
        elif op == ">=":
            filtered = df[df[col] >= value]
        elif op == "<=":
            filtered = df[df[col] <= value]
        else:
            filtered = df[df[col] == value]

        if filtered.empty:
            return f"No rows matched condition: `{col} {op} {value}`"

        return (
            f"### Filter Result: `{col} {op} {value}`\n\n"
            f"- Matching rows: **{len(filtered):,}**\n\n"
            + _table_markdown(filtered, limit=25)
        )

    text_pattern = r"([a-zA-Z0-9_ ]+)\s*(=|equals|is)\s*[\"']?([^\"']+)[\"']?"
    text_match = re.search(text_pattern, query.lower())
    if not text_match:
        return None
    raw_col, _, raw_val = text_match.groups()
    col = _find_best_column(raw_col, df.columns.tolist())
    if not col:
        return None

    value = raw_val.strip()
    filtered = df[df[col].astype(str).str.lower() == value.lower()]
    if filtered.empty:
        return f"No rows matched condition: `{col} = {value}`"
    return (
        f"### Filter Result: `{col} = {value}`\n\n"
        f"- Matching rows: **{len(filtered):,}**\n\n"
        + _table_markdown(filtered, limit=25)
    )


def row_level_intents(df: pd.DataFrame, query: str) -> Optional[str]:
    q = query.lower().strip()
    nums = _extract_all_numbers(q)

    if any(k in q for k in ["all rows", "show all", "display all", "entire dataset"]):
        return (
            "### All Rows Request\n\n"
            f"Dataset has **{len(df):,}** rows. "
            "Full rendering inside chat is heavy, so here is a preview:\n\n"
            + _table_markdown(df, limit=200)
            + "\n\nUse the **Data** tab to browse the full dataset interactively."
        )

    if any(k in q for k in ["head", "first rows", "first row", "top rows", "show first"]):
        n = _extract_number(q, default=5)
        return f"### First {n} Rows\n\n" + _table_markdown(df.head(n), limit=n)

    if any(k in q for k in ["tail", "last rows", "last row", "show last"]):
        n = _extract_number(q, default=5)
        return f"### Last {n} Rows\n\n" + _table_markdown(df.tail(n), limit=n)

    range_match = (
        re.search(r"(?:from|form)\s*(\d+)\s*(?:to|-)\s*(\d+)", q)
        or re.search(r"rows?\s*(?:from|form)?\s*(\d+)\s*(?:to|-)\s*(\d+)", q)
        or re.search(r"between\s*(\d+)\s*and\s*(\d+)", q)
    )
    if range_match:
        start = int(range_match.group(1))
        end = int(range_match.group(2))
        if start < 1:
            start = 1
        if end < start:
            start, end = end, start
        sliced = df.iloc[start - 1 : end]
        if sliced.empty:
            return f"No rows available in range {start} to {end}."
        return f"### Rows {start} to {end}\n\n" + _table_markdown(sliced, limit=max(1, end - start + 1))

    if "sample" in q or "random rows" in q:
        n = min(_extract_number(q, default=5), max(1, len(df)))
        sample = df.sample(n=n, random_state=42)
        return f"### Random Sample ({n} rows)\n\n" + _table_markdown(sample, limit=n)

    if "rows" in q and len(nums) == 1 and any(k in q for k in ["show", "display", "give", "me", "rows", "row"]):
        n = min(nums[0], len(df))
        return f"### First {n} Rows\n\n" + _table_markdown(df.head(n), limit=n)

    if any(k in q for k in ["row count", "how many rows", "number of rows", "total rows"]):
        return f"### Row Count\n\nThis dataset has **{len(df):,}** rows."

    if any(k in q for k in ["column count", "how many columns", "number of columns", "total columns"]):
        return f"### Column Count\n\nThis dataset has **{df.shape[1]}** columns."

    if any(k in q for k in ["list columns", "show columns", "column names"]):
        cols = pd.DataFrame({"column": df.columns})
        return "### Column Names\n\n" + cols.to_markdown(index=False)

    if any(k in q for k in ["select columns", "only columns", "keep columns"]):
        cols_lower = [c.lower() for c in df.columns]
        selected = [c for c in df.columns if c.lower() in q or _clean_text(c) in _clean_text(q)]
        if not selected:
            return (
                "Could not identify selected columns. Example: `select columns <col1>, <col2>, <col3>`.\n\n"
                f"Available columns: {', '.join(cols_lower[:20])}"
            )
        return f"### Selected Columns\n\n" + _table_markdown(df[selected], limit=50)

    if "sort by" in q:
        col = _find_best_column(q, df.columns.tolist())
        if not col:
            return "Could not identify a column to sort by."
        ascending = not any(k in q for k in ["desc", "descending", "highest first"])
        sorted_df = df.sort_values(by=col, ascending=ascending)
        order = "ascending" if ascending else "descending"
        return f"### Sorted by `{col}` ({order})\n\n" + _table_markdown(sorted_df, limit=25)

    return None


def smart_fallback(df: pd.DataFrame, query: str) -> str:
    col = _find_best_column(query, df.columns.tolist())
    if col:
        if pd.api.types.is_numeric_dtype(df[col]):
            s = df[col].dropna()
            if s.empty:
                return f"`{col}` has no non-null values."
            return (
                f"### Quick Insight for `{col}`\n"
                f"- Count: **{s.count():,}**\n"
                f"- Mean: **{s.mean():,.4f}**\n"
                f"- Median: **{s.median():,.4f}**\n"
                f"- Min/Max: **{s.min():,.4f} / {s.max():,.4f}**\n"
                f"- Std Dev: **{s.std():,.4f}**"
            )
        top = df[col].astype(str).value_counts().head(10).reset_index()
        top.columns = [col, "count"]
        return f"### Top Values for `{col}`\n\n" + top.to_markdown(index=False)

    columns_preview = ", ".join([f"`{c}`" for c in df.columns[:12]])

    return (
        "I could not fully interpret that prompt yet, but I can still help.\n\n"
        "Use one of these universal prompt formats:\n"
        "- `average <column_name>`\n"
        "- `correlation between <column_1> and <column_2>`\n"
        "- `sum of <numeric_column> by <group_column>`\n"
        "- `show rows where <numeric_column> > 100`\n"
        "- `show rows where <column_name> = <value>`\n"
        "- `top 10 by <numeric_column>`\n"
        "- `show duplicate rows`\n"
        "- `95th percentile of <numeric_column>`\n"
        "- `monthly trend by <date_column>`\n"
        "- `sql: select * from data limit 20`\n\n"
        "Use exact names from your dataset columns:\n"
        f"{columns_preview}"
    )


def answer_chat_query(query: str, df: pd.DataFrame) -> Tuple[str, str]:
    q = query.lower().strip()
    if q in {"help", "menu", "commands", "examples"}:
        return "help", smart_fallback(df, query)

    search_intent = search_report(df, query)
    if search_intent:
        return "search", search_intent

    sql_intent = sql_query_report(df, query)
    if sql_intent:
        return "sql", sql_intent

    row_intent = row_level_intents(df, query)
    if row_intent:
        return "rows", row_intent

    if any(k in q for k in ["overview", "profile", "summary"]):
        return "overview", dataset_overview(df) + "\n\n" + numeric_summary(df)
    if any(k in q for k in ["missing", "null", "na"]):
        return "missing", missing_values(df)
    if any(k in q for k in ["schema", "columns", "dtypes"]):
        return "schema", schema_report(df)
    if any(k in q for k in ["top", "category", "value counts"]):
        return "top_categories", top_categories(df)
    if any(k in q for k in ["stat", "describe", "numeric"]):
        return "numeric_summary", numeric_summary(df)
    for intent_name, handler in [
        ("metric", lambda: metric_for_column(df, query)),
        ("unique", lambda: unique_count_report(df, query)),
        ("correlation", lambda: correlation_report(df, query)),
        ("grouped_aggregation", lambda: grouped_aggregation(df, query)),
        ("top_bottom", lambda: top_bottom_report(df, query)),
        ("duplicates", lambda: duplicate_rows_report(df, query)),
        ("quantile", lambda: quantile_report(df, query)),
        ("date", lambda: date_report(df, query)),
        ("filter", lambda: filter_rows_report(df, query)),
    ]:
        result = handler()
        if result:
            return intent_name, result
    return "smart_fallback", smart_fallback(df, query)

