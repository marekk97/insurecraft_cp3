# InsureCraft ELT — week 5

## 1. Project Overview
Creating an ELT pipeline for claims, claim payments, policyholders and their associated geographical data from postcodes. Raw datasets are extracted from PostgreSQL database, CSV files and API, and subsequently loaded into a single PostgreSQL database schema. Individual datasets are transformed and tested within the database through dbt, which creates cleaned staging tables in PostgreSQL. Claims summary data mart is also created in the same PostgreSQL schema via dbt. Whole ELT pipeline is orchestrated using Airflow in one DAG.

## 2. Business Requirements
### 2.1. Definition of Done
- The DAG runs green end to end in the sandbox.
- dbt build passes (a warning about orphan claims is expected: explain it).
- Reconciliation matches week 3, or you can explain every difference.
- README updated: how to run it and what changed from week 3.



## 3. Dataset Sources
The following datasets have been used as source raw data:
| Dataset | Source | Description | Primary key |
|---|---|---|---|
| Policyholders | PostgreSQL | Information about people insured through InsureCraft. Their date of birth, postcode etc. | `policyholder_id` |
| Claims | CSV | Information about insurance claims on policies. Its claim type, peril, status etc.| `claim_id` |
| Claim Payments | PostgreSQL | Information about payments made on insurance claims. | `payment_id` |
| Postcodes | postcodes.io API | Regional information associated with each UK postcode | `postcode` |

## 3. Target Datasets (Deliverables)
The target tables in the PostgreSQL database schema after data cleaning and creating data marts:
| Dataset | Destination |Type| Description |
|---|---|---|---|
| Staged Policyholders (stg_policyholders) | PostgreSQL |Staged dataset|Cleaned policyholders dataset. |
| Staged Claims (stg_claims) | PostgreSQL | Staged dataset|Cleaned claims dataset.|
| Staged Claim Payments (stg_claim_payments) | PostgreSQL |Staged dataset |Cleaned claim_payments dataset. |
| Staged Postcodes (stg_postcodes) | PostgreSQL | Staged dataset|Cleaned postcodes dataset. |
| Claims Summary (claims_summary)| PostgreSQL | Mart |Summary of information about each claim. |

## 4. Technology Stack

The following technology has been utilised to implement the ELT pipeline and turn raw data into the target datasets:

| Technology | Pipeline Stage | Purpose |
|---|---|---|
| `Python` | Extract & Load |For Extracting data from multiple sources, API calls and loading data to a single PostgreSQL schema. |
| `dbt` | Transform |For datasets' transformation and testing within the PostgreSQL database itself. |
| `Airflow` | Pipeline orchestration |For orchestration of the overall ELT pipeline |



## 5. Pipeline Workflow
This section provides details of the full ELT pipeline from raw datasets to the transformed data. High level Airflow pipeline shows the sequence in which tasks are executed as specified in the DAG file `dags/insurecraft_elt.py`, whilst further details are provided in the detailed pipeline below.

### 5.1: High-level Airflow orchestration pipeline


```mermaid
flowchart LR
    S0["Extract & Load Policyholders"] --> S1
    S1["Lookup & Load Postcodes"] --> X["Extract (make an extra copy)"]
    S2["Extract & Load Claims Payments"] --> X
    S3["Extract & Load Policyholders"] --> X
    S0 --> X
    X --> T1["Transform with dbt"]
    T1 --> T2["Reconcile Claims Summary with the correct dataset version"]
  
```


---

### 5.2: Detailed pipeline



