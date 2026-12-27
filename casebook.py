"""Private, user-owned CAPA history. No database, credentials or network access."""

import json
import re
from datetime import datetime, timezone

from rca_core import (
    ACTION_FIELDS, ROOT_PENDING, ROOT_VERIFIED, SIX_M, clean_text,
    plant_today, parse_action_date, readiness_status, review_result, schedule_status,
)

CASEBOOK_VERSION = 1
MAX_CASES = 200
MAX_BYTES = 4 * 1024 * 1024
ID_PATTERN = re.compile(r"CAPA-\d{8}-[0-9A-F]{8}\Z")


def _string(value, label, limit=12000):
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text.")
    if len(value) > limit:
        raise ValueError(f"{label} is too long (maximum {limit} characters).")
    if clean_text(value) != value.strip():
        raise ValueError(f"{label} contains unsupported characters.")
    return value.strip()


def _lines(value, label):
    if not isinstance(value, list) or len(value) > 100:
        raise ValueError(f"{label} must contain no more than 100 text items.")
    return [_string(item, label) for item in value]


def validate_record(record, as_of=None):
    """Validate and normalize imported data before it may become an active case."""
    if not isinstance(record, dict):
        raise ValueError("Invalid case record.")
    meta = record.get("meta")
    data = record.get("data")
    if not isinstance(meta, dict) or not isinstance(data, dict):
        raise ValueError("Each case must include metadata and investigation data.")
    meta_fields = {
        "id": 40, "date": 30, "stage": 180, "problem_type": 180,
        "severity": 80, "defect": 6000, "reference": 180,
        "observations": 6000, "source": 100,
    }
    checked_meta = {key: _string(meta.get(key, ""), key, limit)
                    for key, limit in meta_fields.items()}
    case_id = checked_meta["id"]
    if not ID_PATTERN.fullmatch(case_id):
        raise ValueError("Invalid CAPA ID.")
    try:
        created = datetime.strptime(checked_meta["date"], "%d-%b-%Y").date()
        if created.strftime("%Y%m%d") != case_id.split("-")[1]:
            raise ValueError
    except ValueError:
        raise ValueError(f"{case_id}: invalid or inconsistent case date.") from None
    if not all(checked_meta[k] for k in ("stage", "problem_type", "severity", "defect", "source")):
        raise ValueError(f"{case_id}: required case metadata is missing.")

    draft = {}
    for field in ("containment", "five_whys", "evidence_to_check"):
        draft[field] = _lines(data.get(field, []), field)
    fishbone = data.get("fishbone", {})
    if not isinstance(fishbone, dict):
        raise ValueError(f"{case_id}: invalid fishbone register.")
    draft["fishbone"] = {key: _lines(fishbone.get(key, []), key) for key in SIX_M}
    for field in ("suspected_root_cause", "verified_root_cause", "verification_evidence",
                  "effectiveness_evidence", "effectiveness_date", "effectiveness_outcome",
                  *(key for key, _ in ACTION_FIELDS)):
        default = "Pending" if field == "effectiveness_outcome" else ""
        draft[field] = _string(data.get(field, default), field)
    assignments = data.get("assignments", {})
    if not isinstance(assignments, dict):
        raise ValueError(f"{case_id}: invalid action assignments.")
    draft["assignments"] = {}
    for key, _ in ACTION_FIELDS:
        a = assignments.get(key, {})
        if not isinstance(a, dict):
            raise ValueError(f"{case_id}: invalid action record.")
        draft["assignments"][key] = {
            field: _string(a.get(field, "Not started" if field == "status" else ""), field)
            for field in ("owner", "target", "status", "completed_on", "completion_evidence")
        }
    status = data.get("root_status", ROOT_PENDING)
    if status not in (ROOT_PENDING, ROOT_VERIFIED):
        raise ValueError(f"{case_id}: invalid root cause status.")
    checked_data = review_result(draft, checked_meta["severity"], status == ROOT_VERIFIED, as_of)
    updated_at = _string(record.get("updated_at", ""), "Updated date", 50)
    try:
        updated = datetime.fromisoformat(updated_at)
        if updated.tzinfo is None:
            raise ValueError
    except ValueError:
        raise ValueError(f"{case_id}: invalid last-saved date.") from None
    return {"meta": checked_meta, "data": checked_data, "updated_at": updated.astimezone(timezone.utc).isoformat()}


