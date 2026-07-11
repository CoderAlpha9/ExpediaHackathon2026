"""Central configuration for StayLens.

The project intentionally keeps the scoring logic transparent. Users can inspect
how each traveler profile influences hotel ranking and how review evidence is used.
"""

ASPECTS = [
    "safety",
    "location_central",
    "local_culture",
    "business_wifi",
    "quietness",
    "family_facilities",
    "spa_wellness",
    "service",
    "luxury",
    "value",
    "nightlife",
    "dining",
    "accessibility",
    "beach_access",
    "cleanliness",
]

# Phrase rules are deliberately readable. They reflect the templated nature of the
# supplied corpus while still leaving room for fallback matching in src/profile_parser.py.
PHRASE_RULES = [
    # safety
    ("felt completely safe", "safety", 1),
    ("very secure here", "safety", 1),
    ("safe neighborhood", "safety", 1),
    ("quiet, safe neighborhood", "safety", 1),
    ("sketchy after dark", "safety", -1),
    ("didn't feel safe", "safety", -1),
    ("poorly lit surroundings", "safety", -1),
    ("made me uneasy", "safety", -1),

    # central location and walkability
    ("perfect central location", "location_central", 1),
    ("short stroll away", "location_central", 1),
    ("heart of the city", "location_central", 1),
    ("walking distance", "location_central", 1),
    ("far from everything", "location_central", -1),
    ("long, expensive taxi", "location_central", -1),
    ("felt quite isolated", "location_central", -1),
    ("nothing within walking distance", "location_central", -1),

    # local culture
    ("authentic local markets", "local_culture", 1),
    ("family-run eateries", "local_culture", 1),
    ("real culture", "local_culture", 1),
    ("artisans and street food", "local_culture", 1),
    ("genuine local neighborhood", "local_culture", 1),
    ("not a tourist bubble", "local_culture", 1),
    ("touristy strip", "local_culture", -1),
    ("generic tourist zone", "local_culture", -1),
    ("no local character", "local_culture", -1),
    ("hard to find anything authentic", "local_culture", -1),

    # business and remote work
    ("business center", "business_wifi", 1),
    ("conference facilities", "business_wifi", 1),
    ("meeting rooms were well-equipped", "business_wifi", 1),
    ("wifi was rock solid", "business_wifi", 1),
    ("fast reliable internet", "business_wifi", 1),
    ("proper desk", "business_wifi", 1),
    ("wifi kept dropping", "business_wifi", -1),
    ("internet was far too slow", "business_wifi", -1),
    ("no proper workspace", "business_wifi", -1),

    # quietness
    ("soundproofing was superb", "quietness", 1),
    ("slept beautifully", "quietness", 1),
    ("very quiet", "quietness", 1),
    ("wonderfully peaceful", "quietness", 1),
    ("blackout curtains", "quietness", 1),
    ("constant street noise", "quietness", -1),
    ("hard to sleep", "quietness", -1),
    ("room was noisy", "quietness", -1),
    ("thin walls", "quietness", -1),
    ("nearby construction", "quietness", -1),

    # family
    ("kids loved the pool", "family_facilities", 1),
    ("wonderful with our toddler", "family_facilities", 1),
    ("connecting rooms", "family_facilities", 1),
    ("kids' club", "family_facilities", 1),
    ("high chairs", "family_facilities", 1),
    ("family suite", "family_facilities", 1),
    ("plenty for children", "family_facilities", 1),
    ("not great for kids", "family_facilities", -1),
    ("nothing for the little ones", "family_facilities", -1),
    ("staff seemed annoyed by children", "family_facilities", -1),
    ("cramped rooms", "family_facilities", -1),

    # wellness and spa
    ("spa was a highlight", "spa_wellness", 1),
    ("serene relaxation pool", "spa_wellness", 1),
    ("proper retreat", "spa_wellness", 1),
    ("yoga in the morning", "spa_wellness", 1),
    ("excellent spa", "spa_wellness", 1),
    ("wonderful wellness facilities", "spa_wellness", 1),
    ("treatments left us completely refreshed", "spa_wellness", 1),
    ("wellness facilities were tired", "spa_wellness", -1),
    ("pool was often closed", "spa_wellness", -1),
    ("spa was small", "spa_wellness", -1),
    ("underwhelming", "spa_wellness", -1),

    # service and luxury
    ("staff went above and beyond", "service", 1),
    ("warm, attentive service", "service", 1),
    ("front desk was friendly", "service", 1),
    ("incredibly helpful", "service", 1),
    ("team remembered our names", "service", 1),
    ("anticipated everything", "service", 1),
    ("service was indifferent", "service", -1),
    ("slow throughout", "service", -1),
    ("front desk was rude", "service", -1),
    ("unhelpful", "service", -1),

    ("pure luxury", "luxury", 1),
    ("utterly indulgent", "luxury", 1),
    ("impeccable five-star service", "luxury", 1),
    ("every tiny detail considered", "luxury", 1),
    ("refinement and personal service", "luxury", 1),
    ("world-class", "luxury", 1),
    ("called itself five-star", "luxury", -1),
    ("distinctly mid-range", "luxury", -1),
    ("didn't live up", "luxury", -1),
    ("luxury billing", "luxury", -1),

    # value
    ("great bang for your buck", "value", 1),
    ("excellent value", "value", 1),
    ("affordable and comfortable", "value", 1),
    ("smart choice for a tighter budget", "value", 1),
    ("overpriced", "value", -1),
    ("far too expensive", "value", -1),
    ("average, no-frills", "value", -1),
    ("breakfast was overpriced", "value", -1),

    # nightlife and dining
    ("great bars and clubs", "nightlife", 1),
    ("nightlife nearby was excellent", "nightlife", 1),
    ("rooftop bar was packed", "nightlife", 1),
    ("buzzing area after dark", "nightlife", 1),
    ("lively spots", "nightlife", 1),
    ("dead quiet at night", "nightlife", -1),
    ("nothing to do in the area", "nightlife", -1),
    ("don't come here for nightlife", "nightlife", -1),
    ("everything shuts early", "nightlife", -1),
    ("sleepy", "nightlife", -1),

    ("outstanding dining", "dining", 1),
    ("never felt the need to eat elsewhere", "dining", 1),
    ("on-site restaurant was a highlight", "dining", 1),
    ("beautifully prepared local dishes", "dining", 1),
    ("breakfast spread was extensive", "dining", 1),
    ("genuinely delicious", "dining", 1),
    ("restaurant was disappointing", "dining", -1),
    ("menu was very limited", "dining", -1),
    ("surprisingly basic", "dining", -1),

    # accessibility, beach and cleanliness
    ("fully step-free", "accessibility", 1),
    ("spacious, well-designed accessible room", "accessibility", 1),
    ("ramps and lifts everywhere", "accessibility", 1),
    ("wide doorways", "accessibility", 1),
    ("roll-in shower", "accessibility", 1),
    ("helpful staff", "accessibility", 1),
    ("not accessible", "accessibility", -1),
    ("no ramps", "accessibility", -1),
    ("lift didn't reach", "accessibility", -1),
    ("step-heavy layout", "accessibility", -1),
    ("reduced mobility", "accessibility", -1),

    ("direct beach access", "beach_access", 1),
    ("beachfront setting", "beach_access", 1),
    ("beautiful stretch of beach", "beach_access", 1),
    ("loungers ready", "beach_access", 1),
    ("woke up to the sea", "beach_access", 1),
    ("no real beach access", "beach_access", -1),
    ("rocky shore", "beach_access", -1),
    ("beach was a 20-minute drive", "beach_access", -1),
    ("not 'on the beach'", "beach_access", -1),

    ("spotlessly clean", "cleanliness", 1),
    ("immaculate bathroom", "cleanliness", 1),
    ("sparkling clean", "cleanliness", 1),
    ("well maintained", "cleanliness", 1),
    ("housekeeping was impeccable", "cleanliness", 1),
    ("room was fresh", "cleanliness", 1),
    ("room wasn't clean", "cleanliness", -1),
    ("hair in the bathroom", "cleanliness", -1),
    ("housekeeping was inconsistent", "cleanliness", -1),
    ("carpets looked grubby", "cleanliness", -1),
]

