
# FDE Copilot – System Architecture

```mermaid
flowchart TD
    U["FDE User"] --> UI["Streamlit UI"]

    UI --> D["Dashboard"]
    UI --> T["My Tasks"]
    UI --> K["Knowledge Assistant"]
    UI --> A["Action Centre"]

    D --> G["LangGraph Workflow"]
    T --> TA["Task Intelligence Agent"]
    T <--> DB[("SQLite Workspace Store")]
    K --> R["RAG Pipeline"]
    K --> DL["Document Loader (.txt, .md, .pdf)"]
    A --> G

    G --> TA
    G --> R
    G --> B["AI Daily Briefing"]

    TA --> P["Priority & Deadline Evaluation"]
    P --> DB

    R --> DL
    DL --> TS["Text Splitter"]
    TS --> E["Gemini Embeddings"]
    E --> VS[("ChromaDB Vector Store")]
    VS --> RET["Metadata-Scoped Retriever"]
    RET --> LLM["Gemini LLM"]

    B --> LLM
    LLM --> G

    G --> H{"Human Approval"}
    H -->|Approved| AT["Action Tool"]
    H -->|Rejected| END1["Stop Action"]
    AT --> ED["Customer Follow-up Draft"]

    G <--> CP[("SQLite Checkpointer")]

    ED --> UI
    END1 --> UI
```
