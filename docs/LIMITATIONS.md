# Limitations

1. The dataset contains two years of reviews, so long-term seasonality should not be overstated.
2. Review text is synthetic and templated. Real production reviews would require broader multilingual and domain adaptation.
3. The bundled semantic encoder is compact and trained for the StayLens aspect taxonomy. A larger pretrained model could improve interpretation of highly unusual wording.
4. Price, availability, precise coordinates and booking conversion data are not included.
5. Traveler type is missing for many reviews.
6. The optional FLAN-T5 generator is not bundled because of model size. It must be downloaded once before use.
7. Generated summaries are supporting explanations. The ranked evidence and source snippets remain the authoritative output.
8. The prototype does not learn ranking weights from booking outcomes.
