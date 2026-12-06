# CivicAI | Technical portfolio brief

**Problem:** Public benefits information is fragmented, and language barriers increase navigation friction. Unconstrained model output can misrepresent rules or imply entitlement.

**Solution:** A small source-grounded multilingual navigation service with a separate decision policy, review routing and provenance. The prototype never adjudicates eligibility. Human review tickets are a demonstration of workflow, not a staffed service.

**Technical evidence:** FastAPI, Pydantic, SQLite, multilingual retrieval, schema validation, test-driven remediation, baseline comparison, reproducible case-level evaluation and container packaging. The optional model adapter uses approved-source IDs rather than unconstrained text.

**Evidence interpretation:** 66 synthetic development cases and 20 additional exploratory challenges, all matching expected routing after remediation. First runs were 61/66 and 13/20; preserve them to make the tuning process visible. Twelve automated API tests passed. Do not describe these as held-out performance or clinical/legal validation.

**Next milestones:** independent caseworker labels; held-out cross-language test suite; embedding/LLM retrieval comparison; real source-update pipeline; privacy/security and accessibility assessment; deployment in a consented sandbox; assisted pilot with measured workload and resident comprehension.

**Application wording (only after reviewing the code and reproducing results yourself):** “CivicAI is a local-first prototype for multilingual public benefits navigation. It combines a FastAPI service, curated government sources, deterministic risk routing, and a metadata-only review workflow. The project includes synthetic multilingual evaluation cases and documented failures from iterative testing. My next step is independent validation with domain experts.” Do not claim sole authorship, production deployment, nonprofit adoption or actual resident outcomes.
