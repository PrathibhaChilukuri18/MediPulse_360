# MediPulse 360 - Data Warehouse Design

## Entity Relationship Diagram

```mermaid
erDiagram
    DIM_PATIENT ||--o{ FACT_VISIT : patient_id
    DIM_DEPARTMENT ||--o{ FACT_VISIT : department_id
    DIM_DEPARTMENT ||--o{ DIM_DOCTOR : department_id
    DIM_DEPARTMENT ||--o{ DIM_WARD : department_id
    DIM_DEPARTMENT ||--o{ FACT_BED_OCCUPANCY : department_id

    DIM_DATE ||--o{ FACT_VISIT : visit_date
    DIM_DATE ||--o{ FACT_BED_OCCUPANCY : date
    DIM_DATE ||--o{ FACT_LAB : lab_date
    DIM_DATE ||--o{ FACT_PHARMACY : issue_date

    FACT_VISIT ||--o{ FACT_LAB : visit_id
    FACT_VISIT ||--o{ FACT_PHARMACY : visit_id
    DIM_MEDICINE ||--o{ FACT_PHARMACY : medicine_id

    DIM_PATIENT {
        STRING patient_id PK
        STRING age_band
        STRING gender_band
        STRING city
        STRING risk_group
        DATE registration_date
    }

    DIM_DEPARTMENT {
        STRING department_id PK
        STRING department_name
        INT64 department_capacity
    }

    DIM_DOCTOR {
        STRING doctor_id PK
        STRING doctor_name
        STRING department_id FK
        STRING specialization
    }

    DIM_WARD {
        STRING ward_id PK
        STRING ward_name
        STRING department_id FK
    }

    DIM_MEDICINE {
        STRING medicine_id PK
        STRING medicine_name
        INT64 reorder_level
        BOOL critical_medicine
    }

    DIM_DATE {
        DATE date_id PK
        INT64 year
        INT64 quarter
        INT64 month_number
        STRING month_name
        INT64 week_number
        INT64 day
        STRING day_name
        BOOL is_weekend
    }

    DIM_SHIFT {
        STRING shift_id PK
        STRING shift_name
        TIME start_time
        TIME end_time
    }

    FACT_VISIT {
        STRING visit_id PK
        STRING patient_id FK
        STRING department_id FK
        DATE visit_date FK
        TIMESTAMP arrival_time
        TIMESTAMP triage_time
        TIMESTAMP admission_time
        TIMESTAMP discharge_time
        STRING visit_type
        STRING status
        INT64 waiting_minutes
        FLOAT64 length_of_stay_days
    }

    FACT_BED_OCCUPANCY {
        DATE date PK, FK
        STRING department_id PK, FK
        STRING department_name
        INT64 total_beds
        INT64 bed_demand
        INT64 estimated_occupied_beds
        INT64 estimated_available_beds
        INT64 excess_demand
        FLOAT64 estimated_occupancy_rate
        INT64 admissions
        INT64 discharges
    }

    FACT_LAB {
        STRING lab_id PK
        STRING visit_id FK
        STRING test_type
        DATE lab_date FK
        TIMESTAMP ordered_at
        TIMESTAMP completed_at
        STRING result_status
        INT64 sla_minutes
        INT64 turnaround_minutes
        STRING sla_status
    }

    FACT_PHARMACY {
        STRING prescription_id PK
        STRING medicine_id FK
        STRING visit_id FK
        DATE issue_date FK
        TIMESTAMP issued_at
        INT64 quantity
        INT64 opening_stock
        INT64 replenishment_quantity
        INT64 stock_level
        INT64 reorder_level
        STRING stock_status
    }
```

## Fact Table Granularity

| Fact Table | Intended Grain | Business Purpose |
|---|---|---|
| fact_visit | One row per visit | Patient activity, waiting time and length of stay |
| fact_bed_occupancy | One row per department per date | Capacity and bed demand |
| fact_lab | One row per laboratory record | Turnaround time and SLA monitoring |
| fact_pharmacy | One row per prescription record | Medicine consumption and stockout monitoring |

## Star Schema and Fact Constellation

```mermaid
flowchart TD
    A[Dim Patient] --> V[Fact Visit]
    B[Dim Date] --> V
    C[Dim Department] --> V

    B --> O[Fact Bed Occupancy]
    C --> O

    V --> L[Fact Lab]
    B --> L

    V --> P[Fact Pharmacy]
    B --> P
    M[Dim Medicine] --> P

    C --> D[Dim Doctor]
    C --> W[Dim Ward]
    S[Dim Shift - Standalone Dimension]
```

## Design Notes

- The Gold layer contains seven dimension tables and four fact tables.
- Shared dimensions support consistent analysis across business processes.
- The warehouse uses a fact constellation with star-schema structures
  and normalized relationships.
- Primary and foreign keys shown in the diagrams represent logical keys,
  not physically enforced BigQuery constraints.
- Doctor and ward dimensions connect through department_id.
- The shift dimension currently has no direct foreign-key relationship
  with the four fact tables.
- The bed occupancy fact has an intended composite key of date and
  department_id.
- Date relationships represent analytical join paths.
- Source and processing metadata columns are omitted from the diagrams
  for readability. Full definitions are available in the SQL scripts.

## Data Quality

dbt tests validate selected primary-key uniqueness, non-null values,
referential integrity and accepted values.

All 29 implemented dbt data-quality tests passed during validation.

## Privacy

All healthcare records used in this project are synthetic.
Patient demographics are represented through analytical categories.

