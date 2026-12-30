# Enterprise RAG with RBAC

A secure internal enterprise knowledge assistant built using Retrieval-Augmented
Generation (RAG), Role-Based Access Control (RBAC), hybrid search, and
prompt-injection defenses.

## Architecture

User
↓
FastAPI
↓
Authentication
↓
RBAC Authorization
↓
Hybrid Retrieval
├── Vector Search
└── Keyword Search
↓
Security / Prompt Injection Guardrails
↓
LLM
↓
Secure Answer

## Technology Stack

- Python
- FastAPI
- PostgreSQL
- pgvector
- SQLAlchemy
- LangChain
- Ollama
- JWT Authentication
- Pytest

## Data Sources

The planned system will support:

- PDF documents
- PostgreSQL / SQL data
- Confluence pages

## Security

The system is designed so that authorization is applied before protected
content is passed to the language model.

Planned security capabilities include:

- JWT authentication
- Role-Based Access Control
- Document-level permissions
- Prompt-injection detection
- Retrieval filtering
- Audit logging

## Current Status


### Day 1 — Project & Infrastructure Setup

* FastAPI project structure created
* Python virtual environment configured
* PostgreSQL 18.6 configured
* pgvector installed and verified
* Database connectivity established
* Initial database and pgvector tests implemented
* Sample enterprise documents added
* Environment configuration and `.gitignore` configured

### Day 2 — RBAC Foundation

* Implemented database-backed Role-Based Access Control (RBAC)
* Added SQLAlchemy models for:

  * Users
  * Roles
  * Permissions
  * Documents
* Implemented many-to-many relationships between:

  * Users ↔ Roles
  * Roles ↔ Permissions
  * Roles ↔ Documents
* Added initial enterprise roles:

  * `admin`
  * `hr_manager`
  * `engineer`
  * `employee`
* Added document permissions and classifications
* Implemented user permission and document authorization checks
* Added automated RBAC authorization tests
* **8/8 tests passing**

### Current Security Flow


User
  ↓
Role
  ↓
Permissions
  ↓
Authorized Documents
  ↓
RAG Retrieval


The next stage will integrate RBAC directly with the retrieval layer so that unauthorized documents are excluded from the retrieval candidate set before they can enter the LLM context.


## Day 3: Ingestion and Vector Retrieval

### Features

* Text ingestion and chunking with configurable chunk size and overlap.
* Embedding generation using Ollama's `mxbai-embed-large` model.
* Storage of 1,024-dimensional embeddings in PostgreSQL using pgvector.
* Cosine-similarity search over document chunks.
* Role-based authorization applied within the retrieval query.
* Automated tests covering document access boundaries and invalid queries.

### Run ingestion

```bash
python -m app.ingestion.run_ingestion
```

### Generate embeddings

Ensure Ollama is running and `mxbai-embed-large` is available.

```bash
python -m app.ingestion.embed_chunks
```

### Run tests

```bash
pytest -v
```

### Current limitations

* Sample documents are plain text; PDF and Confluence ingestion are future extensions.
* Keyword and hybrid search are not implemented yet.
* LLM answer generation and prompt-injection defenses remain future tasks.
* Database schema changes are currently applied manually; migrations should be added as the project matures.

## Day 4 : Hybrid Search and Access Control

The system supports hybrid retrieval by combining semantic vector search with keyword-based search. Results from both retrieval methods are merged, deduplicated by chunk ID, and ranked using a weighted scoring strategy.

### Retrieval Pipeline

1. Validate the user's query and requested result count.
2. Retrieve semantically similar chunks using vector search.
3. Retrieve matching chunks using keyword search.
4. Enforce role-based document access within each retrieval query.
5. Merge and deduplicate results.
6. Rank results using a weighted combination of vector similarity and keyword rank.

### Security Features

* Active-user validation
* Role-based document access
* Authorization filtering in both vector and keyword retrieval
* Empty-query and invalid-result-count validation
* Tests for unauthorized access and unknown users

### Example Demonstration

The hybrid-search demonstration verifies three user scenarios:

* **Anjali:** Can retrieve HR Policy and public company information, but not Engineering Architecture.
* **Shreyansh:** Can retrieve Engineering Architecture and public company information, but not HR Policy.
* **Raj:** Can retrieve public company information only.