def make_record(meta, data, as_of=None):
    return validate_record({"meta": meta, "data": data,
                            "updated_at": datetime.now(timezone.utc).isoformat()}, as_of)


def serialize_casebook(records):
    """Used for both export and preflight before changing session state."""
    if len(records) > MAX_CASES:
        raise ValueError(f"A casebook supports up to {MAX_CASES} cases. Download this archive before starting a separate casebook.")
    payload = {"format": "EdgeGuard CAPA casebook", "version": CASEBOOK_VERSION,
               "cases": list(records.values())}
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8")
    if len(encoded) > MAX_BYTES:
        raise ValueError("Casebook exceeds 4 MB. Download the existing archive before starting a separate casebook.")
    return encoded


def deserialize_casebook(raw, as_of=None):
    """Import JSON only, bounded in size and structure. Never execute uploaded content."""
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("Use a valid EdgeGuard JSON file no larger than 4 MB.")
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError, RecursionError):
        raise ValueError("The file is not a valid EdgeGuard JSON casebook.") from None
    if (not isinstance(payload, dict) or payload.get("format") != "EdgeGuard CAPA casebook"
            or type(payload.get("version")) is not int or payload.get("version") != CASEBOOK_VERSION):
        raise ValueError("Unsupported casebook format or version.")
    cases = payload.get("cases")
    if not isinstance(cases, list) or len(cases) > MAX_CASES:
        raise ValueError(f"A casebook must contain at most {MAX_CASES} cases.")
    result = {}
    for record in cases:
        checked = validate_record(record, as_of)
        key = checked["meta"]["id"]
        if key in result:
            raise ValueError(f"Duplicate case ID in file: {key}")
        result[key] = checked
    serialize_casebook(result)
    return result


def merge_casebooks(current, imported):
    """Never replace a different existing record, even when its date is older."""
    merged = dict(current)
    conflicts = []
    added = 0
    for key, record in imported.items():
        if key not in merged:
            merged[key] = record
            added += 1
        elif (merged[key]["meta"], merged[key]["data"]) != (record["meta"], record["data"]):
            conflicts.append(key)
    if conflicts:
        raise ValueError("Import canceled: differing copies of " + ", ".join(conflicts[:5])
                         + ". Export your current casebook before clearing the session and opening the other copy.")
    serialize_casebook(merged)
    return merged, added


def upsert_case(records, record):
    result = dict(records)
    result[record["meta"]["id"]] = record
    serialize_casebook(result)
    return result


def dashboard(records, as_of=None):
    """All counts come from saved records; unscheduled tasks are tracked separately."""
    today = as_of or plant_today()
    cases = []
    actions = []
    for record in records.values():
        meta, data = record["meta"], record["data"]
        case_status = readiness_status(data)
        case_actions = []
        for key, label in ACTION_FIELDS:
            assignment = data["assignments"][key]
            schedule = schedule_status(assignment, today)
            action_row = {
                "CAPA ID": meta["id"],
                "Reference": meta["reference"],
                "Process": meta["stage"],
                "Action": label,
                "Owner": assignment["owner"] or "Unassigned",
                "Target": assignment["target"] or "Not scheduled",
                "Action status": assignment["status"],
                "Schedule": schedule,
                "Days overdue": (today - parse_action_date(assignment["target"])).days
                if schedule == "Overdue" else 0,
            }
            actions.append(action_row)
            case_actions.append(action_row)
        cases.append({
            "CAPA ID": meta["id"],
            "Date": meta["date"],
            "Process": meta["stage"],
            "Reference": meta["reference"],
            "Problem": meta["defect"],
            "Severity": meta["severity"],
            "Completed actions": f"{sum(a['Action status'] == 'Completed' for a in case_actions)}/3",
            "Overdue": sum(a["Schedule"] == "Overdue" for a in case_actions),
            "Effectiveness": data["effectiveness_outcome"],
            "QMS readiness": case_status,
        })
    return {
        "cases": cases,
        "actions": actions,
        "total": len(cases),
        "overdue": sum(a["Schedule"] == "Overdue" for a in actions),
        "due_today": sum(a["Schedule"] == "Due today" for a in actions),
        "unscheduled": sum(a["Schedule"] == "Unscheduled" for a in actions),
        "effective": sum(c["Effectiveness"] == "Effective" for c in cases),
        "ineffective": sum(c["Effectiveness"] == "Ineffective" for c in cases),
        "ready": sum(c["QMS readiness"] == "Ready for QMS approval" for c in cases),
    }
