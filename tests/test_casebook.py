import csv
import io
import json
import unittest
from copy import deepcopy
from datetime import date

from docx import Document

from casebook import (
    dashboard, deserialize_casebook, make_record, merge_casebooks,
    serialize_casebook, upsert_case, MAX_BYTES,
)
from rca_core import (
    ACTION_FIELDS, ROOT_PENDING, SIX_M, blank_result, build_case_meta,
    readiness_status, review_result, schedule_status, tracker_csv,
)
from reporting import build_a4_word_report, draw_a4_fishbone


TODAY = date(2027, 1, 15)


def create_meta():
    return build_case_meta("Finish Grinding & Honing", "Sharpness", "Major",
                           "Micro-chipping on cutting edges", "Batch B-109",
                           "Inspection record IR-7", "Manual draft")


def completed_fields():
    fields = blank_result("Major")
    fields.update(
        containment=["Isolated batch"],
        five_whys=["Investigate failure chain"],
        fishbone={key: ["Candidate"] for key in SIX_M},
        verified_root_cause="Dressing setup differed from approved setup.",
        verification_evidence="Trial R-17",
        corrective_action="Restore approved dressing setup",
        preventive_action="Add dressing check to setup",
        verification="Examine follow-up batches",
        effectiveness_outcome="Effective",
        effectiveness_date="2027-01-14",
        effectiveness_evidence="Follow-up records meet the approved criterion.",
    )
    for key, _ in ACTION_FIELDS:
        fields["assignments"][key] = {
            "owner": "QC Engineer", "target": "2027-01-13",
            "status": "Completed",
            "completed_on": "2027-01-14" if key == "verification" else "2027-01-12",
            "completion_evidence": "Completion record R-20",
        }
    return fields