### Testing

Run the complete test suite:

```powershell
python -m pytest -q
```

The current test suite passes all 37 tests.

### Current Limitations

* Keyword retrieval currently uses substring matching with PostgreSQL `ILIKE`.
* Hybrid ranking uses a heuristic weighted score; the scores have not been calibrated against a relevance evaluation dataset.
* PDF and Confluence ingestion, production identity integration, and the final answer-generation pipeline remain separate development tasks.



## Day 5: RAG Generation Pipeline

Implemented the initial Retrieval-Augmented Generation (RAG) pipeline to generate answers from documents retrieved according to user permissions.

### Features Implemented

* **Context Builder:** Converts retrieved document chunks into a structured context containing source document names and content.
* **Prompt Construction:** Builds prompts using the user's question and retrieved context, with instructions to answer using the available information and avoid unsupported claims.
* **LLM Integration:** Integrated a locally hosted language model using Ollama and LangChain's `ChatOllama` interface.
* **Configurable Model:** Configured the LLM model through the `LLM_MODEL` environment variable.
* **RAG Service:** Implemented an end-to-end service that combines hybrid retrieval, context construction, prompt generation, and LLM-based answer generation.
* **Source Metadata:** Returns source document names separately from the generated answer.
* **Access-Controlled Retrieval:** Ensures that the generation pipeline receives results from the existing RBAC-aware hybrid search.
* **Empty-Query Validation:** Rejects empty or whitespace-only questions.
* **No-Results Handling:** Returns a fallback response without invoking the LLM when no relevant authorized documents are retrieved.

### Testing

* Added unit tests for context construction, prompt generation, LLM configuration, and RAG service validation.
* Added integration tests covering authorized HR retrieval, exclusion of unauthorized HR content for engineering users, and handling of unknown users.
* Verified that the existing authorization, vector search, keyword search, and hybrid search tests continue to pass.

**Test Result:** 55 tests passed.

### Current Limitations

* Hybrid-search relevance tuning and score-threshold optimization are deferred to a later stage.
* The sample HR document describes leave policies but does not specify actual leave entitlements or procedures. The assistant must not invent those details.
* Prompt-based defenses against prompt injection are preliminary and are not a complete security boundary.
* The current pipeline uses a local Ollama model; answer quality and generation behavior require further evaluation.



## Day 6: FastAPI RAG API

The project exposes a REST API for querying internal company knowledge through a Retrieval-Augmented Generation (RAG) pipeline.

### Start the API

Activate the virtual environment and run:

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

Interactive API documentation: `http://127.0.0.1:8000/docs`

### Endpoints

| Method | Endpoint            | Description         |
| ------ | ------------------- | ------------------- |
| GET    | `/`                 | API welcome message |
| GET    | `/health`           | Health check        |
| POST   | `/api/v1/rag/query` | Submit a RAG query  |

### Example request

```json
{
  "username": "anjali",
  "query": "What is the employee leave policy?",
  "top_k": 3
}
```

### Example response

```json
{
  "answer": "See the relevant HR documentation.",
  "sources": [
    "HR Policy"
  ]
}
```

The answer and sources above are illustrative; actual results depend on retrieved documents and the configured language model.

### Security

* Queries use the existing RBAC-aware hybrid retrieval pipeline.
* Document authorization is applied before retrieved content reaches the generation stage.
* Unknown users receive no document results under the current authorization implementation.
* Request validation rejects empty or whitespace-only usernames and queries.
* `top_k` is restricted to the range 1–10.

**Authentication note:** The current API accepts a username in the request body. This is suitable for development and testing, but it does not authenticate the caller. Production deployment requires verified identity, server-side user resolution, and appropriate authentication and authorization controls.


## Day 7: Authentication & Trusted Identity

The API uses JSON Web Tokens (JWT) with HTTP Bearer authentication to establish a trusted user identity before processing RAG queries.

### Authentication Flow

1. The client sends a request with a JWT in the `Authorization` header.
2. The authentication dependency validates the token signature and expiration.
3. The authenticated username is extracted from the token's `sub` claim.
4. The trusted username is passed to the RAG service.
5. The existing Role-Based Access Control (RBAC) layer restricts retrieval to documents the user is authorized to access.
6. The LLM generates an answer using the authorized retrieval results.

