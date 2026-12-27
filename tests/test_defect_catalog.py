"""Coverage of the shared process/category/defect catalog."""
import unittest

from defect_catalog import (
    PROCESS_STAGES, PROBLEM_TYPES, STAGE_CATALOG, OTHER, HARDNESS, BURR, EDGE,
    WRAPPING, PACKAGING, YIELD, category_options, matching_defects, make_defect_template,
)


class DefectCatalogTest(unittest.TestCase):
    def test_every_stage_offers_valid_unique_categories_and_manual_entry(self):
        self.assertEqual(set(STAGE_CATALOG), set(PROCESS_STAGES))
        for stage in PROCESS_STAGES:
            with self.subTest(stage=stage):
                categories = category_options(stage)
                self.assertIn(OTHER, categories)
                self.assertEqual(len(categories), len(set(categories)))
                self.assertTrue(set(categories) <= set(PROBLEM_TYPES))
                all_categories = category_options(stage, True)
                self.assertEqual(set(all_categories), set(PROBLEM_TYPES))
                self.assertEqual(all_categories[:len(categories)], categories)
                for category in all_categories:
                    symptoms = matching_defects(stage, category)
                    self.assertEqual(len(symptoms), len(set(symptoms)))
                    if category == OTHER:
                        self.assertEqual(symptoms, [])
                    else:
                        self.assertTrue(symptoms)

    def test_recommended_defects_match_process(self):
        for index, category, symptom in (
            (2, BURR, "Excessive punching burr"),
            (2, YIELD, "Blade count per kilogram below expected value"),
            (4, HARDNESS, "Hardness below specification"),
            (9, EDGE, "Micro-chipping on cutting edge"),
            (15, WRAPPING, "Blade wrapper slipping / misfeeding"),
            (16, PACKAGING, "Cellophane sealing defect"),
        ):
            stage = PROCESS_STAGES[index]
            with self.subTest(stage=stage, category=category):
                self.assertIn(category, category_options(stage))
                self.assertIn(symptom, matching_defects(stage, category))
                self.assertNotIn("Unrelated symptom", matching_defects(stage, category))

    def test_cross_process_override_exposes_other_categories(self):
        stage = PROCESS_STAGES[4]
        self.assertNotIn(WRAPPING, category_options(stage))
        self.assertIn(WRAPPING, category_options(stage, True))
        self.assertIn("Wrapper slipping or misfeeding", matching_defects(stage, WRAPPING))

    def test_template_matches_selected_scope_without_invented_measurements(self):
        stage = PROCESS_STAGES[4]
        symptom = "Hardness below specification"
        template = make_defect_template(stage, HARDNESS, symptom)
        self.assertIn(stage, template)
        self.assertIn(HARDNESS, template)
        self.assertIn(symptom, template)
        self.assertIn("[enter actual finding]", template)
        self.assertIn("[enter requirement]", template)
        illustrative = make_defect_template(stage, HARDNESS, symptom, illustrative=True)
        self.assertIn("not actual plant data", illustrative)
        self.assertIn(symptom, illustrative)
        self.assertNotIn("Micro-chipping on cutting edge", illustrative)


if __name__ == "__main__":
    unittest.main()
