import io
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import plotly.express as px
import streamlit as st

from core.analytics import answer_chat_query, dataset_overview
from core.auth import authenticate_user, create_user
from core.db import add_analysis, get_user_analyses, init_db
from core.llm import answer_with_ollama, answer_with_openai, ollama_status

st.set_page_config(
    page_title="DataMind AI - CSV Analyzer SaaS",
    page_icon="🧠",
    layout="wide",
)


@dataclass
class ChatMessage:
    role: str
    content: str


def init_state() -> None:
    init_db()
    if "messages" not in st.session_state:
        st.session_state.messages: List[ChatMessage] = [
            ChatMessage(
                role="assistant",
                content=(
                    "Welcome to **DataMind AI** - complete CSV analyzer chatbot.\n\n"
                    "Use these universal formats with your own column names:\n"
                    "- `dataset overview`\n"
                    "- `show missing values`\n"
                    "- `show column schema`\n"
                    "- `average <column_name>`\n"
                    "- `sum of <numeric_column> by <group_column>`\n"
                    "- `show rows where <column_name> = <value>`\n"
                    "- `top 10 by <numeric_column>`\n"
                    "- `show duplicate rows`\n"
                    "- `sql: select * from data limit 20`\n\n"
                    "Type `help` any time to see command formats."
                ),
            )
        ]
    if "df" not in st.session_state:
        st.session_state.df = None
    if "file_name" not in st.session_state:
        st.session_state.file_name = ""
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = ""
    if "current_user" not in st.session_state:
        st.session_state.current_user: Optional[Dict] = None
    if "page" not in st.session_state:
        st.session_state.page = "Marketing"
    if "use_openai" not in st.session_state:
        st.session_state.use_openai = False
    if "openai_api_key" not in st.session_state:
        st.session_state.openai_api_key = ""
    if "ai_provider" not in st.session_state:
        st.session_state.ai_provider = "Local (Free)"
    if "ollama_model" not in st.session_state:
        st.session_state.ollama_model = "llama3.1:8b"


