# Balaji English V1 acceptance, 21 December 2026

**Local evaluation build installed. Public beta and production release remain blocked.**

| Scope | Pass | Partial | Blocked | Unverified | Fail | Verified |
|---|---:|---:|---:|---:|---:|---:|
| Original historical snapshot, 305 rows | 222 | 59 | 17 | 5 | 2 | 72.79% |
| Preserved English baseline, 303 rows | 222 | 60 | 17 | 4 | 0 | 73.27% |
| Current cumulative English evidence, 303 rows | 226 | 56 | 17 | 4 | 0 | 74.59% |

The [matrix](LOCAL_ENGLISH_MATRIX.md) credits only complete passes. Retained evidence is marked by ID. The result is not a fresh physical retest of all requirements. P06-06 gained human manual activation evidence. P09-31 gained aggregate and runner memory measurements. P02-12 and P09-51 gained real midstream provider interruption and recovery evidence from the same trial. The historical figures are unchanged. The [previous report](local-acceptance/FINAL_ACCEPTANCE_REPORT.md) remains available.

[Run the installed build](FINAL_INSTALLATION_REPORT.md) after unmuting the microphone. All five requested commands reached verified outcomes with human participation, across several iterations. Recognition remained inconsistent. The assistant requested repeats, unrecognized targets failed safely, and the operator denied incorrect proposals. A repeated run of all five on the exact final installed wheel is still required before release. See [voice acceptance](FINAL_VOICE_ACCEPTANCE_REPORT.md) and [diagnostic findings](VOICE_TO_ACTION_DEBUG_REPORT.md).

[Product audit](FINAL_PRODUCT_AUDIT.md) covers tests and limitations. [Resource results](FINAL_PERFORMANCE_REPORT.md) include a sampled 769,507,328 B combined PSS peak. [Security review](FINAL_SECURITY_REPORT.md), [desktop tests](DESKTOP_AUTOMATION_ACCEPTANCE.md), [Vani comparison](VANI_BALAJI_GAP_ANALYSIS.md) and [browser review](BROWSER_BRIDGE_SECURITY_REPORT.md) describe design decisions. The [remaining defects](REMAINING_DEFECTS.md) include test conditions and next actions. No commit, push, upload or publication was made.
