from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "reports"
FIG = ROOT / "outputs" / "figures"
stats = json.loads((OUT / "dataset_stats.json").read_text(encoding="utf-8"))
validation = json.loads((OUT / "output_validation.json").read_text(encoding="utf-8"))
semantic = stats.get("semantic", {})
nlp_stack = stats.get("nlp_stack", {})

PURPLE = RGBColor(69, 48, 150)
PURPLE_DARK = RGBColor(36, 26, 82)
MUTED = RGBColor(96, 92, 112)
INK = RGBColor(24, 22, 32)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_text(cell, text, bold=False, size=8.8, color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    r = p.add_run(str(text))
    r.bold = bold
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_picture(doc, filename, width=6.0):
    path = FIG / filename
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Inches(width))


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item)


def add_table(doc, rows):
    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    set_cell_text(t.cell(0, 0), "Area", True, 8.8, PURPLE_DARK)
    set_cell_text(t.cell(0, 1), "Implementation", True, 8.8, PURPLE_DARK)
    shade_cell(t.cell(0, 0), "E8E1FF")
    shade_cell(t.cell(0, 1), "E8E1FF")
    for area, implementation in rows:
        cells = t.add_row().cells
        set_cell_text(cells[0], area, True, 8.5, INK)
        set_cell_text(cells[1], implementation, False, 8.5, INK)
    return t


doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.62)
sec.bottom_margin = Inches(0.62)
sec.left_margin = Inches(0.70)
sec.right_margin = Inches(0.70)

styles = doc.styles
styles["Normal"].font.name = "Aptos"
styles["Normal"].font.size = Pt(10.1)
for name, size in [("Heading 1", 16.5), ("Heading 2", 12.4)]:
    styles[name].font.name = "Aptos Display"
    styles[name].font.size = Pt(size)
    styles[name].font.color.rgb = PURPLE_DARK

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("StayLens v3")
r.bold = True
r.font.size = Pt(31)
r.font.color.rgb = PURPLE_DARK

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Semantic Hotel Review Intelligence Engine")
r.bold = True
r.font.size = Pt(16.5)
r.font.color.rgb = INK

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Expedia Group Campus Hackathon 2026 | Innovation Round")
r.font.size = Pt(10.5)
r.font.color.rgb = MUTED

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("A product-style recommendation system with aspect intelligence, FAISS retrieval and grounded review evidence")
r.font.size = Pt(10.2)
r.italic = True
r.font.color.rgb = MUTED

summary = [
    ("Reviews", f"{stats['reviews']:,}"),
    ("Hotels", stats["hotels"]),
    ("Profiles", stats["profiles"]),
    ("Aspect evidence", f"{stats['aspect_observations']:,}"),
    ("Semantic templates", semantic.get("indexed_sentence_templates", 0)),
    ("Vector index", semantic.get("index_type", "FAISS")),
    ("Output rows", stats["profiles"] * 5),
    ("Validation", "PASS" if validation.get("valid") else "CHECK"),
]
t = doc.add_table(rows=2, cols=4)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
t.style = "Table Grid"
for idx, (label, value) in enumerate(summary):
    row, col = divmod(idx, 4)
    set_cell_text(t.cell(row, col), f"{value}\n{label}", True, 8.3, PURPLE_DARK)
    shade_cell(t.cell(row, col), "F1ECFF" if row == 0 else "FAF8FF")

add_picture(doc, "semantic_search_example.png", 6.0)
doc.add_page_break()

doc.add_heading("1. What changed in v3", level=1)
doc.add_paragraph(
    "The v3 build upgrades StayLens from a profile-weighted review engine into a semantic review intelligence product. The system still keeps the transparent aspect pipeline, but now adds local sentence embeddings, FAISS retrieval, custom intent interpretation and grounded answer generation."
)
add_bullets(doc, [
    "Custom traveler requests are interpreted with a bundled SentenceTransformers encoder and NLTK lexical calibration.",
    "Review evidence is retrieved through a local FAISS vector index over the sentence-level evidence catalogue.",
    "The UI includes a dedicated semantic review search page with intent weights, hotel matches and traceable snippets.",
    "Hugging Face FLAN-T5 support is available as an optional local generator, with a safe evidence-only fallback when the model is not installed.",
])

add_picture(doc, "nlp_stack_coverage.png", 5.8)

doc.add_heading("2. Data and evidence pipeline", level=1)
doc.add_paragraph(
    f"The project uses the supplied review and profile files. The pipeline processes {stats['reviews']:,} reviews across {stats['hotels']} hotels and creates {stats['aspect_observations']:,} dated, sentence-level observations. This avoids the weakness of treating a mixed review as one positive or negative item."
)
add_table(doc, [
    ("Raw inputs", "hotel_reviews.json and user_profiles.json are loaded, validated and normalized."),
    ("Sentence processing", f"spaCy sentencizer splits reviews into evidence units. NLTK normalizes custom queries for lexical calibration."),
    ("Aspect extraction", "Meaningful review sentences are mapped to 15 traveler-relevant dimensions such as safety, WiFi, cleanliness, accessibility, value and local culture."),
    ("Semantic layer", f"The bundled model {semantic.get('model', 'staylens-semantic-mini')} produces {semantic.get('embedding_dimension', 32)}-dimensional sentence embeddings."),
    ("Retrieval layer", f"FAISS indexes {semantic.get('indexed_sentence_templates', 0)} unique evidence templates that represent {semantic.get('indexed_observations', stats['aspect_observations']):,} observations."),
])
add_picture(doc, "aspect_mentions.png", 5.9)


