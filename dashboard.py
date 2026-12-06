"""Local-only, auditable review surface for the feasibility register.

Run: python -m streamlit run dashboard.py --server.address 127.0.0.1
An optional EWASTE_DB environment variable selects an isolated database for tests.
"""
from __future__ import annotations

import csv
import io
import json
import math
import os

import streamlit as st

from platform_core import Platform, REGISTERS, ROOT
from bootstrap import ensure_research_database


st.set_page_config(page_title="E-Waste | Feasibility", page_icon="♻", layout="wide")


def parsed(value):
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return value


def csv_text(rows):
    stream = io.StringIO()
    if rows:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" else v for k, v in row.items()})
    return stream.getvalue()


def browse(p, table, key, editable=False):
    rows = p.rows(table)
    query = st.text_input("Search all fields", key=f"search_{key}").strip().casefold()
    statuses = sorted({str(r["status"]) for r in rows if r.get("status")})
    selected = st.multiselect("Status filter", statuses, key=f"status_{key}") if statuses else []
    filtered = [r for r in rows if (not query or query in json.dumps(r, ensure_ascii=False).casefold())
                and (not selected or r.get("status") in selected)]
    st.caption(f"{len(filtered)} of {len(rows)} records · export includes the current filters")
    st.dataframe(filtered, width="stretch", hide_index=True, alt=f"Filtered {table.replace('_', ' ')} records; inspect an individual record below for full details.")
    st.download_button("Download filtered CSV", csv_text(filtered), f"{table}.csv", "text/csv", key=f"csv_{key}")
    identifiable = [r for r in filtered if r.get("id")]
    if not identifiable:
        return
    options = {r["id"]: r for r in identifiable}
    ident = st.selectbox("Inspect record", list(options), format_func=lambda i: f"{i} · {options[i].get('title', options[i].get('status', table))}", key=f"record_{key}")
    record = options[ident]
    with st.expander("Record details and traceability", expanded=True):
        st.json({k: parsed(v) if k in {"details", "criteria", "result", "payload", "criteria_results"} else v for k, v in record.items()})
        links = [r for r in p.rows("links") if ident in (r["from_id"], r["to_id"])]
        if links:
            st.dataframe(links, width="stretch", hide_index=True, alt="Traceability links connecting the selected record to supporting project records.")
    if editable:
        with st.expander("Edit details · named human required"):
            st.caption("Only this register record's details can change here. Status, identity, task state and evidence stay under their controlled workflows. Edits are audited; they do not validate a gate.")
            with st.form(f"edit_{key}_{ident}"):
                editor = st.text_input("Human editor name")
                details = st.text_area("Details (JSON object)", json.dumps(parsed(record["details"]), indent=2, ensure_ascii=False), height=240)
                confirm = st.checkbox("I reviewed these changes and am recording them under my own name.")
                save = st.form_submit_button("Save audited details")
            if save:
                try:
                    value = json.loads(details)
                    if not isinstance(value, dict):
                        raise ValueError("Details must be a JSON object.")
                    if not confirm:
                        raise ValueError("Confirm your review before saving.")
                    p.edit_record(table, ident, value, editor)
                    st.success("Details saved with an audit record. Refresh the view to see the updated table.")
                except (ValueError, TypeError) as exc:
                    st.error(str(exc))


