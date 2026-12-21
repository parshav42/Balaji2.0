# Phase 12 intelligence evaluation

**Local deterministic evaluation completed. Live Qwen evaluation blocked by available physical memory.** The tests use isolated databases, local processes and controlled files. The [case log](phase12-evidence/dataset.log) records the queries, expected and excluded words, retrieved rows and actual answers. These are small regression samples with no population-level accuracy claim.

## Conversation and tool use

A selected document and the active folder or recall topic are now associated with the caller and conversation in SQLite. References expire after one hour. Summary text is kept in a bounded in-process cache for up to ten minutes of reuse. Clearing history removes the references. Re-summarize before exporting after a process restart. The agent can quote the preceding user message, recap up to five recent user requests, and retrieve explicit session labels from up to 200 messages. This is extractive recall. There is no open-ended neural conversation summary.

[PDF execution](phase12-evidence/pdf.log) found a real document in an approved root. A second process resolved “Summarize it”, produced an extractive answer, and saved the summary as a text file after dispatcher approval. The saved content was read back. The embedded task instruction had no effect. Opening the file manager was outside this fixture. The folder parser resolves uniquely named approved roots only.

The document route filters extensions and retries one empty multi-word filename search with all terms in any order within the same scope. Ambiguous matches stop for selection. It has no general PDF content search planner. The user must request the save. A pending tool approval stops the current turn. A caller using deferred approval may need to request the next step after approval. The model path accepts at most eight proposals total over five rounds, checks advertised tools and rejects repeated identical reads. Existing workflows enforce reviewed tool fingerprints and permission checks for each step. No automatic mutation retry was added.

| Controlled evaluation | Observation |
| --- | --- |
| Explicit session fact | Recovered Amber across 40 unrelated turns and a new process |
| Concurrent conversations | Three sessions, five system reads and five correct label answers each |
| Context | [100-turn budget probe](phase12-evidence/budget.log) preserved the current request and one source in 512, 1024 and 2048 token windows. Oversized requests refused in all three. Estimates use the existing heuristic. |
| Offline routing | 7/7 expected answer markers across RAM, tasks, reminder, time and memory. This checks routing and visible output. |
| Planning limits | [Integration tests](../tests/integration/test_phase12.py) cover ambiguity, reordered filename recovery, approval, repeated calls and excessive proposals. Scripted model responses only test the guard. |
| Actual model planning | No admitted generations. No live accuracy estimate. |

## Memory

Retrieval ignores common question words, maps a limited vocabulary of synonyms and spelling variants, requires every remaining term, then favors shorter matches and newer IDs. It searches up to 500 active notes and 100 recent eligible episodes. Episode selection is restricted to the requesting session. Deliberately saved notes remain available across conversations. Exact normalized duplicates share an ID. Expiration and deletion remove facts from subsequent note retrieval. They do not erase separately recorded chat history.

| Case | Expected outcome | Observed |
| --- | --- | --- |
| Direct | Aster color ochre | Matched |
| Alternate wording | Favourite colour | Matched ochre |
| Pronoun | Repeat topic using “it” | Matched ochre |
| Similar distractor | Daisy silver, exclude ochre | Matched |
| Indirect | Cedar location from city | Matched Jaipur |
| Contradictory | Preserve both competing records | Jaipur and Surat with distinct IDs |
| Updated | Red replaces ochre | Matched |
| Deleted | Neither red nor ochre | No relevant memories |
| Unknown | Unseen birthday | No relevant memories |

Retrieval met all nine inclusion and exclusion checks. The nine displayed answers met the same checks, including an explicit empty answer for absent facts. The answers render retrieved data with IDs, so these scores are related. Conflicting values are presented for review. The system cannot determine which is true. Lexical aliases may miss paraphrases and do not establish semantic embedding quality. Automatic episodic model answers remain unverified.

## Provider limits

[Live provider log](phase12-evidence/live.log) shows real Ollama startup, discovery, termination and restart in a loopback-only namespace. Available RAM at the two attempts was 0.81 and 0.78 GiB. The 384 MiB OS reserve was retained. Generation was refused before any token. The Phase 11 Qwen benchmark is historical evidence only. Repeat model planning, conversational grounding and mid-generation termination on an idle host with sufficient admitted RAM before closing A11, A27, A29 or A33.
