# Balaji V1 English acceptance

**NOT READY FOR RELEASE**

Phase 13 is local on branch balaji at b07549e. Existing work and the [Phase 12 snapshot](phase13-evidence/phase12/) are preserved. Nothing was pushed or published. No new model was downloaded. The wake candidate remains disabled and physical calibration postponed.

| Metric | Full historical scope | English V1 |
|---|---:|---:|
| Requirements | 305 | 303 |
| Passed | 222 | 222 |
| Failed | 2 | 0 |
| Partial | 59 | 60 |
| Missing | 0 | 0 |
| Blocked | 17 | 17 |
| Not verified | 5 | 4 |
| Verified | 72.79% | 73.27% |
| Open P1 / P2 | 7 / 16 | 7 / 15 |

P06-10 and P06-11 are deferred. The percentage change comes entirely from the denominator. P06-16 gained partial synthetic noise evidence. No new full pass is claimed. Physical and external checks retained their original bars. The English matrix references prior results by ID.

## Findings

- The [English speech evaluation](PHASE13_ENGLISH_SPEECH_REPORT.md) measured 5.59% word error, 4.57% character error, 45/56 exact normalized utterances and 606 ms median recognition on captured synthetic inputs. Indian English human acceptance is open.
- The [command and scenario report](PHASE13_INTELLIGENCE_EVALUATION.md) records 48/56 expected routes and 23/37 strict execution checks. Confirmation prevented unintended writes in the test harness. Incorrect names and arguments still occurred.
- The [resource report](PHASE13_RESOURCE_OPTIMIZATION_REPORT.md) records a 120,008,704 B initial XWayland footprint, 367,882,240 B sampled clock-turn tree and 638,480,384 B Chromium tree. Actual Qwen generation remained blocked by safe admission.
- [Integration checks](phase13-evidence/checks.log) passed. Pytest completed 203 passes and one opt-in skip in 44.86 s. Ruff lint and format passed across the configured tree, with 145 files checked for formatting. Mypy passed 58 modules. Authenticated Chromium, React production build, sdist, wheel, Twine, isolated wheel installation with previously provisioned dependencies, both pip checks and no-route installed wheel smoke passed.

## Outstanding acceptance

| Area | Issues and required evidence |
|---|---|
| Engineering | A11 open-ended continuity, A21 model cancellation, A23 loaded runner and extended soak, A27 live mid-generation recovery, A29 automatic grounded answers, A33 model planning and A35 live permission assurance |
| Desktop | A03 native nonactivating Wayland orb, A12 folder identity, A14 window switching, A16 physical shortcuts, A19 mixed DPI and placement, A20 tray and login, A34 workflow login recovery |
| Human speech and interaction | A04 deferred calibration, A30 human English speech, noise, interruption and A36 full spoken scenarios |
| External configuration | A10 authorized drafts, A25 productivity providers, A26 secure keyring and remote authentication, A28 interactive login, A31 fresh-user installation |
| Deferred language scope | A06 retained in the historical ledger only |

See [product scope](V1_ENGLISH_PRODUCT_SCOPE.md), [303-row acceptance matrix](V1_ENGLISH_ACCEPTANCE_MATRIX.md), [all original groups](DEFECT_RESOLUTION_STATUS.md), [remaining defects](REMAINING_DEFECTS.md) and [checkpoint](RESUME_CHECKPOINT.md). The retained XWayland result cannot establish native Wayland compatibility.
