# FDE Copilot – AI-Powered Productivity Assistant for Forward Deployed Engineers

## Overview

FDE Copilot is an AI-powered productivity assistant designed to help Forward Deployed Engineers (FDEs) manage their daily responsibilities, prioritize tasks, identify blockers, and make informed decisions.

FDEs often work across multiple customer projects, technical integrations, deadlines, and dependencies. Keeping track of all these responsibilities manually can make it difficult to identify what needs attention first.

FDE Copilot acts as an intelligent command centre that understands task priorities, retrieves relevant technical knowledge, generates daily briefings, and recommends actionable next steps.

## Problem Statement

Forward Deployed Engineers frequently manage multiple customer engagements simultaneously. Their responsibilities include resolving technical issues, coordinating with customers, tracking dependencies, and delivering projects within deadlines.

Important blockers can delay downstream activities, and engineers may spend significant time searching documentation and deciding what to work on next.

There is a need for an intelligent assistant that can connect task information with technical knowledge and proactively recommend the next best action.

## Solution

FDE Copilot combines AI agents, retrieval-augmented generation (RAG), task intelligence, and human-in-the-loop workflows to provide an integrated productivity assistant.

It helps engineers answer three important questions:

- What should I focus on today?
- What is blocking my progress?
- What action should I take next?

## Key Features

### 1. Intelligent Dashboard
- Overview of active projects and tasks.
- "Today's Command Brief" answering daily focus, blockers, and next actions.
- Task priority and deadline summaries.
- Identification of overdue and upcoming tasks.

### 2. AI-Powered Task Prioritization & Workspace Persistence
- Evaluates business priority and customer impact.
- Considers deadline urgency.
- Identifies task dependencies.
- Provides explainable priority score breakdowns and recommendations.
- Supports creating tasks/projects and updating task statuses persisted in SQLite (`WorkspaceStore`).

### 3. Knowledge Assistant (RAG)
- Retrieves relevant information from technical documents (`.txt`, `.md`, `.pdf`).
- Supports in-app document uploads, ChromaDB index management, and customer / document-type metadata filtering.
- Uses ChromaDB for vector-based retrieval.
- Uses Gemini to generate context-grounded answers.
- Provides relevant source document references.

### 4. AI Daily Briefing
- Summarizes important tasks.
- Highlights critical blockers.
- Explains recommended next steps.
- Incorporates relevant technical knowledge.

### 5. Human-in-the-Loop Action Centre
- Identifies actionable recommendations.
- Requests human approval before proceeding.
- Uses LangGraph interrupts and checkpointing.
- Generates customer follow-up drafts after approval.

**Important:** The current implementation generates email drafts; it does not send emails automatically.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| User Interface | Streamlit |
| Agent Orchestration | LangGraph |
| Large Language Model | Google Gemini |
| Embeddings | Gemini Embedding |
| Vector Database | ChromaDB |
| Retrieval | LangChain |
| Workflow Checkpointing & Workspace | SQLite |
| Data Validation | Pydantic |
| Configuration | Python dotenv / Streamlit Secrets |

## Architecture

The application consists of five major layers:

1. **Presentation Layer:** Streamlit dashboard and user interaction.
2. **Orchestration Layer:** LangGraph coordinates the workflow.
3. **Intelligence Layer:** Task evaluation, knowledge retrieval and briefing generation.
4. **Knowledge Layer:** Document loading, chunking, embeddings and ChromaDB retrieval.
5. **Action Layer:** Human approval, checkpointing and follow-up draft generation.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture diagram and [DAILY_PLAYBOOK.md](DAILY_PLAYBOOK.md) for the daily FDE onboarding and usage workflow.

## Project Structure

```text
fde-copilot/
├── .streamlit/
│   └── config.toml
├── agents/
│   └── task_agent.py
├── database/
│   ├── models.py
│   └── store.py
├── data/
│   ├── sample/
│   └── uploads/
├── graph/
│   ├── state.py
│   └── workflow.py
├── rag/
│   ├── document_loader.py
│   ├── text_splitter.py
│   ├── embedding.py
│   ├── vector_store.py
│   ├── retriever.py
│   └── qa.py
├── tools/
│   └── action_tools.py
├── app.py
├── run_agent.py
├── requirements.txt
├── .env.example
├── ARCHITECTURE.md
├── DAILY_PLAYBOOK.md
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or compatible version.
- Google Gemini API key.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/sakshi02479/fde-copilot.git
cd fde-copilot
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

macOS/Linux:

```bash
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit your actual API key.

### 5. Run the application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal.

## Live Demo

**Deployed application:** [\[Streamlit application URL\]](https://fde-copilot-rfh4npzxavxpznhlavvirq.streamlit.app/)

**GitHub repository:** https://github.com/sakshi02479/fde-copilot

## Demo Scenario

The application uses a synthetic FDE customer engagement scenario.

Customer A's API integration is blocked because updated API credentials are pending.

FDE Copilot:

1. Identifies the authentication issue as a critical blocker.
2. Prioritizes the task based on customer impact and urgency.
3. Retrieves the technical explanation from the knowledge base.
4. Includes the blocker in the daily briefing.
5. Recommends following up with Customer A.
6. Requests human approval.
7. Generates a follow-up email draft after approval.

## Future Enhancements

- GitHub issue and project integration.
- Email and calendar integrations.
- Meeting transcript analysis and automatic task extraction.
- Predictive project risk detection.
- Multi-customer knowledge bases.
- Persistent cloud database and long-term workflow state.
- Advanced task dependency and workload analysis.

## Security and Data Privacy

- API credentials are managed through environment variables or deployment secrets.
- Local secrets and generated database files should not be committed.
- The demonstration uses synthetic customer information.
- Human approval is required before the current action workflow generates a customer follow-up draft.

## Hackathon Project

Built for the AI Engineering / AgentForge 2026 hackathon under the theme:

**Personal AI Assistants & Autonomous Productivity**

---

*FDE Copilot – Helping Forward Deployed Engineers focus on what matters most.*