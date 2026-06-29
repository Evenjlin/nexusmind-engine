## 🧬 System Architecture Matrix

NexusMind functions as an isolated state graph machine where decoupled intelligence nodes synchronize asynchronously to convert abstract search queries into verified technical intelligence dossiers.

```mermaid
graph TD
    %% Styling Configuration
    classDef ui fill:#0d1117,stroke:#00f2fe,stroke-width:2px,color:#fff;
    classDef core fill:#161b22,stroke:#9b51e0,stroke-width:2px,color:#fff;
    classDef storage fill:#0d1117,stroke:#4facfe,stroke-width:2px,color:#fff;
    classDef external fill:#21262d,stroke:#8b949e,stroke-width:1px,color:#8b949e;

    %% Workflow Nodes
    User([Target Allocation Request]) --> UI[Streamlit Interface Layer]
    UI -->|Session State Sync| Engine{Orchestrator Pipeline}
    
    subgraph Multi-Agent Graph Engine
        Engine --> N1[Node 1: Search Agent]
        N1 -->|Live Search Links| N2[Node 2: Reader Scraping Core]
        N2 -->|Raw DOM Text Matrix| N3[Node 3: Synthesis Writer Chain]
        N3 -->|Markdown Draft Report| N4[Node 4: Evaluation Critic Chain]
        N4 -->|Factual Score & Feedback Loop| N3
    end

    %% External & Persistence Operations
    N1 <-->|Gemini API Tools| WebFabric((Deep Web Fabric))
    N2 <-->|DOM Parser / Scraping| TargetWeb([Target Web Endpoints])
    
    N3 & N4 -->|Structured Execution State| JSON[Compilation Payload]
    JSON -->|Async Automatic Write| Vault[(Local Workspace History Vault)]
    Vault -->|Hydrate Legacy State| UI

    %% Assign Styles
    class UI ui;
    class Engine,N1,N2,N3,N4 core;
    class Vault,JSON storage;
    class WebFabric,TargetWeb external;