def render_global_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at top left, #0f172a, #020617 45%);
        }
        .hero-card {
            padding: 1.8rem;
            border-radius: 20px;
            background: linear-gradient(120deg, rgba(124,58,237,.35), rgba(14,165,233,.28));
            border: 1px solid rgba(255,255,255,0.15);
            color: white;
            margin-bottom: 1rem;
        }
        .hero-title {
            font-size: 2.2rem;
            font-weight: 700;
            margin-bottom: 0.4rem;
        }
        .hero-subtitle {
            color: #dce3ea;
            font-size: 1rem;
            line-height: 1.4;
        }
        .glass-card {
            border-radius: 16px;
            padding: 1rem;
            background: rgba(255,255,255,0.03);
            border: 1px solid rgba(255,255,255,0.12);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def marketing_homepage() -> None:
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-title">DataMind AI</div>
            <div class="hero-subtitle">
                AI-powered CSV analyzer chatbot for modern teams. Upload data, ask questions,
                and get instant insights with premium dashboards and export-ready outputs.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta1, cta2, cta3 = st.columns([1, 1, 2])
    with cta1:
        if st.button("Start Free", use_container_width=True):
            st.session_state.page = "Auth"
            st.rerun()
    with cta2:
        if st.button("View Product", use_container_width=True):
            st.session_state.page = "Product"
            st.rerun()
    with cta3:
        st.caption("No credit card required. Built for analysts, founders, and data teams.")

    st.markdown("### Why teams choose DataMind AI")
    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown(
            """
            <div class="glass-card">
            <b>Conversational Analytics</b><br/>
            Ask in plain English and get structured insights.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with f2:
        st.markdown(
            """
            <div class="glass-card">
            <b>Production Workflow</b><br/>
            User auth, history tracking, export, and dashboard views.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with f3:
        st.markdown(
            """
            <div class="glass-card">
            <b>Premium UI</b><br/>
            A polished interface designed for portfolio and client demos.
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Pricing")
    p1, p2, p3 = st.columns(3)
    with p1:
        st.info("**Starter**\n\n$0/mo\n\n- 3 files/day\n- Basic analytics\n- Community support")
    with p2:
        st.success("**Pro**\n\n$29/mo\n\n- Unlimited files\n- Full dashboard\n- Analysis history")
    with p3:
        st.warning("**Enterprise**\n\nCustom\n\n- Team workspace\n- SSO (roadmap)\n- Priority support")

    st.markdown("### Testimonials")
    t1, t2 = st.columns(2)
    with t1:
        st.caption(
            '"DataMind AI helped us reduce weekly reporting time from 6 hours to 45 minutes." - Growth Lead'
        )
    with t2:
        st.caption(
            '"The UI feels premium and the chat insights are perfect for quick executive summaries." - Ops Manager'
        )
    st.markdown("### Portfolio Ready")
    st.success(
        "DataMind AI includes authentication, history tracking, interactive dashboards, and AI-assisted CSV analysis."
    )


def product_overview_page() -> None:
    st.subheader("Product Walkthrough")
    st.markdown(
        "DataMind AI combines chatbot analysis, visual intelligence, and SaaS account workflows."
    )
    step1, step2, step3 = st.columns(3)
    with step1:
        st.info("**Step 1**\n\nCreate account and login")
    with step2:
        st.info("**Step 2**\n\nUpload CSV and run chat analysis")
    with step3:
        st.info("**Step 3**\n\nSave history and share insights")


def download_clean_csv(df: pd.DataFrame) -> None:
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    st.download_button(
        label="Download current dataset as CSV",
        data=csv_buffer.getvalue(),
        file_name="processed_dataset.csv",
        mime="text/csv",
    )


def auth_page() -> None:
    st.subheader("Sign in to DataMind AI")
    tab_login, tab_signup = st.tabs(["Login", "Create Account"])

    with tab_login:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login", use_container_width=True):
            ok, message, user = authenticate_user(email, password)
            if ok and user:
                st.session_state.current_user = user
                st.success(message)
                st.session_state.page = "App"
                st.rerun()
            else:
                st.error(message)

    with tab_signup:
        name = st.text_input("Full Name", key="signup_name")
        company = st.text_input("Company (optional)", key="signup_company")
        email = st.text_input("Work Email", key="signup_email")
        password = st.text_input("Password (min 8 chars)", type="password", key="signup_password")
        if st.button("Create Account", use_container_width=True):
            ok, message = create_user(name, email, password, company)
            if ok:
                st.success(message)
            else:
                st.error(message)


def render_chat(df: pd.DataFrame) -> None:
    for msg in st.session_state.messages:
        with st.chat_message(msg.role):
            st.markdown(msg.content)

    prompt = st.chat_input("Ask your question about the dataset...")
    if prompt:
        st.session_state.messages.append(ChatMessage(role="user", content=prompt))
        with st.chat_message("user"):
            st.markdown(prompt)

        provider = st.session_state.ai_provider
        if provider == "OpenAI":
            if st.session_state.openai_api_key.strip():
                response = answer_with_openai(st.session_state.openai_api_key, prompt, df)
            else:
                response = "OpenAI key missing. Add API key in sidebar or switch AI provider."
        elif provider == "Ollama (Free Local)":
            response = answer_with_ollama(prompt, df, model=st.session_state.ollama_model)
        else:
            response = None

        ollama_unavailable = bool(response) and "Could not connect to Ollama" in response
        if (
            not response
            or response.startswith("OpenAI request failed:")
            or response.startswith("Ollama request failed:")
            or ollama_unavailable
        ):
            _, response = answer_chat_query(prompt, df)
            if provider != "Local (Free)":
                if provider == "Ollama (Free Local)" and ollama_unavailable:
                    response = (
                        "Ollama is not running right now. Switched to local free analytics for this prompt.\n\n"
                        "---\n"
                        f"{response}"
                    )
                else:
                    response = f"AI provider failed. Using local free analytics fallback.\n\n---\n{response}"

        st.session_state.messages.append(ChatMessage(role="assistant", content=response))
        with st.chat_message("assistant"):
            st.markdown(response)
        if st.session_state.current_user:
            add_analysis(
                st.session_state.current_user["id"],
                st.session_state.file_name or "unknown.csv",
                prompt,
                response,
            )


def app_dashboard() -> None:
    user = st.session_state.current_user
    if not user:
        st.warning("Please login to continue.")
        st.session_state.page = "Auth"
        st.rerun()
    with st.sidebar:
        st.markdown(f"### Hello, {user['name']}")
        nav = st.radio("Navigation", ["Dashboard", "Analyzer", "History", "Account"])
        st.divider()
        st.markdown("### AI Settings")
        st.session_state.ai_provider = st.selectbox(
            "AI Provider",
            ["Local (Free)", "Ollama (Free Local)", "OpenAI"],
            index=["Local (Free)", "Ollama (Free Local)", "OpenAI"].index(st.session_state.ai_provider),
            help="Local is fully free. Ollama is free but requires local setup. OpenAI requires paid API quota.",
        )
        if st.session_state.ai_provider == "OpenAI":
            st.session_state.openai_api_key = st.text_input(
                "OpenAI API Key",
                value=st.session_state.openai_api_key,
                type="password",
                placeholder="sk-...",
                help="Stored only in this session.",
            )
        elif st.session_state.ai_provider == "Ollama (Free Local)":
            st.session_state.ollama_model = st.text_input(
                "Ollama Model",
                value=st.session_state.ollama_model,
                help="Example: llama3.1:8b",
            )
            ok, message = ollama_status()
            if ok:
                st.success(message)
            else:
                st.warning("Ollama not detected. App will auto-fallback to Local (Free) analytics.")
        if st.button("Logout", use_container_width=True):
            st.session_state.current_user = None
            st.session_state.df = None
            st.session_state.page = "Marketing"
            st.rerun()

    if nav == "Dashboard":
        st.subheader("SaaS Dashboard")
        analyses = get_user_analyses(user["id"])
        k1, k2, k3 = st.columns(3)
        k1.metric("Total Analyses", len(analyses))
        k2.metric("Last Active", datetime.now().strftime("%d %b %Y"))
        k3.metric("Plan", "Pro Trial")
        st.markdown("#### Recent activity")
        if analyses:
            st.dataframe(
                pd.DataFrame(analyses, columns=["File", "Query", "Response", "Created At"]).head(10),
                use_container_width=True,
            )
        else:
            st.info("No analyses yet. Upload a CSV and start chatting.")

    elif nav == "Analyzer":
        st.subheader("AI CSV Analyzer Workspace")
        if st.session_state.ai_provider == "OpenAI" and not st.session_state.openai_api_key.strip():
            st.warning("OpenAI selected but API key is empty. Add key in sidebar or choose a free provider.")
        if st.session_state.ai_provider == "Local (Free)":
            st.info("Using Local (Free) analytics engine. No API key or billing required.")
        if st.session_state.ai_provider == "Ollama (Free Local)":
            st.info("Using Ollama when available. If unavailable, DataMind AI auto-uses Local (Free) mode.")
        uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
        if uploaded_file is not None:
            st.session_state.df = pd.read_csv(uploaded_file)
            st.session_state.file_name = uploaded_file.name
            st.success(f"Loaded {uploaded_file.name}")

        if st.session_state.df is None:
            st.info("Upload a CSV to begin analysis.")
            return
        df = st.session_state.df
        t1, t2, t3 = st.tabs(["Chat", "Data", "Visuals"])
        with t1:
            render_chat(df)
        with t2:
            st.markdown(dataset_overview(df))
            st.dataframe(df.head(200), use_container_width=True)
            download_clean_csv(df)
        with t3:
            num_cols = df.select_dtypes(include="number").columns.tolist()
            cat_cols = df.select_dtypes(exclude="number").columns.tolist()
            if num_cols:
                hist_col = st.selectbox("Distribution Column", num_cols)
                st.plotly_chart(px.histogram(df, x=hist_col, template="plotly_dark"), use_container_width=True)
            if len(num_cols) > 1:
                scatter_x = st.selectbox("Scatter X", num_cols, key="scatter_x")
                scatter_y = st.selectbox("Scatter Y", num_cols, key="scatter_y")
                st.plotly_chart(
                    px.scatter(df, x=scatter_x, y=scatter_y, template="plotly_dark"),
                    use_container_width=True,
                )
            if cat_cols:
                cat = st.selectbox("Category Column", cat_cols)
                top_values = df[cat].astype(str).value_counts().head(10)
                chart_df = pd.DataFrame({"category": top_values.index, "count": top_values.values})
                st.plotly_chart(
                    px.bar(chart_df, x="count", y="category", orientation="h", template="plotly_dark"),
                    use_container_width=True,
                )

    elif nav == "History":
        st.subheader("Analysis History")
        analyses = get_user_analyses(user["id"], limit=100)
        if not analyses:
            st.info("No history yet.")
            return
        for file_name, query, response, created_at in analyses:
            with st.expander(f"{created_at} - {file_name}"):
                st.markdown(f"**Query:** {query}")
                st.markdown(response)
    else:
        st.subheader("Account")
        st.markdown(f"- Name: **{user['name']}**")
        st.markdown(f"- Email: **{user['email']}**")
        st.markdown(f"- Company: **{user['company'] or 'N/A'}**")
        st.markdown(f"- Joined: **{user['created_at']}**")


def main() -> None:
    init_state()
    render_global_styles()
    page = st.session_state.page
    if page == "Marketing":
        marketing_homepage()
    elif page == "Product":
        product_overview_page()
        if st.button("Go to Signup", use_container_width=True):
            st.session_state.page = "Auth"
            st.rerun()
    elif page == "Auth":
        auth_page()
    else:
        app_dashboard()


if __name__ == "__main__":
    main()
