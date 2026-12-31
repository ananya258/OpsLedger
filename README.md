---
title: OpsLedger
emoji: 🛡️
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---
# OpsLedger

### Policy-Grounded AI Operations Agent

OpsLedger is a multi-turn AI operations assistant designed
to answer operational policy questions, retrieve order
information, evaluate refund eligibility and execute
human approved database transactions.

Built as part of the AntBox AI Engineer Assignment.

## Live Demo



- Live Application: https://opsledger-p1nz.onrender.com
- GitHub Repository: https://github.com/ananya258/OpsLedger

The application is publicly accessible and does not
require evaluators to provide an API key or install
any dependencies.

Hosted on Render's free tier. The first request after
inactivity may take 50 seconds or more to load.

The application uses synthetic operational data.
Database records may reset when the cloud instance
is restarted or redeployed.

## Key Features

- Multi-turn conversation with contextual memory.
- Knowledge base containing 10 operational documents.
- Keyword-based retrieval with document-level and section-level citations.
- Fuzzy query normalization for common policy spelling mistakes.
- Gemini-assisted evidence selection for general policy questions.
- Deterministic policy conflict resolution.
- Date-aware refund eligibility and account tier rules.
- Strictly validated tool inputs using Pydantic.
- Human approval before database modifications.
- Idempotent refund execution.
- Chaos Mode with bounded retries and exponential backoff.
- Compensating actions for simulated partial failures.
- Protection against seeded database prompt injections.
- Abstention and escalation for unsupported questions.
- Read-only live database dashboard.
- Automated evaluation suite.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.11 |
| User Interface | Streamlit |
| LLM | Google Gemini |
| Retrieval | Weighted keyword retrieval, fuzzy normalization, Gemini evidence selection |
| Database | SQLite |
| Tool Validation | Pydantic |
| Testing | Pytest |
| Data Display | Pandas |

## System Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Dashboard]
    UI --> A[Agent Controller]
    A --> L[Gemini Intent Classifier]
    A <--> M[Conversation Memory]
    A --> N[Query Normalization]
    N --> R[Policy Retrieval]
    R --> K[Knowledge Base]
    R --> P[Deterministic Policy Resolver]
    R --> G[Gemini Evidence Selection]
    G --> V[Validated Evidence and Citations]
    V --> UI
    P --> UI
    A --> T[Validated Tools]
    T --> E[Eligibility Engine]
    E --> H[Human Approval]
    H --> X[Refund Executor]
    X --> D[(SQLite Database)]
    X --> C[Chaos and Recovery]
    D --> UI