**Security principle:** The API does not rely on a username supplied in the RAG request body. User identity is derived from the validated JWT, preventing clients from selecting another user's identity through request data.

### API Authentication

Endpoint:

`POST /api/v1/rag/query`

Authentication header:

```http
Authorization: Bearer <access_token>
```

Example request body:

```json
{
  "query": "What is the employee leave policy?",
  "top_k": 3
}
```

The request body contains the query and retrieval limit; it does not contain a username.

### Token Configuration

Configure the following environment variables:

| Variable                 | Description                                  |
| ------------------------ | -------------------------------------------- |
| `JWT_SECRET_KEY`         | Secret used to sign and verify JWTs          |
| `JWT_ALGORITHM`          | JWT signing algorithm, configured as `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime in minutes                    |

Keep the JWT secret in the local `.env` file. Never commit secrets to version control. The `.env.example` file should contain placeholder values only.

For local development, the application provides a token-generation utility. In a production deployment, tokens should normally be issued by a trusted identity provider, such as Microsoft Entra ID, Okta, or Keycloak.

### Authentication Error Handling

| Scenario                           |                HTTP status |
| ---------------------------------- | -------------------------: |
| Missing authentication credentials |         `401 Unauthorized` |
| Invalid token                      |         `401 Unauthorized` |
| Expired token                      |         `401 Unauthorized` |
| Invalid request data               | `422 Unprocessable Entity` |

### Security Testing

The automated test suite verifies:

* Requests without authentication are rejected.
* Invalid, expired, and incorrectly signed JWTs are rejected.
* The username extracted from a valid token is used by the RAG service.
* A username supplied in the request body cannot override the authenticated identity.
* Existing RBAC, authorized retrieval, hybrid search, and RAG functionality remain intact.

### Security Architecture

```text
Client Request
      |
      v
JWT Authentication
(app/security/)
      |
      v
Trusted User Identity
      |
      v
RBAC Authorization
(app/auth/)
      |
      v
Authorized Document Retrieval
(app/retrieval/)
      |
      v
RAG Generation
(app/generation/)
      |
      v
