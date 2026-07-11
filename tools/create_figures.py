from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

reviews = pd.read_json(ROOT / "data/raw/hotel_reviews.json")
reviews["review_date"] = pd.to_datetime(reviews["review_date"])
obs = pd.read_csv(ROOT / "data/processed/aspect_observations.csv")
hotel_scores = pd.read_csv(ROOT / "data/processed/hotel_aspect_scores.csv")
temporal = pd.read_csv(ROOT / "data/processed/temporal_scores.csv")
profiles = json.loads((ROOT / "data/processed/parsed_profiles.json").read_text())
recs = json.loads((ROOT / "outputs/recommendations/official_recommendations.json").read_text())
stats = json.loads((ROOT / "outputs/reports/dataset_stats.json").read_text())

purple = "#6F4CFF"
purple_dark = "#241A52"
purple_soft = "#E8DEFF"
green = "#1EA672"
red = "#C83E4D"
muted = "#67617B"
grid = "#E5DDF9"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.titleweight": "bold",
    "axes.edgecolor": "#DDD7EE",
    "axes.labelcolor": muted,
    "xtick.color": muted,
    "ytick.color": muted,
})


def finish(fig, path):
    fig.patch.set_facecolor("white")
    fig.tight_layout()
    fig.savefig(path, dpi=190, bbox_inches="tight", facecolor="white")
    plt.close(fig)

# 1 monthly review volume
monthly = reviews.set_index("review_date").resample("ME").size()
fig, ax = plt.subplots(figsize=(8.2, 3.8))
ax.plot(monthly.index, monthly.values, linewidth=2.6, color=purple)
ax.fill_between(monthly.index, monthly.values, color=purple_soft, alpha=0.75)
ax.set_title("Review volume over time", loc="left", color=purple_dark, fontsize=14)
ax.set_ylabel("Reviews")
ax.grid(axis="y", color=grid, alpha=0.7)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "monthly_review_volume.png")

# 2 aspect mentions
aspect_counts = obs.groupby("aspect").size().sort_values(ascending=True)
fig, ax = plt.subplots(figsize=(7.8, 5.0))
ax.barh(aspect_counts.index, aspect_counts.values, color=purple, alpha=0.86)
ax.set_title("Aspect evidence volume", loc="left", color=purple_dark, fontsize=14)
ax.set_xlabel("Sentence-level observations")
ax.grid(axis="x", color=grid, alpha=0.7)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "aspect_mentions.png")

# 3 sentiment mix by aspect
mix = obs.groupby(["aspect", "sentiment"]).size().unstack(fill_value=0)
for col in [-1, 1]:
    if col not in mix.columns:
        mix[col] = 0
mix["net"] = mix[1] - mix[-1]
mix = mix.sort_values("net", ascending=True)
fig, ax = plt.subplots(figsize=(7.8, 5.0))
ax.barh(mix.index, mix[1], color=green, label="positive")
ax.barh(mix.index, -mix[-1], color=red, label="negative")
ax.axvline(0, color="#BBB5CC", linewidth=1)
ax.set_title("Positive and negative evidence by aspect", loc="left", color=purple_dark, fontsize=14)
ax.set_xlabel("Mentions, centered around zero")
ax.legend(frameon=False, loc="lower right")
ax.grid(axis="x", color=grid, alpha=0.7)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "aspect_sentiment_mix.png")

# 4 profile archetypes
prof = pd.DataFrame(profiles)
arch = prof["archetype"].value_counts().sort_values()
fig, ax = plt.subplots(figsize=(7.6, 4.5))
ax.barh(arch.index, arch.values, color=purple, alpha=0.85)
ax.set_title("Traveler archetypes represented", loc="left", color=purple_dark, fontsize=14)
ax.set_xlabel("Profiles")
ax.grid(axis="x", color=grid, alpha=0.7)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "profile_archetypes.png")

# 5 rating vs confidence
fig, ax = plt.subplots(figsize=(7.4, 4.2))
scatter = ax.scatter(hotel_scores["review_count"], hotel_scores["avg_rating"], s=hotel_scores["confidence"] * 180, alpha=0.75, color=purple)
ax.set_title("Hotel rating vs evidence depth", loc="left", color=purple_dark, fontsize=14)
ax.set_xlabel("Review count")
ax.set_ylabel("Average rating")
ax.grid(color=grid, alpha=0.6)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "rating_vs_confidence.png")

