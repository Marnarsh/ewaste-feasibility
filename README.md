# E-waste feasibility research platform

This trusted-local Python/SQLite platform records bounded research for an unvalidated vape-waste collection concept. Task completion means acceptance of a research deliverable. It does not establish product safety, regulatory viability, recycling acceptance or an investment Go decision.

The subsequent `FTO_ASSESSMENT.md` covers both proposed architectures in the United States, with claim-specific screening and additional U.S. family leads. It is a preliminary assessment, not a counsel-issued freedom-to-operate opinion. Neither design is cleared. See `research/fto_status.json` for failed official-register retrievals and `research/fto_review.json` for independent technical review. The live database includes these follow-on records; the initial-cycle counts below describe the original snapshot.

The populated delivery contains 25 evidence records from 23 distinct references (20 external URLs and three internal judgments), 15 independently reviewed preliminary topic tasks, 12 unsent approval drafts and three patent leads. Read `PRELIMINARY_REPORT.md` and `VALIDATION.md`. Double-click `Start-Feasibility.cmd` to open the local dashboard, or use the commands below.

The initial native session used three research specialists, followed by cross-review. `ingest_initial.py` maps their retained JSON artifacts to topic deliverables, traceable requirements and independent review records. Execution timestamps for that initial import describe validation/import, not reconstructed research wall times. It does not rerun research. The original source date/interpretation/limitations are retained. Patent and supplier records are leads, not approvals.

For reproducible dependencies use `requirements-lock.txt`; `requirements.txt` provides supported version ranges. No external adapter exists for communications, purchases or physical activities: restricted and positive-cost tasks cannot be dispatched, even if approved. The UI records human decisions for later human execution. Local users/processes with filesystem access can change SQLite or assert names; this is not a multi-user authorization service.

## Install and run on Windows

The dashboard now initializes an absent or empty database automatically from the
committed research artifacts, including the FTO follow-up. No database upload or
cloud secret is needed. Existing populated databases are preserved. First startup
loads 31 evidence records, five patent records and 12 pending drafts; it performs
no web research, external contact or paid API calls. Concurrent sessions share one
initialization, and failed builds leave the target empty so startup can retry.

The dashboard is **read-only by default**, including on Streamlit Community Cloud.
The Windows launcher enables trusted local editing with `EWASTE_ALLOW_EDITS=1`.
Do not set that flag on a public deployment: it is not authentication. Public
visitors can search, export and use temporary financial scenarios, but cannot
record approvals or modify registers. Hosted SQLite is disposable: after a cloud
reset the app rebuilds the published research, not private local project changes.

For manual import outside the dashboard, run the following after installing dependencies:

```powershell
.\.venv\Scripts\python.exe ingest_initial.py
.\.venv\Scripts\python.exe research/register_fto.py
```

These commands import the retained public-source research artifacts; they do not
contact organizations or repeat web research. SQLite databases, local approval
history, credentials, logs and virtual environments are excluded from Git. The
FTO assessment's reference to the adjacent simulator is historical context; that
separate project is not required to run this platform and is not included here.

From this directory in PowerShell, using Python 3.11 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe platform_core.py init
.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.address 127.0.0.1
```

Use explicit virtual-environment executables; activation is optional. The default database is `feasibility.db`. Preserve it and the research artifacts when updating the application. Initialization seeds the project; it is not an external research operation.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe platform_core.py report
.\.venv\Scripts\python.exe platform_core.py recover
```

`report` writes `PRELIMINARY_REPORT.md` beside the selected database. `recover` returns expired running tasks to Ready and marks their executions Interrupted; it does not cancel or poll native Codex agents. Stop stale work before redispatching it. Back up SQLite with its backup API or stop writers and close connections first, rather than copying a live database without its WAL state.

## Bounded native Codex workflow

Read `AGENTS.md`, `CHARTER.md` and `agents/definitions.json`. The orchestrator is the primary database writer; specialists produce JSON files. Dispatch creates packets and leases:

```powershell
.\.venv\Scripts\python.exe platform_core.py dispatch --tasks 3 --minutes 20
```

Packets appear in `dispatch/`. In an active Codex session, give each packet to its named specialist using native subagents. The packet bridge is manual: the CLI does not spawn agents, call an LLM API, browse the web or run a daemon. Keep at most three specialist executions active, do not nest agents, and stop when the first task/source/time budget is exhausted. Missing research tools require a Blocked result, never invented findings. Native session/tool availability is a prerequisite for actual research; the mock mode needs none.

Return the execution identifier and responsible agent exactly as dispatched. Each evidence record must link to existing requirement, assumption or regulatory-requirement IDs in the database. `topics` alone is not traceability. A minimal illustrative envelope is:

