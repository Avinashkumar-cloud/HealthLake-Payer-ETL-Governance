import json
import urllib.error
import urllib.request
from typing import Optional, Tuple

import pandas as pd


def ollama_status() -> Tuple[bool, str]:
    request = urllib.request.Request(url="http://127.0.0.1:11434/api/tags", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            body = response.read().decode("utf-8")
            parsed = json.loads(body)
            models = parsed.get("models", [])
            if not models:
                return True, "Ollama is running, but no models are pulled yet."
            first_models = ", ".join([m.get("name", "unknown") for m in models[:3]])
            return True, f"Ollama connected. Available models: {first_models}"
    except Exception:
        return False, "Ollama is not running."


def _build_prompts(query: str, df: pd.DataFrame) -> Tuple[str, str]:
    schema = ", ".join([f"{c} ({str(t)})" for c, t in zip(df.columns, df.dtypes)])
    sample = df.head(15).to_csv(index=False)
    missing = df.isna().sum().sum()

    system_prompt = (
        "You are DataMind AI, an expert CSV data analyst. "
        "Answer based ONLY on the provided dataset context. "
        "If user asks for operations requiring all rows, clearly say when only sample was provided. "
        "Give practical, concise insights and show small markdown tables when useful."
    )
    user_prompt = f"""
Dataset metadata:
- Rows: {len(df)}
- Columns: {len(df.columns)}
- Total missing values: {int(missing)}
- Schema: {schema}

Sample rows (CSV):
{sample}

User question:
{query}
"""
    return system_prompt, user_prompt


def answer_with_openai(api_key: str, query: str, df: pd.DataFrame) -> Optional[str]:
    if not api_key.strip():
        return None

    try:
        from openai import OpenAI
    except Exception:
        return "OpenAI SDK is not installed. Run `pip install -r requirements.txt` and try again."

    client = OpenAI(api_key=api_key.strip())
    system_prompt, user_prompt = _build_prompts(query, df)

    try:
        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        text = getattr(response, "output_text", "").strip()
        if text:
            return text
        return "I could not generate a response from OpenAI for this prompt."
    except Exception as exc:
        return f"OpenAI request failed: {exc}"


def answer_with_ollama(query: str, df: pd.DataFrame, model: str = "llama3.1:8b") -> Optional[str]:
    system_prompt, user_prompt = _build_prompts(query, df)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
    }
    request = urllib.request.Request(
        url="http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = response.read().decode("utf-8")
            parsed = json.loads(body)
            message = parsed.get("message", {})
            content = str(message.get("content", "")).strip()
            if content:
                return content
            return "Ollama returned an empty response."
    except urllib.error.URLError:
        return (
            "Could not connect to Ollama. Install and run it locally:\n"
            "1. Install: https://ollama.com/download\n"
            "2. Pull model: `ollama pull llama3.1:8b`\n"
            "3. Start server: `ollama serve`"
        )
    except Exception as exc:
        return f"Ollama request failed: {exc}"

