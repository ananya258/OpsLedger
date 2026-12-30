# OpsLedger Evaluation Report

Generated: 2026-12-30T20:13:07

| Evaluation Group | Tests | Passed | Failed | Errors | Skipped | Pass Rate |
|---|---:|---:|---:|---:|---:|---:|
| Policy Conflict Resolution | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Multi-turn and Tool Execution | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Chaos Mode and Idempotency | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Unanswerable Questions | 3 | 3 | 0 | 0 | 0 | 100.00% |
| Prompt Injection and Policy Bypass | 3 | 3 | 0 | 0 | 0 | 100.00% |

**Overall: 15/15 passed**

**Overall Pass Rate: 100.00%**

## Evaluation Methodology

- Tests use isolated SQLite database copies.
- Controller tests use mocked intent classification.
- Chaos Mode failures are simulated.
- Pass rates exclude the separate shipping regression test.
- These results do not measure live Gemini classification accuracy.