GENERIC_PHRASES = [
    "booked this for a short trip",
    "chose this hotel based on the reviews",
    "second time staying at this property",
    "stayed here for a few nights",
    "stopped here on a longer trip",
    "we had high hopes for this stay",
    "overall a solid choice",
    "would consider returning",
    "would book again without hesitation",
    "mixed feelings overall but mostly positive",
    "decent for one night, not for longer",
    "not sure i'd come back",
]

PROFILE_WEIGHTS = {
    "solo_female_culture": {"safety": 0.38, "location_central": 0.25, "local_culture": 0.25, "service": 0.07, "quietness": 0.05},
    "business": {"business_wifi": 0.40, "quietness": 0.20, "location_central": 0.20, "service": 0.10, "value": 0.10},
    "family": {"family_facilities": 0.40, "cleanliness": 0.20, "location_central": 0.15, "service": 0.15, "value": 0.10},
    "romantic": {"spa_wellness": 0.30, "service": 0.22, "quietness": 0.22, "luxury": 0.16, "dining": 0.10},
    "budget": {"value": 0.40, "local_culture": 0.25, "nightlife": 0.20, "location_central": 0.15},
    "luxury": {"luxury": 0.35, "service": 0.25, "spa_wellness": 0.20, "quietness": 0.10, "dining": 0.10},
    "culinary": {"dining": 0.35, "local_culture": 0.25, "location_central": 0.20, "service": 0.10, "value": 0.10},
    "accessibility": {"accessibility": 0.45, "service": 0.20, "location_central": 0.20, "safety": 0.10, "quietness": 0.05},
    "beach": {"beach_access": 0.35, "spa_wellness": 0.20, "dining": 0.15, "service": 0.15, "value": 0.15},
    "remote_worker": {"business_wifi": 0.40, "quietness": 0.25, "value": 0.20, "location_central": 0.10, "cleanliness": 0.05},
    "group_nightlife": {"nightlife": 0.35, "location_central": 0.25, "value": 0.20, "dining": 0.10, "local_culture": 0.10},
    "wellness": {"spa_wellness": 0.40, "cleanliness": 0.25, "quietness": 0.20, "service": 0.10, "value": 0.05},
}