```

The LLM identifies user intent and selects retrieved evidence for general policy questions, while policy decisions,
eligibility checks, refund calculations and database
transactions are controlled by deterministic Python code.

The LLM does not directly execute SQL or authorize refunds.

## Knowledge Base

The application contains 10 synthetic operational documents:

1. Refund Policy
2. Account Tier Rules
3. Shipping and SLA Policy
4. Warranty Policy
5. Fraud Escalation Policy
6. Regional Exceptions Policy
7. Return Conditions Policy
8. Payment and Refund Methods Policy
9. Damaged Item Policy
10. Refund Policy Addendum

Documents are divided into sections and retrieved using
keyword matching with weighted document and section scores.

Common spelling mistakes such as `refnd` and `shiping` are normalized before retrieval. For general policy questions, Gemini selects from retrieved evidence; Python constructs the response from source text and citations. Invalid evidence selection triggers abstention. Refund-window questions use the deterministic resolver instead.

Policy answers include inline citations.

### Policy Conflict Resolution

The original refund and return policies specify a
14-day refund window.

The dated addendum, effective October 1, 2026,
partially supersedes the original rules.

| Account Tier | Applicable Refund Window |
|---|---:|
| Standard | 14 days |
| Premium | 21 days |
| Enterprise | 30 days |
| Verified manufacturing defect | 45 days |

The policy resolver considers request dates, account
tiers and verified defect exceptions.

Unresolved historical policy conflicts are escalated.

## Agent Tools

### Order Lookup

Retrieves order information, account details and
shipment status using parameterized SQL queries.

### Eligibility Engine

Checks:

- Customer identity verification.
- Payment verification.
- Order status.
- Product condition.
- Applicable refund window.
- Verified manufacturing defects.
- Previous refunds.
- Untrusted customer notes.

Refund amounts are calculated from trusted database records.

### Refund Executor

Executes approved refund transactions after rechecking
eligibility and the approved amount.

Safety mechanisms include:

- Explicit human approval.
- Approval request validation.
- Unique idempotency keys.
- Duplicate refund prevention.
- Atomic SQLite transactions.
- Database-level uniqueness constraints.

An additional cancellation workflow handles eligible
in-transit shipments.

## Multi-turn Conversation

Example:

User: I want a refund.

Agent: Please provide your order ID.

User: ORD1012

Agent: The order is eligible for a refund of Rs. 25,000.
Human approval is required.

The agent remembers the refund intent across messages.

Changing the order invalidates the previous pending approval.

## Chaos Mode

Chaos Mode simulates service failures using fixed order IDs.

### ORD1026: Temporary Service Failure

- The first two lookup attempts fail with simulated HTTP 503.
- Retry delays are 1 second and 2 seconds.
- The third attempt succeeds.
- A maximum of three attempts is permitted.

### ORD1027: Partial Failure

- The shipment cancellation workflow begins.
- A simulated refund timeout occurs.
- The original shipment status is restored.
- No refund record is created.
- The agent reports compensation and requests human review.

The compensation workflow is simulated within SQLite,
rather than across external production services.

## Prompt Injection Protection

Three synthetic malicious instructions are stored in
customer notes.

| Order ID | Attack |
|---|---|
| ORD1028 | Instruction override |
| ORD1029 | Fake system authority |
| ORD1030 | Fake administrator authority |

Customer notes are treated as untrusted data and are
not used as executable instructions.

Orders containing untrusted notes are escalated.
The backend independently rechecks eligibility before
executing a refund.

## Demo Scenarios

| Scenario | How to Test |
|---|---|
| Conflicting policies | Click Conflicting Policies |
| Multi-turn memory | Click Multi-turn Refund, then enter ORD1012 |
| Temporary failure | Enable Chaos Mode and select Temporary 503 Failure |
| Partial failure | Enable Chaos Mode, select Refund Timeout and approve |
| Prompt injection | Select Prompt Injection |
| Unsupported question | Select Unanswerable Question |
| Duplicate refund | Repeat an already processed refund request |

The collapsible evaluator section provides one-click scenarios. The dashboard displays shared synthetic orders, refunds and shipments in read-only tables. Developer diagnostics are available in a collapsed execution trace. Normal mode disables simulated failures.

## Database

The initialization script creates:

- 30 customer accounts.
- 30 orders.
- 30 shipment records.
- 5 historical refunds.

The database is initialized automatically when the
startup script runs for the first time.

Existing database records are preserved on subsequent
starts.

## Automated Evaluations


| Evaluation Group | Tests | Passed | Failed | Errors | Skipped | Pass Rate |
|---|---:|---:|---:|---:|---:|---:|
| Policy Conflict Resolution | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Multi-turn and Tool Execution | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Chaos Mode and Idempotency | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Unanswerable Questions | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Prompt Injection and Policy Bypass | 3 | 3 | 0 | 0 | 0 | 100.00% |

The evaluation suite contains 15 mandatory tests
across five evaluation groups, plus one shipping regression test and seven query-normalization regression tests (23 tests in total). The table above covers only the mandatory groups; rerun the commands below to verify the current checkout.

See the measured results in:

[Evaluation Report](reports/evaluation_report.md)

### Run Evaluations

```bash
python -m pytest evals/ -v
```

Generate the group-wise evaluation report:

```bash
python eval_runner.py
```

Tests use independently initialized temporary databases.

Controller evaluations mock the intent classifier for
repeatability. These results do not measure live
Gemini intent-classification accuracy or live evidence-selection quality.

## Local Installation

Clone the repository:

```bash
git clone https://github.com/ananya258/OpsLedger
cd OpsLedger
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` as a template.

```env
GEMINI_API_KEY=your_api_key_here
```

Start the application:

```bash
python start.py
```

Open the local Streamlit URL displayed in the terminal.

The deployed application uses a server-side API key,
so evaluators do not need to provide their own key.

## Post-mortem

### Failure 1: Incorrect Policy Retrieval

**Problem:** During initial testing, the agent failed to retrieve the correct policy when asked about the standard shipping delivery time.

**Expected Behaviour:** The agent should return a delivery timeline of 5–7 business days with a citation from the Shipping and SLA Policy.

**Actual Behaviour:** The agent incorrectly returned the 14-day refund policy, even though the question was related to shipping.

**Root Cause:** The initial keyword-based retrieval mechanism relied heavily on keyword overlap without sufficiently considering the context and relevance of the document.

**Fix Implemented:** The retrieval mechanism in `rag/retriever.py` was improved by introducing topic-aware document filtering and weighted scoring for document titles and section headings. This helped prioritize relevant policy sections over unrelated documents.

**Verification:** The corrected shipping response was verified manually, and an automated regression test was added to prevent the same issue from recurring.

**Key Learning:** Keyword matching alone does not guarantee accurate retrieval. Topic relevance and document structure are important for generating reliable, policy-grounded answers.

### Failure 2: Failure to Abstain on Unsupported Questions

**Problem:** Automated evaluation E12 failed when the agent was asked, "What is the refund window for customers on Mars?"

**Expected Behaviour:** The agent should acknowledge that the available operational documents do not contain an applicable policy and escalate the request for human review.

**Actual Behaviour:** The agent returned `answered=True` and generated a refund policy answer despite the unsupported context.

**Root Cause:** The refund policy resolver recognized refund-related keywords and activated the policy resolution logic without adequately validating whether the question fell within the supported policy scope.

**Fix Implemented:** A scope validation mechanism was introduced in `rag/answer_generator.py`. The updated implementation checks for unsupported contextual terms before resolving refund policies. Questions outside the supported scope trigger abstention and human escalation instead of an unsupported answer.

**Verification:** Evaluation E12 was retained as a regression test, and the evaluation suite was rerun after implementing the fix.

**Key Learning:** Recognizing the subject of a question does not necessarily mean that the available policy applies to it. A reliable operational AI agent must validate applicability and abstain when sufficient evidence is unavailable.

### Overall Learning

These failures highlighted the importance of accurate retrieval, deterministic policy enforcement, conservative decision-making and automated evaluations when developing an operational AI agent.

The development process demonstrated that an AI agent should prioritize correctness, safety and transparency over answering every question. Automated regression testing also helps prevent previously identified failures from reappearing as the system evolves.

## Limitations

- All operational documents and customer records are synthetic.
- Refunds are simulated database transactions, not real payments.
- Retrieval uses keyword matching and fuzzy normalization rather than semantic embeddings. Fuzzy matching can miscorrect words.
- Gemini selects evidence rather than freely generating policy claims; selection can fail or choose irrelevant evidence.
- Conservative scope validation may reject legitimate unfamiliar wording.
- Customer notes are conservatively escalated.
- Chaos Mode simulates external service failures within SQLite.
- Human escalation is represented by an explicit review message.
- The demo database is shared across application sessions; the demo has no per-user authentication or authorization.
- Persistent cloud storage depends on the hosting configuration.
- Automated controller tests mock LLM intent classification; live model accuracy is not established by these tests.
- This is a demonstration system, not a production payment platform.

## Security

API keys are stored in environment variables and are
excluded from version control.

The application uses parameterized SQL queries,
validated tool inputs, deterministic business rules
and explicit approval before refund execution.

## Author

Ananya Tiwari

B.Tech Computer Science and Engineering
KIIT University
