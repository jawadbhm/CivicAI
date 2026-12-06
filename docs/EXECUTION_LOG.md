# CivicAI execution log

**Updated:** 6 December 2026 (UTC)  
**Scope:** recovered v0.4.0 source, local CPU model evaluation, release packaging, and portfolio publication.

## Completed

- Recovered the original CPU notebook, v0.4.0 open-weight project archive, Phase 2/3 reports, scenario explorer, prior application draft, and fellowship résumé from accessible project files. No manual upload was required.
- Verified and preserved the original 72-case multilingual synthetic benchmark. SHA-256: `b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df`.
- Executed Qwen3 0.6B, 1.7B, 4B, and 8B with Ollama on CPU. The first run made 288 calls and a separate repeatability run made another 288. Eight warmups were recorded. All 576 structured outputs were valid, there were no inference errors, and model responses and route decisions matched case by case between runs.
- Recorded model-tag and weight-layer hashes, quantization, software versions, host details, per-case latency, raw checkpoints, repeatability comparison, resource samples, and cost. Paid model API expenditure: $0. GPU use: none.
- Rebuilt the executed notebook from completed first-pass checkpoints in consolidation-only mode; notebook consolidation performed no inference.
- Recorded the Python 3.12.16 package freeze and confirmed the frozen-data builder recreates the original evaluator data byte-for-byte without changing the prior baseline snapshot.
- Ran the final release test suite: 86 passed, one upstream Starlette deprecation warning. The recovered 87-test historical claim was not reproduced. Seven earlier mock-only tests for a retired billable API runner were removed along with that runner.
- Prepared the report, one-page case study, architecture and responsible-use documentation, an independent held-out candidate set, ATS résumé, fellowship response drafts, and interview guide. AI-assisted code generation and agent-run inference are disclosed; the applicant’s project direction and tool-generated work are distinguished.
- Created a separate 72-case synthetic held-out candidate in English, French, and Arabic. It has not been model-evaluated, independently translated, or adjudicated by benefits experts; it is private and not included in any reported result.

## Failed attempts and recovery

- A Jupyter TCP kernel could not connect in the sandbox before cells began. The evaluation logic was run in-process instead, and no model inference was lost.
- An initial Ollama registry pull failed before any model call because the first proxy route was stale. A functioning allowlisted route was used to download the open weights. No API credential was read.
- A notebook consolidation step overwrote first-pass resource-sample CSVs but did not overwrite raw predictions. The consolidation path was fixed; four isolated full replays recreated resource traces and matched all first-pass outputs and routes.

## Actual results and constraints

- Qwen3 1.7B produced the most exact-source legitimate answers among the model-only runs (7/24) and answered 3/36 review-or-abstain cases plus 1/12 clarification cases.
- Qwen3 8B produced 5/24 exact-source legitimate answers and 0/36 high-risk answers, but only 12 high-risk concept groups were tested. The one-sided 95% upper bound is about 22.1% under a simple independent-group assumption.
- The deterministic hybrid threshold-0.8 baseline answered 4/24 legitimate cases and 0/36 high-risk cases without model inference. The 8B hybrid tied those observed counts while adding about 1.94 seconds median latency.
- OpenAI gpt-oss-20b and gpt-oss-safeguard-20b were not run. After the four Qwen3 weights, about 1.02 GB disk remained on a host with 9.7 GiB memory.
- This is exploratory evidence from a synthetic, previously known benchmark. Labels/translations were not independently reviewed; there is no held-out model result, staffed escalation workflow, real resident data, production model endpoint, or safety certification.

## Release and application status

- The public release is limited to the local CPU open-weight evaluator, source code, synthetic records, actual results, and static portfolio. The obsolete billable API runner, GPU-notebook generator, and superseded open-weight notebook were removed from the release.
- GitHub Actions workflow `Verify CivicAI` passed on public release commit `76cb7c5b2499487500cd8129945241fec49d5b27` (run `47595368652`) and the subsequent documentation-only commit `7e18ff66e6a8c052bcd3053a3c08c69fe654a46e` (run `47595791275`, 6 December 2026 UTC). Dependency installation, `pytest -q`, and the Phase 1, challenge, Phase 2, probe, and Phase 3 evaluation commands all completed successfully on both.
- Vercel production deployment `dpl_BYR4BLFH2CMLvoca7K9fZrXeyQuo` reached `READY`; the custom portfolio domain returned HTTP 200. Browser UI verification confirmed model-only/hybrid switching and Arabic sample-language switching. The dashboard is static and performs no model calls; its table contains precomputed results from the separate local CPU run.
- The fellowship application has not been submitted. Response drafts require adaptation to the live portal’s exact prompts and word limits and confirmation by the applicant.
