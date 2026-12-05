# FDE Copilot — Daily Onboarding & Productivity Playbook

Use this playbook when adopting **FDE Copilot** as your daily command centre at a new company or across active customer engagements.

---

## Day-1 Setup (10 Minutes)

1. **Personalise Your Profile**
   - Open the sidebar **Workspace Settings** expander in the Streamlit app (`streamlit run app.py`).
   - Update your name, role, and technical skills (persisted in `data/fde_workspace.sqlite`).

2. **Seed Your Real Projects & Tasks**
   - Go to **My Tasks → ➕ Add Task or Project**.
   - Add your active customer engagements (with target delivery dates and business priority), then add your open tasks, deadlines, prerequisite task dependencies, and external blockers.
   - To return to the synthetic hackathon demo state at any time, click **Reset to Demo Data** in the sidebar.

3. **Upload Company & Customer Knowledge Docs**
   - Go to **Knowledge Assistant → 📤 Upload & Manage Knowledge Documents**.
   - Upload `.txt`, `.md`, or `.pdf` files and tag each with its **Customer Scope** (`General` for company-wide product docs, or a specific customer name) and **Document Type** (`runbook`, `architecture`, `troubleshooting`, `meeting_notes`, `checklist`, `general`).

---

## Recommended Documents to Index

| Category | Suggested Filename | Customer Scope | Doc Type | What to Include |
|---|---|---|---|---|
| Product Onboarding | `product_architecture.md` | `General` | `architecture` | Core services, supported auth flows, rate limits, webhook schemas |
| Troubleshooting | `common_errors_playbook.md` | `General` | `troubleshooting` | 401/403/429/5xx causes, TLS/network checks, escalation steps |
| Internal Ownership | `team_escalation_matrix.txt` | `General` | `general` | Internal team owners for auth, infra, SDKs, billing, and SLAs |
| Customer Environment | `<customer>_integration_spec.md` | `<Customer Name>` | `runbook` | Endpoints, auth setup, staging vs. prod constraints, go-live prerequisites |
| Sync & Decisions | `<customer>_weekly_notes.md` | `<Customer Name>` | `meeting_notes` | Technical decisions, agreed owners, open action items |
| Launch Readiness | `fde_launch_checklist.md` | `General` | `checklist` | Security sign-off, test coverage, monitoring, and UAT steps |

### Data Hygiene & Security Rules
- **Never upload raw secrets:** Redact API keys, bearer tokens, passwords, and private certificates before indexing.
- **Keep customer PII out of local vector stores:** Use role labels (`Customer A`, `Engineering Lead`) instead of sensitive customer personal data when sending prompts to external LLM APIs.
- **Name files clearly:** The file stem becomes the citation label (for example, `acme_auth_runbook.md` displays as `📄 acme_auth_runbook`).

---

## Daily 5-Minute FDE Routine

1. **Morning Triage (`Dashboard` + `Action Centre`)**
   - Check **Today's Command Brief** on the Dashboard for your #1 priority, active blockers, and next action.
   - Run **Action Centre → Run FDE Copilot** to generate a cross-project **AI Daily Briefing** and review the top recommended follow-up before approving a draft.
2. **During Technical Deep Dives (`Knowledge Assistant`)**
   - Filter by **Customer** and **Document Type** to avoid cross-customer noise while debugging integrations or preparing for customer calls.
3. **Mid-Day & EOD Updates (`My Tasks`)**
   - Update task statuses (`To Do` → `In Progress` → `Blocked` → `Completed`) directly on each task card.
   - Marking a prerequisite task `Completed` automatically unlocks dependent downstream tasks and updates priority scores.

