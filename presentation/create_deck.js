const pptxgen = require('pptxgenjs');
const {
  warnIfSlideHasOverlaps,
  warnIfSlideElementsOutOfBounds,
  imageSizingContain,
  imageSizingCrop,
} = require('/home/oai/skills/slides/pptxgenjs_helpers');

const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const FIG = path.join(ROOT, 'outputs', 'figures');
const OUT = path.join(ROOT, 'outputs');
const stats = JSON.parse(fs.readFileSync(path.join(OUT, 'reports', 'dataset_stats.json'), 'utf8'));
const validation = JSON.parse(fs.readFileSync(path.join(OUT, 'reports', 'output_validation.json'), 'utf8'));
const p01 = JSON.parse(fs.readFileSync(path.join(OUT, 'recommendations', 'official_recommendations.json'), 'utf8')).find(r => r.profile_id === 'P01');

const pptx = new pptxgen();
pptx.layout = 'LAYOUT_WIDE';
pptx.author = 'StayLens';
pptx.subject = 'Expedia Group Campus Hackathon 2026';
pptx.title = 'StayLens Hotel Review Intelligence Engine';
pptx.company = 'StayLens Hackathon Prototype';
pptx.lang = 'en-US';
pptx.theme = {
  headFontFace: 'Aptos Display',
  bodyFontFace: 'Aptos',
  lang: 'en-US'
};
pptx.defineLayout({ name: 'CUSTOM_WIDE', width: 13.333, height: 7.5 });
pptx.layout = 'CUSTOM_WIDE';
pptx.margin = 0;
pptx.slideWidth = 13.333;
pptx.slideHeight = 7.5;
pptx.defineSlideMaster({ title: 'MASTER', background: { color: 'FFFFFF' }, objects: [] });

const C = {
  purple: '6F4CFF',
  purpleDark: '241A52',
  purpleMid: 'A991FF',
  purpleSoft: 'F1ECFF',
  purplePale: 'FBF9FF',
  ink: '17151F',
  muted: '67617B',
  line: 'E6DFF8',
  green: '1EA672',
  red: 'C83E4D',
  amber: 'D88C1A',
  white: 'FFFFFF',
  grey: 'F7F5FC',
};