```mermaid
---
config:
  flowchart:
    diagramPadding: 30
    padding: 30
    nodeSpacing: 80
    rankSpacing: 100
    subGraphTitleMargin:
      top: 20
      bottom: 40
---
flowchart TD

    classDef invisible fill:none,stroke:none

    subgraph EL["Python: Extract & Load"]

        subgraph ELC["Extract & Load Claims"]
            A[("Claims (PostgreSQL)")]
            E[/"DataFrame: Claims"/]
            I[("target_schema.claims</br>(PostgreSQL)")]

            A -->|Extract| E
            E -->|Load| I
        end

        subgraph ELP["Extract & Load Claim Payments"]
            B[("Claim Payments (PostgreSQL)")]
            F[/"DataFrame: Claim Payments"/]
            J[("target_schema.claim_payments</br>(PostgreSQL)")]

            B -->|Extract| F
            F -->|Load| J
        end

        subgraph ELH["Extract & Load Policyholders"]
            C[/"Policyholders (CSV)"/]
            G[/"DataFrame: Policyholders"/]
            K[("target_schema.policyholders</br>(PostgreSQL)")]

            C -->|Extract| G
            G -->|Load| K
        end

        subgraph ELPC["Lookup & Load Postcodes"]
            D{{"Postcodes.io API"}}
            H[/"DataFrame: Postcodes"/]
            L[("target_schema.postcodes</br>(PostgreSQL)")]

            D -->|Extract regional information| H
            H -->|Load| L
        end

        G -->|API request with<br/>policyholder postcodes| D

    end

    subgraph DBT["dbt: Staging Layer"]

        subgraph SC["Staging Claims"]
            T1["dbt:<br/>Transform & Materialise (Staging)"]:::invisible
            M1[("target_schema.stg_claims</br>(PostgreSQL)")]
            N1["dbt: Claims Tests"]:::invisible

            T1 --> M1
            M1 --> N1
        end

        subgraph SP["Staging Claim Payments"]
            T2["dbt:<br/>Transform & Materialise (Staging)"]:::invisible
            M2[("target_schema.stg_claim_payments</br>(PostgreSQL)")]
            N2["dbt: Claim Payments Tests"]:::invisible

            T2 --> M2
            M2 --> N2
        end

        subgraph SH["Staging Policyholders"]
            T3["dbt:<br/>Transform & Materialise (Staging)"]:::invisible
            M3[("target_schema.stg_policyholders</br>(PostgreSQL)")]
            N3["dbt: Policyholders Tests"]:::invisible

            T3 --> M3
            M3 --> N3
        end

        subgraph SPC["Staging Postcodes"]
            T4["dbt:<br/>Transform & Materialise (Staging)"]:::invisible
            M4[("target_schema.stg_postcodes</br>(PostgreSQL)")]
            N4["dbt: Postcodes Tests"]:::invisible

            T4 --> M4
            M4 --> N4
        end

        subgraph MART["dbt: Marts Layer"]
            O[("target_schema.claims_summary</br>(PostgreSQL)")]
            P["dbt: Mart Tests"]:::invisible

            O --> P
        end

        N1 & N2 & N3 & N4 --> |"dbt: Join"|O

    end

    I --- T1
    J --- T2
    K --- T3
    L --- T4
```

## 6. Repository Structure
```text
insurecraft_cp3/
├── data/
│   ├── policyholders.csv (needs to be uploaded from provided link)
│   └── README.md/
├── dags/
│   ├── insurecraft_etl/
│   │    ├── __init__.py
│   │    ├── elt_tasks.py
│   │    ├── extract.py
│   │    ├── transform.py
│   │    └── load.py
│   └── insurecraft_elt.py
├── dbt/insurecraft/
│   ├── macros/
│   │    ├── normalise_postcode.sql
│   │    └── tidy.sql
│   ├── models/
│   │    ├── marts/
│   │    │    ├── _marts.yml
│   │    │    └── claims_summary.sql
│   │    └── staging/
│   │         ├── _sources.yml
│   │         ├── _staging.yml
│   │         ├── stg_claim_payments.sql
│   │         ├── stg_claims.sql
│   │         ├── stg_policyholders.sql
│   │         └── stg_postcodes.sql
│   ├── snapshots/
│   │    └── README.md
│   ├── tests/
│   │    └── assert_no_negative_durations.sql
│   ├── .dbtignore
│   ├── dbt_project.yml
│   └── profiles.yml
├── docs/
│   └── brief.md
├── .airflowignore
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
└── run_local.py
```


## 7. Extract & Load
Python functions have been written to extract raw data from its sources and load them into a target PostgreSQL schema. These functions can be found in `insurecraft_etl/elt_tasks.py`. Configuration steps need to be done before running the pipeline, please refer to section 'Setup & Configuration' at the end of the README.md file.

### 7.1 PostgreSQL tables

Datasets: `claims`, `claim_payments`

`claims` and `claim_payments` datasets were extracted from PostgreSQL. Database credentials, connection details and target database schema need to be written in the `.env` file to successfully connect to the database. Python functions `extract_load_claims()` and `extract_load_payments()` extract raw datasets from PostgreSQL into a `pandas DataFrame` and load them into a target schema.

### 7.2 CSV files

Datasets: `policyholders`

`policyholders.csv` file needs to be manually uploaded into the `/data` folder. The `extract_load_policyholders()` extracts the dataset into a DataFrame and loads it into the target PostgreSQL schema.

### 7.3 Datasets from API

Datasets: `postcodes`

Postcodes are looked up using the `lookup_postcodes()` function. This function takes all the distinct postcodes from the policyholders DataFrame and sends them as a request to the postcodes.io API. The regional information such as region, local_authority, longitude and latitude are returned and loaded into the `postcodes` Dataframe. Subsequently, this dataframe is loaded into the PostgreSQL target schema.



## 8. Transform (dbt)
Raw datasets were transformed with `dbt`. All datasets were cleaned in the `Staging layer` and subsequently joined in the `Marts layer` to form the `claims_summary mart`. Tests for each staged dataset are defined in the `_staging.yml` and for marts in the `_marts.yml` file.


### 8.1 Claims dataset (stg_claims model)

Model directory: `dbt/insurecraft/staging/stg_slaims.sql`

#### Data formatting
- `loss_date`,`reported_date` and `closed_date` casted to date format
- Leading and trailing spaces removed in the `peril` column and each words' first letter capitalised
- `status` column values mapped to Open, Settled, Declined, Closed, Reopened

#### Handling invalid values
- rows with `reported_date` earlier than `loss_date` were removed