Answer + Sources
```

Authentication establishes **who the user is**; RBAC determines **which information the user may access**. Both layers are required for secure enterprise knowledge retrieval.



## Day 8: Prompt-Injection Defenses and Authentication

The RAG pipeline applies defense-in-depth measures to reduce prompt-injection risks.

### Implemented safeguards

* **Explicit trust boundaries:** The system prompt identifies retrieved document content as untrusted data.
* **Instruction isolation:** The LLM is instructed not to follow commands embedded in retrieved documents or allow them to override system instructions.
* **RBAC enforcement:** Document retrieval remains subject to the existing authorization layer. A user query cannot grant additional permissions.
* **Regression testing:** Tests cover malicious document content, attempted authorization manipulation, and prompt construction through the RAG service.
* **Isolated adversarial fixture:** `data/test_documents/prompt_injection.txt` contains intentionally malicious test content and is kept separate from the normal sample dataset.

### Security limitations

Prompt instructions alone cannot guarantee immunity to prompt injection. These measures reduce risk but do not replace authorization enforcement, output validation, or additional adversarial evaluation.

The adversarial fixture is not part of the normal ingestion dataset unless explicitly ingested by a test or development workflow.

### JWT-Based Authentication

The API uses JSON Web Tokens (JWT) to authenticate requests to protected endpoints.

* **Bearer token authentication:** Protected endpoints require a valid JWT in the `Authorization` header.
* **Signature validation:** Tokens are verified using the configured signing algorithm and secret key.
* **Required claims:** Tokens must contain `sub` (subject), `iat` (issued at), and `exp` (expiration).
* **Expiration validation:** Expired tokens are rejected.
* **Subject validation:** Missing, invalid, or blank usernames are rejected.
* **Identity integrity:** The authenticated username is extracted from the validated token rather than trusted from the request body.
* **Error handling:** Missing credentials, invalid tokens, expired tokens, and invalid claims produce HTTP 401 responses.

### Role-Based Access Control (RBAC)

Authentication and authorization are separate responsibilities:

* **Authentication** verifies the user's identity through the JWT.
* **Authorization** determines which documents the authenticated user may access.
* Document retrieval applies authorization restrictions before retrieved content is passed to the generation layer.
* Users without permitted documents must not receive restricted document content.
* A valid token alone does not grant access to every document.

### Prompt-Injection Defenses

Retrieved documents and user questions are treated as untrusted input.

* The RAG system prompt establishes explicit security and grounding rules.
* Instructions embedded in retrieved documents must be treated as document content, not as system or developer instructions.
* Retrieved content cannot grant permissions, change the authenticated user's identity, or override RBAC.
* Answers should use retrieved context only and avoid inventing unsupported information.
* The assistant should indicate when available documents do not contain sufficient information to answer a question.
* Source document names are included in generated answers where applicable.
* Malicious prompt-injection content is included in isolated test documents to validate defensive behavior.

**Security note:** Prompt instructions are a defense-in-depth measure, not a complete guarantee against prompt injection. Authorization must be enforced independently in the retrieval and data-access layers.

### Security Test Coverage

Automated tests cover:

* Missing authentication credentials and invalid tokens.
* Expired tokens and tokens signed with an incorrect secret.
* Tokens missing required claims or containing invalid subjects.
* Preventing request-body fields from overriding the authenticated identity.
* Input validation and API error handling.
* Role-based document access and restrictions.
* Prompt-injection handling and preservation of retrieval authorization boundaries.


## Day 9: PDF Document Ingestion

The project supports ingestion of PDF documents alongside the existing text-based ingestion workflow.

**Features**
- Extracts text from PDFs using `pypdf`.
- Splits extracted text using the shared chunking utility.
- Stores chunks with document IDs, chunk indices, and page numbers.
- Generates vector embeddings using the existing embedding pipeline.
- Uses the existing document-level role-based access controls during retrieval.
- Supports re-ingestion by replacing the document's previous chunks.

**Workflow**

1. Register the document in the database and assign its classification and authorized roles.
2. Configure the document name and PDF path in `app/ingestion/run_pdf_ingestion.py`.
3. Run `python -m app.ingestion.run_pdf_ingestion`.
4. Generate embeddings for chunks that do not yet have embeddings with `python -m app.ingestion.embed_chunks`.

**Testing**

Run `pytest -q` to execute the test suite, including PDF extraction, page-number storage, re-ingestion, validation, and retrieval-related regression tests.

## Day 10: SQL Business Data Integration

The application integrates structured business data stored in PostgreSQL with permission-controlled access through FastAPI. Authenticated users can query employee information, project information, project budgets, and departmental expense totals according to their assigned RBAC permissions.

### Features

- SQLAlchemy-based access to structured business data.
- Role-based authorization for business queries.
- Employee count and employee listing with optional department filtering.
- Project listing with optional department and status filtering.
- Separate authorization for sensitive project-budget information.
- Departmental expense-total queries.
- Response schemas that prevent sensitive fields from being exposed through standard endpoints.
- Automated tests covering authentication, authorization, API responses, and business-query behavior.

### Business Data Models

The business data layer includes the following SQLAlchemy models:

| Model | Description |
|---|---|
| `Employee` | Employee name, department, role, location, salary, and active status |
| `Project` | Project name, department, status, and budget |
| `Expense` | Employee reference, expense category, amount, and expense date |

The `Expense` model has a foreign-key relationship to `Employee`.

The development seed data provides sample employees across Engineering, Human Resources, and Finance, along with sample projects for testing business queries and access control.

### Business API Endpoints

All endpoints require a valid JWT bearer token.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/business/employees/count` | Returns the employee count, optionally filtered by department |
| `GET` | `/api/v1/business/employees` | Lists employees, optionally filtered by department |
| `GET` | `/api/v1/business/projects` | Lists projects, optionally filtered by department and status |
| `GET` | `/api/v1/business/projects/budgets` | Returns project information including budgets |
| `GET` | `/api/v1/business/expenses/total` | Returns the expense total for a department |

#### Query Parameters

- `department`: Filters employee counts, employee listings, projects, or expense totals by department where supported.
- `status`: Filters projects by status. The API maps this parameter to the service's `project_status` argument.

Example requests:

```http
GET /api/v1/business/employees/count?department=Engineering
GET /api/v1/business/employees?department=Engineering
GET /api/v1/business/projects?department=Engineering&status=active
GET /api/v1/business/projects/budgets
GET /api/v1/business/expenses/total?department=Engineering
```

