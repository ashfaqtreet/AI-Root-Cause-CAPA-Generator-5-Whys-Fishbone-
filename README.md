# EdgeGuard AI — RCA & CAPA Copilot

A Streamlit investigation workspace for razor blade manufacturing and quality teams. It guides users through process-specific 6M fishbone analysis, 5 Whys, evidence verification, corrective/preventive actions and casebook monitoring.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

For AI-assisted investigations, configure `GROQ_API_KEY` in Streamlit Secrets or enter it in the sidebar. Never commit API credentials. Manual investigations, casebook management and report generation do not need an API key. For local configuration, create an untracked `.streamlit/secrets.toml`.

## Investigation workflow

1. Choose the blade manufacturing process, then a relevant defect category and severity. The investigation form offers matching specific defects and editable description templates. Use your own description for unlisted symptoms, or enable cross-process categories for unusual cases. Fill the template with actual findings; changing a selection does not silently erase manually entered descriptions. Optionally enter a case or batch reference and actual inspection observations.
2. Open the **Process-specific 6M investigation guide** for checks relevant to the selected operation and defect category. The technical guide is a reference only: use the actual equipment, approved plant limits and recorded observations. Generate an AI-assisted draft (the same technical guide is included automatically) or start a blank manual investigation. AI generation sends the description, process, category, severity and observations to Groq; omit sensitive data. AI suggestions are hypotheses, not established facts.
3. Review and edit the six cause categories, containment, proposed 5 Whys, suspected root cause and evidence checks. Record the actual supporting evidence and investigator-confirmed cause before choosing Save as investigator-verified. The verification-pending save keeps the case unverified.
4. Enter corrective, preventive and effectiveness-verification actions, responsible persons/departments and target dates (YYYY-MM-DD or DD-Mon-YYYY). Set each action status. Completion requires an action, owner, valid target and actual completion date, and completion evidence.
5. Record an effectiveness assessment (date, actual results and evidence). An Effective assessment requires completed corrective and preventive actions by the assessment date. An Ineffective assessment requires reassessment, not closure.
6. Save the review. Export the editable Word CAPA report, landscape fishbone PNG and CSV action tracker. The diagram is an overview (up to three abbreviated causes per category); the complete cause register is in the Word report. Exports reflect the same saved review and stable CAPA ID.

## CAPA casebook and monitoring

Open the **CAPA history & monitoring** tab. Every successfully saved investigation stays in the active session's casebook, even when a new case is created. Search past cases and reopen them with their original CAPA ID. Save before switching; unsaved edits are not retained.

- View overdue, due-today, unscheduled and completed actions. Schedule calculations use Pakistan time; a pending action is overdue only after its target date.
- Review effectiveness outcomes and cases ready for QMS approval. This is a readiness indication, not a formal approval, electronic signature, or automatic CAPA closure.
- Download a JSON casebook (up to 200 cases / 4 MB) and a consolidated CSV action tracker. Save backups to approved private storage; JSON files contain readable case details and are **not encrypted**.
- In a later session, upload the JSON casebook to restore or merge your records. Identical records are skipped. If existing case IDs contain different data, the entire import is rejected rather than overwriting any case. Download the current casebook before clearing it to open an alternative version.

There is deliberately no server-global history or shared database. Session data disappears when the session ends; **durability depends on exporting and retaining the casebook file**. For a multi-user deployment with automatic centralized storage, use authenticated access, tenant/role permission checks and a properly configured database in a future release.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py rca_core.py reporting.py casebook.py defect_catalog.py process_guidance.py
```

The tests exercise malformed/partial AI response normalization, verification safeguards, manual-case reporting, Word/PNG synchronization, stable case identity, date boundaries, dashboard aggregates, action completion evidence, effectiveness readiness, safe casebook import/export and CSV export. They do not require a live Groq key. For end-to-end acceptance, also start the app, create and review multiple manual cases, back up/restore the casebook, verify the action dashboard, and test AI with your configured key.