# 6 scoring breakdown
labels = ["Profile fit", "Semantic fit", "Rating reliability", "Evidence confidence", "Verified signal", "Risk penalties"]
values = [50, 10, 15, 15, 10, -20]
colors = [purple, "#8B6BFF", "#BCA7FF", "#D6C8FF", "#E5DBFF", red]
fig, ax = plt.subplots(figsize=(7.4, 3.9))
ax.bar(labels, values, color=colors)
ax.axhline(0, color="#BBB5CC", linewidth=1)
ax.set_title("Transparent recommendation scoring", loc="left", color=purple_dark, fontsize=14)
ax.set_ylabel("Relative contribution")
ax.tick_params(axis="x", rotation=15)
ax.grid(axis="y", color=grid, alpha=0.65)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "scoring_breakdown.png")

# 7 temporal alert counts
alerts_path = ROOT / "outputs/reports/temporal_alerts.json"
alerts = pd.read_json(alerts_path) if alerts_path.exists() and alerts_path.stat().st_size > 2 else pd.DataFrame()
fig, ax = plt.subplots(figsize=(5.8, 3.8))
if not alerts.empty:
    cnt = alerts["direction"].value_counts().reindex(["decline", "improvement"]).fillna(0)
    ax.bar(cnt.index, cnt.values, color=[red, green], alpha=0.88)
    for i, v in enumerate(cnt.values):
        ax.text(i, v + 0.2, str(int(v)), ha="center", color=purple_dark, weight="bold")
else:
    ax.bar(["no alerts"], [0], color=purple)
ax.set_title("Quarterly drift alerts", loc="left", color=purple_dark, fontsize=14)
ax.set_ylabel("Alert count")
ax.grid(axis="y", color=grid, alpha=0.65)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "temporal_alert_counts.png")

# 8 profile weight matrix
aspect_order = ["safety", "location_central", "local_culture", "business_wifi", "quietness", "family_facilities", "spa_wellness", "service", "luxury", "value", "nightlife", "dining", "accessibility", "beach_access", "cleanliness"]
arch_weights = {}
for p in profiles:
    arch_weights[p["archetype"]] = p["weights"]
mat = pd.DataFrame([{a: arch_weights[arch].get(a, 0) for a in aspect_order} | {"archetype": arch} for arch in sorted(arch_weights)]).set_index("archetype")
fig, ax = plt.subplots(figsize=(8.4, 4.9))
im = ax.imshow(mat.values, cmap="Purples", aspect="auto", vmin=0, vmax=0.45)
ax.set_yticks(range(len(mat.index)))
ax.set_yticklabels(mat.index, fontsize=7)
ax.set_xticks(range(len(aspect_order)))
ax.set_xticklabels([a.replace("_", "\n") for a in aspect_order], fontsize=7, rotation=0)
ax.set_title("Profile priority matrix", loc="left", color=purple_dark, fontsize=14)
fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "profile_weight_matrix.png")

# 9 sample recommendation leaderboard for P01
p01 = next(r for r in recs if r["profile_id"] == "P01")
top = pd.DataFrame(p01["top_hotels"]).sort_values("score")
fig, ax = plt.subplots(figsize=(7.5, 3.9))
ax.barh(top["hotel_name"], top["score"], color=purple, alpha=0.86)
ax.set_title("Example top 5 recommendation output for P01", loc="left", color=purple_dark, fontsize=14)
ax.set_xlabel("Score")
for i, v in enumerate(top["score"]):
    ax.text(v + 0.03, i, f"{v:.2f}", va="center", color=purple_dark, weight="bold", fontsize=8)
ax.grid(axis="x", color=grid, alpha=0.65)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "p01_leaderboard.png")

# 10 top hotel aspect heatmap for the first P01 recommendation
hotel_id = p01["top_hotels"][0]["hotel_id"]
sub = temporal[temporal["hotel_id"] == hotel_id]
pivot = sub.pivot_table(index="aspect", columns="quarter", values="centered_score", fill_value=0)
fig, ax = plt.subplots(figsize=(8.2, 4.8))
im = ax.imshow(pivot.values, cmap="RdBu", aspect="auto", vmin=-1, vmax=1)
ax.set_yticks(range(len(pivot.index)))
ax.set_yticklabels(pivot.index, fontsize=8)
ax.set_xticks(range(len(pivot.columns)))
ax.set_xticklabels(pivot.columns, rotation=45, ha="right", fontsize=8)
ax.set_title(f"Quarterly sentiment heatmap for {hotel_id}", loc="left", color=purple_dark, fontsize=14)
fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "top_hotel_temporal_heatmap.png")

