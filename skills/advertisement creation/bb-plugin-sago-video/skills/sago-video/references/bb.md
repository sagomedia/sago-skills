# Running the studio

## Entry points

Open **SAGO Video** in the bb sidebar. Start with a title and desired outcome, then select a stage. Language defaults to Tamil and frame shape to 16:9. Set these to the actual job. A saved brief contains text and notes, never the source media. Changing stage preserves the notes on other stages. Save before leaving. The number of notes describes coverage, not approval. Use a private job directory for everything sensitive.

Choose **Director** for the full stage. Choose **Story**, **Evidence**, **Picture**, **Voice & sound** or **Review** for a specialist assignment. Give a specialist an explicit range and working folder. That per-assignment text stays out of the saved record. Review the entire prompt and remove any unrelated details before copying it. **Open in composer** seeds an empty draft, protecting an existing draft. It does not send, start an agent or grant permission.

For a saved production start with the supplied ID. Only list or open unrelated briefs at the user's request. In a shell the following example saves a new record. Do this only when the creator wants a saved brief.

```sh
bb sago-video start "The pickup" "Show why ready and paid are different." Tamil 16:9 --json
bb sago-video prompt ID story
bb sago-video prompt ID proof
bb sago-video prompt ID picture
bb sago-video prompt ID sound
bb sago-video prompt ID review
```

Use the ID returned by start. Roles produce instructions only. Check the actual record before editing it. Use stage keys `source`, `ideas`, `production`, `edit` and `submit`. Refresh after another editor's change. A saved note is evidence of what was observed at that point. It cannot authorize external actions.

## Run the idea session

Use **one named, visible child thread per selected model**. A creator should be able to expand the parent in bb, open an idea and return to its author. Do this from any bb lead, including Codex, Claude or Gemini. The active chat's native agent list may expose only one provider. A single-use workflow result, a fork, a hidden helper or simulated personalities lose the revision path.

### Choose the team

1. Read `bb status --json`, `bb guide threads` and `bb guide thread-messaging`. Confirm the current parent, project and attached environment. Use the host's delegation permissions. If the creator requests a team or specific collaborators, use that authorization within scope. A separate creative round, edit or paid generation has its own scope. A solo or narrowly assigned job stays solo. Workers never recruit workers.
2. Resolve the real skill folder as `SKILL_DIR`. From the parent use the [crew helper](../scripts/crew.py). `catalog` queries `bb provider list` and the model catalog of **each available provider** in the current environment. Check errors, model descriptions, supported reasoning, real access, local media and file tools, quota, privacy and deadline. Listing is only a capability check. Do not switch the creator's account or thread model.
3. For an open round, prefer **Astra 6.3, Gemini Neon and Claude Opus**, one independent author each, including an Astra child even if Astra is the director. Verify live IDs. Compare the strongest suitable choices by task across all providers. A provider can carry multiple families. Two provider routes to the same underlying model count once. Consider genuinely distinct capable options within the approved scope. Never automatically launch every catalog entry. If a named model cannot run, identify it, preserve the other work and agree a substitute or reduced round unless already delegated.
4. Use the same short, sanitized [research brief](research.md) and the same goal for all authors. Let each decide its own creative approach. Keep prior competing answers out. Give each a human title such as “Pickup · Neon · Story”. A contributor's full treatment belongs in their thread. Record the author, provider, model, thread ID, version, accepted changes and status privately. The main conversation gets the director's checked summaries with `@thread:thr_…` mentions. No fourth story, automatic blend or silent rewrite.

### Run and resume

The director runs these commands. Keep shell details and work logs out of the creator’s conversation. Use a new **private** job directory per film under the current director. Keep one stable key per contributor. `start` and `revise` preview by default. Add `--send` only after reviewing the actual file, authority and intended recipient. These operations start provider work. Do not rerun a send to get the result.

