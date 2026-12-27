# EdgeGuard AI — RCA & CAPA Copilot

A Streamlit investigation workspace for razor blade manufacturing and quality teams. It guides users through process-specific 6M fishbone analysis, 5 Whys, evidence verification and corrective/preventive actions.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

For AI-assisted investigations, configure `GROQ_API_KEY` in Streamlit Secrets or enter it in the sidebar. Never commit API credentials. Manual investigations and report generation do not need an API key. For local configuration, create an untracked `.streamlit/secrets.toml`.

## Investigation workflow

1. Choose the blade manufacturing process, defect category and severity. Describe the problem, optionally enter a case or batch reference and actual inspection observations.
2. Generate an AI-assisted draft or start a manual investigation. AI generation sends the description, process, category, severity and observations to Groq; omit sensitive data. AI suggestions are hypotheses, not established facts.
3. Review and edit the six cause categories, containment, proposed 5 Whys, suspected root cause and evidence checks. Record the actual supporting evidence and investigator-confirmed cause before choosing Save as investigator-verified. The verification-pending save keeps the case unverified.
4. Enter corrective, preventive and effectiveness-verification actions, responsible persons/departments and target dates. Save the review before exporting.
5. Export the editable Word CAPA report, landscape fishbone PNG and CSV action tracker. The diagram is an overview (up to three abbreviated causes per category); the complete cause register is in the Word report. Exports reflect the same saved review and stable CAPA ID.

The app keeps one active case in the current Streamlit session; it does not provide persistent database storage or electronic approval. Download the case and its tracker before starting a new one or leaving. A verified cause is an investigator record, not automatic QMS sign-off or CAPA closure.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py rca_core.py reporting.py
```

The tests exercise malformed/partial AI response normalization, verification safeguards, manual-case reporting, Word/PNG synchronization, stable case identity and CSV export. They do not require Groq or network access. For end-to-end acceptance, also start the app, create a manual draft, save edits and download each export, then verify AI generation with your own configured key.
