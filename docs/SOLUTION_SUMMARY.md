# Solution Summary

## Selected problem

Hotel Review Intelligence Engine

## Business problem

Average ratings do not explain whether a hotel is suitable for a particular traveler. A property can score well overall while still having repeated concerns about safety, accessibility, WiFi, cleanliness or noise. Review text also changes over time and often contains contradictory opinions from different traveler groups.

## Proposed solution

StayLens converts review text into a structured intelligence layer. It extracts 15 hotel aspects, tracks quarterly changes, identifies contradictory evidence and ranks the top five hotels for each traveler profile.

Version 3 adds semantic intent understanding and local retrieval. A bundled SentenceTransformers encoder maps natural-language requests to traveler dimensions. FAISS retrieves related review evidence, and a grounded answer layer summarizes only the retrieved snippets. A local Hugging Face FLAN-T5 model can be enabled for generative responses, while the evidence-native fallback remains fully functional without it.

## Expected impact

For travelers, StayLens provides more relevant hotel choices and explains each recommendation with dated evidence. For Expedia, the same intelligence layer can support ranking explanations, partner monitoring, trend detection and review-driven product decisions.

## Key numbers

- 50,000 hotel reviews
- 120 hotels
- 50 traveler profiles
- 15 traveler-relevant aspects
- 91,439 aspect observations
- 75 indexed evidence sentence patterns
- 20 high-confidence temporal alerts
- 250 validated recommendation rows
