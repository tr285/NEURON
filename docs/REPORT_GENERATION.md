# NEURON — Technical Report Generation (Phase 4)

`TechnicalReportGenerator` (`backend/reports/generator.py`) generates grounded reports across 10 types:
`project_overview`, `architecture_analysis`, `codebase_analysis`, `dependency_analysis`, `technical_debt_analysis`, `error_analysis`, `security_observations`, `development_progress`, `change_summaries`, `project_handover`.

Every report separates **Verified Findings (Observations)**, **Inferences**, and **Recommendations**, includes exact source paths and dependencies, and supports export to **Markdown**, **HTML**, and **PDF** via `/api/v1/reports/{report_id}/export`.