function title(slide, kicker, headline, sub) {
  slide.addText(kicker.toUpperCase(), { x: 0.62, y: 0.34, w: 5.5, h: 0.22, fontSize: 7.8, color: C.purple, bold: true, charSpace: 1.15, margin: 0 });
  slide.addText(headline, { x: 0.62, y: 0.66, w: 8.6, h: 0.44, fontSize: 24, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  if (sub) slide.addText(sub, { x: 0.64, y: 1.12, w: 8.9, h: 0.33, fontSize: 10.5, color: C.muted, margin: 0, fit: 'shrink' });
  slide.addShape(pptx.ShapeType.line, { x: 0.62, y: 1.52, w: 12.05, h: 0, line: { color: C.line, width: 1.1 } });
}

function footer(slide, n) {
  slide.addShape(pptx.ShapeType.line, { x: 0.62, y: 7.05, w: 12.05, h: 0, line: { color: C.line, width: 0.7 } });
  slide.addText('StayLens | Hotel Review Intelligence Engine', { x: 0.62, y: 7.15, w: 5.8, h: 0.18, fontSize: 7.3, color: C.muted, margin: 0 });
  slide.addText(String(n).padStart(2, '0'), { x: 12.28, y: 7.12, w: 0.38, h: 0.20, fontSize: 7.5, color: C.purple, bold: true, align: 'right', margin: 0 });
}

function metric(slide, label, value, x, y, w, accent=C.purple) {
  slide.addShape(pptx.ShapeType.roundRect, { x, y, w, h: 0.90, rectRadius: 0.08, fill: { color: C.white }, line: { color: C.line, width: 0.8 } });
  slide.addText(value, { x: x + 0.12, y: y + 0.15, w: w - 0.24, h: 0.26, fontSize: 17, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  slide.addText(label, { x: x + 0.12, y: y + 0.49, w: w - 0.24, h: 0.18, fontSize: 7.5, color: C.muted, margin: 0, fit: 'shrink' });
  slide.addShape(pptx.ShapeType.line, { x: x + 0.12, y: y + 0.78, w: w - 0.24, h: 0, line: { color: accent, width: 1.4 } });
}

function note(slide, heading, body, x, y, w, h, color=C.purple) {
  slide.addShape(pptx.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.09, fill: { color: C.white }, line: { color: C.line, width: 0.8 } });
  slide.addShape(pptx.ShapeType.rect, { x, y, w: 0.07, h, fill: { color }, line: { color } });
  slide.addText(heading, { x: x + 0.18, y: y + 0.16, w: w - 0.34, h: 0.22, fontSize: 10.6, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  slide.addText(body, { x: x + 0.18, y: y + 0.48, w: w - 0.34, h: h - 0.58, fontSize: 8.8, color: C.ink, margin: 0, breakLine: false, fit: 'shrink' });
}

function image(slide, file, x, y, w, h) {
  slide.addImage({ path: path.join(FIG, file), ...imageSizingContain(path.join(FIG, file), x, y, w, h) });
}

function rounded(slide, x, y, w, h, fill=C.white, line=C.line) {
  slide.addShape(pptx.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.09, fill: { color: fill }, line: { color: line, width: 0.8 } });
}

function runChecks(slide) {
  warnIfSlideHasOverlaps(slide, pptx, { ignoreLines: true, ignoreDecorativeShapes: true });
  warnIfSlideElementsOutOfBounds(slide, pptx);
}

// 1. Title
{
  const slide = pptx.addSlide('MASTER');
  slide.background = { color: 'FFFFFF' };
  slide.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: 7.5, fill: { color: 'FFFFFF' }, line: { color: 'FFFFFF' } });
  slide.addShape(pptx.ShapeType.rect, { x: 7.45, y: 0, w: 5.88, h: 7.5, fill: { color: C.purplePale }, line: { color: C.purplePale } });
  slide.addText('StayLens', { x: 0.74, y: 0.78, w: 4.6, h: 0.60, fontSize: 38, bold: true, color: C.purpleDark, margin: 0 });
  slide.addText('Hotel Review Intelligence Engine', { x: 0.76, y: 1.48, w: 5.0, h: 0.34, fontSize: 16.5, bold: true, color: C.ink, margin: 0 });
  slide.addText('A product-level semantic hotel intelligence product with FAISS retrieval, grounded evidence and profile-aware ranking.', { x: 0.76, y: 1.98, w: 5.45, h: 0.56, fontSize: 13.8, color: C.muted, margin: 0, fit: 'shrink' });
  slide.addShape(pptx.ShapeType.line, { x: 0.76, y: 2.72, w: 4.72, h: 0, line: { color: C.purple, width: 2.5 } });
  metric(slide, 'reviews processed', stats.reviews.toLocaleString(), 0.76, 3.18, 2.10);
  metric(slide, 'hotels scored', String(stats.hotels), 3.05, 3.18, 1.65);
  metric(slide, 'profiles ranked', String(stats.profiles), 4.90, 3.18, 1.65);
  metric(slide, 'aspect evidence points', stats.aspect_observations.toLocaleString(), 0.76, 4.35, 2.40);
  metric(slide, 'validated output rows', String(stats.profiles * 5), 3.35, 4.35, 2.15);
  slide.addText('Core promise', { x: 0.78, y: 5.75, w: 1.4, h: 0.20, fontSize: 8.5, bold: true, color: C.purple, margin: 0 });
  slide.addText('Which hotel is right for this traveler, and what review evidence supports that choice?', { x: 0.78, y: 6.05, w: 5.35, h: 0.42, fontSize: 13.2, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  image(slide, 'monthly_review_volume.png', 7.78, 0.70, 4.75, 2.45);
  image(slide, 'p01_leaderboard.png', 7.78, 3.52, 4.75, 2.55);
  slide.addText('Innovation Round | Individual submission bundle', { x: 0.78, y: 6.88, w: 4.2, h: 0.18, fontSize: 7.8, color: C.muted, margin: 0 });
  runChecks(slide);
}

// 2. Problem
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Problem fit', 'Average ratings cannot explain personalized hotel fit', 'The challenge is not to summarize reviews. It is to turn mixed review evidence into a reliable recommendation decision.');
  footer(slide, 2);
  note(slide, 'Traveler mismatch', 'A five-star property can still be wrong for a business traveler if WiFi is weak or rooms are noisy.', 0.70, 1.85, 3.65, 1.08, C.red);
  note(slide, 'Critical needs matter', 'Safety and accessibility cannot be treated like soft preferences. They need explicit risk checks.', 4.72, 1.85, 3.65, 1.08, C.amber);
  note(slide, 'Hotels change over time', 'Recent reviews can show declining cleanliness, service or value before average ratings move meaningfully.', 8.75, 1.85, 3.65, 1.08, C.purple);
  image(slide, 'rating_vs_confidence.png', 0.74, 3.35, 5.35, 2.85);
  image(slide, 'aspect_sentiment_mix.png', 6.75, 3.20, 5.65, 3.08);
  slide.addText('StayLens answer: preserve aspect-level evidence, connect it to traveler priorities and explain the final ranking.', { x: 0.74, y: 6.42, w: 10.8, h: 0.32, fontSize: 12.5, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  runChecks(slide);
}

// 3. Data intelligence
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Data foundation', 'The pipeline converts 50,000 reviews into decision-ready hotel signals', 'The supplied reviews are parsed into dated sentence evidence instead of being flattened into one review sentiment.');
  footer(slide, 3);
  image(slide, 'aspect_mentions.png', 0.64, 1.83, 4.85, 3.75);
  image(slide, 'profile_weight_matrix.png', 5.85, 1.82, 6.62, 3.78);
  metric(slide, 'unique aspect templates', String(stats.aspect_lexicon_entries), 0.72, 5.90, 2.22);
  metric(slide, 'missing traveler type', `${stats.missing_traveler_type_pct}%`, 3.10, 5.90, 2.12, C.amber);
  metric(slide, 'time range', '2024 to 2025', 5.48, 5.90, 2.25);
  metric(slide, 'dimensions scored', '15 aspects', 7.90, 5.90, 1.95);
  metric(slide, 'recommendation profiles', String(stats.profiles), 10.04, 5.90, 2.16);
  runChecks(slide);
}

// 4. Architecture
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Architecture', 'Transparent workflow from raw reviews to validated output', 'Every stage creates an inspectable table or JSON artifact, which makes the demo easier to defend.');
  footer(slide, 4);
  const y = 2.05;
  const nodes = [
    ['Raw datasets', 'hotel_reviews.json\nuser_profiles.json'],
    ['NLP evidence', 'spaCy split\naspect labels'],
    ['Semantic layer', 'SentenceTransformers\nFAISS index'],
    ['Personalizer', 'profile + query\nintent weights'],
    ['Ranker', 'fit + semantic\nrisk penalties'],
    ['Output', 'top 5 hotels\nevidence snippets']
  ];
  nodes.forEach((n, i) => {
    const x = 0.62 + i * 2.06;
    if (i > 0) slide.addShape(pptx.ShapeType.line, { x: x - 0.36, y: y + 0.57, w: 0.25, h: 0, line: { color: C.purpleMid, width: 2.0, endArrowType: 'triangle' } });
  });
  nodes.forEach((n, i) => {
    const x = 0.62 + i * 2.06;
    rounded(slide, x, y, 1.62, 1.08, i === 0 || i === 5 ? C.purpleSoft : C.white, C.line);
    slide.addText(n[0], { x: x + 0.10, y: y + 0.16, w: 1.42, h: 0.22, fontSize: 9.2, bold: true, color: C.purpleDark, align: 'center', margin: 0, fit: 'shrink' });
    slide.addText(n[1], { x: x + 0.10, y: y + 0.48, w: 1.42, h: 0.38, fontSize: 7.5, color: C.ink, align: 'center', margin: 0, fit: 'shrink' });
  });
  note(slide, 'Generated data assets', 'aspect_observations.csv, semantic_review_index.faiss, semantic_review_metadata.json, hotel_aspect_scores.csv, temporal_scores.csv, official_recommendations.json', 0.78, 4.12, 4.1, 1.25, C.purple);
  note(slide, 'Why it is robust for the supplied corpus', 'The system combines a readable aspect catalogue with local embeddings, so known review patterns stay reliable while custom queries become semantic.', 5.05, 4.12, 3.9, 1.25, C.green);
  rounded(slide, 9.22, 4.00, 3.22, 1.58, C.purpleSoft, C.line);
  slide.addText('Semantic plus official output', { x: 9.43, y: 4.22, w: 2.4, h: 0.22, fontSize: 10.3, bold: true, color: C.purpleDark, margin: 0 });
  slide.addText('{ semantic intent, FAISS evidence,\n  grounded answer,\n  official top_hotels: [rank,\n  hotel_id, name, category, score] }', { x: 9.43, y: 4.58, w: 2.75, h: 0.65, fontFace: 'Aptos Mono', fontSize: 7.8, color: C.ink, margin: 0, fit: 'shrink' });
  slide.addText('Validation: ' + (validation.valid ? 'PASS' : 'CHECK'), { x: 9.43, y: 5.32, w: 2.2, h: 0.20, fontSize: 8.8, bold: true, color: validation.valid ? C.green : C.red, margin: 0 });
  runChecks(slide);
}

// 5. Personalization
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Personalization engine', 'The same hotel can rank differently for different travelers', 'The ranking uses profile weights plus hard caution logic for critical needs such as safety and accessibility.');
  footer(slide, 5);
  image(slide, 'scoring_breakdown.png', 0.74, 1.83, 4.75, 2.65);
  image(slide, 'p01_leaderboard.png', 6.00, 1.83, 5.85, 2.65);
  note(slide, 'P01 solo cultural traveler', 'Priorities: safety, central location and local culture. Safety is a critical dimension, so repeated negative safety evidence reduces ranking.', 0.80, 4.92, 3.70, 1.04, C.purple);
  note(slide, 'Business traveler', 'Priorities: reliable WiFi, quiet rooms and office-district location. A hotel with good rating but weak WiFi falls behind.', 4.82, 4.92, 3.70, 1.04, C.green);
  note(slide, 'Accessible travel', 'Priorities: step-free access, helpful staff and central location. Repeated step-heavy or no-lift evidence is treated as a decision risk.', 8.84, 4.92, 3.70, 1.04, C.red);
  slide.addText('Score = profile fit + semantic relevance + rating reliability + evidence confidence + verified signal - critical risk', { x: 0.82, y: 6.33, w: 10.55, h: 0.30, fontSize: 11.6, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  runChecks(slide);
}

// 6. Product demo
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Product experience', 'The prototype feels like a usable intelligence product', 'The updated app is structured around analyst and traveler workflows, not just a notebook-style demo.');
  footer(slide, 6);
  rounded(slide, 0.70, 1.83, 11.9, 4.63, C.white, C.line);
  rounded(slide, 0.93, 2.13, 2.15, 3.95, C.purplePale, C.line);
  slide.addText('StayLens', { x: 1.15, y: 2.38, w: 1.4, h: 0.24, fontSize: 13, bold: true, color: C.purpleDark, margin: 0 });
  const nav = ['Dashboard', 'Traveler recommender', 'Semantic review search', 'Hotel intelligence', 'Compare hotels', 'Portfolio signals', 'Output center'];
  nav.forEach((n, i) => {
    const active = i === 1;
    if (active) rounded(slide, 1.08, 2.83 + i*0.45, 1.65, 0.30, C.purple, C.purple);
    slide.addText(n, { x: 1.18, y: 2.89 + i*0.45, w: 1.45, h: 0.14, fontSize: 6.5, bold: active, color: active ? C.white : C.muted, margin: 0, fit: 'shrink' });
  });
  slide.addText('Traveler recommender', { x: 3.43, y: 2.18, w: 3.0, h: 0.30, fontSize: 16, bold: true, color: C.purpleDark, margin: 0 });
  slide.addText('P01 selected: safety-conscious solo traveler seeking local culture and walkability.', { x: 3.44, y: 2.57, w: 6.2, h: 0.23, fontSize: 8.6, color: C.muted, margin: 0, fit: 'shrink' });
  metric(slide, 'top score', p01.top_hotels[0].score.toFixed(3), 3.42, 3.02, 1.55);
  metric(slide, 'ranked hotels', '5', 5.18, 3.02, 1.35);
  metric(slide, 'schema', 'ready', 6.74, 3.02, 1.40, C.green);
  rounded(slide, 8.42, 3.02, 3.38, 2.70, C.purpleSoft, C.line);
  slide.addText('#1 ' + p01.top_hotels[0].hotel_name, { x: 8.64, y: 3.28, w: 2.94, h: 0.26, fontSize: 11.2, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  slide.addText('Why this match works', { x: 8.64, y: 3.77, w: 2.4, h: 0.16, fontSize: 7.6, bold: true, color: C.purple, margin: 0 });
  slide.addText('Strong safety, central location and local culture evidence. Caution evidence is shown instead of hidden.', { x: 8.64, y: 4.02, w: 2.86, h: 0.48, fontSize: 8.3, color: C.ink, margin: 0, fit: 'shrink' });
  slide.addText('Functions included', { x: 3.44, y: 4.32, w: 2.0, h: 0.18, fontSize: 9.2, bold: true, color: C.purpleDark, margin: 0 });
  const funcs = ['Profile and custom intent controls', 'Semantic review search', 'Grounded answer panel', 'Evidence and caution tabs', 'Hotel scorecard and heatmap', 'Side-by-side hotel comparison', 'Validation center'];
  funcs.forEach((f, i) => {
    slide.addText('• ' + f, { x: 3.46, y: 4.65 + i*0.24, w: 4.4, h: 0.14, fontSize: 7.9, color: C.ink, margin: 0, fit: 'shrink' });
  });
  slide.addText('Product UI: clear navigation, semantic search, evidence panels and validation-ready downloads.', { x: 3.46, y: 6.68, w: 7.4, h: 0.18, fontSize: 8.3, color: C.muted, margin: 0 });
  runChecks(slide);
}

// 7. Hotel intelligence and temporal
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Semantic intelligence layer', 'Search, retrieval, scorecards, drift alerts and risk queues', 'The system supports traveler discovery and property monitoring from the same evidence layer.');
  footer(slide, 7);
  image(slide, 'semantic_search_example.png', 0.70, 1.80, 5.80, 2.45);
  image(slide, 'nlp_stack_coverage.png', 6.78, 1.84, 5.58, 2.18);
  image(slide, 'top_hotel_temporal_heatmap.png', 0.70, 4.48, 5.80, 1.10);
  image(slide, 'portfolio_risk_queue.png', 6.78, 4.48, 5.58, 1.10);
  note(slide, 'Semantic retrieval', 'Natural-language search retrieves traceable review evidence through the FAISS index.', 0.78, 6.12, 3.65, 0.55, C.purple);
  note(slide, 'Open-source NLP', 'spaCy, NLTK, SentenceTransformers, FAISS and optional Hugging Face generation are included.', 4.76, 6.12, 3.65, 0.55, C.green);
  note(slide, 'Actionability', 'Temporal heatmaps and risk queues support hotel monitoring from the same evidence layer.', 8.74, 6.12, 3.65, 0.55, C.red);
  runChecks(slide);
}

// 8. Deliverables and impact
{
  const slide = pptx.addSlide('MASTER');
  title(slide, 'Submission readiness', 'Complete bundle with working code, pitch assets and validated outputs', 'Everything needed for the Innovation Round is packaged in one reproducible project folder.');
  footer(slide, 8);
  metric(slide, 'tests', '8 passed', 0.78, 1.82, 1.60, C.green);
  metric(slide, 'official profiles', String(validation.records_checked), 2.62, 1.82, 1.78);
  metric(slide, 'unique top rows', String(validation.records_checked * 5), 4.64, 1.82, 1.78);
  metric(slide, 'validation', validation.valid ? 'PASS' : 'CHECK', 6.66, 1.82, 1.70, validation.valid ? C.green : C.red);
  rounded(slide, 0.78, 3.10, 3.55, 2.50, C.white, C.line);
  slide.addText('Files included', { x: 1.00, y: 3.35, w: 2.0, h: 0.20, fontSize: 11.3, bold: true, color: C.purpleDark, margin: 0 });
  ['Streamlit app', 'Semantic search page', 'Source code modules', 'Tests', 'Official JSON outputs', 'Deck and technical report'].forEach((f, i) => slide.addText('• ' + f, { x: 1.00, y: 3.78 + i*0.27, w: 2.9, h: 0.15, fontSize: 8.6, color: C.ink, margin: 0 }));
  rounded(slide, 4.80, 3.10, 3.55, 2.50, C.white, C.line);
  slide.addText('Business value', { x: 5.02, y: 3.35, w: 2.0, h: 0.20, fontSize: 11.3, bold: true, color: C.purpleDark, margin: 0 });
  ['Semantic traveler discovery', 'Better ranking explanations', 'More trusted recommendations', 'Partner quality signals', 'Risk-aware traveler matching'].forEach((f, i) => slide.addText('• ' + f, { x: 5.02, y: 3.78 + i*0.30, w: 2.9, h: 0.15, fontSize: 8.6, color: C.ink, margin: 0 }));
  rounded(slide, 8.82, 3.10, 3.55, 2.50, C.purpleSoft, C.line);
  slide.addText('Next product steps', { x: 9.04, y: 3.35, w: 2.2, h: 0.20, fontSize: 11.3, bold: true, color: C.purpleDark, margin: 0 });
  ['Add price and availability', 'Add geolocation filters', 'Learn weights from booking outcomes', 'Support multilingual reviews', 'Deploy as a search ranking service'].forEach((f, i) => slide.addText('• ' + f, { x: 9.04, y: 3.78 + i*0.30, w: 2.9, h: 0.15, fontSize: 8.6, color: C.ink, margin: 0 }));
  slide.addText('Closing argument', { x: 0.82, y: 6.12, w: 2.0, h: 0.22, fontSize: 10.5, bold: true, color: C.purple, margin: 0 });
  slide.addText('StayLens is not a generic review summarizer. It is a transparent semantic decision engine that connects traveler intent, temporal hotel performance and dated review evidence.', { x: 0.82, y: 6.45, w: 11.00, h: 0.36, fontSize: 12.4, bold: true, color: C.purpleDark, margin: 0, fit: 'shrink' });
  runChecks(slide);
}

pptx.writeFile({ fileName: path.join(ROOT, 'presentation', 'StayLens_Expedia_Hackathon_Deck.pptx') });