# 11 risk queue summary
risk_rows = []
for _, row in hotel_scores.iterrows():
    flags = 0
    for aspect in ["safety", "accessibility", "cleanliness", "service", "business_wifi"]:
        mentions = row[f"{aspect}_mentions"] or 0
        neg = row[f"{aspect}_negative"] or 0
        if mentions > 0 and neg >= 5 and neg / mentions >= 0.35:
            flags += 1
    if flags:
        risk_rows.append((row["hotel_name"], flags, row["review_count"]))
risk_df = pd.DataFrame(risk_rows, columns=["hotel", "risk_flags", "reviews"]).sort_values(["risk_flags", "reviews"], ascending=True).tail(10)
fig, ax = plt.subplots(figsize=(7.6, 4.2))
if not risk_df.empty:
    ax.barh(risk_df["hotel"], risk_df["risk_flags"], color=red, alpha=0.82)
else:
    ax.barh(["No repeated critical risks"], [0], color=green)
ax.set_title("Portfolio risk queue", loc="left", color=purple_dark, fontsize=14)
ax.set_xlabel("Repeated critical risk flags")
ax.grid(axis="x", color=grid, alpha=0.65)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "portfolio_risk_queue.png")

print(f"Figures created in {FIG}")


# 12 semantic retrieval example
try:
    import sys
    sys.path.append(str(ROOT))
    from src.semantic_engine import SemanticReviewEngine
    from src.rag_pipeline import SemanticRAGPipeline
    from src.grounded_llm import GroundedAnswerGenerator
    engine = SemanticReviewEngine()
    generator = GroundedAnswerGenerator(ROOT)
    rag = SemanticRAGPipeline(engine, generator)
    query = "quiet hotel with reliable WiFi and central location for remote work"
    result = rag.search(query, obs, top_k=10)
    sem = pd.DataFrame(result["hotel_results"]).head(5)
    fig, ax = plt.subplots(figsize=(7.8, 4.2))
    if not sem.empty:
        sem = sem.sort_values("search_score", ascending=True)
        labels = [str(x)[:34] for x in sem["hotel_name"]]
        ax.barh(labels, sem["search_score"], color=purple, alpha=0.88)
        ax.set_xlabel("Semantic search score")
    else:
        ax.barh(["No results"], [0], color=purple)
    ax.set_title("Semantic review search example", loc="left", color=purple_dark, fontsize=14)
    ax.grid(axis="x", color=grid, alpha=0.65)
    for s in ax.spines.values():
        s.set_visible(False)
    finish(fig, FIG / "semantic_search_example.png")
except Exception as exc:
    fig, ax = plt.subplots(figsize=(7.8, 3.2))
    ax.text(0.02, 0.55, "Semantic retrieval assets are generated during the pipeline run.", color=purple_dark, fontsize=12, weight="bold")
    ax.text(0.02, 0.35, str(exc)[:120], color=muted, fontsize=8)
    ax.axis("off")
    finish(fig, FIG / "semantic_search_example.png")

# 13 NLP stack coverage
stack_labels = ["spaCy sentence split", "NLTK query normalization", "SentenceTransformers", "FAISS vector index", "Hugging Face generator"]
stack_values = [1, 1, 1, 1, 0.55]
fig, ax = plt.subplots(figsize=(7.4, 3.7))
ax.barh(stack_labels[::-1], stack_values[::-1], color=[purple, purple, purple, purple, "#D88C1A"][::-1], alpha=0.88)
ax.set_xlim(0, 1.05)
ax.set_xticks([0, 0.5, 1.0])
ax.set_xticklabels(["not used", "fallback", "active"])
ax.set_title("NLP and retrieval stack coverage", loc="left", color=purple_dark, fontsize=14)
for i, v in enumerate(stack_values[::-1]):
    label = "active" if v == 1 else "optional local generation"
    ax.text(v + 0.02, i, label, va="center", fontsize=8.2, color=muted)
ax.grid(axis="x", color=grid, alpha=0.65)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, FIG / "nlp_stack_coverage.png")