class CasebookTests(unittest.TestCase):
    def test_status_boundaries(self):
        for target, expected in [("2027-01-14", "Overdue"), ("2027-01-15", "Due today"),
                                 ("2027-01-16", "Open"), ("", "Unscheduled"), ("bad", "Invalid date")]:
            self.assertEqual(schedule_status({"target": target, "status": "In progress"}, TODAY), expected)
        self.assertEqual(schedule_status({"target": "2027-01-14", "status": "Completed",
                                          "completed_on": "2027-01-15"}, TODAY), "Completed late")
        self.assertEqual(schedule_status({"target": "2027-01-14", "status": "Completed",
                                          "completed_on": "2027-01-14"}, TODAY), "Completed")

    def test_mandatory_completion_record(self):
        fields = completed_fields()
        fields["assignments"]["corrective_action"]["completion_evidence"] = ""
        with self.assertRaisesRegex(ValueError, "completion requires"):
            review_result(fields, "Major", confirm=True, as_of=TODAY)
        fields = completed_fields()
        fields["assignments"]["corrective_action"]["completed_on"] = "2027-01-16"
        with self.assertRaisesRegex(ValueError, "future"):
            review_result(fields, "Major", confirm=True, as_of=TODAY)
        fields = blank_result("Major")
        fields["assignments"]["corrective_action"]["target"] = "31-Feb-2027"
        with self.assertRaisesRegex(ValueError, "valid date"):
            review_result(fields, "Major", as_of=TODAY)

    def test_effectiveness_validation_and_readiness(self):
        fields = completed_fields()
        data = review_result(fields, "Major", confirm=True, as_of=TODAY)
        self.assertEqual(readiness_status(data), "Ready for QMS approval")
        pending = review_result(fields, "Major", confirm=False, as_of=TODAY)
        self.assertEqual(pending["root_status"], ROOT_PENDING)
        self.assertEqual(readiness_status(pending), "Root cause pending")
        fields["effectiveness_evidence"] = ""
        with self.assertRaisesRegex(ValueError, "supporting evidence"):
            review_result(fields, "Major", confirm=True, as_of=TODAY)
        fields = completed_fields()
        fields["assignments"]["preventive_action"] = {"status": "In progress", "target": "2027-01-15"}
        with self.assertRaisesRegex(ValueError, "completed on or before"):
            review_result(fields, "Major", confirm=True, as_of=TODAY)
        fields = completed_fields()
        fields["effectiveness_outcome"] = "Ineffective"
        ineffective = review_result(fields, "Major", confirm=True, as_of=TODAY)
        self.assertEqual(readiness_status(ineffective), "Reassessment required")

    def test_casebook_roundtrip_and_import_does_not_overwrite(self):
        meta = create_meta()
        data = review_result(completed_fields(), "Major", confirm=True, as_of=TODAY)
        record = make_record(meta, data, TODAY)
        book = upsert_case({}, record)
        restored = deserialize_casebook(serialize_casebook(book), TODAY)
        self.assertEqual(restored, book)
        merged, added = merge_casebooks(book, restored)
        self.assertEqual(added, 0)
        self.assertEqual(merged, book)
        changed = deepcopy(record)
        changed["data"]["suspected_root_cause"] = "Different version"
        with self.assertRaisesRegex(ValueError, "Import canceled"):
            merge_casebooks(book, upsert_case({}, changed))
        self.assertEqual(book[meta["id"]], record)
        other = make_record(create_meta(), blank_result("Major"), TODAY)
        merged, added = merge_casebooks(book, upsert_case({}, other))
        self.assertEqual(added, 1)
        self.assertEqual(len(merged), 2)

    def test_reject_invalid_imports(self):
        for raw in (b"not json", b"{}", b"[]" , b"x" * (MAX_BYTES + 1),
                    b'{"format":"EdgeGuard CAPA casebook","version":true,"cases":[]}'):
            with self.assertRaises(ValueError):
                deserialize_casebook(raw, TODAY)
        record = make_record(create_meta(), blank_result("Major"), TODAY)
        payload = json.loads(serialize_casebook({record["meta"]["id"]: record}))
        payload["cases"].append(record)
        with self.assertRaisesRegex(ValueError, "Duplicate case ID"):
            deserialize_casebook(json.dumps(payload).encode(), TODAY)
        payload["cases"] = [record]
        payload["cases"][0]["data"]["root_status"] = "Verified by investigator"
        with self.assertRaisesRegex(ValueError, "verified cause"):
            deserialize_casebook(json.dumps(payload).encode(), TODAY)

    def test_dashboard_and_tracker_across_cases(self):
        first = make_record(create_meta(), review_result(completed_fields(), "Major", True, TODAY), TODAY)
        second_fields = blank_result("Major")
        second_fields["assignments"]["corrective_action"]["target"] = "2027-01-14"
        second_fields["assignments"]["preventive_action"]["target"] = "2027-01-15"
        second = make_record(create_meta(), review_result(second_fields, "Major", as_of=TODAY), TODAY)
        book = upsert_case(upsert_case({}, first), second)
        metrics = dashboard(book, TODAY)
        self.assertEqual(metrics["total"], 2)
        self.assertEqual(metrics["overdue"], 1)
        self.assertEqual(metrics["due_today"], 1)
        self.assertEqual(metrics["unscheduled"], 1)
        self.assertEqual(metrics["ready"], 1)
        self.assertEqual(metrics["effective"], 1)
        rows = list(csv.DictReader(io.StringIO(tracker_csv(book.values(), TODAY).decode("utf-8-sig"))))
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(row["Schedule status"] == "Overdue" for row in rows), 1)
        self.assertEqual(sum(row["Schedule status"] == "Completed late" for row in rows), 1)

    def test_report_includes_effectiveness_and_completed_action(self):
        fields = completed_fields()
        meta = create_meta()
        data = review_result(fields, "Major", confirm=True, as_of=TODAY)
        png = draw_a4_fishbone(meta["defect"], meta["stage"], data["fishbone"], meta["date"])
        doc = Document(io.BytesIO(build_a4_word_report(data, meta, png)))
        all_text = "\n".join([p.text for p in doc.paragraphs] +
                             [cell.text for table in doc.tables for row in table.rows for cell in row.cells])
        for expected in ("Completion record R-20", "Completed: 2027-01-14",
                         "Follow-up records meet the approved criterion.",
                         "Ready for QMS approval", "Open – Draft pending approval"):
            self.assertIn(expected, all_text)


if __name__ == "__main__":
    unittest.main()
