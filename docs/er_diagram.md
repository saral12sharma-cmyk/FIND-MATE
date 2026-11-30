# FindMate — Database Schema & Entity-Relationship (ER) Diagram

The FindMate database utilizes SQLite for simple local installation and persistence, managed via SQLAlchemy ORM.

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    LOST_REPORT {
        int id PK "Primary Key, Auto-increment"
        string item_name "Item Title / Model"
        string category "Standardized Taxonomy Category"
        text description "Detailed physical descriptors"
        string color "Primary Color"
        string brand "Manufacturer / Brand"
        string location "Last-seen Location"
        string date_lost "Date item was lost (YYYY-MM-DD)"
        string contact_name "Claimant Name"
        string contact_email "Claimant Email (Optional)"
        string contact_phone "Claimant Phone (Optional)"
        string image_path "URL to uploaded image"
        string status "Open | Matched | Recovered | Closed"
        string source "User | CSV_Import"
        datetime created_at "Timestamp of creation"
        datetime updated_at "Timestamp of last status update"
    }

    FOUND_REPORT {
        int id PK "Primary Key, Auto-increment"
        string item_name "Item Title / Model"
        string category "Standardized Taxonomy Category"
        text description "Physical descriptors and condition"
        string color "Color"
        string brand "Manufacturer / Brand"
        string location "Location Found / Airport City"
        string date_found "Date item was found (YYYY-MM-DD)"
        string finder_name "Finder / Staff Name"
        string contact_email "Finder Email (Optional)"
        string contact_phone "Finder Phone (Optional)"
        string handover_info "Custody / Deposit Desk location"
        string image_path "URL to uploaded image"
        string status "Open | Matched | Resolved | Closed"
        string source "User | CSV_Import | AAI_Reference"
        datetime created_at "Timestamp of creation"
        datetime updated_at "Timestamp of last update"
    }

    MATCH_RECORD {
        int id PK "Primary Key, Auto-increment"
        int lost_id FK "References LOST_REPORT(id)"
        int found_id FK "References FOUND_REPORT(id)"
        float similarity_score "Calculated Hybrid Match Score (0.0 to 100.0)"
        text factors_json "Detailed factor breakdown dictionary"
        string status "Candidate | Confirmed | Rejected"
        text notes "Optional verification notes"
        datetime created_at "Timestamp match was confirmed"
    }

    LOST_REPORT ||--o{ MATCH_RECORD : "evaluated_in"
    FOUND_REPORT ||--o{ MATCH_RECORD : "matched_in"
```

## 2. Table Column Specifications

### `lost_reports`
- Stores reports filed by individuals who have lost belongings.
- Includes mandatory claimant name and contact information.
- Status values: `Open` (default), `Matched` (candidate confirmed), `Recovered` (physically handed back), `Closed` (cancelled or expired).

### `found_reports`
- Stores reports filed by finders, facility staff, or transit authorities.
- Features `handover_info` specifying the physical custodian (e.g., "Airport Terminal 3 Lost Property Desk Counter 2").
- Contact information is masked when displayed publicly to safeguard privacy.

### `match_records`
- Persists confirmed matches between a lost report and a found report.
- Stores historical similarity scores and JSON breakdowns for auditing and evaluation.