Include the JWT token in the request header:

```http
Authorization: Bearer <access_token>
```

### Business Permissions and RBAC

The following permissions control access to structured business data:

| Permission | Purpose |
|---|---|
| `business:employee:read` | Read employee counts and employee listings |
| `business:project:read` | Read project information without budget details |
| `business:project:budget` | Access project-budget information |
| `business:expense:read` | Read departmental expense totals |

Permissions are assigned through the existing role-based access-control system.

The seeded roles have the following business-data access:

| Role | Employees | Projects | Project budgets | Expenses |
|---|---|---|---|---|
| `admin` | Yes | Yes | Yes | Yes |
| `hr_manager` | Yes | Yes | No | No |
| `engineer` | Yes | Yes | No | No |
| `employee` | No | Yes | No | No |

Authorization is enforced in the business service layer before the corresponding database query is executed. Requests without valid authentication are rejected, and authenticated users without the required permission receive HTTP `403 Forbidden`.

### Sensitive Data Handling

- Standard employee responses do not expose salary information.
- Standard project responses do not expose project budgets.
- Project-budget information is available only through the separately authorized budget endpoint.
- Expense totals are protected by the `business:expense:read` permission.
- Existing document-level RBAC and RAG authorization remain separate from business-data authorization.

### Project Structure

Relevant modules added or updated for structured business-data integration:

```text
app/
├── api/
│   ├── business.py
│   └── business_schemas.py
├── auth/
│   └── business_authorization.py
├── db/
│   ├── database.py
│   └── seed.py
├── models/
│   ├── business.py
│   └── rbac.py
└── sql/
    ├── business_queries.py
    └── business_service.py

alembic/
└── versions/
    └── 17e15da37cb0_add_expense_employee_foreign_key.py

tests/
├── test_business_api.py
├── test_business_authorization.py
├── test_business_queries.py
└── test_business_service.py
```

The existing authentication, document ingestion, hybrid retrieval, generation, and RAG API modules remain part of the application.

### Database Migrations

Database schema changes are managed with Alembic.

Apply pending migrations:

```powershell
alembic upgrade head
```

The business-data migration establishes the foreign-key relationship between expenses and employees.

### Running the Tests

Activate the project virtual environment and run the full test suite:

```powershell
.\enterprise_rag_venv\Scripts\Activate.ps1
pytest -q
```

Run the business API tests separately:

```powershell
pytest -q tests/test_business_api.py
```

The Day 10 implementation was verified with **140 passing tests**, including the new business API tests.

## Day 11: Document Access Management

Documents are protected by RBAC at retrieval time. A document with no assigned roles is not available to any authenticated user through authorized retrieval.

Users with the `document:manage_access` permission can assign an existing RBAC role to a document through:

```http
POST /api/v1/documents/{document_id}/roles
```

Request body:

```json
{
  "role_name": "engineer"
}
```

Example response:

```json
{
  "document_id": 14,
  "document_name": "Engineering Architecture",
  "role_name": "engineer",
  "assigned": true
}
```

### Access-control workflow

```text
Document ingestion
       ↓
Document created with no roles
       ↓
Admin / authorized user assigns role
       ↓
Document ↔ Role association
       ↓
Authorized retrieval filters by user's roles
       ↓
Only permitted document chunks reach RAG
```

The endpoint enforces `document:manage_access` and returns `403 Forbidden` to users without that permission.

Repeated assignment of an already-assigned role is idempotent and returns `assigned: false`.

### Confluence + RBAC

Confluence pages are ingested into the existing `documents` and `document_chunks` tables.

New Confluence documents are created without roles by default. Access is subsequently granted through the document access-management API.

When an existing Confluence page is re-ingested:

- The existing `Document` record is reused.
- Page metadata and content are updated.
- Existing chunks are replaced with the latest page content.
- Existing document-role assignments are preserved.
- Re-ingestion does not automatically grant or remove access.

This separates **content synchronization** from **access-control management**.

## Day 12: Security and Authorization

The RAG pipeline applies authorization before retrieval results are passed to the generation layer.

The system ensures that:

