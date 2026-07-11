# Submission Checklist

## Run and verify

```bash
pip install -r requirements.txt
python run_pipeline.py
pytest -q
python -m streamlit run app.py
```

Optional before the final recorded demo:

```bash
python tools/bootstrap_hf_models.py
```

## Check the product

- Dashboard loads without errors
- Traveler Recommender returns five hotels
- Custom intent changes the interpreted priorities
- Semantic Review Search returns ranked evidence
- Hotel Intelligence charts render correctly
- Output Center reports a valid schema

## Check the deliverables

- Source code and raw data are present
- README contains setup instructions
- Official recommendations contain 50 profiles
- Every profile contains five unique hotels
- Deck and report open correctly
- Demo video is three to five minutes
- OneDrive folder permission is set to Everyone can view