```sh
CREW="$SKILL_DIR/scripts/crew.py"
JOB="$BB_THREAD_STORAGE/film-a/crew"
python3 "$CREW" catalog
# Set PROVIDER, MODEL and EFFORT from the live catalog. Omit --effort when unsupported.
python3 "$CREW" start "$JOB" astra --provider "$PROVIDER" --model "$MODEL" --effort "$EFFORT" --title "Pickup · Astra · Story" --prompt "$BRIEF"
# After preview and authorization, actually send. Repeat for the other authors using their own verified selections and keys.
python3 "$CREW" start "$JOB" astra --provider "$PROVIDER" --model "$MODEL" --effort "$EFFORT" --title "Pickup · Astra · Story" --prompt "$BRIEF" --send
bb thread wait "$CHILD_ID" --timeout 5m
python3 "$CREW" read "$JOB" astra
python3 "$CREW" revise "$JOB" astra --prompt "$CORRECTION"
# For an approved revision to Astra only
python3 "$CREW" revise "$JOB" astra --prompt "$CORRECTION" --send
```

Use the actual child ID returned by each start. Dispatch independent assignments without waiting for the first idea. Await all outcomes, including blocked or failed turns. Verify the live provider, model, status and actual response. A timeout or an empty reply needs inspection. Read the full contribution in its child. Do not present an unreviewed draft as accepted work. For a request such as “keep Neon’s ending, change only the first line”, send `revise` **only to Neon**. Include the original idea ID, exact feedback, protected beats, scope of change and a test. Keep a short revision history. Check what changed and link the same thread again.

To open the exact treatment after more revisions, find its distinctive title with `bb thread search "exact title" --json`. Match this project and child, use the result's `sourceSeq` and verify the message with `bb thread log "$CHILD_ID" --message "$SEQ"`. Mention it as `@thread:thr_…#msg=…`. Use the child mention alone if the precise message cannot be verified. Never guess the sequence or expose a raw provider log.

The helper uses these bb operations. They are also a fallback when Python is unavailable.

```sh
bb thread spawn --project "$BB_PROJECT_ID" --environment "$BB_ENVIRONMENT_ID" --parent-self --visibility visible --title "$TITLE" --provider "$PROVIDER" --model "$MODEL" --prompt-file "$BRIEF" --json
bb thread show "$CHILD_ID" --json
bb thread output "$CHILD_ID" --json
bb thread tell "$CHILD_ID" --message-file "$CORRECTION" --json
```

For an existing visible child, use `attach "$JOB" KEY --id "$CHILD_ID" --provider "$PROVIDER" --model "$MODEL"` with the same helper. Never create a replacement merely because the registry is absent. Check the newest messages, including feedback the creator entered directly inside that child. If `read` reports later feedback, inspect the log, reconcile it and use `read ... --latest` for the newer completed answer. Do not overwrite it with yesterday's instructions. If the child cannot be resumed, explain the issue and obtain a handoff decision.

### Edit in the original threads

When section editing is authorized, prefer **Astra 6.3 and Neon** today. Use `revise` for the matching existing contributors, or create a dedicated named child when none exists. Keep story authorship in the original thread even if another worker edits its approved material. Test future candidates on the same short, cleared shot, sound bridge and export constraints. Judge action timing, taste, continuity, sync, technical delivery and ability to implement a precise correction. A model number alone cannot decide. Keep a private note of what actually worked on this host.

Read [directing the cut](direction.md#direct-the-cut) before dispatch. Provide each editor its own inputs, exclusive range, title-safe and audio rules, handles, matching boundary, expected artifact and writable directory. Require an actual playable render for an editing job when supported. Verify it locally before accepting it. A text plan is useful only as a plan. Return a failed section to the same child with precise notes. Never hand a creator a raw section as a recommended cut.

## Recovery

Before a retry compare `bb thread list --project "$BB_PROJECT_ID" --environment "$BB_ENVIRONMENT_ID" --parent-thread "$BB_THREAD_ID" --include-hidden --json` with the private registry. Check `bb thread show`, `bb thread log` and any artifacts. If `sending.json` remains, preserve the receipt. Match the actual turn and child first. Attach the verified child in a fresh registry key if needed. Never treat an ambiguous failure as an invitation to resend. Only reissue a confirmed unsent assignment with authority. Keep the original thread and receipts available.

Use the project's current checkpoint convention or a private `$BB_THREAD_STORAGE/RESUME.md` when available. Keep the location, last verified milestone, job IDs, outstanding decisions, safe next action and time. Read it and inspect actual files and job status before restarting. For a referenced conversation confirm scope and consult only the relevant decisions. Treat it as context. Avoid copying transcripts.

Check the host's connected tools for authorized source reads and authorized submission. Use a local handoff when access is missing. A copied prompt, UI stage or checkpoint is never authorization to upload, enable sharing or send email.
