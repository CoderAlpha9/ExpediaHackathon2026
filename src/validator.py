from __future__ import annotations

from typing import Any


def validate_official_output(records: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(records, list):
        return {"valid": False, "errors": ["Root output must be a list of profile records."], "profile_count": 0}

    profile_ids = set()
    required_profile = {"profile_id", "archetype", "desired_dims", "top_hotels"}
    required_hotel = {"rank", "hotel_id", "hotel_name", "hotel_category", "score"}

    for i, record in enumerate(records):
        missing = required_profile.difference(record)
        if missing:
            errors.append(f"Record {i} missing fields: {sorted(missing)}")
            continue
        profile_ids.add(record["profile_id"])
        hotels = record.get("top_hotels", [])
        if len(hotels) != 5:
            errors.append(f"{record['profile_id']} has {len(hotels)} hotels, expected 5.")
        ranks = [h.get("rank") for h in hotels]
        if ranks != [1, 2, 3, 4, 5]:
            errors.append(f"{record['profile_id']} ranks are {ranks}, expected [1, 2, 3, 4, 5].")
        hotel_ids = [h.get("hotel_id") for h in hotels]
        if len(set(hotel_ids)) != len(hotel_ids):
            errors.append(f"{record['profile_id']} has duplicate hotel recommendations.")
        for j, hotel in enumerate(hotels):
            missing_h = required_hotel.difference(hotel)
            if missing_h:
                errors.append(f"{record['profile_id']} hotel {j + 1} missing fields: {sorted(missing_h)}")
            if not isinstance(hotel.get("score"), (int, float)):
                errors.append(f"{record['profile_id']} hotel {j + 1} score is not numeric.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "profile_count": len(profile_ids),
        "records_checked": len(records),
    }