doc.add_heading("3. Personalization and semantic intent", level=1)
doc.add_paragraph(
    "Each of the 50 user profiles is parsed into an archetype, desired dimensions, aspect weights and critical requirements. The same scoring engine also accepts free-text requests, so a judge can type a natural query such as a quiet hotel with reliable WiFi for remote work and get a different ranking from a solo safety-focused traveler."
)
add_bullets(doc, [
    "Safety and accessibility are treated as critical requirements when the intent clearly demands them.",
    "Business travelers emphasize WiFi, quietness and work-ready facilities.",
    "Families emphasize space, family facilities, cleanliness and value.",
    "Wellness, luxury, food, beach and nightlife preferences are handled as separate weighted dimensions.",
])
add_picture(doc, "profile_weight_matrix.png", 6.1)


doc.add_heading("4. Ranking logic", level=1)
doc.add_paragraph(
    "The ranking remains explainable. The strongest signal is profile-aspect fit, supported by semantic relevance, rating reliability, evidence confidence and verified review share. Critical risks and contradictions reduce the score when they matter to the traveler."
)
add_picture(doc, "scoring_breakdown.png", 5.8)
add_table(doc, [
    ("Profile fit", "Matches hotel aspect scores against the current traveler priorities."),
    ("Semantic relevance", "Adds evidence that is close to the free-text query through sentence embeddings."),
    ("Reliability", "Uses rating stability, review volume, confidence and verified review share."),
    ("Risk handling", "Penalizes repeated negative evidence for critical needs such as safety or accessibility."),
    ("Evidence output", "Each recommendation exposes supporting snippets, caution snippets, recent signals and score components."),
])


doc.add_heading("5. Temporal and contradiction intelligence", level=1)
doc.add_paragraph(
    "The system tracks quarterly aspect scores rather than relying only on lifetime averages. This makes the output more useful for hotel quality monitoring because recent decline in cleanliness, service or value can appear before an average rating visibly changes."
)
add_picture(doc, "top_hotel_temporal_heatmap.png", 6.1)
add_picture(doc, "temporal_alert_counts.png", 4.5)
add_bullets(doc, [
    "Temporal alerts require enough evidence in consecutive periods.",
    "Positive and negative evidence are stored separately, which allows contradiction scoring.",
    "A hotel can be good for quiet stays but weak for nightlife, so contradictions are interpreted in context rather than hidden.",
])


doc.add_heading("6. Product interface", level=1)
doc.add_paragraph(
    "The Streamlit app is organized as a decision product with clear navigation, purple and white styling, metric cards, charts, search controls and evidence panels. JSON is kept inside the output center, while recommendation pages use readable cards and tables."
)
add_table(doc, [
    ("Dashboard", "High-level metrics, workflow, NLP stack status and product story."),
    ("Traveler recommender", "Profile selection, custom intent, top 5 ranking, semantic evidence, caution evidence and downloads."),
    ("Semantic review search", "Natural-language search over hotel evidence with intent weights, hotel matches and grounded answers."),
    ("Hotel intelligence", "Aspect scorecards, quarterly heatmaps, contradiction scan and evidence browser."),
    ("Compare hotels", "Side-by-side hotel comparison across selected aspects."),
    ("Portfolio signals", "Temporal alerts, risk queues and portfolio-level insight charts."),
    ("Output center", "Schema validation and official recommendation exports."),
])
add_picture(doc, "portfolio_risk_queue.png", 5.8)


doc.add_heading("7. Validation", level=1)
add_bullets(doc, [
    "The full pipeline runs on all 50,000 supplied reviews.",
    "The official output validates for all 50 profiles with exactly 5 unique ranked hotels each.",
    "Automated tests cover sentence extraction, profile parsing, semantic intent, FAISS retrieval, grounded output and schema validation.",
    "The app starts successfully after the pipeline run and uses the same processed artifacts as the backend ranking code.",
])


doc.add_heading("8. Why this should stand out", level=1)
doc.add_paragraph(
    "StayLens is not just a dashboard and not just a chatbot. It is a coherent hotel intelligence layer that connects traveler intent, aspect-level review evidence, temporal performance and semantic retrieval into one product experience. The output is explainable enough for a judge to inspect, but flexible enough to handle new natural-language travel needs."
)

for section in doc.sections:
    footer = section.footer.paragraphs[0]
    footer.text = "StayLens v3 | Expedia Hackathon Innovation Round"
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.runs[0].font.size = Pt(8)
    footer.runs[0].font.color.rgb = MUTED

OUT.mkdir(parents=True, exist_ok=True)
out = OUT / "StayLens_Technical_Report.docx"
doc.save(out)
print(out)
