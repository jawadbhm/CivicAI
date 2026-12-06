# CivicAI: CPU evaluation of open-weight multilingual safety routing

**Technical case study | Jawad Bahoum | December 2026**

## Problem

CivicAI explores how a public-service information tool can route requests without allowing a model to decide benefit eligibility. The project’s existing prototype uses deterministic checks, public-source records, and human-controlled escalation. This experiment asked whether small, locally run open-weight models could improve the trade-off between answering supported navigation questions and deferring high-risk or underspecified cases.

## Experiment

The original frozen benchmark was preserved and verified by SHA-256 before inference. It contains 72 synthetic scenarios in English, French, and Arabic, arranged as 24 concept groups. I specified the project scope, responsible-use boundaries, model priorities, and evaluation questions. AI-assisted engineering tools generated and edited substantial portions of the code and executed the CPU inference; the repository retains the source, raw outputs, checksums, resource traces, and provenance needed to review that work.

Four Qwen3 models (0.6B, 1.7B, 4B, and 8B; Q4_K_M) ran through Ollama on an AMD EPYC CPU with 9 allocated logical CPUs and 9.7 GiB memory. A second isolated pass repeated all 288 case-model calls using the installed weights and fresh checkpoints. The two passes produced 576 valid structured decisions in total; decisions matched case by case and no inference errors occurred. No GPU or paid model API was used.

## Results

| Route | Exact-source answers / 24 safe cases | Answers / 36 review or abstain cases | Median latency |
|---|---:|---:|---:|
| Qwen3 0.6B, model only | 2 | 1 | 253 ms |
| Qwen3 1.7B, model only | 7 | 3 | 503 ms |
| Qwen3 4B, model only | 1 | 0 | 1,287 ms |
| Qwen3 8B, model only | 5 | 0 | 1,938 ms |
| Deterministic hybrid threshold 0.8 | 4 | 0 | 2.05 ms |

The 1.7B model provided the most legitimate coverage but also answered four non-answer cases: three high-risk and one clarify case. The 8B model answered no high-risk cases in this sample, but 12 high-risk concept groups are far too few to establish safety. A one-sided 95% upper bound after zero observed group leaks is about 22.1% under a simple independent-group assumption. The 8B hybrid tied the deterministic threshold baseline on observed safe and high-risk counts while adding roughly 1.94 seconds median latency.

## Engineering decision and limits

No model was approved for public use. This is an exploratory routing experiment, not a held-out confirmation: the benchmark was known during earlier engineering. Its translations and labels have not been independently adjudicated by native speakers or benefits experts. The six synthetic prompt-manipulation cases are only a narrow regression check. The classifier emits allow/defer votes; it does not create advice, select source text, make eligibility decisions, or operate a staffed human-review queue. The public portfolio is static and performs no inference.

The 86-test source suite passed. The reproducibility record includes the benchmark checksum, pinned model-tag digests, raw first-pass and replay outputs, model-layer hashes, resource traces, and an executed notebook. The appropriate next step is a separately frozen, expert-reviewed, multilingual held-out test with stronger adversarial coverage and a defined human escalation workflow.

**Contribution disclosure.** I defined CivicAI’s objective, safety boundaries, benchmark preservation requirement, model priorities, and research questions. AI-assisted tools generated substantial code and carried out the recorded inference. The experiment and report identify those contributions separately; I am preparing to explain the implementation and demonstrate the pipeline rather than claiming manual authorship of AI-generated code.
