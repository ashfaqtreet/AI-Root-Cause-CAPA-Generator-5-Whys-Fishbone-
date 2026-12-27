import csv
import io
import unittest
from zipfile import ZipFile

from docx import Document
from PIL import Image

from rca_core import (
    SIX_M, ROOT_PENDING, ROOT_VERIFIED, action_tracker_csv,
    blank_result, build_case_meta, normalize_result, parse_json_loose,
    review_result,
)
from reporting import draw_a4_fishbone, build_a4_word_report


class RCATests(unittest.TestCase):
    def setUp(self):
        self.meta = build_case_meta(
            "Finish Grinding & Honing", "Sharpness", "Major",
            "Observed excessive micro-chipping on the cutting edge after finish grinding.",
            "Batch B-109", "Microscope inspection recorded micro-chipping.", "Manual investigation draft",
        )

    def test_fenced_json_and_irregular_shape(self):
        parsed = parse_json_loose('Here is the result: ```json\n{"fishbone":{"Environment":["High humidity"],"Man":null},"five_whys":"Why one\u005c\u006eWhy two"}\n```')
        result = normalize_result(parsed, "Major")
        self.assertEqual(result["fishbone"]["Mother Nature"], ["High humidity"])
        self.assertEqual(result["fishbone"]["Man"], [])
        self.assertEqual(result["five_whys"], ["Why one", "Why two"])
        self.assertEqual(set(result["fishbone"]), set(SIX_M))
        with self.assertRaises(ValueError):
            normalize_result([], "Major")

    def test_ai_cannot_record_verified_cause_or_assign_owner(self):
        result = normalize_result({"root_status": ROOT_VERIFIED, "verified_root_cause": "Claim",
                                   "assignments": {"corrective_action": {"owner": "Invented"}}}, "Major")
        self.assertEqual(result["root_status"], ROOT_PENDING)
        self.assertEqual(result["verified_root_cause"], "")
        self.assertEqual(result["assignments"]["corrective_action"]["owner"], "")

    def test_manual_and_investigator_review(self):
        fields = blank_result("Major")
        self.assertEqual(fields["root_status"], ROOT_PENDING)
        self.assertEqual(fields["fishbone"]["Machine"], [])
        fields.update(verified_root_cause="Dressing error", verification_evidence="")
        with self.assertRaises(ValueError):
            review_result(fields, "Major", confirm=True)
        fields["verification_evidence"] = "Trial record R-17"
        verified = review_result(fields, "Major", confirm=True)
        self.assertEqual(verified["root_status"], ROOT_VERIFIED)
        self.assertEqual(verified["verification_evidence"], "Trial record R-17")
        self.assertEqual(review_result(fields, "Major", confirm=False)["root_status"], ROOT_PENDING)

    def test_case_identity_and_csv_formula_protection(self):
        other = build_case_meta("Stage", "Type", "Major", "Evidence", "", "", "Manual")
        self.assertNotEqual(other["id"], self.meta["id"])
        edited = blank_result("Major")
        edited["corrective_action"] = "=HYPERLINK(\"https://example.com\")"
        edited["assignments"]["corrective_action"] = {"owner": "QC Eng", "target": "15-Jan-2027"}
        result = review_result(edited, "Major")
        rows = list(csv.reader(io.StringIO(action_tracker_csv(result, self.meta).decode("utf-8-sig"))))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[1][0], self.meta["id"])
        self.assertTrue(rows[1][2].startswith("'="))
        self.assertEqual(rows[1][3:5], ["QC Eng", "15-Jan-2027"])

    def test_report_and_png_reflect_saved_edits(self):
        fields = blank_result("Major")
        fields.update(
            containment=["Quarantine affected batch"],
            five_whys=["Why 1: suspected inconsistent dressing", "Why 2: inspect settings"],
            fishbone={k: ["Inspect cause A", "Measure cause B", "Trial cause C", "Fourth full cause"] for k in SIX_M},
            suspected_root_cause="Dressing setup variation",
            evidence_to_check=["Review dressing log"],
            verified_root_cause="Dressing setup error",
            verification_evidence="Trial record R-17",
            corrective_action="Correct and validate the setup",
            preventive_action="Update the setup checklist",
            verification="Review edge inspection results against approved limit",
        )
        fields["assignments"]["corrective_action"] = {"owner": "QC Engineer", "target": "15-Jan-2027"}
        data = review_result(fields, "Major", confirm=True)
        png = draw_a4_fishbone(self.meta["defect"], self.meta["stage"], data["fishbone"], self.meta["date"])
        with Image.open(io.BytesIO(png)) as image:
            self.assertEqual(image.format, "PNG")
            self.assertGreater(image.width, image.height)
        docx = build_a4_word_report(data, self.meta, png)
        with ZipFile(io.BytesIO(docx)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn(png, [archive.read(x) for x in archive.namelist() if x.startswith("word/media/")])
        doc = Document(io.BytesIO(docx))
        texts = [p.text for p in doc.paragraphs]
        texts.extend(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
        content = "\n".join(texts)
        for expected in (self.meta["id"], "Batch B-109", "Trial record R-17", "QC Engineer", "15-Jan-2027", "Fourth full cause", "Verified by investigator", "Open – Draft pending approval"):
            self.assertIn(expected, content)

    def test_blank_manual_report_can_be_generated(self):
        data = blank_result("Major")
        png = draw_a4_fishbone(self.meta["defect"], self.meta["stage"], data["fishbone"], self.meta["date"])
        doc = Document(io.BytesIO(build_a4_word_report(data, self.meta, png)))
        self.assertTrue(doc.tables)


if __name__ == "__main__":
    unittest.main()
