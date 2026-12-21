# Balaji Phase 12 acceptance

**NOT READY FOR RELEASE**

The application remains local on branch balaji at b07549e with uncommitted Phase 11 and Phase 12 changes. No push, publication, speech download, wake enablement or desktop configuration change occurred.

| Metric | Original | Phase 11 | Phase 12 |
| --- | --- | --- | --- |
| Verified functionality | 61.64% | 72.79% | 72.79% |
| Passed | 188 | 222 | 222 |
| Failed | 16 | 2 | 2 |
| Partial | 61 | 55 | 59 |
| Not implemented | 1 | 0 | 0 |
| Blocked | 29 | 17 | 17 |
| Not verified | 10 | 9 | 5 |
| Executed | 271 | 282 | 286 |
| P0 / P1 / P2 / P3 | 0 / 14 / 21 / 2 | 0 / 7 / 16 / 0 | 0 / 7 / 16 / 0 |
| Default pytest | 161 passed, 1 skipped | 180 passed, 1 skipped | 193 passed, 1 skipped |
| Conversation | Code word failed | Explicit recall passed | 40 intervening turns and restart passed |
| Planning | Natural commands failed | Selected direct routes passed | 7/7 deterministic checks and approved PDF export |
| Memory | No comparable dataset | Expiry and provenance verified | 9/9 retrieval and 9/9 rendered answers |
| Browser acknowledgement | 26.40 ms | 14.58 ms | 29.82 ms, worker released by 48.21 ms |
| First token / throughput | 2.5813 s / 36.234 tok/s | 2.378 s / 48.43 tok/s | Insufficient RAM for a new run |

P09-47 passed across real concurrent local sessions. P06-09 dropped to partial on a new English substitution. P08-18, P08-19, P09-03 and P09-14 moved from unverified to partial. The last five unverified rows are P06-16 noise, P06-18 self-activation, P08-20 multiple displays, P09-11 live recursive model behavior and P09-49 long sessions. The Hindi and Marathi failures remain. No grouped defect was closed on partial evidence.

## Release gates

Seven engineering issues need further work. A11 open-ended dialogue, A33 model planning, A29 automatic episodic grounding, A21 provider-side interruption, A27 mid-generation Ollama recovery, A23 loaded runner measurements and extended soak, and A35 broader security assurance remain open. The installed model was discovered but lacked safe working memory. No live model scores are inferred from local command results.

Eight desktop gates remain. A03 native Wayland surface, A12 file manager identity, A14 application switching, A16 global shortcuts, A19 physical geometry and scaling, A20 tray and login startup, A34 workflow behavior across login and A36 complete voice-first acceptance require appropriate sessions or devices.

Eight additional gates involve operator decisions, hardware or configuration. A04 wake calibration is deferred, A06 multilingual recognition failed, A10 provider drafts and A25 productivity accounts are unavailable, A26 keyring and remote authentication need a sandbox, A28 interactive sign-in remains untested, A30 human audio and interruption require devices and A31 fresh-user acceptance remains pending. Publication is outside authorization.

## Evidence

- [Intelligence evaluation](PHASE12_INTELLIGENCE_REPORT.md) and [reliability evaluation](PHASE12_RELIABILITY_REPORT.md)
- [All remaining issues and next steps](REMAINING_DEFECTS.md) and [operator procedures](USER_MANUAL_VERIFICATION.md)
- [Current matrix](REGRESSION_TEST_MATRIX.md) and [machine-readable statuses](REGRESSION_AUDIT_RESULTS.json)
- [Phase 11 snapshot](phase12-evidence/phase11/) and [original audit](FINAL_AUDIT_REPORT.md)
- [Engineering checks](phase12-evidence/checks.log) and [checkpoint](RESUME_CHECKPOINT.md)
