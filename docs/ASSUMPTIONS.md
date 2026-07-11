# Assumptions

1. The supplied review and profile files are the primary source of truth.
2. Hotel city is taken from the final part of the hotel name.
3. The review text is strongly templated, so readable phrase rules are used for aspect polarity extraction.
4. Semantic search is used for intent interpretation and evidence retrieval, not as a replacement for the transparent scorecard.
5. Verified reviews receive more weight, but unverified reviews are not discarded.
6. Missing traveler type is treated as unknown.
7. Quarterly movement is shown only when both comparison periods contain enough evidence.
8. Safety and accessibility can trigger stronger penalties because they can be essential requirements.
9. The optional Hugging Face generator must use retrieved evidence only.
10. The official output keeps the exact required fields even though the internal detailed output contains additional explanation data.
