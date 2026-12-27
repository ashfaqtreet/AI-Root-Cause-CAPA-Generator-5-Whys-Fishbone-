"""Streamlit smoke test — runs without a Groq key when UI dependencies are installed."""

import importlib.util
from pathlib import Path
import unittest

UI_AVAILABLE = all(importlib.util.find_spec(name) is not None for name in ("streamlit", "groq"))


@unittest.skipUnless(UI_AVAILABLE, "Streamlit/Groq dependencies are not installed")
class StreamlitSmokeTest(unittest.TestCase):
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