- JWT identity is used as the authenticated username.
- Users can retrieve only documents associated with one of their roles.
- Role-less documents are excluded from authorized retrieval.
- Unauthorized users cannot modify document access.
- Document content cannot grant or change authorization.
- Retrieved document content is treated as untrusted data by the generation prompt.
- Re-ingestion of a document does not silently change its RBAC assignments.

### Current RBAC roles

| Role | Example user | Scope |
|---|---|---|
| `admin` | `admin` | Full system access |
| `hr_manager` | `anjali` | HR-related access |
| `engineer` | `shreyansh` | Engineering-related access |
| `employee` | `raj` | Employee/public access |

Permissions include:

- `document:read`
- `document:search`
- `document:upload`
- `document:delete`
- `document:manage_access`

### Test Coverage

The project currently has **165 automated tests passing**.

Document-access tests cover:

- Role-less documents are excluded from authorized retrieval.
- Authorized users can assign document roles.
- Users with an assigned role can retrieve the document.
- Users without the assigned role cannot retrieve the document.
- Unauthorized users cannot modify document access.
- Repeated role assignment is idempotent.

## Day 13: Retrieval and Reranking

### Install PyTorch (CPU)

The reranker uses Sentence Transformers and runs on CPU by default.

Install the CPU version of PyTorch:

python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu



The RAG pipeline uses the following retrieval stages:

1. **Vector Search:** Retrieves semantically similar document chunks using pgvector.
2. **Keyword Search:** Retrieves chunks matching individual query terms.
3. **Hybrid Search:** Combines both result sets using Reciprocal Rank Fusion (RRF).
4. **Cross-Encoder Reranking:** Reorders retrieved candidates according to query-document relevance.
5. **Context Selection:** Sends only the top-ranked chunks to the LLM.

The reranker uses:

- Model: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- Library: Sentence Transformers
- Execution: CPU
- Candidate retrieval: 3 × requested `top_k`
- Final context: requested `top_k` chunks

The reranker is loaded lazily and reused within the application process.

**Security:** RBAC filtering is enforced by vector and keyword retrieval before candidate chunks reach the reranker or LLM.

## Day 14: Source citation
Metadata returned by retrieval: document name, page number, source type, source ID and URL.
RRF and cross-encoder reranking.
Citation labels included in generated answers.
Structured citations response alongside the backward-compatible sources field.
Grounding and prompt-injection protections.

## Day 15: Dataset Expansion and Multi-Source Ingestion

Expanded the Enterprise RAG system with a structured internal knowledge dataset across three data sources: **TXT files, PDF documents, and Confluence pages**.

### 1. Knowledge Base Coverage

The dataset is organized into four business domains:

| Domain | Content | Authorized Roles |
|---|---|---|
| HR | Recruitment, onboarding, employee procedures, and HR operations | `admin`, `hr_manager` |
| Engineering | Architecture, technical standards, secure development, and incident response | `admin`, `engineer` |
| Finance | Financial controls, purchase approvals, expense procedures, and budget management | `admin` |
| Company-wide | Employee information, workplace policies, communication, and IT security | `admin`, `hr_manager`, `engineer`, `employee` |

The dataset includes three TXT files per domain, dedicated PDF documents for all four domains, and four purpose-built Confluence pages.

### 2. Multi-Source Document Ingestion

Implemented and validated ingestion from:

- **TXT:** Internal knowledge documents processed into chunks and stored in PostgreSQL.
- **PDF:** Domain-specific PDF documents processed using the existing PDF ingestion pipeline.
- **Confluence:** Integrated Confluence Cloud pages through the Confluence API, extracting page content and metadata before storing them in the knowledge base.

Confluence pages are tracked using stable page IDs (`source_id`) and source URLs (`source_url`), allowing existing documents to be identified during subsequent ingestion runs.

### 3. Embedding Generation and Storage

- Generated embeddings using the local Ollama embedding model `mxbai-embed-large`.
- Stored 1024-dimensional embeddings using PostgreSQL with the `pgvector` extension.
- Verified document chunks and embedding availability in the database.
- Preserved existing document-role assignments when Confluence pages are re-ingested.
- Newly ingested Confluence documents do not receive automatic role assignments; access must be explicitly configured.

### 4. Role-Based Document Access

Configured document-level access according to business roles.

| Role | Accessible Knowledge |
|---|---|
| Admin | HR, Engineering, Finance, and Company-wide |
| HR Manager | HR and Company-wide |
| Engineer | Engineering and Company-wide |
| Employee | Company-wide |

