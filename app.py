"""CareerVector AI System — Streamlit application."""

from __future__ import annotations

import json
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from careervector.analyzer import analyze
from careervector.models import Recommendation
from careervector.text_extractor import extract_text, validate_text

st.set_page_config(
    page_title="CareerVector AI",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

REC_COLORS = {
    Recommendation.STRONG_APPLY: "#22C55E",
    Recommendation.APPLY: "#84CC16",
    Recommendation.APPLY_WITH_GAPS: "#EAB308",
    Recommendation.UPSKILL_FIRST: "#F97316",
    Recommendation.PASS: "#EF4444",
}


def inject_css() -> None:
    st.markdown(
        """
        <style>
        .main-header {
            font-size: 2.4rem;
            font-weight: 700;
            background: linear-gradient(90deg, #6366F1, #A855F7);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
        }
        .sub-header { color: #94A3B8; font-size: 1.05rem; margin-bottom: 1.5rem; }
        .metric-card {
            background: linear-gradient(135deg, #1E293B 0%, #334155 100%);
            border-radius: 12px;
            padding: 1.2rem;
            border: 1px solid #334155;
        }
        .rec-badge {
            display: inline-block;
            padding: 0.5rem 1.2rem;
            border-radius: 999px;
            font-weight: 700;
            font-size: 1.1rem;
        }
        div[data-testid="stMetric"] {
            background: #1E293B;
            padding: 1rem;
            border-radius: 10px;
            border: 1px solid #334155;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def score_gauge(score: float) -> go.Figure:
    color = "#22C55E" if score >= 70 else "#EAB308" if score >= 50 else "#EF4444"
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%", "font": {"size": 42, "color": "#F8FAFC"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#64748B"},
                "bar": {"color": color},
                "bgcolor": "#1E293B",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": "#450A0A"},
                    {"range": [50, 70], "color": "#422006"},
                    {"range": [70, 100], "color": "#052E16"},
                ],
            },
            title={"text": "Overall Match Score", "font": {"color": "#94A3B8"}},
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=280,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig


def category_radar(categories) -> go.Figure:
    names = [c.name for c in categories]
    scores = [c.score for c in categories]
    fig = go.Figure(
        data=go.Scatterpolar(
            r=scores + [scores[0]],
            theta=names + [names[0]],
            fill="toself",
            fillcolor="rgba(99, 102, 241, 0.35)",
            line=dict(color="#6366F1", width=2),
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="#334155"),
            bgcolor="#1E293B",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=360,
        margin=dict(l=40, r=40, t=30, b=30),
        showlegend=False,
    )
    return fig


def category_bar(categories) -> go.Figure:
    df = pd.DataFrame(
        {
            "Category": [c.name for c in categories],
            "Score": [c.score for c in categories],
            "Weight": [f"{int(c.weight * 100)}%" for c in categories],
        }
    )
    fig = px.bar(
        df,
        x="Score",
        y="Category",
        orientation="h",
        color="Score",
        color_continuous_scale=["#EF4444", "#EAB308", "#22C55E"],
        range_color=[0, 100],
        text="Score",
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=320,
        coloraxis_showscale=False,
        xaxis=dict(range=[0, 110], gridcolor="#334155"),
        yaxis=dict(gridcolor="#334155"),
        font=dict(color="#F8FAFC"),
    )
    return fig


def skill_heatmap(skill_matches) -> go.Figure | None:
    jd_skills = [s for s in skill_matches if s.in_job_description][:20]
    if not jd_skills:
        return None

    rows = []
    for s in jd_skills:
        rows.append(
            {
                "Skill": s.skill,
                "In Resume": 1 if s.in_resume else 0,
                "Importance": round(s.importance, 2),
                "Status": "Matched" if s.in_resume else "Missing",
            }
        )
    df = pd.DataFrame(rows)
    fig = px.bar(
        df,
        x="Importance",
        y="Skill",
        color="Status",
        color_discrete_map={"Matched": "#22C55E", "Missing": "#EF4444"},
        orientation="h",
        title="JD Skills — Match Status (by importance)",
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=max(300, len(rows) * 28),
        font=dict(color="#F8FAFC"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    return fig


def read_input(label: str, key_prefix: str) -> str | None:
    tab_upload, tab_paste = st.tabs(["Upload file", "Paste text"])

    with tab_upload:
        uploaded = st.file_uploader(
            f"{label} file",
            type=["pdf", "docx", "txt", "md"],
            key=f"{key_prefix}_upload",
        )
        if uploaded:
            try:
                text = extract_text(uploaded.read(), uploaded.name)
                st.success(f"Extracted {len(text):,} characters from `{uploaded.name}`")
                return validate_text(text, label)
            except Exception as exc:
                st.error(str(exc))
                return None

    with tab_paste:
        pasted = st.text_area(
            f"Or paste {label.lower()}",
            height=220,
            placeholder=f"Paste your {label.lower()} here…",
            key=f"{key_prefix}_paste",
        )
        if pasted and pasted.strip():
            try:
                return validate_text(pasted, label, min_chars=80)
            except Exception as exc:
                st.error(str(exc))
                return None

    return None


def render_results(result) -> None:
    rec_color = REC_COLORS.get(result.recommendation, "#6366F1")

    st.markdown("---")
    st.markdown("## Analysis Results")

    col_gauge, col_rec, col_meta = st.columns([1.2, 1.3, 1])

    with col_gauge:
        st.plotly_chart(score_gauge(result.overall_score), use_container_width=True)

    with col_rec:
        st.markdown(
            f'<p class="rec-badge" style="background:{rec_color}22;color:{rec_color};'
            f'border:2px solid {rec_color};">{result.recommendation.value}</p>',
            unsafe_allow_html=True,
        )
        st.markdown(f"**Confidence:** {result.confidence}%")
        st.info(result.summary)

    with col_meta:
        m1, m2 = st.columns(2)
        m1.metric("Matched Skills", len(result.matched_skills))
        m2.metric("Missing Skills", len(result.missing_skills))
        m1.metric("Semantic Fit", f"{result.semantic_similarity:.1f}%")
        m2.metric("JD Skills Found", result.metadata.get("jd_skill_count", 0))

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.plotly_chart(category_radar(result.category_scores), use_container_width=True)
    with chart_col2:
        st.plotly_chart(category_bar(result.category_scores), use_container_width=True)

    detail_tab1, detail_tab2, detail_tab3, detail_tab4 = st.tabs(
        ["Strengths & Gaps", "Category Breakdown", "Skill Matrix", "Action Plan"]
    )

    with detail_tab1:
        s_col, g_col = st.columns(2)
        with s_col:
            st.markdown("### Strengths")
            for item in result.strengths:
                st.markdown(f"- {item}")
        with g_col:
            st.markdown("### Missing Skills (priority order)")
            if result.missing_skills:
                for skill in result.missing_skills:
                    st.markdown(f"- `{skill}`")
            else:
                st.success("No critical skill gaps detected.")

    with detail_tab2:
        for cat in result.category_scores:
            st.markdown(f"**{cat.name}** — {cat.score:.1f}% (weight {int(cat.weight * 100)}%)")
            st.caption(cat.details)
            st.progress(min(cat.score / 100, 1.0))

    with detail_tab3:
        heatmap = skill_heatmap(result.skill_matches)
        if heatmap:
            st.plotly_chart(heatmap, use_container_width=True)
        else:
            st.warning("No structured skills detected in the job description.")

        if result.matched_skills:
            st.markdown("**All matched skills:**")
            st.write(", ".join(f"`{s}`" for s in result.matched_skills))

    with detail_tab4:
        st.markdown("### Recommended Next Steps")
        for i, action in enumerate(result.action_items, 1):
            st.markdown(f"{i}. {action}")
        st.markdown("### Experience Alignment")
        st.write(result.experience_alignment)

    st.markdown("---")
    report = result.to_dict()
    report["generated_at"] = datetime.now().isoformat()
    st.download_button(
        label="Download JSON Report",
        data=json.dumps(report, indent=2),
        file_name=f"careervector_report_{datetime.now():%Y%m%d_%H%M%S}.json",
        mime="application/json",
    )


def main() -> None:
    inject_css()

    st.markdown('<p class="main-header">CareerVector AI System</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Advanced resume ↔ job description fit analysis · AI-powered skill matching</p>',
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown("### How it works")
        st.markdown(
            """
            1. Upload or paste your **resume**
            2. Upload or paste the **job description**
            3. Get a weighted **match score**
            4. Review **strengths**, **gaps**, and **apply/pass** guidance
            """
        )
        st.markdown("---")
        st.markdown("**Scoring weights**")
        st.markdown("- Technical skills: 40%")
        st.markdown("- Semantic fit: 25%")
        st.markdown("- Experience: 15%")
        st.markdown("- Education/certs: 10%")
        st.markdown("- Soft skills: 10%")
        st.markdown("---")
        st.caption("Powered by TF-IDF semantic matching, skill taxonomy, and fuzzy extraction.")

    col_resume, col_jd = st.columns(2)

    with col_resume:
        st.markdown("### Resume")
        resume_text = read_input("Resume", "resume")

    with col_jd:
        st.markdown("### Job Description")
        jd_text = read_input("Job Description", "jd")

    analyze_clicked = st.button("Analyze Fit", type="primary", use_container_width=True)

    if analyze_clicked:
        if not resume_text or not jd_text:
            st.warning("Please provide both a resume and a job description.")
            return

        with st.spinner("Running NLP analysis…"):
            try:
                result = analyze(resume_text, jd_text)
                st.session_state["last_result"] = result
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")
                return

    if "last_result" in st.session_state:
        render_results(st.session_state["last_result"])


if __name__ == "__main__":
    main()
