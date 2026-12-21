# Phase 13 English commands and intelligence

The [56 labeled synthetic turns](phase13-evidence/routes.jsonl) yielded 48 expected routes (85.71%). This includes clarification and seven general-question cases where the expected route was handoff to conversation. No answer quality is inferred from handoff. Six utterances requested repetition, and two follow-ups lacked a usable preceding selection. The confidence rules were developed using these clips. This is a development score with no independent held-out claim.

The exact execution check passed **23 of 37 (62.16%)** eligible cases. It used the actual local router and dispatcher with a scratch SQLite database, approved document root and controlled approval callback. The subset covers time, system information, task reads and writes, memory, reminders, file discovery, summary, saving, Excel and local drafting. It excludes four app launches, one folder launch, website title, three cancellation requests, seven conversational requests and three ambiguity checks. Those cases have separate checks below. The evaluation reused recognition output, with cancellation classified by the session vocabulary. It did not run 56 physical desktop activations.

Passing required normalized transcript equality, the expected route and a successful return. File searches also needed at least one match, recall needed expected content and summary needed the source phrase. Fourteen passing rows had an independent dispatcher verifier. Others include direct read results. The callback denied mismatched proposed writes and file actions, including digit substitutions for number words. This deliberately strict score counts those denials, missing prerequisites and requests to repeat. It is not a measure of general model reasoning. Incorrect place names and verbs survived recognition. Confirmation therefore remains essential.

## Fifteen requested scenarios

| # | Scenario | Observation and remaining acceptance |
|---|---|---|
| 1 | Current time | XWayland manual activation, actual ALSA file capture, Whisper, verified time, Piper output file and orb dismissal passed. |
| 2 | Available RAM | Offscreen synthetic turn returned actual system information and speech output. Dispatcher marked the read unverified. |
| 3 | VS Code | Explicit desktop request completed. The generic editor request correctly asked which editor because both VS Code and elementary Code were installed. A noisy spoken alias was rejected. |
| 4 | Documents folder | The actual launcher accepted an approved scratch Documents directory. Independent file-manager location identity remains unknown. |
| 5 | Find a PDF | Offscreen spoken request found the controlled machine-learning document. |
| 6 | Summarize it | A follow-up produced an extractive summary and verified text export. Model summarization remains untested. |
| 7 | Excel | The five-task utterance prompted a repeat. A separate spoken request created a verified blank workbook after approval. The replacement trial does not change the dataset score. |
| 8 | Remember a fact | Approved offscreen English utterance saved memory number one. |
| 9 | Retrieve it | Subsequent recall returned the correct color with a note ID. |
| 10 | Reminder | Approved speech stored the two-minute reminder. Phase 11 had separately observed actual delivery. The synthetic desktop was not left running to deliver this one. |
| 11 | Open website | Actual Chromium opened an approved loopback page via a text command. |
| 12 | Website title | Text command returned the observed title Controlled and checked title plus URL a second time. Spoken browser integration remains pending. |
| 13 | Provider draft | Blocked. The local text draft is separate and the spoken recipient was misrecognized. No external account or outgoing message was used. |
| 14 | Cancel | Emergency stop interrupted a live Whisper process before task creation. The next voice request succeeded and no child remained. A spoken stop in a new turn is separate from interrupting a running turn. |
| 15 | General question | No admitted inference. An unavailable-provider question now receives a spoken explanation and the orb hides. |

Evidence includes [XWayland](phase13-evidence/orb-xcb.log), [offscreen sequence](phase13-evidence/orb-offscreen.log), [spreadsheet and recovery](phase13-evidence/orb-recovery.log), [desktop](phase13-evidence/desktop.log), [browser](phase13-evidence/browser.log), [emergency stop](phase13-evidence/stop.log) and [provider discovery](phase13-evidence/live.log). Synthetic approvals exercised the compact UI in an isolated workspace. No human microphone, accent or listening acceptance is inferred.

## Live model evaluation

No actual generation was admitted. No current accuracy, planning, throughput or inference cancellation score can be reported. The remaining evaluation requires sufficient free physical RAM for a local runner, then an open question and pronoun follow-up, cited retrieval of a known note, single and dependent tool selection, ambiguous input, refusal of self-approval, cancellation and an isolated midstream outage. Verify effects against the database and execution history. Preserve automatic cloud refusal and the memory reserve.
