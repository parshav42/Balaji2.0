# Continuous conversation tests

## Automated coverage

The focused local test command is:

```bash
python -m pytest -q \
  tests/integration/test_mcp_permissions.py::test_read_permission_modes_and_automatic_context_denial \
  tests/integration/test_mcp_permissions.py::test_approval_grants_are_scoped_and_sensitive_actions_stay_once \
  tests/integration/test_voice_session.py \
  tests/integration/test_phase13.py::test_installed_application_launch_is_low_risk_and_needs_no_repeat_prompt \
  tests/unit/test_wake_model.py \
  tests/unit/test_platform_adapters.py
```

The focused command passed 25 tests. Covered cases include consecutive captured utterances routed through one conversation session, voice dismissal, inactivity timeout, “Stop listening” versus dismissal, cancellation, independently configured phrase scores, safe persistent grants, sensitive-action denial, revocation, low-risk installed-app launch, and Linux/Windows adapter behavior simulated in Linux tests. The full Linux suite passed 238 tests with 2 skipped; see [resource benchmarks](./RESOURCE_BENCHMARKS.md).

## Operator acceptance still required

Use a real microphone and speaker with explicit consent. Verify:

1. Enable follow-up listening and confirm the default timeout is 30 seconds.
2. Speak two or more commands, including a contextual reference; confirm the same session's history is used.
3. Confirm the orb stays visible while waiting and hides at timeout or voice dismissal.
4. Say each supported dismissal phrase and verify it returns to wake standby.
5. Say “Stop listening”; confirm capture stops until manual resume. Separately test tray mute, emergency cancellation and service exit.
6. Interrupt speech using the configured shortcut; test headset-only barge-in separately.
7. Leave the computer idle for eight hours and measure standby CPU/RSS and microphone state.
8. Repeat on supported Linux desktop environments and actual Windows 10/11 hardware.

The automated tests use fake audio/model scores and do not verify physical microphone capture, echo prevention, contextual model quality, orb presentation/focus behavior, inactivity timing on a physical device, or eight-hour stability. Windows tests on Linux are adapter tests only.