#### Handling null values
- Only rows, which had no null values in columns: `peril`, `status`, `loss_date` and `reported_date`were kept

#### Handling duplicates
- Kept only one row per `claim_id` by selecting distinct on claim_id

Tests
- claim_id - unique, not null
- policy_id - relationship with stg_policyholders - warn of policy ids not in policyholders

#### Dimensions comparison

| Dimension | raw_claims |stg_claims|
|---|---|---|
| Rows |50,500 |49,102|
| Columns | 9|9|



### 8.2 Claim payments dataset (stg_claim_payments model)

Model directory: `dbt/insurecraft/staging/stg_claim_payments.sql`

#### Data formatting
- `amount` column has been casted to numeric type with 2 decimal places
- `payment_date`  has been cast to date format

#### Handling duplicates
- Selected only distinct rows

#### Handling missing values
- Rows where `amount` was null were removed 


#### Tests
- payment_id - unique and not null

#### Dimension comparison

| Dimension | raw_claim_paymets |stg_claim_payments|
|---|---|---|
| Rows |83,444 |80,966|
| Columns | 5|5|

#### Further configuration
- This model has been configured as an `incremental model`

### 8.3 Policyholders dataset (stg_policyholders model)

Model directory: `dbt/insurecraft/staging/stg_policyholders.sql`

#### Data formatting
- Selected only policy_id, product and postcode columns
- Leading and trailing spaces removed from the `product` column and first letter of each word was capitalised
- `postcode` column was normalised using the  `normalise_postcode()` macro

#### Handling duplicates
- Selected first `policy_id` row from duplicated based on `_source_row` column

#### Handling missing values
- Rows with null value in `policy_id` columns were removed

#### Tests
- policy_id - unique, not null



#### Dimension comparison

| Dimension | raw_policyholders |stg_policyholders|
|---|---|---|
| Rows |61,200 |60,000|
| Columns | 9|3|

### 8.4 Postcodes dataset

Model directory: `dbt/insurecraft/staging/stg_postcodes.sql`


#### Data formatting
- Latitude and longitude to double precision
- If no region, then country takes its place

- Keeping only distinct postcodes

#### Handling missing values
- If `region` column is null, then country takes its place

#### Tests
- postcode - unique, not null


#### Dimension comparison

| Dimension | raw_postcodes |stg_postcodes|
|---|---|---|
| Rows |1,542 |1,542|
| Columns | 6|6|

### 8.5 Mart: claims_summary creation
#### Procedure
- Temporary CTE with `total_paid` and number of payments (`payment_count`) calculated for each `claim_id` is created
- `stg_claims` is inner joined with `stg_policyholders`
- `stg_claims` dataset is left joined with `stg_postcodes` and the temporary CTE
- `days_to_report` and `days_open` columns are calculated
- `policy_id` is pseudonymised to `policy_ref`

#### Tests
- policy_ref - not null
- peril and status - accepted_values
- total_paid - not null
- assert_no_negative durations - custom test where days_open and days_to_report cannot be negative

## 9. Airflow Orchestration

Whole pipeline is orchestrated through one DAG in Airflow, connected to the Digital Futures Airflow server. The DAG is defined in the `dags/insurecraft_elt.py` script, specifying the Extract and Load function order followed by the dbt build BashOperator and ending with reconciling claims_summary with reference dataset.

## 10. Setup and Configuration

Python packages required in this project are:

| Library | Purpose |
|---|---|
| `pandas` | For reading in data and data cleaning |
| `SQLAlchemy` | For database connection |
| `psycopg` | PostgreSQL database driver |
| `requests` | API connection and data extraction |
| `python-dotenv` | For managing environment variables |

To install the required Python packages run:
```bash
python -m pip install -r requirements.txt
```

For successful connection to the PostgreSQL database these configurations in the `.env` file need to be filled in:

| Field | Description |
|---|---|
| `INSURECRAFT_DB_HOST` | Name of the database host |
| `INSURECRAFT_DB_PORT` | Post number for database connection |
| `INSURECRAFT_DB_USER` | Your username |
| `INSURECRAFT_DB_PASSWORD` | Your password |
| `INSURECRAFT_DB_NAME` | Name of the database on the host |
| `INSURECRAFT_DB_ROLE` | Role on the database for permissions |
| `TARGET_SCHEMA` | Schema on PostgreSQL where all tables will be uploaded |
| `POLICYHOLDERS_CSV` | Path to the 'policyholders.csv' file |
| `PSEUDONYM_SALT` | Salt for policy_id pseudonymisation |
| `RECONCILE_SCHEMA` | Schema holding the reference claims_summary |
| `INSURECRAFT_DBT_BIN` | Path to dbt |




## 11. Running the pipeline locally
### 11.1 Execute whole pipeline

Run the following command to execute the whole pipeline
```bash
python run_local.py
```
### 11.2 Build dbt models

To build the dbt models navigate to the `dbt/insurecraft` folder and execute the following command:
```bash
dbt build
```

### 11.3 Run all dbt tests
In order to run all tests defined in dbt run this command in the `dbt/insurecraft` directory:
```bash
dbt build
```

