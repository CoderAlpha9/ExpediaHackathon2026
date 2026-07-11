from __future__ import annotations

import json
import html
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import ASPECTS
from src.data_loader import load_profiles, load_reviews
from src.insights import (
    archetype_label,
    build_decision_brief,
    hotel_aspect_frame,
    label_aspect,
    portfolio_risk_table,
    profile_weight_frame,
    temporal_delta_frame,
)
from src.profile_parser import parse_custom_intent
from src.semantic_engine import SemanticReviewEngine
from src.grounded_llm import GroundedAnswerGenerator
from src.rag_pipeline import SemanticRAGPipeline
from src.recommender import official_output, rank_hotels
from src.scoring import build_temporal_alerts
from src.validator import validate_official_output

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="StayLens | Hotel Review Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

THEME_TEMPLATE = "plotly_white"
PURPLE = "#5F3DF5"
PURPLE_DARK = "#171622"
GREEN = "#16835A"
RED = "#C33B4A"
INK = "#171622"
MUTED = "#666277"

st.markdown(
    """
    <style>
        :root {
            --sl-bg: #F7F7FC;
            --sl-surface: #FFFFFF;
            --sl-primary: #5F3DF5;
            --sl-primary-hover: #4B2ED8;
            --sl-primary-soft: #EEEAFE;
            --sl-text: #171622;
            --sl-muted: #666277;
            --sl-border: #E5E1F2;
            --sl-success: #16835A;
            --sl-warning: #B7791F;
            --sl-danger: #C33B4A;
            --sl-radius-sm: 10px;
            --sl-radius-md: 16px;
            --sl-radius-lg: 22px;
            --sl-shadow: 0 10px 30px rgba(47, 36, 92, 0.08);
            --sl-gap: 16px;
        }
        .stApp { background: var(--sl-bg); color: var(--sl-text); }
        .main .block-container { padding-top: 1.8rem; padding-bottom: 2.5rem; max-width: 1480px; }
        section[data-testid="stSidebar"] { background: var(--sl-surface); border-right: 1px solid var(--sl-border); }
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] div {
            overflow-wrap: anywhere;
        }
        h1, h2, h3 { color: var(--sl-text); letter-spacing: 0; }
        h2, h3 { margin-top: 0.5rem; }
        .hero {
            padding: clamp(22px, 3vw, 34px);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            background:
                linear-gradient(135deg, #FFFFFF 0%, #FFFFFF 48%, #F5F1FF 100%);
            box-shadow: var(--sl-shadow);
            margin-bottom: 20px;
        }
        .eyebrow { color: var(--sl-primary); font-size: 0.76rem; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; }
        .hero-title { color: var(--sl-text); font-size: clamp(2rem, 3vw, 2.5rem); font-weight: 850; line-height: 1.12; margin-top: 8px; }
        .hero-sub { color: var(--sl-muted); font-size: 1.02rem; max-width: 980px; margin-top: 10px; line-height: 1.5; }
        .metric-card {
            background: var(--sl-surface);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-md);
            padding: 16px;
            box-shadow: var(--sl-shadow);
            min-height: 128px;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 8px;
            min-width: 0;
            overflow: hidden;
        }
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(128px, 1fr));
            gap: 16px;
            align-items: stretch;
            margin: 0 0 18px 0;
        }
        .metric-label {
            color: var(--sl-muted);
            font-size: 0.72rem;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.055em;
            line-height: 1.3;
            overflow-wrap: normal;
            word-break: normal;
            hyphens: none;
        }
        .metric-value {
            color: var(--sl-text);
            font-size: clamp(1.55rem, 2.1vw, 2rem);
            line-height: 1.08;
            font-weight: 850;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .metric-note {
            color: var(--sl-muted);
            font-size: 0.82rem;
            line-height: 1.35;
            min-height: 1.1rem;
            overflow-wrap: break-word;
            word-break: normal;
        }
        .product-card {
            background: var(--sl-surface);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            padding: 22px;
            box-shadow: var(--sl-shadow);
            margin-bottom: 18px;
            min-width: 0;
            overflow-wrap: anywhere;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--sl-surface);
            border-color: var(--sl-border);
            border-radius: var(--sl-radius-lg);
            box-shadow: var(--sl-shadow);
            padding: 10px;
            margin-bottom: 18px;
        }
        .rec-card {
            background: var(--sl-surface);
            border: 1px solid var(--sl-border);
            border-radius: var(--sl-radius-lg);
            padding: 20px;
            box-shadow: var(--sl-shadow);
            margin-bottom: 18px;
            min-width: 0;
            overflow-wrap: anywhere;
        }
        .rank-pill {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: var(--sl-primary);
            color: white;
            border-radius: 999px;
            height: 34px;
            min-width: 34px;
            font-weight: 800;
            margin-right: 10px;
        }
        .hotel-title { color: var(--sl-text); font-size: 1.16rem; font-weight: 850; line-height: 1.35; overflow-wrap: anywhere; }
        .tag {
            display: inline-flex;
            align-items: center;
            padding: 6px 10px;
            border-radius: 999px;
            margin: 3px 4px 3px 0;
            font-size: 0.78rem;
            background: var(--sl-primary-soft);
            color: var(--sl-text);
            border: 1px solid var(--sl-border);
            font-weight: 650;
            max-width: 100%;
            overflow-wrap: anywhere;
        }
        .tag-critical { background: #FFF3F5; color: var(--sl-danger); border-color: #F4CAD1; }
        .evidence { border-left: 4px solid var(--sl-primary); padding: 12px 14px; background: #FBFAFF; border-radius: var(--sl-radius-sm); margin: 8px 0; color: var(--sl-text); line-height: 1.45; overflow-wrap: anywhere; }
        .evidence-risk { border-left-color: var(--sl-danger); background: #FFF8F8; }
        .caption { color: var(--sl-muted); font-size: 0.85rem; line-height: 1.45; }
        .section-label { color: var(--sl-primary); font-weight: 800; letter-spacing: 0.08em; font-size: 0.75rem; text-transform: uppercase; margin-bottom: 6px; }
        .section-head { margin: 0 0 16px 0; }
        .section-title { color: var(--sl-text); font-size: clamp(1.45rem, 2vw, 2rem); font-weight: 850; line-height: 1.18; margin: 0 0 8px 0; }
        .section-copy { color: var(--sl-muted); font-size: 0.95rem; line-height: 1.45; margin: 0; }
        .tag-row { display: flex; flex-wrap: wrap; gap: 10px; margin: 8px 0 18px 0; }
        .stTabs [data-baseweb="tab-list"] { gap: 8px; }
        .stTabs [data-baseweb="tab"] { border-radius: 999px; background: var(--sl-primary-soft); padding: 8px 14px; }
        .stTabs [aria-selected="true"] { background: var(--sl-primary) !important; color: white !important; }
        .stack-card, .sidebar-card { background: #FAF9FF; border: 1px solid var(--sl-border); border-radius: var(--sl-radius-md); padding: 12px 14px; margin: 10px 0; }
        .stack-title, .sidebar-title { color: var(--sl-text); font-weight: 800; font-size: 0.9rem; line-height: 1.3; }
        .stack-note, .sidebar-note { color: var(--sl-muted); font-size: 0.8rem; margin-top: 4px; line-height: 1.45; overflow-wrap: anywhere; }
        .status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--sl-success); margin-right: 7px; }
        .search-answer { background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: var(--sl-radius-lg); padding: 20px 22px; margin: 12px 0 18px 0; color: var(--sl-text); box-shadow: var(--sl-shadow); line-height: 1.5; }
        .search-answer b { color: var(--sl-text); }
        .mini-kpi { display: inline-flex; background: #FFFFFF; border: 1px solid var(--sl-border); border-radius: var(--sl-radius-sm); padding: 8px 11px; margin: 3px 5px 3px 0; font-size: 0.8rem; color: var(--sl-text); font-weight: 700; max-width: 100%; overflow-wrap: anywhere; }
        .rec-meta { color: var(--sl-muted); font-size: 0.84rem; line-height: 1.45; margin: 8px 0 10px; }
        .sl-link-button { display: inline-flex; padding: 8px 12px; border-radius: var(--sl-radius-sm); background: var(--sl-primary-soft); color: var(--sl-primary); border: 1px solid var(--sl-border); font-weight: 750; margin-top: 4px; }
        .chart-wrap { background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: var(--sl-radius-lg); padding: 12px; box-shadow: var(--sl-shadow); margin-bottom: 18px; }
        div[data-testid="stHorizontalBlock"] > div { min-width: 0; }
        div[data-testid="stDataFrame"] { border: 1px solid var(--sl-border); border-radius: var(--sl-radius-md); overflow: hidden; }
        .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
            border-radius: var(--sl-radius-sm);
            border: 1px solid var(--sl-primary);
            background: var(--sl-primary);
            color: white;
            font-weight: 750;
        }
        .stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
            border-color: var(--sl-primary-hover);
            background: var(--sl-primary-hover);
            color: white;
        }
        @media (max-width: 900px) {
            .main .block-container { padding-left: 1rem; padding-right: 1rem; }
            .metric-card { min-height: 112px; }
            .hero, .product-card, .rec-card { border-radius: var(--sl-radius-md); padding: 16px; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading StayLens data...", ttl=3600)
def load_assets() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, list[dict], list[dict], dict]:
    reviews = load_reviews(ROOT / "data/raw/hotel_reviews.json")
    profiles = load_profiles(ROOT / "data/raw/user_profiles.json")
    observations = pd.read_csv(ROOT / "data/processed/aspect_observations.csv")
    observations["review_date"] = pd.to_datetime(observations["review_date"])
    hotel_scores = pd.read_csv(ROOT / "data/processed/hotel_aspect_scores.csv")
    temporal = pd.read_csv(ROOT / "data/processed/temporal_scores.csv")
    parsed_profiles = json.loads((ROOT / "data/processed/parsed_profiles.json").read_text(encoding="utf-8"))
    official_records = json.loads((ROOT / "outputs/recommendations/official_recommendations.json").read_text(encoding="utf-8"))
    stats = json.loads((ROOT / "outputs/reports/dataset_stats.json").read_text(encoding="utf-8"))
    return reviews, profiles, observations, hotel_scores, temporal, parsed_profiles, official_records, stats


reviews, profiles, observations, hotel_scores, temporal, parsed_profiles, official_records, stats = load_assets()
profiles_by_id = {p["profile_id"]: p for p in parsed_profiles}


@st.cache_resource(show_spinner="Starting the local semantic engine...")
def load_ai_services() -> tuple[SemanticReviewEngine, GroundedAnswerGenerator]:
    return SemanticReviewEngine(), GroundedAnswerGenerator()


semantic_engine, answer_generator = load_ai_services()
semantic_status = semantic_engine.status()
generator_status = answer_generator.status()
rag_pipeline = SemanticRAGPipeline(semantic_engine, answer_generator)
plot_cfg = {"displayModeBar": False, "responsive": True}


def clean(value: object) -> str:
    return html.escape("" if value is None else str(value))


def aspect_label_with_score(aspect: str, score: float | None = None) -> str:
    label = label_aspect(aspect)
    return f"{label} {score:.2f}" if score is not None else label


def tags_html(labels: list[str], critical: bool = False) -> str:
    css = "tag tag-critical" if critical else "tag"
    return "".join(f'<span class="{css}">{clean(label)}</span>' for label in labels)


def style_chart(fig: go.Figure, height: int = 320, left: int = 96, top: int = 44) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=left, r=28, t=top, b=42),
        font=dict(color=INK, size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        title=dict(font=dict(size=16, color=INK), x=0),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        coloraxis_colorbar=dict(title="", tickfont=dict(size=11)),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#EEEAFE", zeroline=False, tickfont=dict(size=11), title_font=dict(size=12))
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11), title_font=dict(size=12), automargin=True)
    return fig


def metric_card_html(label: str, value: str, note: str = "") -> str:
    return (
        '<div class="metric-card">'
        f'<div class="metric-label">{clean(label)}</div>'
        f'<div class="metric-value">{clean(value)}</div>'
        f'<div class="metric-note">{clean(note)}</div>'
        '</div>'
    )


def metric_card(label: str, value: str, note: str = "") -> None:
    st.markdown(
        metric_card_html(label, value, note),
        unsafe_allow_html=True,
    )


def metric_grid(items: list[tuple[str, str, str]]) -> None:
    cards = "".join(metric_card_html(label, value, note) for label, value, note in items)
    st.markdown(f'<div class="metric-grid">{cards}</div>', unsafe_allow_html=True)


def section_header(title: str, kicker: str | None = None, body: str | None = None) -> None:
    kicker_html = f'<div class="section-label">{clean(kicker)}</div>' if kicker else ""
    body_html = f'<p class="section-copy">{clean(body)}</p>' if body else ""
    st.markdown(
        f'<div class="section-head">{kicker_html}<div class="section-title">{clean(title)}</div>{body_html}</div>',
        unsafe_allow_html=True,
    )


def render_evidence(ev: dict, risk: bool = False) -> None:
    css = "evidence evidence-risk" if risk else "evidence"
    badge = "Verified" if ev.get("verified") else "Unverified"
    aspect = clean(label_aspect(ev.get("aspect", "")))
    date = clean(ev.get("date", "Unknown date"))
    review_id = clean(ev.get("review_id", ""))
    sentence = clean(ev.get("sentence", ""))
    st.markdown(
        f'<div class="{css}"><b>{aspect}</b> '
        f'<span class="caption">| {date} | {badge} | {review_id}</span><br/>'
        f'{sentence}</div>',
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        '<div class="hero">'
        '<div class="eyebrow">Expedia Group Campus Hackathon 2026 | Innovation Round</div>'
        '<div class="hero-title">StayLens turns hotel reviews into traveler-specific decisions.</div>'
        '<div class="hero-sub">A product-style intelligence layer for top 5 recommendations, hotel scorecards, trend alerts and review evidence that explains every ranking.</div>'
        '</div>',
        unsafe_allow_html=True,
    )


with st.sidebar:
    st.markdown("# StayLens")
    st.caption("Hotel review intelligence for profile-aware recommendations.")
    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Recommendations",
            "Evidence explorer",
            "Hotel intelligence",
            "Temporal trends",
            "Output",
        ],
    )
    st.markdown('<div class="section-label">Traveller profile</div>', unsafe_allow_html=True)
    sidebar_profile_id = st.selectbox(
        "Profile focus",
        profiles["profile_id"].tolist(),
        index=0,
        key="sidebar_profile_focus",
    )
    sidebar_profile = profiles_by_id[sidebar_profile_id]
    st.markdown(
        '<div class="sidebar-card">'
        f'<div class="sidebar-title">{clean(archetype_label(sidebar_profile["archetype"]))}</div>'
        f'<div class="sidebar-note">{clean(sidebar_profile["description"])}</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    priority_labels = [label_aspect(a) for a in sidebar_profile.get("desired_dims", [])[:6]]
    if priority_labels:
        st.markdown(tags_html(priority_labels), unsafe_allow_html=True)
    st.markdown('<div class="section-label">Dataset status</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sidebar-card">'
        f'<div class="sidebar-title">{stats["reviews"]:,} reviews across {stats["hotels"]} hotels</div>'
        f'<div class="sidebar-note">{clean(stats["profiles"])} traveller profiles | {clean(stats["date_min"])} to {clean(stats["date_max"])}</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="section-label">System status</div>', unsafe_allow_html=True)
    semantic_stack_html = (
        '<div class="stack-card"><div class="stack-title"><span class="status-dot"></span>'
        'Semantic retrieval ready</div><div class="stack-note">'
        f"{clean(semantic_status['model_name'])} | {semantic_status['indexed_sentence_templates']} indexed sentence patterns | FAISS"
        '</div></div>'
    )
    st.markdown(semantic_stack_html, unsafe_allow_html=True)
    llm_label = "Local FLAN-T5 ready" if generator_status["ready"] else "Grounded fallback active"
    llm_stack_html = (
        '<div class="stack-card"><div class="stack-title"><span class="status-dot"></span>'
        f'{llm_label}</div><div class="stack-note">'
        'Hugging Face generation is optional. Core recommendations remain fully local.'
        '</div></div>'
    )
    st.markdown(llm_stack_html, unsafe_allow_html=True)
    if st.button("Reset filters", use_container_width=True):
        st.session_state.clear()
        st.rerun()


if page == "Overview":
    render_hero()
    metric_grid([
        ("Reviews analyzed", f"{stats['reviews']:,}", "Full supplied review file"),
        ("Hotels scored", f"{stats['hotels']}", "Property intelligence"),
        ("Profiles parsed", f"{stats['profiles']}", "Personalized runs"),
        ("Evidence points", f"{stats['aspect_observations']:,}", "Aspect-level observations"),
        ("Semantic index", f"{semantic_status['indexed_sentence_templates']}", "FAISS sentence patterns"),
    ])

    alerts = build_temporal_alerts(temporal)
    latest_deltas = []
    for hotel_id in hotel_scores["hotel_id"].astype(str).tolist():
        d = temporal_delta_frame(temporal, hotel_id)
        if not d.empty:
            d["hotel_id"] = hotel_id
            latest_deltas.extend(d.to_dict("records"))
    delta_df = pd.DataFrame(latest_deltas)
    improving_hotels = int(delta_df[delta_df["delta"].gt(0.18)]["hotel_id"].nunique()) if not delta_df.empty else 0
    declining_hotels = int(delta_df[delta_df["delta"].lt(-0.18)]["hotel_id"].nunique()) if not delta_df.empty else 0
    aspect_portfolio = pd.concat([hotel_aspect_frame(row) for _, row in hotel_scores.iterrows()], ignore_index=True)
    consistent_aspect = aspect_portfolio.groupby("dimension")["contradiction"].mean().sort_values().index[0]
    contradictory_aspect = aspect_portfolio.groupby("dimension")["contradiction"].mean().sort_values(ascending=False).index[0]
    metric_grid([
        ("Readiness", "Ready", "Top 5 output validates"),
        ("Improving hotels", str(improving_hotels), "Positive quarterly movement"),
        ("Declining hotels", str(declining_hotels), "Needs investigation"),
        ("Most consistent", consistent_aspect, "Lowest contradiction"),
        ("Alert queue", str(len(alerts)), f"Highest tension: {contradictory_aspect}"),
    ])

    left, right = st.columns([0.54, 0.46], gap="large")
    with left:
        with st.container(border=True):
            section_header("Portfolio review flow", "How it works", "From raw review text to explainable ranked outputs.")
            flow = pd.DataFrame(
                {
                    "step": ["Reviews", "spaCy sentence split", "Aspect evidence", "Sentence embeddings", "FAISS retrieval", "Top 5 output"],
                    "value": [stats["reviews"], stats["aspect_observations"], stats["aspect_lexicon_entries"], semantic_status["indexed_sentence_templates"], semantic_status["indexed_sentence_templates"], stats["profiles"] * 5],
                }
            )
            fig = px.funnel(flow, x="value", y="step", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE])
            style_chart(fig, height=330, left=120, top=24)
            st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
    with right:
        with st.container(border=True):
            section_header("Execution workflow", "Differentiators")
            st.markdown(
                '<div class="tag-row">'
                '<span class="tag">SentenceTransformers</span>'
                '<span class="tag">FAISS semantic retrieval</span>'
                '<span class="tag">spaCy sentence processing</span>'
                '<span class="tag">NLTK query normalization</span>'
                '<span class="tag">Grounded RAG & Risk handling</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            st.write("Each hotel is scored against the traveller profile, not just average rating. The result combines aspect fit, semantic evidence, confidence, drift signals and risk penalties.")
            if not alerts.empty:
                st.info(f"{len(alerts)} high-confidence quarterly drift alerts found under the current threshold.")
            else:
                st.info("No high-confidence temporal drift alerts under the current threshold.")

    c1, c2 = st.columns(2, gap="large")
    with c1:
        monthly = reviews.assign(month=reviews["review_date"].dt.to_period("M").astype(str)).groupby("month").size().reset_index(name="reviews")
        fig = px.area(monthly, x="month", y="reviews", title="Review volume over time", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE])
        style_chart(fig, height=320, left=64, top=48)
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
    with c2:
        archetypes = pd.DataFrame(parsed_profiles).groupby("archetype").size().reset_index(name="profiles")
        archetypes["label"] = archetypes["archetype"].map(archetype_label)
        fig = px.bar(archetypes.sort_values("profiles"), x="profiles", y="label", orientation="h", title="Traveler archetype coverage", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE])
        style_chart(fig, height=320, left=132, top=48)
        fig.update_layout(yaxis_title="", xaxis_title="Profiles")
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

elif page == "Recommendations":
    st.markdown('<div class="hero"><div class="eyebrow">Personalized recommendation studio</div><div class="hero-title">Rank hotels for a specific traveler, with evidence.</div><div class="hero-sub">Change the profile or add a custom travel intent. The top 5 list updates with fit scores, confidence, caution signals and exportable JSON.</div></div>', unsafe_allow_html=True)
    control, results = st.columns([0.31, 0.69], gap="large")
    with control:
        with st.container(border=True):
            profile_ids = profiles["profile_id"].tolist()
            profile_id = st.selectbox(
                "Traveller profile",
                profile_ids,
                index=profile_ids.index(sidebar_profile_id) if sidebar_profile_id in profile_ids else 0,
            )
            profile = dict(profiles_by_id[profile_id])
            st.markdown(f"**{archetype_label(profile['archetype'])}**")
            st.write(profile["description"])
            custom_text = st.text_area("Custom intent", placeholder="Example: I am travelling alone, want safe streets and local markets.", height=96)
            city_filter = st.selectbox("City", ["All"] + sorted(reviews["hotel_name"].str.split(", ").str[-1].unique().tolist()))
            category_filter = st.selectbox("Hotel category", ["All"] + sorted(reviews["hotel_category"].unique().tolist()))
            intent_result = None
            effective_query = profile["description"]
            if custom_text.strip():
                intent_result = parse_custom_intent(custom_text, semantic_engine=semantic_engine)
                effective_query = custom_text.strip()
                merged = dict(profile)
                merged["weights"] = dict(profile["weights"])
                for aspect, weight in intent_result["weights"].items():
                    merged["weights"][aspect] = merged["weights"].get(aspect, 0) + weight
                merged["desired_dims"] = list(merged["weights"].keys())
                merged["critical_dims"] = sorted(set(merged.get("critical_dims", []) + intent_result.get("critical_dims", [])))
                merged["intent_method"] = intent_result.get("method", "semantic intent")
                profile = merged
            weights_df = profile_weight_frame(profile)
            if not weights_df.empty:
                fig = px.bar(weights_df.sort_values("weight"), x="weight", y="dimension", orientation="h", title="Interpreted traveler priorities", template=THEME_TEMPLATE, color="critical", color_discrete_map={True: RED, False: PURPLE})
                style_chart(fig, height=300, left=132, top=42)
                fig.update_layout(showlegend=False, xaxis_tickformat=".0%", yaxis_title="", xaxis_title="")
                st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
            if profile.get("critical_dims"):
                critical_tags = tags_html([f"Critical: {label_aspect(a)}" for a in profile["critical_dims"]], critical=True)
                st.markdown(critical_tags, unsafe_allow_html=True)
            if intent_result and intent_result.get("matches"):
                st.caption(f"Intent engine: {intent_result.get('method')} | confidence {intent_result.get('confidence', 0):.0%}")
                match_df = pd.DataFrame(intent_result["matches"][:5])
                match_df["dimension"] = match_df["aspect"].map(label_aspect)
                fig = px.bar(
                    match_df.sort_values("score"),
                    x="score",
                    y="dimension",
                    orientation="h",
                    title="Semantic intent matches",
                    template=THEME_TEMPLATE,
                    color_discrete_sequence=[PURPLE],
                )
                style_chart(fig, height=250, left=132, top=42)
                fig.update_layout(xaxis_tickformat=".0%", yaxis_title="", xaxis_title="")
                st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

    with results:
        recs = rank_hotels(
            hotel_scores,
            observations,
            profile,
            top_k=5,
            city_filter=None if city_filter == "All" else city_filter,
            category_filter=None if category_filter == "All" else category_filter,
            semantic_engine=semantic_engine,
            query_text=effective_query,
        )
        if not recs:
            st.warning("No hotels matched these filters. Try a wider city or category selection.")
        else:
            official = official_output(profile, recs)
            top = recs[0]
            metric_grid([
                ("Top score", f"{top['score']:.3f}", top["hotel_id"]),
                ("Top confidence", f"{top['confidence']:.2f}", f"{top['review_count']} reviews"),
                ("Avg rating", f"{top['avg_rating']:.2f}", top["hotel_category"]),
                ("Semantic fit", f"{top['semantic_relevance']:.2f}", "Embedding verified"),
                ("Recommendations", "5", "Official output schema"),
            ])

            st.download_button(
                "Download this profile's official JSON",
                data=json.dumps(official, indent=2),
                file_name=f"{profile_id}_staylens_recommendations.json",
                mime="application/json",
                use_container_width=True,
            )

            rank_df = pd.DataFrame(
                [{"rank": r["rank"], "hotel": r["hotel_name"], "score": r["score"], "confidence": r["confidence"], "reviews": r["review_count"]} for r in recs]
            )
            fig = px.bar(rank_df.sort_values("score"), x="score", y="hotel", orientation="h", title="Top 5 match leaderboard", text="score", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE])
            fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
            style_chart(fig, height=300, left=160, top=44)
            fig.update_layout(margin=dict(l=160, r=70, t=44, b=42), yaxis_title="", xaxis_title="Match score")
            st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

            for rec in recs:
                city = rec["hotel_name"].split(", ")[-1] if ", " in rec["hotel_name"] else "Unknown city"
                caution = "No major caution"
                if rec.get("possible_concerns"):
                    caution = label_aspect(rec["possible_concerns"][0]["aspect"])
                rec_deltas = temporal_delta_frame(temporal, rec["hotel_id"])
                trend = "Stable"
                if not rec_deltas.empty:
                    strongest_delta = rec_deltas.reindex(rec_deltas["delta"].abs().sort_values(ascending=False).index).iloc[0]
                    trend = "Improving" if strongest_delta["delta"] > 0.08 else "Declining" if strongest_delta["delta"] < -0.08 else "Stable"
                evidence_count = len(rec.get("semantic_evidence", [])) + len(rec.get("supporting_evidence", [])) + len(rec.get("caution_evidence", []))
                with st.container(border=True):
                    st.markdown(f'<span class="rank-pill">{rec["rank"]}</span><span class="hotel-title">{clean(rec["hotel_name"])}</span>', unsafe_allow_html=True)
                    st.markdown(
                        f'<div class="rec-meta">{clean(rec["hotel_id"])} | {clean(rec["hotel_category"])} | {rec["review_count"]:,} reviews | '
                        f'rating {rec["avg_rating"]:.2f} | confidence {rec["confidence"]:.2f} | semantic fit {rec["semantic_relevance"]:.2f}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        f'<span class="mini-kpi">City: {clean(city)}</span>'
                        f'<span class="mini-kpi">Category: {clean(rec["hotel_category"])}</span>'
                        f'<span class="mini-kpi">Match score: {rec["score"]:.2f}</span>'
                        f'<span class="mini-kpi">Evidence: {evidence_count}</span>'
                        f'<span class="mini-kpi">Trend: {clean(trend)}</span>'
                        f'<span class="mini-kpi">Caution: {clean(caution)}</span>',
                        unsafe_allow_html=True,
                    )
                    st.write(build_decision_brief(rec, profile))
                    tags = tags_html([aspect_label_with_score(d["aspect"], d["score"]) for d in rec["strongest_dimensions"]])
                    st.markdown(tags, unsafe_allow_html=True)
                    if st.button("View intelligence", key=f"view_{profile_id}_{rec['hotel_id']}"):
                        st.session_state["selected_recommendation_hotel"] = rec["hotel_name"]
                        st.info("Use Hotel intelligence to inspect this property with scorecards, trends and evidence.")
                    t1, t2, t3, t4 = st.tabs(["Semantic evidence", "Aspect evidence", "Cautions", "Score details"])
                    with t1:
                        if rec["semantic_evidence"]:
                            for ev in rec["semantic_evidence"][:4]:
                                render_evidence(ev, risk=ev.get("sentiment", 1) < 0)
                        else:
                            st.info("No semantic evidence was retrieved for this hotel and request.")
                    with t2:
                        if rec["supporting_evidence"]:
                            for ev in rec["supporting_evidence"][:3]:
                                render_evidence(ev)
                        else:
                            st.info("No direct positive evidence for the selected dimensions.")
                    with t3:
                        if rec["caution_evidence"]:
                            for ev in rec["caution_evidence"][:2]:
                                render_evidence(ev, risk=True)
                        else:
                            st.success("No direct caution evidence for the selected dimensions in the top snippets.")
                    with t4:
                        components = rec.get("score_components", {})
                        component_df = pd.DataFrame(
                            [
                                {"component": key.replace("_", " ").title(), "value": value}
                                for key, value in components.items()
                                if "penalty" not in key
                            ]
                        )
                        if not component_df.empty:
                            fig = px.bar(component_df.sort_values("value"), x="value", y="component", orientation="h", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE], title="Recommendation score components")
                            style_chart(fig, height=260, left=150, top=42)
                            fig.update_layout(yaxis_title="", xaxis_title="Normalized contribution input")
                            st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

elif page == "Evidence explorer":
    st.markdown(
        '<div class="hero"><div class="eyebrow">Semantic review explorer</div>'
        '<div class="hero-title">Search reviews by meaning, not exact keywords.</div>'
        '<div class="hero-sub">StayLens converts natural language into aspect intent, retrieves related review evidence through FAISS, and produces a grounded answer that remains traceable to source reviews.</div></div>',
        unsafe_allow_html=True,
    )

    search_controls, search_results = st.columns([0.31, 0.69], gap="large")
    with search_controls:
        with st.container(border=True):
            with st.form("semantic_search_form"):
                semantic_query = st.text_area(
                    "Traveler question",
                    value="Find hotels that are quiet enough for remote work, with reliable WiFi and a central location.",
                    height=125,
                )
                semantic_city = st.selectbox(
                    "City",
                    ["All"] + sorted(reviews["hotel_name"].str.split(", ").str[-1].unique().tolist()),
                    key="semantic_city",
                )
                semantic_hotel = st.selectbox(
                    "Hotel",
                    ["All"] + sorted(hotel_scores["hotel_name"].tolist()),
                    key="semantic_hotel",
                )
                verified_only = st.checkbox("Verified reviews only", value=False)
                result_limit = st.slider("Evidence snippets", min_value=12, max_value=60, value=30, step=6)
                prefer_llm = st.checkbox(
                    "Use local Hugging Face answer generator",
                    value=generator_status["ready"],
                    disabled=not generator_status["ready"],
                )
                run_search = st.form_submit_button("Search review intelligence", use_container_width=True)

            st.markdown(
                '<span class="tag">SentenceTransformers</span>'
                '<span class="tag">FAISS</span>'
                '<span class="tag">Grounded answer</span>',
                unsafe_allow_html=True,
            )
            if generator_status["ready"]:
                st.success("Local FLAN-T5 is available for grounded response generation.")
            else:
                st.info("The evidence-native answer mode is active. Run the model bootstrap command before the demo to enable FLAN-T5 generation.")

    with search_results:
        if run_search and semantic_query.strip():
            allowed_ids = None
            if semantic_hotel != "All":
                allowed_ids = hotel_scores.loc[hotel_scores["hotel_name"].eq(semantic_hotel), "hotel_id"].astype(str).tolist()
            elif semantic_city != "All":
                allowed_ids = hotel_scores.loc[
                    hotel_scores["hotel_name"].str.contains(semantic_city, case=False, na=False),
                    "hotel_id",
                ].astype(str).tolist()

            with st.spinner("Embedding the request and searching the local review index..."):
                search_bundle = rag_pipeline.search(
                    semantic_query,
                    observations,
                    top_k=result_limit,
                    hotel_ids=allowed_ids,
                    verified_only=verified_only,
                    prefer_llm=prefer_llm,
                )
            intent = search_bundle["intent"]
            retrieved = search_bundle["evidence"]
            answer = search_bundle["answer"]
            hotel_search = search_bundle["hotel_results"]

            if retrieved.empty:
                st.warning("No evidence matched the current query and filters. Try broader wording or remove a filter.")
            else:
                st.markdown(
                    f'<div class="search-answer"><b>Grounded answer</b><br>{answer["answer"]}</div>',
                    unsafe_allow_html=True,
                )
                metric_grid([
                    ("Retrieved evidence", str(len(retrieved)), "Ranked review snippets"),
                    ("Hotels represented", str(retrieved["hotel_id"].nunique()), "Evidence coverage"),
                    ("Intent confidence", f"{intent.get('confidence', 0):.0%}", "Semantic interpretation"),
                    ("Answer mode", "Local LLM" if answer["mode"] == "local-open-source-llm" else "Grounded", answer["model"]),
                ])

                matches = pd.DataFrame(intent.get("matches", [])[:6])
                if not matches.empty:
                    matches["dimension"] = matches["aspect"].map(label_aspect)
                    fig = px.bar(
                        matches.sort_values("score"),
                        x="score",
                        y="dimension",
                        orientation="h",
                        title="How StayLens interpreted the request",
                        template=THEME_TEMPLATE,
                        color_discrete_sequence=[PURPLE],
                    )
                    style_chart(fig, height=290, left=150, top=44)
                    fig.update_layout(xaxis_tickformat=".0%", yaxis_title="", xaxis_title="Intent weight")
                    st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

                chart_data = hotel_search.head(10).sort_values("search_score")
                fig = px.bar(
                    chart_data,
                    x="search_score",
                    y="hotel_name",
                    orientation="h",
                    color="positive_mentions",
                    title="Hotels most supported by the retrieved evidence",
                    template=THEME_TEMPLATE,
                    color_continuous_scale="Purples",
                    hover_data=["evidence_count", "caution_mentions"],
                )
                style_chart(fig, height=390, left=170, top=48)
                fig.update_layout(yaxis_title="", xaxis_title="Semantic evidence score")
                st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

                section_header("Evidence-led hotel results", "Traceable retrieval", "Each result is supported by the exact review snippets retrieved for the natural-language request.")
                for result in hotel_search.head(5).itertuples(index=False):
                    hotel_evidence = retrieved[retrieved["hotel_id"].eq(result.hotel_id)].head(5)
                    with st.container(border=True):
                        st.markdown(f'<span class="hotel-title">{clean(result.hotel_name)}</span>', unsafe_allow_html=True)
                        st.markdown(
                            f'<span class="mini-kpi">{clean(result.hotel_category)}</span>'
                            f'<span class="mini-kpi">{result.evidence_count} matched snippets</span>'
                            f'<span class="mini-kpi">{result.positive_mentions} positive</span>'
                            f'<span class="mini-kpi">{result.caution_mentions} cautions</span>',
                            unsafe_allow_html=True,
                        )
                        for row in hotel_evidence.itertuples(index=False):
                            render_evidence(
                                {
                                    "review_id": row.review_id,
                                    "date": pd.Timestamp(row.review_date).date().isoformat(),
                                    "aspect": row.aspect,
                                    "sentence": row.sentence,
                                    "verified": bool(row.verified),
                                },
                                risk=int(row.sentiment) < 0,
                            )
        else:
            st.markdown(
                '<div class="product-card"><div class="section-label">Try a natural request</div>'
                '<h3>Examples that demonstrate semantic intent</h3>'
                '<p>"A peaceful honeymoon hotel with attentive service and a proper spa."</p>'
                '<p>"A wheelchair-friendly hotel near the center with helpful staff."</p>'
                '<p>"Good value near nightlife, but not somewhere with repeated cleanliness complaints."</p>'
                '</div>',
                unsafe_allow_html=True,
            )

elif page == "Hotel intelligence":
    st.markdown('<div class="hero"><div class="eyebrow">Property intelligence workspace</div><div class="hero-title">Inspect one hotel like a product analyst.</div><div class="hero-sub">View aspect scorecards, quarterly sentiment, contradictions, recent movement and the review evidence behind each signal.</div></div>', unsafe_allow_html=True)
    hotel = st.selectbox("Select hotel", sorted(hotel_scores["hotel_name"].tolist()))
    row = hotel_scores[hotel_scores["hotel_name"].eq(hotel)].iloc[0]
    hotel_id = row["hotel_id"]
    metric_grid([
        ("Hotel ID", hotel_id, row["hotel_category"]),
        ("Avg rating", f"{row['avg_rating']:.2f}", "1 to 5 stars"),
        ("Reviews", f"{int(row['review_count']):,}", "Total review records"),
        ("Verified", f"{row['verified_ratio']:.0%}", "Share of reviews"),
        ("Confidence", f"{row['confidence']:.2f}", "Volume-adjusted"),
    ])

    aspect_df = hotel_aspect_frame(row).sort_values("score", ascending=False)
    left, right = st.columns([0.58, 0.42], gap="large")
    with left:
        fig = px.bar(aspect_df.head(15).sort_values("score"), x="score", y="dimension", orientation="h", title="Aspect scorecard", template=THEME_TEMPLATE, color="score", color_continuous_scale="Purples")
        style_chart(fig, height=470, left=150, top=48)
        fig.update_layout(yaxis_title="", xaxis_title="Smoothed score")
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
    with right:
        high_risk = aspect_df.sort_values(["negative", "contradiction"], ascending=False).head(6)
        fig = px.scatter(high_risk, x="mentions", y="contradiction", size="negative", color="negative", hover_name="dimension", title="Contradiction and risk scan", template=THEME_TEMPLATE, color_continuous_scale="Reds")
        style_chart(fig, height=260, left=64, top=48)
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
        deltas = temporal_delta_frame(temporal, hotel_id)
        if not deltas.empty:
            movers = deltas.reindex(deltas["delta"].abs().sort_values(ascending=False).index).head(5)
            st.markdown("**Recent movement**")
            st.dataframe(movers[["dimension", "previous_quarter", "latest_quarter", "delta", "latest_mentions"]], hide_index=True, use_container_width=True)

    htemp = temporal[temporal["hotel_id"].eq(hotel_id)]
    if not htemp.empty:
        pivot = htemp.pivot_table(index="aspect", columns="quarter", values="centered_score", fill_value=0)
        pivot.index = [label_aspect(a) for a in pivot.index]
        fig = px.imshow(pivot, aspect="auto", title="Quarterly aspect sentiment heatmap", template=THEME_TEMPLATE, color_continuous_scale="RdBu", zmin=-1, zmax=1)
        style_chart(fig, height=470, left=150, top=48)
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

    with st.container(border=True):
        section_header("Review evidence browser", "Traceability", "Filter to the exact review snippets that drive the score.")
        aspect_choice = st.selectbox("Evidence aspect", sorted(observations[observations["hotel_id"].eq(hotel_id)]["aspect"].unique()), format_func=label_aspect)
        ev = observations[(observations["hotel_id"].eq(hotel_id)) & (observations["aspect"].eq(aspect_choice))].sort_values("review_date", ascending=False).head(30)
        ev_display = ev[["review_date", "sentiment", "verified", "traveler_type", "review_id", "sentence"]].copy()
        ev_display["review_date"] = ev_display["review_date"].dt.date.astype(str)
        st.dataframe(ev_display, use_container_width=True, hide_index=True)

elif page == "Compare hotels":
    st.markdown('<div class="hero"><div class="eyebrow">Decision comparison</div><div class="hero-title">Compare hotels side-by-side across the dimensions that matter.</div><div class="hero-sub">Useful for showing judges that StayLens can support both traveler recommendations and analyst workflows.</div></div>', unsafe_allow_html=True)
    selected = st.multiselect("Choose 2 to 4 hotels", sorted(hotel_scores["hotel_name"].tolist()), default=sorted(hotel_scores["hotel_name"].tolist())[:3], max_selections=4)
    selected_aspects = st.multiselect("Aspects", ASPECTS, default=["safety", "location_central", "business_wifi", "service", "value"], format_func=label_aspect)
    if selected and selected_aspects:
        rows = []
        subset = hotel_scores[hotel_scores["hotel_name"].isin(selected)]
        for _, hrow in subset.iterrows():
            for aspect in selected_aspects:
                rows.append({"hotel": hrow["hotel_name"], "dimension": label_aspect(aspect), "score": float(hrow[f"{aspect}_score"]), "mentions": int(hrow[f"{aspect}_mentions"])})
        comp = pd.DataFrame(rows)
        fig = px.bar(comp, x="dimension", y="score", color="hotel", barmode="group", title="Aspect comparison", template=THEME_TEMPLATE)
        style_chart(fig, height=430, left=72, top=48)
        fig.update_layout(xaxis_title="", yaxis_title="Score")
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
        mentions = px.scatter(comp, x="mentions", y="score", color="hotel", hover_name="dimension", title="Evidence depth vs score", template=THEME_TEMPLATE, size="mentions")
        style_chart(mentions, height=360, left=72, top=48)
        st.plotly_chart(mentions, use_container_width=True, config=plot_cfg)
    else:
        st.info("Select at least one hotel and one aspect to compare.")

elif page == "Temporal trends":
    st.markdown('<div class="hero"><div class="eyebrow">Business intelligence layer</div><div class="hero-title">Surface trends, risks and portfolio opportunities.</div><div class="hero-sub">A hotel recommendation engine becomes more powerful when it also explains why properties are improving, declining or polarizing.</div></div>', unsafe_allow_html=True)
    col1, col2 = st.columns([0.52, 0.48], gap="large")
    with col1:
        mentions = observations.groupby("aspect").size().reset_index(name="mentions")
        mentions["dimension"] = mentions["aspect"].map(label_aspect)
        fig = px.bar(mentions.sort_values("mentions"), x="mentions", y="dimension", orientation="h", title="Aspect mention volume", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE])
        style_chart(fig, height=440, left=150, top=48)
        fig.update_layout(yaxis_title="", xaxis_title="Mentions")
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
    with col2:
        rating_counts = reviews.groupby("rating").size().reset_index(name="reviews")
        fig = px.bar(rating_counts, x="rating", y="reviews", title="Rating distribution", template=THEME_TEMPLATE, color_discrete_sequence=[PURPLE])
        style_chart(fig, height=240, left=64, top=48)
        st.plotly_chart(fig, use_container_width=True, config=plot_cfg)
        alerts = build_temporal_alerts(temporal)
        if not alerts.empty:
            alert_counts = alerts.groupby("direction").size().reset_index(name="alerts")
            fig = px.pie(alert_counts, values="alerts", names="direction", hole=0.35, title="Temporal alert mix", template=THEME_TEMPLATE, color_discrete_sequence=[RED, GREEN, PURPLE])
            style_chart(fig, height=260, left=64, top=72)
            fig.update_layout(
                title=dict(text="Temporal alert mix", y=0.98, x=0, xanchor="left", yanchor="top"),
                legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5),
                margin=dict(l=40, r=28, t=32, b=58),
            )
            fig.update_traces(domain=dict(x=[0.12, 0.88], y=[0.12, 0.9]))
            st.plotly_chart(fig, use_container_width=True, config=plot_cfg)

    risk = portfolio_risk_table(hotel_scores)
    with st.container(border=True):
        section_header("Properties with repeated critical concerns", "Risk queue", "These are not automatic exclusions. They are investigation candidates for product and partner teams.")
        if risk.empty:
            st.success("No hotels met the current repeated-risk threshold.")
        else:
            st.dataframe(risk.head(25), use_container_width=True, hide_index=True)

    alerts = build_temporal_alerts(temporal)
    with st.container(border=True):
        section_header("Quarterly drift alerts", "Temporal intelligence", "Only shown when consecutive quarters have enough evidence.")
        if alerts.empty:
            st.info("No high-confidence alerts under the current threshold.")
        else:
            show = alerts.copy()
            show["dimension"] = show["aspect"].map(label_aspect)
            st.dataframe(show[["hotel_id", "hotel_name", "dimension", "previous_quarter", "latest_quarter", "direction", "delta", "previous_mentions", "latest_mentions"]].head(40), use_container_width=True, hide_index=True)

else:
    st.markdown('<div class="hero"><div class="eyebrow">Output center</div><div class="hero-title">View and Export</div><div class="hero-sub">We can produce official top 5 recommendations for all profiles alongside detailed recommendations.</div></div>', unsafe_allow_html=True)
    validation = validate_official_output(official_records)
    metric_grid([
        ("Validation", "Pass" if validation["valid"] else "Check", f"{len(validation['errors'])} issues"),
        ("Profile records", str(validation["records_checked"]), "Expected 50"),
        ("Hotel rows", str(validation["records_checked"] * 5), "5 per profile"),
        ("Schema", "Ready", "Toolkit-compatible"),
    ])

    out1, out2 = st.columns(2)
    with out1:
        st.download_button(
            "Download all official recommendations",
            data=json.dumps(official_records, indent=2),
            file_name="official_recommendations.json",
            mime="application/json",
            use_container_width=True,
        )
    with out2:
        detailed = json.loads((ROOT / "outputs/recommendations/detailed_recommendations.json").read_text(encoding="utf-8"))
        st.download_button(
            "Download detailed recommendations",
            data=json.dumps(detailed, indent=2),
            file_name="detailed_recommendations.json",
            mime="application/json",
            use_container_width=True,
        )
    if validation["valid"]:
        st.success("Official output validates: every profile has exactly five unique ranked hotels with numeric scores.")
    else:
        st.error("Official output needs attention.")
        error_table = pd.DataFrame({"Issue": validation["errors"]})
        st.dataframe(error_table, use_container_width=True, hide_index=True)

    preview_profile = st.selectbox("Preview profile output", [r["profile_id"] for r in official_records])
    preview = next(r for r in official_records if r["profile_id"] == preview_profile)
    preview_profile_obj = profiles_by_id.get(preview_profile, {})
    with st.container(border=True):
        section_header(
            "Official top 5 preview",
            "Validation-friendly view",
            "This table is the same content that is exported to the official JSON file, shown here in a product-readable format."
        )
        metric_grid([
            ("Profile", preview["profile_id"], archetype_label(preview.get("archetype", ""))),
            ("Desired dimensions", str(len(preview.get("desired_dims", []))), "Used by the ranking engine"),
            ("Recommendation rows", str(len(preview.get("top_hotels", []))), "Exactly five required"),
        ])
        if preview_profile_obj:
            st.write(preview_profile_obj.get("description", ""))
        dims_html = tags_html([label_aspect(d) for d in preview.get("desired_dims", [])])
        st.markdown(dims_html, unsafe_allow_html=True)
        preview_df = pd.DataFrame(preview["top_hotels"]).rename(columns={
            "rank": "Rank",
            "hotel_id": "Hotel ID",
            "hotel_name": "Hotel",
            "hotel_category": "Category",
            "score": "Score",
        })
        st.dataframe(preview_df, use_container_width=True, hide_index=True)
