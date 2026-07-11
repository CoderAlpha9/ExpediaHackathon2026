# StayLens v3: Hotel Review Intelligence Engine

StayLens is a local hotel intelligence product built for the Expedia Group Campus Hackathon 2026 Innovation Round. It processes the supplied 50,000 hotel reviews and 50 traveler profiles, tracks hotel performance over time, detects aspect-level strengths and risks, and returns a personalized top 5 recommendation list with traceable review evidence.

## Product pages

| Page | Purpose |
|---|---|
| Dashboard | Product overview, dataset scale, architecture flow and AI stack status |
| Traveler recommender | Profile-aware top 5 ranking with semantic intent, evidence, cautions and score components |
| Semantic review search | Natural-language search, FAISS retrieval, grounded answers and evidence-led hotel ranking |
| Hotel intelligence | Property scorecards, contradiction analysis, quarterly trends and review evidence |
| Compare hotels | Side-by-side comparison across selected traveler dimensions |
| Portfolio signals | Temporal alerts, aspect volume and repeated critical concerns |
| Output center | Official output validation and downloadable recommendation files |

## Technical architecture

```text
hotel_reviews.json + user_profiles.json
                |
        spaCy sentence processing
                |
     aspect and polarity extraction
                |
 hotel x aspect x quarter score tables
                |
 SentenceTransformers embeddings + FAISS
                |
 profile weights + semantic intent + risk logic
                |
 top 5 recommendations + evidence + grounded answer
```

The core recommendation engine remains transparent. Semantic retrieval adds a new signal, but it does not replace the aspect scorecard, confidence adjustment or critical safety and accessibility checks.

## Setup

Python 3.11 or 3.12 is recommended. Python 3.13 was also used successfully during validation.

```bash
python -m venv .venv
```

Activate the environment, then install dependencies:

```bash
pip install -r requirements.txt
```

Run the complete processing and recommendation pipeline:

```bash
python run_pipeline.py
```

Run the test suite:

```bash
pytest -q
```

Start the product interface:

```bash
python -m streamlit run app.py
```

## Optional local open-source generator

The semantic encoder and FAISS index are already included and do not need internet access. The optional generative answer layer uses `google/flan-t5-small` through Hugging Face Transformers.

Download it once before the final demo:

```bash
python tools/bootstrap_hf_models.py
```

The model is saved under `models/flan-t5-small`. After this step, the Semantic Review Search page can generate a concise grounded response. Without it, StayLens uses the built-in evidence-native summarizer and all core functionality still works.

## Command-line semantic search

```bash
python tools/search_reviews.py "quiet central hotel with reliable WiFi for remote work" --limit 20
```

Add `--verified-only` to restrict evidence or `--use-llm` after the FLAN-T5 bootstrap.

## Main outputs

- `outputs/recommendations/official_recommendations.json`
- `outputs/recommendations/detailed_recommendations.json`
- `outputs/reports/output_validation.json`
- `outputs/reports/dataset_stats.json`
- `outputs/reports/temporal_alerts.json`
- `data/processed/aspect_observations.csv`
- `data/processed/hotel_aspect_scores.csv`
- `data/processed/temporal_scores.csv`
- `data/processed/semantic_review_index.faiss`
- `data/processed/semantic_review_metadata.json`
- `models/staylens-semantic-mini/`

## Recommendation score

The v3 score combines:

- 50% profile and aspect fit
- 10% semantic review relevance
- 15% rating reliability
- 15% evidence confidence
- 10% verified-review share
- Contradiction penalties
- Critical safety or accessibility penalties

The official schema remains unchanged. The additional semantic fields are stored only in the detailed output and interface.

## Final demo sequence

1. Open the Dashboard and explain the review scale and local AI stack.
2. Open Traveler Recommender and select P01.
3. Enter a custom request and show the interpreted dimensions.
4. Open the Semantic Evidence tab for the first recommendation.
5. Switch to Semantic Review Search and ask a natural-language question.
6. Show the grounded answer, hotel ranking and source evidence.
7. Open Hotel Intelligence and demonstrate quarterly movement and contradiction handling.
8. Open Output Center and show the validated top 5 output.

## Validation completed

The packaged build was checked with:

```bash
python run_pipeline.py
pytest -q
python -m streamlit run app.py
```

The pipeline processes all 50,000 reviews, generates 91,439 aspect observations, indexes 75 distinct evidence sentence patterns, creates recommendations for all 50 profiles and validates exactly five unique hotels per profile.
