# Demo Script

## 1. Product framing

Open the Dashboard.

Explain that StayLens does not rank hotels only by average rating. It combines aspect-level performance, traveler priorities, semantic review relevance, confidence, verified-review share, contradiction signals and critical risk checks.

Point out the dataset scale and the local AI stack cards in the sidebar.

## 2. Profile-aware recommendation

Open Traveler Recommender and select P01.

Show the interpreted priorities: safety, central location and local culture. Explain that safety is critical for this profile.

Enter this custom request:

> I am traveling alone and want safe streets, local markets and a walkable central base.

Show the semantic intent chart. Open the first recommendation and review:

- Semantic evidence
- Aspect evidence
- Cautions
- Score details

## 3. Semantic review search

Open Semantic Review Search.

Use this query:

> Find hotels that are quiet enough for remote work, with reliable WiFi and a central location.

Show how the system:

1. Interprets the request into aspects
2. Searches the FAISS index
3. Ranks hotels using positive and caution evidence
4. Produces a grounded answer
5. Displays the exact source reviews

If FLAN-T5 has been downloaded, enable the local Hugging Face answer generator. Otherwise, explain that the evidence-native answer mode is intentionally available as a safe fallback.

## 4. Hotel intelligence

Open Hotel Intelligence for one recommended hotel.

Show the aspect scorecard, contradiction scan, recent movement and quarterly heatmap. Explain that temporal alerts are created only when consecutive quarters have enough evidence.

## 5. Submission validation

Open Output Center.

Show the validation status and the readable top five preview. Explain that the exported official JSON follows the toolkit schema exactly.

## Closing line

StayLens connects traveler intent, hotel performance over time and traceable review evidence in one local decision system.