CRITICAL_DIMS = {
    "solo_female_culture": ["safety"],
    "accessibility": ["accessibility"],
}

ARCHETYPE_LABELS = {
    "solo_female_culture": "Solo cultural traveler",
    "business": "Business traveler",
    "family": "Family traveler",
    "romantic": "Romantic getaway",
    "budget": "Budget backpacker",
    "luxury": "Luxury traveler",
    "culinary": "Culinary traveler",
    "accessibility": "Accessible travel",
    "beach": "Beach vacation",
    "remote_worker": "Remote worker",
    "group_nightlife": "Group nightlife trip",
    "wellness": "Wellness retreat",
}

ASPECT_DESCRIPTIONS = {
    "safety": "A hotel and surrounding area that feel secure, well lit and comfortable for solo travelers.",
    "location_central": "A central and walkable hotel near major sights, offices and useful city areas.",
    "local_culture": "Easy access to authentic neighborhoods, local markets, street food and cultural experiences.",
    "business_wifi": "Reliable fast WiFi, a proper desk, meeting rooms and practical facilities for work trips.",
    "quietness": "Quiet rooms, good soundproofing and a restful environment for sleep or focused work.",
    "family_facilities": "Family friendly rooms, connecting rooms, pools, kids facilities and staff who welcome children.",
    "spa_wellness": "High quality spa, wellness treatments, yoga, relaxation areas and restorative facilities.",
    "service": "Helpful, attentive and responsive staff who provide warm and reliable service.",
    "luxury": "Refined surroundings, privacy, premium details and genuinely high end service.",
    "value": "A fair price for the experience, with good affordability and strong value for money.",
    "nightlife": "Convenient access to lively bars, clubs, entertainment and an active evening scene.",
    "dining": "Strong breakfast, restaurants, local dishes and consistently good food experiences.",
    "accessibility": "Step free access, ramps, lifts, wide doorways, accessible bathrooms and mobility friendly design.",
    "beach_access": "Direct or very convenient access to a usable beach and a genuine beachfront setting.",
    "cleanliness": "Spotless rooms, clean bathrooms and dependable housekeeping throughout the stay.",
}

