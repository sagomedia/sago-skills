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

## Direct collaborators

Use the host's native subagent or workflow mechanism when allowed by the creator and current instructions. Check provider availability. Choose by required ability and supported inputs. New threads, provider changes, paid runs and external messaging are separate actions. A model list grants none of those permissions. Follow bb's current guide for workflow previews. If there is no permitted route, run distinct editorial passes and report who actually did the work.

Give each collaborator just the approved excerpt, scope, constraints, destination and test. For example, give a picture editor frames 120–240 exclusive with 12 frames of handles outside, the file ID and a private section path. Ask the reviewer to explain which action proves the claim, then return timecoded failures. Have the sound editor return a continuous test across both joins. The lead checks all three together and owns the master.

## Recovery

Use the project's current checkpoint convention or a private `$BB_THREAD_STORAGE/RESUME.md` when available. Keep the location, last verified milestone, job IDs, outstanding decisions, safe next action and time. Read it and inspect actual files and job status before restarting. For a referenced conversation confirm scope and consult only the relevant decisions. Treat it as context. Avoid copying transcripts.

Check the host's connected tools for authorized source reads and authorized submission. Use a local handoff when access is missing. A copied prompt, UI stage or checkpoint is never authorization to upload, enable sharing or send email.
