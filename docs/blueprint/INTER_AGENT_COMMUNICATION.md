# 10. Inter-Agent Communication (`INTER_AGENT_COMMUNICATION.md`)

## Purpose
Support purposeful, auditable employee-to-employee and executive communication (work discussions, assistance requests, code/design reviews, blocker escalations, CEO All-Hands) with strict loop, duplicate, and budget guards.

## Verified Existing Implementation
- `backend/company/comms.py`: `CompanyCommsService` manages `company_channels` (`executive`, `department`, `project`, `direct`) and `company_messages` with:
  - Purpose validation (`non-empty`)
  - Duplicate/loop guard (`HTTP 409` if same sender repeats same content in channel)
  - Message & token budget enforcement (`HTTP 429`)
  - `hold_ceo_all_hands()` posting agenda and collecting department head reports.
- **Verified Gap**: Missing `team` and `manager` channel types, missing `thread_id` / `reply_to_message_id` for structured Q&A/disagreements, and `CompanyOrchestrator` only posts a summary to `#executive` rather than routing real inter-agent handoff/review/blocker messages during workflow execution.

## Missing Capabilities
- `team` and `manager` channel types + threaded `reply_to_message_id` + `stopping_condition` (`resolved | escalated | max_turns_reached`).
- Automated handoff/review/blocker messages emitted by `EmployeeWorkerRuntime` and `DepartmentManagerPlanner` (bounded to max 4 turns per thread).
- Living World 3D sync: when a meeting (`executive` / `all-hands`) is active, employees on that floor transition to `Collaborating` / `MEETING` animation state.

## Proposed Design
- **Bounded Conversational Threads**: Every thread has `purpose`, `max_turns` (default 4), `token_budget`, and `status` (`open | resolved | escalated`). Once `max_turns` or `resolved` is reached, further posts require a new escalated thread to the manager.
- **No Uncontrolled Chatter**: Background idle chatter is disabled by default; messages are only created by real task handoffs, reviews, blockers, or user-triggered meetings.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/comms.py`, `backend/company/worker.py`, `backend/api/company_routes.py`.
- **DB**: Add `thread_id`, `reply_to_id`, `max_turns` to `company_messages`; allow `team` and `manager` in `company_channels.channel_type`.
- **Tests**: Verify loop guard (`409`), budget guard (`429`), `max_turns` thread termination, and CEO All-Hands meeting logging.