```json
{
  "execution_id": "RUN-replace-with-packet-id",
  "agent": "replace-with-packet-agent",
  "status": "Under review",
  "summary": "Bounded source review completed; applicability remains unresolved.",
  "findings": [{
    "title": "Actual source title",
    "url": "https://example.org/replace-with-real-source",
    "publication_date": null,
    "retrieved_at": "2026-12-05",
    "evidence": "Source-supported paraphrase, not invented evidence.",
    "interpretation": "Separate project applicability from source statements.",
    "confidence": "medium",
    "limitations": "Describe unresolved verification and applicability.",
    "agent": "replace-with-packet-agent",
    "kind": "verified finding",
    "related_ids": ["replace-with-existing-requirement-id"]
  }],
  "unresolved": ["A concrete follow-on research question"]
}
```

The example is schema documentation, not evidence to import. Valid result statuses are Under review, Blocked and Awaiting external response. Under review needs findings. Source references accept HTTP(S) or `document:`; convert internal research references to documented local artifact references before import. Classifications are verified finding, supplier claim, estimate, engineering judgment and unvalidated hypothesis. Confidence is high, medium or low. The configured `max_sources` cap counts distinct external source URLs; at most 40 findings are allowed per result, including internal judgments. The Python `dispatch` API can set the source cap up to 20; the CLI default is eight. Results must arrive before the lease expires.

```powershell
.\.venv\Scripts\python.exe platform_core.py import .\results\completed-result.json
```

The initial `research/*.json` files are specialist source artifacts. They are not directly importable envelopes until the orchestrator adds execution identity, normalizes authors/references and maps actual related record IDs. Unresolved items generate follow-on tasks; duplicate result hashes and evidence fingerprints are detected. Dependencies must complete before dependent tasks become runnable.

## Independent review and approval controls

An independent reviewer must assess every acceptance criterion before completion. Use the local Python API after reading the result and sources; there is no review CLI command:

```python
import json
from platform_core import Platform
p = Platform()
task_id = "TSK-replace-with-real-id"
task = p.get_task(task_id)
print(json.loads(task["criteria"]))
# Supply the exact criterion strings and individually assessed booleans.
checks = {"replace-with-exact-criterion": True}
p.review(task_id, "independent-reviewer-name", checks,
         "Specific evidence-based acceptance or rejection rationale")
```

Do not mechanically mark all criteria true. A review identity must differ from the task agent. Failed criteria reject the result. Completion does not close the safety, regulatory or downstream-acceptance gates.

External communications, purchases, samples, meetings, proprietary sharing, confidential uploads, subscriptions, physical tests and legal commitments require explicit human approval of the exact scope. Spending defaults to $0; a paid action also needs an explicit budget. `request_approval`, `decide_approval` and `set_budget` record this workflow. Agents must never supply a human approval themselves. Restricted actions are not executed by dispatch, even if approved; execution remains a separately authorized human activity. No outbound adapters are provided.

Names entered into the dashboard/API are local audit assertions, not authenticated human identities. The app is not a security boundary against local filesystem access or malicious Python/SQL callers. Keep it on loopback and restrict access to the machine and project directory. Do not expose this dashboard as a multiuser approval service.

## Mock execution

Use a new, dedicated database path; never run mock mode against project data:

```powershell
.\.venv\Scripts\python.exe platform_core.py --db .\mock-run\feasibility.db mock
.\.venv\Scripts\python.exe platform_core.py --db .\mock-run\feasibility.db report
```

Mock refuses an already populated task database. It runs a synthetic task, result import and independent review without paid APIs or external communication. For another run, choose another new directory. Synthetic fixtures are not research findings.

## Repository and operating limits

- `platform_core.py`: schema, transitions, dependency checks, execution leases, approval checks, result validation, traceability, CSV export and reports.
- `seed.py`: initial requirements, assumptions, tasks and project registers.
- `agents/definitions.json`: responsibilities, permissions, deliverables and escalation rules for the specialist roles.
- `dashboard.py`: local Streamlit register and workflow interface.
- `research/`: source-backed specialist findings and independent review artifacts.
- `tests/`: automated checks; `CHARTER.md` and `IMPLEMENTATION_PLAN.md`: scope and implementation sequence.
- `feasibility.db`, `dispatch/` and generated reports: persistent local execution artifacts.

Preliminary findings include vendor claims, sparse patent discovery and illustrative financial hypotheses. There are no completed customer interviews, supplier quotations, downstream commitments, physical tests or legal/FTO opinions. Source URLs can change; retain source dates and limitations. CSV export is available through the platform/dashboard and escapes leading formula characters.

Initial mechanical experiments must use inert surrogates and still require approval before physical execution. Qualified laboratories must own live-cell failure/fire validation. Suppressing flame does not demonstrate prevention of thermal runaway, propagation or reignition. Keep advancement on hold until safety, Nevada-specific regulatory requirements and written downstream acceptance are resolved.
