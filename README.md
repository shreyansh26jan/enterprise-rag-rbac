# Enterprise RAG with RBAC

**A secure, role-aware enterprise knowledge assistant built with
Retrieval-Augmented Generation (RAG), FastAPI, PostgreSQL, hybrid
retrieval, and document-level access control.**

Enterprise RAG with RBAC demonstrates how an internal AI knowledge
assistant can retrieve and explain company information while enforcing
each user's permissions before protected content reaches the language
model.

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL%20%2B%20pgvector-4169E1)](https://www.postgresql.org/)
[![Tests](https://img.shields.io/badge/Tests-190%20passing-brightgreen)](#testing)
[![License](https://img.shields.io/badge/License-Add%20your%20license-lightgrey)](#license)

**Repository:**
[github.com/shreyansh26jan/enterprise-rag-rbac](https://github.com/shreyansh26jan/enterprise-rag-rbac)\
**Live application:**
[enterprise-rag-rbac.streamlit.app](https://enterprise-rag-rbac.streamlit.app/)\\
**Hosted API:**
[enterprise-rag-rbac-api.onrender.com](https://enterprise-rag-rbac-api.onrender.com)\\
**Interactive API docs:** [Swagger
UI](https://enterprise-rag-rbac-api.onrender.com/docs)

------------------------------------------------------------------------

## Why this project?

A typical RAG application retrieves relevant content and sends it to an
LLM. In an enterprise setting, relevance is not enough: the system must
also establish whether the requesting user is allowed to see each
document.

This project focuses on that boundary.

-   **Identity:** authenticate API requests with JWT bearer tokens.
-   **Authorization:** resolve the authenticated user and their roles
    from the database.
-   **Secure retrieval:** filter vector and keyword retrieval by
    document-role permissions.
-   **Grounded generation:** build model context from authorized
    retrieved chunks and return source citations.
-   **Administration:** manage document-role assignments and review an
    audit history of successful access changes.

The central design principle is that **authorization is enforced in the
data/retrieval layer, not delegated to the language model or the
prompt**.

## Project at a glance

  ---------------------------------------------------------------------
  Area                               Current implementation
  ---------------------------------- ----------------------------------
  Backend                            FastAPI REST API

  Authentication                     JWT bearer authentication

  Authorization                      Database-backed RBAC and
                                     document-level permissions

  Knowledge store                    Supabase PostgreSQL with pgvector

  Hosted embeddings                  Cloudflare Workers AI,
                                     `@cf/baai/bge-large-en-v1.5`

  Hosted generation                  Cloudflare Workers AI,
                                     `@cf/google/gemma-4-26b-a4b-it`

  Retrieval                          Vector search + keyword search +
                                     Reciprocal Rank Fusion

  Reranking                          Sentence Transformers
                                     CrossEncoder; configurable and
                                     disabled in the current hosted
                                     deployment

  Ingestion sources                  TXT, PDF, and Confluence

  Business data                      Permission-controlled employee,
                                     project, budget, and expense
                                     endpoints

  Admin interface                    Streamlit document inventory, role
                                     management, and access audit
                                     history

  Deployment                         Render (API) + Supabase
                                     (database) + Cloudflare Workers AI

  Automated tests                    190 passing in the latest local
                                     full-suite run
  ---------------------------------------------------------------------

The hosted dataset currently contains **21 documents, 140 chunks, and
140 stored embeddings** across TXT, PDF, and Confluence sources.

## Live demo and deployment verification

The application is publicly accessible:

-   **Streamlit application:**
    <https://enterprise-rag-rbac.streamlit.app/>
-   **FastAPI Swagger documentation:**
    <https://enterprise-rag-rbac-api.onrender.com/docs>
-   **API health endpoint:**
    <https://enterprise-rag-rbac-api.onrender.com/health>

The deployed application was manually verified through the public
Streamlit URL on 29 December 2026. The checks covered successful
incognito access, login, document retrieval, administrative access
management, and persistence of audit events in the hosted Supabase
database.

  -----------------------------------------------------------------------
  Public application check            Observed result
  ----------------------------------- -----------------------------------
  Application opens in an incognito   Passed
  browser session                     

  `anjali` (`hr_manager`) retrieves   Passed
  HR documents from TXT, PDF, and     
  Confluence sources                  

  `shreyansh` (`engineer`) retrieves  Passed
  Engineering documents               

  `raj` (`employee`) retrieves        Passed
  Company-wide documents              

  Administrator grants and revokes    Passed
  document-role access                

  Grant/revoke actions appear in the  Passed
  hosted audit view and Supabase      
  table                               
  -----------------------------------------------------------------------

These are recorded manual deployment checks, separate from the automated
backend test suite. They demonstrate the tested role-specific behaviour
of the sample deployment; they are not a substitute for an independent
security audit or a comprehensive penetration test.

## Architecture

``` mermaid
flowchart TD
    U[User / Browser] --> UI[Streamlit on Community Cloud]
    UI --> API[FastAPI on Render]
    API --> AUTH[JWT authentication]
    AUTH --> IDENT[Trusted user identity]
    IDENT --> RBAC[RBAC authorization]
    RBAC --> RET[Authorized retrieval]
    RET --> V[PostgreSQL / pgvector vector search]
    RET --> K[PostgreSQL keyword search]
    V --> F[Merge and Reciprocal Rank Fusion]
    K --> F
    F --> RR[Optional CrossEncoder reranking]
    RR --> CTX[Authorized context and source metadata]
    CTX --> LLM[Cloudflare Workers AI]
    LLM --> ANS[Grounded answer and citations]
    ANS --> UI
    ADMIN[Administrator] --> UI
    API --> AUDIT[Document access audit table]
    API --> DB[(Supabase PostgreSQL)]
    V --> DB
    K --> DB
```

### RAG request flow

1.  The client sends a query with a JWT bearer token.
2.  FastAPI validates the token and derives the username from its
    trusted `sub` claim.
3.  The authorization layer resolves the user's roles and access
    permissions.
4.  Vector and keyword retrieval apply document-level access
    restrictions.
5.  The result sets are merged and ranked using Reciprocal Rank Fusion
    (RRF).
6.  An optional CrossEncoder reranks the candidate chunks.
7.  The context builder prepares authorized content and source metadata.
8.  The configured LLM generates an answer grounded in that context.
9.  The API returns the answer together with structured citations.

A valid JWT does not grant unrestricted access. The user's
database-backed roles determine which documents can enter the retrieval
results and LLM context.

## Role-based access model

The project uses four roles:

  Role           Example demo user   Document access
  -------------- ------------------- --------------------------------------------
  `admin`        `admin`             HR, Engineering, Finance, and Company-wide
  `hr_manager`   `anjali`            HR and Company-wide
  `engineer`     `shreyansh`         Engineering and Company-wide
  `employee`     `raj`               Company-wide only

The sample knowledge base is organized into four domains:

  -----------------------------------------------------------------------
  Domain                  Example content         Authorized roles
  ----------------------- ----------------------- -----------------------
  HR                      Recruitment,            `admin`, `hr_manager`
                          onboarding, employee    
                          procedures, HR          
                          operations              

  Engineering             Architecture, technical `admin`, `engineer`
                          standards, secure       
                          development, incident   
                          response                

  Finance                 Financial controls,     `admin`
                          purchase approvals,     
                          expenses, budgets       

  Company-wide            Employee information,   All four roles
                          workplace policies,     
                          communication, IT       
                          security                
  -----------------------------------------------------------------------

These are document-level permissions. A user's role is checked against a
document's assigned roles before its chunks are eligible for retrieval.

### Security behaviours

-   Protected endpoints require JWT authentication.
-   The RAG API uses the identity in the validated token, not a username
    supplied in the query body.
-   Vector and keyword retrieval both enforce document access.
-   Role-less documents are excluded from authorized retrieval.
-   A user cannot grant themselves document permissions through a query
    or retrieved document.
-   Document re-ingestion preserves existing role assignments.
-   Newly ingested Confluence pages are assigned to the admin role by
    default; administrators can grant additional roles through the
    access-management API.
-   Prompt-injection defenses treat retrieved document text as untrusted
    content. Prompt instructions are defense-in-depth, not a substitute
    for authorization enforcement.

## Key capabilities

### 1. Multi-source document ingestion

The ingestion pipeline supports:

-   **TXT:** text extraction, chunking, metadata, and embedding
    generation.
-   **PDF:** text extraction with page metadata, chunking, and embedding
    generation.
-   **Confluence:** page content and metadata ingestion, using stable
    page IDs and source URLs to identify pages during re-ingestion.

Chunks are stored in PostgreSQL. Embeddings are 1,024-dimensional and
stored with pgvector.

### 2. Hybrid retrieval

The retrieval pipeline combines:

-   **Vector search** for semantic similarity.
-   **Keyword search** for direct term matching.
-   **Reciprocal Rank Fusion (RRF)** to combine and rank the result
    sets.
-   **Optional CrossEncoder reranking** to refine the candidate order.

Authorization filtering is applied before candidate content is sent to
reranking or generation.

### 3. Grounded answers and citations

The RAG API returns generated answers with structured source citations.
Citation metadata can include:

-   Citation label (for example, `S1`)
-   Document name
-   Page number, when available
-   Source type
-   Source ID
-   Source URL
-   Chunk ID

If no authorized relevant documents are retrieved, the service returns a
no-results response rather than asking the LLM to invent an answer from
unavailable context.

### 4. Structured business-data API

In addition to document-based RAG, the application exposes
permission-controlled PostgreSQL business-data endpoints for:

-   Employee counts and employee listings
-   Project listings
-   Project budgets
-   Departmental expense totals

Separate permissions protect sensitive fields and operations. For
example, project-budget access is distinct from ordinary project read
access, and standard employee responses do not expose salary
information.

### 5. Administrator console and access audit trail

The Streamlit Admin Console provides:

-   Document inventory with source and classification filters
-   Document metadata and currently assigned roles
-   Grant and revoke controls for document-role assignments
-   A history of successful document-role changes

The audit trail records the action (`GRANT` or `REVOKE`), administrator
username, document ID and name, role, and timestamp. Audit history is
restricted to users with the document-access management permission.
Repeated idempotent assignments do not create duplicate audit events.

## Retrieval evaluation

A versioned retrieval benchmark is maintained in the repository. The
latest recorded run (`run_003`, benchmark v1.1) evaluated 20 queries: 18
answerable and 2 unanswerable. Metrics below are document-level at **K =
3**; unanswerable queries are excluded from the averages.
Unauthorized-result count was zero for every retrieval configuration.

  ------------------------------------------------------------------------
  Retrieval         Precision@3      Recall@3           MRR   Unauthorized
  configuration                                                    results
  --------------- ------------- ------------- ------------- --------------
  Vector                 0.5741        0.7685        0.9722              0

  Keyword                0.4259        0.5833        0.7685              0

  Hybrid                 0.4630        0.6389        0.9167              0

  Hybrid +               0.4815        0.6574        0.9167              0
  reranking                                                 
  ------------------------------------------------------------------------

These are results from the recorded benchmark, not a claim that every
query is answered correctly. The benchmark artifacts and run history are
retained under `data/evaluation/retrieval/` so retrieval changes can be
compared over time.

## Technology stack

  Layer                     Technologies
  ------------------------- -------------------------------------------
  Language                  Python
  API                       FastAPI, Uvicorn
  Data access               SQLAlchemy
  Database                  PostgreSQL, Supabase, pgvector
  Schema migrations         Alembic
  Authentication            JWT bearer tokens
  RAG orchestration         LangChain
  Hosted embeddings         Cloudflare Workers AI BGE Large
  Hosted LLM                Cloudflare Workers AI Gemma
  Local model development   Ollama (`mxbai-embed-large`, `gemma3:1b`)
  Reranking                 Sentence Transformers, CrossEncoder
  PDF ingestion             pypdf
  Frontend                  Streamlit
  Testing                   Pytest

## API overview

All protected endpoints require:

``` http
Authorization: Bearer <access_token>
```

The main API routes include:

  -------------------------------------------------------------------------------------------
  Method           Endpoint                                              Purpose
  ---------------- ----------------------------------------------------- --------------------
  `GET`            `/health`                                             Service health check

  `POST`           `/api/v1/auth/login`                                  Authenticate and
                                                                         obtain a JWT

  `POST`           `/api/v1/rag/query`                                   Submit an authorized
                                                                         RAG query

  `GET`            `/api/v1/documents`                                   List document
                                                                         inventory
                                                                         (access-management
                                                                         permission required)

  `POST`           `/api/v1/documents/{document_id}/roles`               Grant a role access
                                                                         to a document

  `DELETE`         `/api/v1/documents/{document_id}/roles/{role_name}`   Revoke a role's
                                                                         access to a document

  `GET`            `/api/v1/documents/access-audit`                      List document-role
                                                                         audit events (admin
                                                                         access-management
                                                                         permission required)

  `GET`            `/api/v1/business/employees/count`                    Read employee
                                                                         counts, subject to
                                                                         permission

  `GET`            `/api/v1/business/employees`                          List employees,
                                                                         subject to
                                                                         permission

  `GET`            `/api/v1/business/projects`                           List projects,
                                                                         subject to
                                                                         permission

  `GET`            `/api/v1/business/projects/budgets`                   Read project
                                                                         budgets, subject to
                                                                         permission

  `GET`            `/api/v1/business/expenses/total`                     Read departmental
                                                                         expense totals,
                                                                         subject to
                                                                         permission
  -------------------------------------------------------------------------------------------

For request and response schemas, use the live [Swagger
documentation](https://enterprise-rag-rbac-api.onrender.com/docs).

## Running locally

### Prerequisites

-   Python 3.12 or later
-   PostgreSQL with the pgvector extension
-   Ollama, if using the local embedding and generation providers
-   Git

### 1. Clone the repository

``` powershell
git clone https://github.com/shreyansh26jan/enterprise-rag-rbac.git
cd enterprise-rag-rbac
```

### 2. Create and activate a virtual environment

``` powershell
python -m venv enterprise_rag_venv
.\enterprise_rag_venv\Scripts\Activate.ps1
```

### 3. Install dependencies

For the local development environment:

``` powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using `.env.example` as a reference.
Configure the database connection, JWT settings, and the model provider
settings required by the selected local or hosted inference
configuration.

**Never commit `.env`, production secrets, API tokens, or Streamlit
secrets.** Use placeholders only in `.env.example`.

### 5. Apply database migrations

``` powershell
alembic upgrade head
```

### 6. Start the API

``` powershell
uvicorn app.main:app --reload
```

The local API is available at `http://127.0.0.1:8000`; interactive
documentation is at `http://127.0.0.1:8000/docs`.

### 7. Run the test suite

``` powershell
pytest -q
```

The latest recorded full local test run passed **190 tests**.

> Ingestion and embedding commands depend on the configured database and
> model provider. Review the relevant modules under `app/ingestion/`
> before running ingestion against a non-test database.

## Deployment

The current public deployment is split across these services:

-   **Streamlit Community Cloud:** public Streamlit frontend
-   **Render:** FastAPI backend
-   **Supabase:** PostgreSQL and pgvector database
-   **Cloudflare Workers AI:** hosted embedding and language-model
    inference

### Public URLs

-   **Application:** <https://enterprise-rag-rbac.streamlit.app/>
-   **API:** <https://enterprise-rag-rbac-api.onrender.com>
-   **Swagger UI:** <https://enterprise-rag-rbac-api.onrender.com/docs>
-   **Health check:**
    <https://enterprise-rag-rbac-api.onrender.com/health>

The Streamlit app is configured to call the hosted API through its
`API_BASE_URL` secret. Deployment secrets and demo-account passwords are
configured in the hosting platform and are not committed to this
repository.

The Render free tier may spin the service down after inactivity. The
first request after an idle period can take longer while the service
starts. This is a hosting-tier limitation and may affect the initial
login or query experience.

The public demo uses illustrative sample data and seeded demo roles. Do
not submit real employee, financial, confidential, or otherwise
sensitive information.

## Repository layout

``` text
enterprise-rag-rbac/
├── app/
│   ├── api/                 # FastAPI routers and request/response schemas
│   ├── auth/                # Authorization helpers
│   ├── db/                  # Database connection and seed utilities
│   ├── generation/          # Prompt and answer-generation pipeline
│   ├── ingestion/           # TXT, PDF, embedding, and Confluence ingestion
│   ├── models/              # SQLAlchemy models, including RBAC and audit
│   ├── retrieval/            # Vector, keyword, hybrid search, reranking
│   └── security/            # JWT authentication
├── alembic/                 # Database migration environment and revisions
├── data/
│   └── evaluation/
│       └── retrieval/       # Versioned benchmark and evaluation results
├── frontend/                # Streamlit application, API client, requirements
├── tests/                   # Automated tests
├── .env.example             # Safe environment-variable template
├── requirements.txt
├── Project_Development_Log.md
└── README.md
```

## Security and responsible use

This repository is a portfolio and engineering demonstration, not a
certified enterprise security product.

-   Prompt-injection mitigations are defense-in-depth and cannot
    guarantee that all malicious instructions will be ignored.
-   JWT secrets and service credentials must be supplied through secure
    environment configuration.
-   The demo dataset and seeded users are illustrative; do not load real
    employee, financial, or confidential company information into a
    public demo.
-   Production use should include an organization-managed identity
    provider, secret rotation, operational monitoring, backup and
    recovery procedures, rate limiting, and a security review.
-   The hosted service uses a free-tier deployment and may experience
    cold starts.

## Current status and future work

### Implemented

-   JWT authentication and trusted user identity
-   Database-backed RBAC and document-level access control
-   TXT, PDF, and Confluence ingestion
-   PostgreSQL/pgvector embeddings and vector retrieval
-   Keyword and hybrid retrieval with RRF
-   Optional CrossEncoder reranking
-   RAG generation with source citations
-   Prompt-injection defense-in-depth
-   Permission-controlled structured business-data APIs
-   Document inventory and role-management endpoints
-   Admin Streamlit console
-   Admin-only document access audit history
-   Public Streamlit Community Cloud frontend deployment
-   Render, Supabase, and Cloudflare Workers AI backend deployment
-   Manually verified public role-based demo and hosted audit
    persistence
-   Automated test suite (190 passing in the latest recorded run)
-   Versioned retrieval benchmark and comparison artifacts

### Potential next improvements

-   CI workflow for automated tests on pull requests
-   Structured logs, metrics, tracing, and operational dashboards
-   Broader adversarial and retrieval evaluation
-   Improved retrieval quality for benchmark failure cases
-   Enterprise identity-provider integration
-   Rate limiting, abuse protection, and production-grade deployment
    configuration
-   Additional negative authorization tests against the public
    deployment
-   Guided demo walkthrough and concise screenshots

## License

No license has been specified yet. Unless a license is added to the
repository, the source code should be treated as **all rights
reserved**; do not assume it is available for reuse.

Development Journey: For the detailed implementation milestones,
technical decisions, experiments, and debugging history, see
[Project_Development_Log.md](Project_Development_Log.md).