def overview(p):
    tasks, evidence, approvals = p.rows("tasks"), p.rows("evidence"), p.rows("approvals")
    st.subheader("Decision: HOLD advancement")
    st.write("Continue bounded desk research and compare simpler collection architectures. Research completion does not establish product, process or commercial viability.")
    cols = st.columns(4)
    cols[0].metric("Evidence records", len(evidence))
    cols[1].metric("Research tasks complete", f"{sum(t['status'] == 'Complete' for t in tasks)} / {len(tasks)}")
    cols[2].metric("Pending human decisions", sum(a["status"] == "Pending" for a in approvals))
    cols[3].metric("Active executions", sum(r["status"] == "Running" for r in p.rows("executions")))
    st.markdown("### Mandatory gate scorecard")
    st.dataframe([
        {"Gate": "Safety and process validation", "State": "Unresolved", "Required evidence": "Qualified hazard review and approved validation evidence"},
        {"Gate": "Regulatory viability", "State": "Unresolved", "Required evidence": "Written jurisdiction- and activity-specific determination"},
        {"Gate": "Downstream acceptance", "State": "Unresolved", "Required evidence": "Written acceptance of actual feedstock and residues"},
        {"Gate": "Customer and unit economics", "State": "Unresolved", "Required evidence": "Interviews, willingness to pay, quotations and measured operating inputs"},
    ], width="stretch", hide_index=True, alt="All four advancement gates remain unresolved; each row identifies evidence still required.")
    st.caption("Conservative preliminary scorecard, not an automated Go calculation. A favorable what-if model cannot override a mandatory gate.")
    st.markdown("### Prioritized work")
    remaining = sorted([t for t in tasks if t["status"] not in {"Complete", "Superseded"}], key=lambda t: t["priority"])
    st.dataframe([{k: t[k] for k in ["id", "title", "agent", "priority", "status"]} for t in remaining], width="stretch", hide_index=True, alt="Unfinished research and approval tasks ordered by priority.")
    st.download_button("Download preliminary Markdown report", p.report(), "PRELIMINARY_REPORT.md", "text/markdown")


def approval_view(p, editable=False):
    st.subheader("Human approval queue")
    if not editable:
        st.info("Read-only view. These are unsent inquiry drafts; approvals can only be recorded in the trusted local workspace.")
        browse(p, "approvals", "approval_history")
        return
    st.warning("Local trust boundary: names are self-asserted, not authenticated. Use only on a trusted local machine. An approval records permission for the displayed scope; it does not send a message, spend money or perform a physical activity.")
    pending = {a["id"]: a for a in p.rows("approvals") if a["status"] == "Pending"}
    if pending:
        ident = st.selectbox("Pending approval", list(pending), format_func=lambda i: f"{i} · {pending[i]['scope']}")
        item = pending[ident]
        st.write("**Action:**", item["action"])
        st.write("**Exact scope:**", item["scope"])
        st.write(f"**Maximum amount:** ${item['max_amount']:,.2f}")
        st.text_area("Draft for human review", item["draft"], height=200, disabled=True, key=f"draft_{ident}")
        with st.form(f"approval_{ident}"):
            name = st.text_input("Human decision-maker name")
            rationale = st.text_area("Decision rationale")
            decision = st.radio("Decision", ["Reject", "Approve"], horizontal=True)
            confirmed = st.checkbox("I am the named human and explicitly authorize this decision for the scope, draft and ceiling shown above.")
            submitted = st.form_submit_button("Record human decision")
        if submitted:
            try:
                if not confirmed:
                    raise ValueError("Explicit human confirmation is required.")
                p.decide_approval(ident, decision == "Approve", name, rationale)
                st.success("Decision recorded and audited. No external action was executed.")
            except ValueError as exc:
                st.error(str(exc))
    else:
        st.info("No pending approvals.")
    with st.expander("All approval records"):
        browse(p, "approvals", "approval_history")


def financial_view(p, editable=False):
    st.subheader("Financial assumptions and what-if model")
    st.info("Hypothetical inputs only. No supplier quotation, customer commitment, grant award or validated yield is implied. Zero defaults mean unprovided inputs, not zero real costs.")
    browse(p, "financial_assumptions", "finance", editable=editable)
    st.markdown("### Illustrative monthly service scenario")
    st.caption("Consult the seeded assumptions above. Inputs below are independent, temporary scenarios and are never written to the register.")
    c1, c2, c3 = st.columns(3)
    count = c1.number_input("Devices per month (hypothetical)", min_value=0, value=0, step=100)
    price = c2.number_input("Service revenue per device ($)", min_value=0.0, value=0.0)
    salvage = c3.number_input("Net recovery revenue per device ($)", min_value=0.0, value=0.0)
    c1, c2, c3 = st.columns(3)
    processing = c1.number_input("Downstream cost per device ($)", min_value=0.0, value=0.0)
    handling = c2.number_input("Labor / packaging per device ($)", min_value=0.0, value=0.0)
    fixed = c3.number_input("Monthly fixed costs / pickup minimums ($)", min_value=0.0, value=0.0)
    supplied = st.checkbox("I supplied all relevant costs for this limited scenario; omitted costs remain outside its result.")
    if supplied:
        contribution = price + salvage - processing - handling
        c1, c2, c3 = st.columns(3)
        c1.metric("Contribution per device", f"${contribution:,.2f}")
        c2.metric("Monthly contribution after fixed costs", f"${count * contribution - fixed:,.2f}")
        c3.metric("Break-even devices / month", f"{math.ceil(fixed / contribution):,}" if contribution > 0 else "Not achievable")
        st.caption("Formula: devices × (service revenue + net recovery − downstream − labor/packaging) − fixed costs. Excludes taxes, financing, capital expenditure and any omitted insurance, compliance or residue costs. This is not a feasibility verdict.")


