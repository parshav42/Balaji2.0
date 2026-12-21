# English V1 product audit

Current results combine rechecked evidence and specific retained observations. The [row-level matrix](LOCAL_ENGLISH_MATRIX.md) preserves 303 English IDs. The [historical 305-row ledger](REGRESSION_TEST_MATRIX.md) and the [earlier English baseline](V1_ENGLISH_ACCEPTANCE_MATRIX.md) are unchanged. The two deferred language rows are excluded only from the English denominator.

| Area | Evidence and limits |
|---|---|
| Voice, orb and real applications | [Live trials](FINAL_VOICE_ACCEPTANCE_REPORT.md) passed all five distinct commands with retries across builds. Only manual activation was used. |
| Desktop | [AT-SPI and supervision](DESKTOP_AUTOMATION_ACCEPTANCE.md) include verified frames, operator focus confirmation and crash recovery. Native Wayland windows and global shortcuts remain limited. |
| Browser | [Installed wheel](local-acceptance/visible-browser.log) opened a loopback site in a dedicated visible Brave profile and reread the title with no external route. Chromium headless tests rejected stale IDs and denied clicks. Personal profiles remain isolated. |
| Documents | New tests created TXT, XLSX, PPTX and PDFs and reopened slide and merged PDF structures. PDF overwrite and denial were checked. Existing tests exercise DOCX, search, extractive fallback, summaries and save approvals. Visual Office fidelity and arbitrary complex documents remain unverified. |
| Memory and inference | [No-route trial](local-acceptance/dialog.log) handled triangle follow-up and apricot fact retrieval. A later task reply mentioned unrelated RAM. An exact named-task route and denial test now cover that wording. General planning remains unreliable. [Provider interruption](local-acceptance/provider.log) also elicited the incorrect answer “Bengalabad”. Recovery of transport does not imply factual correctness. |
| Safety and scheduling | Dispatcher and scheduler regressions passed. No real external sending, payment, authentication, remote account setup or login startup was performed. See [security review](FINAL_SECURITY_REPORT.md). |
| Resources and installation | [Laptop measurements](FINAL_PERFORMANCE_REPORT.md) and [installation](FINAL_INSTALLATION_REPORT.md) include aggregate PSS, crash recovery, separate real model tests and installed CLI outside the development environment. |

The full suite recorded 216 passes and one opt-in skip. The skipped live model test passed separately. This counts test cases, not requirements. Earlier failures included an overly strict gate, native tool contention and a missing browser revision. Chromium revision 1243 was explicitly selected for headless tests and installed Brave for the visible dedicated browser. The concurrent installation stress run remains recorded alongside the separate successful rerun. No production or public beta authorization follows from these tests.
