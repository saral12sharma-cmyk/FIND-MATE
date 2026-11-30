# FindMate — System Architecture & Data Flow

FindMate is an AI-powered lost and found recovery system combining a React frontend, Python Flask backend, SQLite database with SQLAlchemy ORM, and an explainable machine learning matching engine.

## 1. High-Level Architecture Diagram

```mermaid
graph TD
    subgraph ClientLayer ["Client Layer (React + Vite)"]
        UI_Home["Home Dashboard"]
        UI_Lost["Report Lost Item"]
        UI_Found["Report Found Item"]
        UI_Match["AI Match Finder"]
        UI_Reports["Reports Registry"]
        UI_EDA["EDA & Viva Hub"]
        UI_Dataset["Dataset Importer"]
    end

    subgraph APILayer ["Backend REST API (Python Flask)"]
        API_Reports["/api/reports (CRUD)"]
        API_Match["/api/match (Candidate Engine)"]
        API_Dataset["/api/dataset (CSV Mapper)"]
        API_Insights["/api/insights (EDA & ML)"]
        API_Upload["/api/upload (Media)"]
    end

    subgraph MLLayer ["Machine Learning Engine"]
        NLP_Pre["Text Normalizer & Category Standardizer"]
        TFIDF["TF-IDF Vectorizer (Unigrams + Bigrams)"]
        COS["Cosine Similarity Computer"]
        HYBRID["Hybrid Multi-Factor Scoring Engine"]
        CLF["Optional Second-Stage Classifier (Logistic Regression)"]
    end

    subgraph DataLayer ["Data Persistence"]
        DB[(SQLite Database - findmate.db)]
        Uploads[Local Uploads Directory]
        CSV_Ref[AAI Public Reference CSV]
        CSV_Pairs[Synthetic Paired Benchmark CSV]
    end

    %% Client to API Connections
    ClientLayer -->|JSON / REST| APILayer

    %% API to ML Engine
    API_Match --> NLP_Pre
    NLP_Pre --> TFIDF
    TFIDF --> COS
    COS --> HYBRID
    API_Insights --> CLF

    %% API to Database
    APILayer -->|SQLAlchemy ORM| DB
    API_Upload --> Uploads
    API_Dataset --> CSV_Ref
    CLF --> CSV_Pairs
```

## 2. End-to-End Matching Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Claimant / Authority
    participant FE as React Frontend
    participant API as Flask Backend
    participant ML as ML Matching Engine
    participant DB as SQLite Database

    User->>FE: Submits Lost Item Query (or selects existing report)
    FE->>API: POST /api/match/query {lost_id, weights, min_threshold}
    API->>DB: Fetch active candidate FoundReports (status != 'Closed')
    DB-->>API: List of candidate found item records
    API->>ML: match_query_against_candidates(lost_item, candidate_items)
    
    rect rgb(240, 248, 255)
        Note over ML: 1. Normalize strings & standardize categories
        Note over ML: 2. Synthesize rich text representation (Name, Brand, Category, Descr)
        Note over ML: 3. Compute TF-IDF matrix & Cosine Similarity vector
        Note over ML: 4. Compute Category agreement & Tokenized Location overlap
        Note over ML: 5. Apply Exponential Date decay: exp(-0.04 * delta_days)
        Note over ML: 6. Calculate Weighted Sum: S_overall = 0.55*S_text + 0.20*S_cat + 0.15*S_loc + 0.10*S_date
    end

    ML-->>API: Top-K ranked candidates with score breakdown & tags
    API-->>FE: HTTP 200 JSON {matches, count, query_item}
    FE-->>User: Displays ranked visual cards with match percentage & factor pills
    User->>FE: Clicks 'Confirm Match'
    FE->>API: POST /api/match/confirm {lost_id, found_id, score}
    API->>DB: Insert MatchRecord & update statuses to 'Matched'
    DB-->>API: Success
    API-->>FE: Confirmation saved
```