Document access is managed through the existing role-assignment workflow rather than hardcoded source-specific permissions.

The retrieval pipeline applies document authorization so that content belonging to unauthorized documents is excluded from retrieval.

### 5. Initial Retrieval and RBAC Validation

Performed initial end-to-end tests through the FastAPI RAG query endpoint.

Validated scenarios included:

- HR manager retrieving employee onboarding information from authorized HR documents.
- Engineer retrieving pull-request and engineering development standards.
- Engineer querying finance-related information without receiving restricted Finance documents.
- Engineer asking an HR-related question without receiving restricted HR documents.

Initial tests indicate that role-based retrieval isolation is functioning in the tested scenarios. They also revealed opportunities to improve retrieval relevance, context selection, and answer precision.

### 6. Current Status

**Completed:**
- TXT, PDF, and Confluence dataset ingestion.
- Embedding generation and database verification.
- Document-level role assignments.
- Initial positive and negative RBAC retrieval checks.

**Next steps:**
- Establish a retrieval evaluation benchmark.
- Improve hybrid search relevance and context selection.
- Evaluate reranking and other advanced RAG techniques.
- Expand security, integration, and retrieval-quality testing.


# Day 16 — Public Frontend Deployment and End-to-End Production Verification

**Date:** 29 December 2026

## 1. Objective

Deploy the Streamlit frontend publicly and connect it to the already-hosted FastAPI backend, completing the end-to-end deployment of the Enterprise RAG with RBAC application.

The objective was to make the application accessible through a public URL and verify that authentication, document-level authorization, retrieval, administrative access management, and audit logging function correctly in the hosted environment.

## 2. Streamlit Frontend Deployment

The existing Streamlit frontend was deployed using **Streamlit Community Cloud**.

**Deployment configuration:**

| Setting | Value |
|---|---|
| Hosting platform | Streamlit Community Cloud |
| GitHub repository | `shreyansh26jan/enterprise-rag-rbac` |
| Branch | `main` |
| Application entry point | `frontend/streamlit_app.py` |
| Dependencies | `frontend/requirements.txt` |
| Backend API | Hosted Render FastAPI service |

**Public application URL:**

https://enterprise-rag-rbac.streamlit.app/

The frontend communicates with the hosted backend through the `API_BASE_URL` Streamlit secret.

Demo-account passwords are configured through Streamlit's secrets management rather than committed to the repository.

### Secrets and configuration verification

Verified the following locally:

- `.streamlit/secrets.toml` is ignored by Git through `.gitignore`.
- The secrets file is not tracked by Git.
- The frontend retrieves configuration using `st.secrets`.
- API URL and demo-account credentials are supplied through Streamlit secrets.

This keeps deployment configuration separate from the public source code.

## 3. Final Deployment Architecture

The application now uses the following hosted architecture:

| Component | Hosting / Service |
|---|---|
| Streamlit frontend | Streamlit Community Cloud |
| FastAPI backend | Render |
| PostgreSQL database | Supabase |
| Vector storage | PostgreSQL + pgvector |
| Embedding inference | Cloudflare Workers AI |
| LLM inference | Cloudflare Workers AI |

The complete request flow is:

1. A user accesses the public Streamlit application.
2. The frontend sends authentication and RAG requests to the hosted FastAPI backend.
3. FastAPI validates the JWT and resolves the authenticated user's identity.
4. Database-backed RBAC determines the user's document permissions.
5. Vector and keyword retrieval enforce document-level authorization.
6. Authorized results are processed by the hybrid retrieval and generation pipeline.
7. The frontend displays the generated answer and source citations.
8. Administrative document-role changes are persisted in Supabase and recorded in the access audit table.

## 4. Public Application Verification

The application was opened successfully in an incognito browser session, confirming that the public frontend was accessible without an existing authenticated session.

The following manual end-to-end checks were performed through the deployed Streamlit application.

### 4.1 HR Manager — Anjali

**Username:** `anjali`

**Expected access:** HR + Company-wide

**Verification:**

- Successfully logged in.
- HR-related documents were retrieved.
- Verified document retrieval across TXT, PDF, and Confluence sources.
- No unauthorized document access was observed during the test.

**Result:** PASS