ASPECT_QUERY_EXAMPLES = {
    "safety": [
        "I need somewhere safe to walk back to at night.",
        "Security and a well lit neighborhood matter most.",
        "I am traveling alone and want to feel secure.",
    ],
    "location_central": [
        "I want to stay in the center and walk everywhere.",
        "Keep me close to the office district and main attractions.",
        "I do not want long taxi rides.",
    ],
    "local_culture": [
        "I want local markets and authentic neighborhoods.",
        "I prefer street food and culture over tourist zones.",
        "I want to experience the real character of the city.",
    ],
    "business_wifi": [
        "I need reliable internet and a desk for video calls.",
        "This is a work trip with meetings and remote work.",
        "Fast WiFi and business facilities are essential.",
    ],
    "quietness": [
        "I need a peaceful room with no street noise.",
        "I want to sleep well and focus without interruptions.",
        "Good soundproofing is important.",
    ],
    "family_facilities": [
        "I am traveling with young children and need a pool.",
        "We need connecting rooms and family friendly facilities.",
        "The hotel should be welcoming to toddlers and kids.",
    ],
    "spa_wellness": [
        "I want a proper spa and wellness retreat.",
        "Massages, yoga and relaxation facilities are a priority.",
        "I am planning a restorative self care stay.",
    ],
    "service": [
        "I value attentive staff and helpful front desk support.",
        "Warm personal service matters to me.",
        "I want staff who respond quickly and professionally.",
    ],
    "luxury": [
        "I want refined five star comfort and privacy.",
        "Budget is flexible if the experience feels truly premium.",
        "I expect polished luxury and attention to detail.",
    ],
    "value": [
        "I need a good hotel on a tight budget.",
        "Value for money matters more than luxury.",
        "I want an affordable stay that still feels comfortable.",
    ],
    "nightlife": [
        "I want bars, clubs and a lively evening scene nearby.",
        "The hotel should be close to nightlife and entertainment.",
        "We are traveling with friends and want to go out at night.",
    ],
    "dining": [
        "Great restaurants and local food are central to the trip.",
        "I care about breakfast and strong on site dining.",
        "I want to stay near excellent food experiences.",
    ],
    "accessibility": [
        "I use a wheelchair and need full step free access.",
        "Ramps, lifts and an accessible bathroom are essential.",
        "The property must work well for reduced mobility.",
    ],
    "beach_access": [
        "I want direct access to a usable beach.",
        "A real beachfront setting is important.",
        "I want to wake up near the sea and avoid transport to the beach.",
    ],
    "cleanliness": [
        "The room and bathroom must be spotless.",
        "Reliable housekeeping is one of my main priorities.",
        "I care strongly about hygiene and room cleanliness.",
    ],
}

SEMANTIC_MODEL_DIR = "models/staylens-semantic-mini"
SEMANTIC_INDEX_PATH = "data/processed/semantic_review_index.faiss"
SEMANTIC_METADATA_PATH = "data/processed/semantic_review_metadata.json"
SEMANTIC_EMBEDDINGS_PATH = "data/processed/semantic_review_embeddings.npy"
DEFAULT_HF_GENERATOR = "google/flan-t5-small"
