"""Streamlit smoke test — runs without a Groq key when UI dependencies are installed."""

import importlib.util
from pathlib import Path
import unittest

UI_AVAILABLE = all(importlib.util.find_spec(name) is not None for name in ("streamlit", "groq"))


@unittest.skipUnless(UI_AVAILABLE, "Streamlit/Groq dependencies are not installed")
class StreamlitSmokeTest(unittest.TestCase):
    def test_cascading_defect_selection_and_manual_evidence(self):
        from streamlit.testing.v1 import AppTest
        from defect_catalog import PROCESS_STAGES, HARDNESS, WRAPPING, MANUAL_DEFECT

        path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(path), default_timeout=30).run()
        self.assertFalse(app.exception)

        def select(key, value):
            app.selectbox(key=key).set_value(value).run()
            self.assertFalse(app.exception)

        def click(label):
            next(button for button in app.button if button.label == label).click().run()
            self.assertFalse(app.exception)

        heat_treatment = PROCESS_STAGES[4]
        wrapping = PROCESS_STAGES[15]
        select("stage_input", heat_treatment)
        self.assertEqual(app.selectbox(key="problem_input").value, HARDNESS)
        self.assertNotIn(WRAPPING, app.selectbox(key="problem_input").options)
        self.assertIn("Hardness below specification", app.selectbox(key="specific_defect_input").options)
        select("specific_defect_input", "Hardness below specification")
        template = app.text_area(key="defect_input").value
        self.assertIn(heat_treatment, template)
        self.assertIn("Hardness below specification", template)
        select("stage_input", wrapping)
        self.assertEqual(app.selectbox(key="problem_input").value, WRAPPING)
        self.assertEqual(app.selectbox(key="specific_defect_input").value, MANUAL_DEFECT)
        self.assertEqual(app.text_area(key="defect_input").value, "")
        self.assertIn("Blade wrapper slipping / misfeeding", app.selectbox(key="specific_defect_input").options)

        app.text_area(key="defect_input").set_value("Actual wrapper slipping observed").run()
        select("stage_input", heat_treatment)
        self.assertEqual(app.text_area(key="defect_input").value, "Actual wrapper slipping observed")
        self.assertTrue(any("different process" in item.value for item in app.warning))
        click("Start manual RCA draft")
        self.assertNotIn("rca_case", app.session_state)
        select("specific_defect_input", "Hardness above specification")
        self.assertEqual(app.text_area(key="defect_input").value, "Actual wrapper slipping observed")
        click("Use selected defect template")
        self.assertIn("Hardness above specification", app.text_area(key="defect_input").value)
        click("Start manual RCA draft")
        meta = app.session_state["rca_case"]["meta"]
        self.assertEqual(meta["stage"], heat_treatment)
        self.assertEqual(meta["problem_type"], HARDNESS)
        self.assertIn("Hardness above specification", meta["defect"])

        click("Load matching illustrative defect")
        self.assertIn("not actual plant data", app.text_area(key="defect_input").value)
        self.assertIn(heat_treatment, app.text_area(key="defect_input").value)

    def test_process_guide_and_ai_request_use_current_selection(self):
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from defect_catalog import PROCESS_STAGES, HARDNESS

        path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(path), default_timeout=30).run()
        self.assertFalse(app.exception)
        app.selectbox(key="stage_input").set_value(PROCESS_STAGES[4]).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key="problem_input").value, HARDNESS)
        self.assertTrue(any("chilled-water flow" in item.value for item in app.markdown))
        self.assertTrue(any("hardness at representative strip positions" in item.value for item in app.markdown))
        app.text_area(key="defect_input").set_value("Illustrative hardness observation")
        app.text_input(key="case_reference").set_value("PRIVATE-TEST-123")
        next(widget for widget in app.text_input if widget.label == "Groq API Key").set_value("test-only")
        with patch("groq.Groq") as fake:
            endpoint = fake.return_value.chat.completions.create
            endpoint.return_value = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                content=json.dumps({"fishbone": {"Machine": ["Check cooling flow"]}, "evidence_to_check": ["Review cooling record"]})
            ))])
            next(button for button in app.button if button.label == "Generate AI draft").click().run()
            self.assertFalse(app.exception)
            endpoint.assert_called_once()
            messages = endpoint.call_args.kwargs["messages"]
            self.assertIn("chilled-water flow", messages[0]["content"])
            self.assertNotIn("PRIVATE-TEST-123", str(messages))
            self.assertEqual(app.session_state["rca_case"]["meta"]["stage"], PROCESS_STAGES[4])
            self.assertEqual(app.session_state["rca_case"]["data"]["fishbone"]["Machine"], ["Check cooling flow"])
            self.assertEqual(app.session_state["rca_case"]["data"]["verified_root_cause"], "")

    def test_create_save_reopen_manual_cases(self):
        from streamlit.testing.v1 import AppTest

        path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(path), default_timeout=30).run()
        self.assertFalse(app.exception)

        def click(label):
            next(button for button in app.button if button.label == label).click().run()
            self.assertFalse(app.exception)

        app.text_area(key="defect_input").set_value("Illustrative micro-chipping observations")
        click("Start manual RCA draft")
        first = app.session_state["rca_case"]["meta"]["id"]
        epoch = app.session_state["review_epoch"]
        app.text_area(key=f"review::{first}::{epoch}::corrective_action").set_value("Check setup")
        app.text_input(key=f"review::{first}::{epoch}::corrective_action_owner").set_value("QC Engineer")
        click("Save review (verification pending)")
        saved = app.session_state["casebook"][first]
        self.assertEqual(saved["data"]["corrective_action"], "Check setup")
        self.assertEqual(saved["data"]["assignments"]["corrective_action"]["owner"], "QC Engineer")

        app.text_area(key="defect_input").set_value("Illustrative packaging variation")
        click("Start manual RCA draft")
        second = app.session_state["rca_case"]["meta"]["id"]
        self.assertNotEqual(first, second)
        self.assertEqual(len(app.session_state["casebook"]), 2)

        app.selectbox(key="history_case_choice").set_value(first).run()
        self.assertFalse(app.exception)
        click("Open selected case")
        self.assertEqual(app.session_state["rca_case"]["meta"]["id"], first)
        self.assertEqual(app.session_state["rca_case"]["data"]["corrective_action"], "Check setup")


if __name__ == "__main__":
    unittest.main()
