# 3. Founding Core Team (`FOUNDING_CORE_TEAM.md`)

## Purpose
Specify the 10-member Founding Executive Core Team on Floor 10 (Executive Headquarters) who coordinate strategy, architecture, operations, finance, IT, security, product, marketing, research, and human resources under the User (Super Admin).

## Verified Existing Implementation
- `backend/company/catalog.py` currently seeds 10 executive roles (`titan-emp-001`..`titan-emp-010`):
  1. `titan-emp-001`: CEO (`ORION (CEO)`)
  2. `titan-emp-002`: CTO
  3. `titan-emp-003`: COO
  4. `titan-emp-004`: CFO
  5. `titan-emp-005`: CIO
  6. `titan-emp-006`: Chief Security Officer (CSO/CISO)
  7. `titan-emp-007`: Chief Product Officer (CPO)
  8. `titan-emp-008`: Chief Marketing Officer (CMO)
  9. `titan-emp-009`: Chief Research Officer (CRO)
  10. `titan-emp-010`: Executive Strategy Analyst (currently in slot 10 instead of CHRO)

## Missing Capabilities
- `CHRO — Chief Human Resources Officer` is missing from the 10 founding executives (`titan-emp-010` is currently `Executive Strategy Analyst`).
- Executives do not yet have structured `decision_scope`, `escalation_rules`, or `executive_review()` hooks in `CompanyOrchestrator`.

## Proposed Design
- **Reconciliation (No Duplicate IDs)**: Update `titan-emp-010` role title/profile to **CHRO — Chief Human Resources Officer** (or preserve backward-compatible alias while making CHRO the 10th Founding Executive, and place Strategy Analyst in Executive Support/Operations) in a migration/catalog update:
  1. **CEO (`titan-emp-001`)**: Central AI coordinator; decomposes company objectives, convenes executive reviews, consolidates final reports. Escalates sensitive/spending/production actions to Super Admin.
  2. **CTO (`titan-emp-002`)**: Engineering & DevOps architecture owner; approves technical designs, code quality, and build readiness.
  3. **COO (`titan-emp-003`)**: Operations, QA, and Support delivery owner; tracks SLA, blockers, and cross-department handoffs.
  4. **CFO (`titan-emp-004`)**: Finance, token/resource budgets, and zero-cost compliance (`allow_paid=False`).
  5. **CIO (`titan-emp-005`)**: Data Engineering, Knowledge Management, and internal systems governance.
  6. **CISO (`titan-emp-006`)**: Cybersecurity, Legal & Compliance, secret isolation, and static security sign-off.
  7. **CPO (`titan-emp-007`)**: Product Management, UX/UI & 3D Design, acceptance criteria owner.
  8. **CMO (`titan-emp-008`)**: Marketing, Sales & Business Development alignment, release messaging.
  9. **CRO (`titan-emp-009`)**: AI Research & Development, model evaluation, benchmarks, controlled self-learning gatekeeper.
  10. **CHRO (`titan-emp-010`)**: Human/Agent workforce planning, capability registry, training/instruction proposal review, visitor experience.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/catalog.py`, `backend/company/orchestrator.py`, `apps/desktop/src/components/world/characterCatalog120.ts`.
- **DB**: Migration `017` adds `decision_scope_json` and `escalation_rules_json` to `company_employees` (additive).
- **Security**: Only Super Admin can approve Level 3 / production / spending actions; executives can veto unsafe deliverables.
- **Tests**: Verify all 10 executives exist with distinct voices, memory namespaces, tool allowlists, and participate in `executive_review`.