def main():
    db_path = os.environ.get("EWASTE_DB", str(ROOT / "feasibility.db"))
    editable = os.environ.get("EWASTE_ALLOW_EDITS", "0") == "1"
    try:
        ensure_research_database(db_path)
    except Exception:
        st.error("The published research could not be initialized. No existing records were replaced. Check the server logs and retry.")
        import logging
        logging.getLogger(__name__).exception("Research initialization failed")
        st.stop()
    p = Platform(db_path)
    if not editable:
        p.db.execute("PRAGMA query_only=ON")
    try:
        st.title("E-Waste Venture")
        st.caption("FEASIBILITY WORKSPACE · RENO / NEVADA · EVIDENCE BEFORE COMMITMENT")
        st.sidebar.title("Review workspace")
        page = st.sidebar.radio("Navigate", ["Decision overview", "Registers", "Evidence explorer", "Human approvals", "Financial what-if"], key="navigation")
        st.sidebar.caption("Trusted local editing enabled." if editable else "Read-only research view. Published findings load automatically; no sign-offs or edits are accepted here.")
        st.sidebar.caption("No background agents or external actions run from this dashboard.")
        if page == "Decision overview":
            overview(p)
        elif page == "Human approvals":
            approval_view(p, editable=editable)
        elif page == "Financial what-if":
            financial_view(p, editable=editable)
        elif page == "Evidence explorer":
            st.subheader("Evidence and source provenance")
            table = st.selectbox("Evidence view", ["evidence", "sources", "links", "reviews"])
            browse(p, table, "evidence_" + table)
            st.caption("Evidence and task results are read-only here. Use the validated import and independent review workflows to change research state.")
        else:
            labels = {"tasks": "Task board", "dependencies": "Task dependencies", "prospects": "Customer prospects", "interviews": "Customer interviews", "patents": "Patent landscape", "materials": "Materials", "suppliers": "Suppliers", "quotations": "Supplier quotations", "requirements": "Requirements", "regulatory_requirements": "Regulatory requirements", "assumptions": "Assumptions", "risks": "Risks / FMEA", "experiments": "Experiments", "decisions": "Decision log", "financial_assumptions": "Financial assumptions", "milestones": "Milestones", "approvals": "Approvals", "executions": "Agent executions", "cycles": "Bounded cycles", "audit": "Audit trail", "links": "Traceability links", "reviews": "Independent reviews"}
            table = st.selectbox("Register", list(labels), format_func=labels.get)
            st.subheader(labels[table])
            if table == "risks":
                st.caption("FMEA values in record details are provisional assessments. Severity, occurrence, detectability and mitigation need qualified review; a low score does not close a safety gate.")
            if table in {"materials", "risks", "suppliers", "prospects", "milestones"}:
                st.markdown("### Comparison matrix")
                matrix=[]
                for record in p.rows(table):
                    details=parsed(record['details'])
                    matrix.append({'Record':record['title'],'Status':record['status'],**(details if isinstance(details,dict) else {'Details':details})})
                st.dataframe(matrix,width="stretch",hide_index=True,alt=f"Comparison of {labels[table].lower()} with current status and recorded uncertainties.")
            browse(p, table, table, editable=editable and table in REGISTERS)
    finally:
        p.db.close()


if __name__ == "__main__":
    main()
