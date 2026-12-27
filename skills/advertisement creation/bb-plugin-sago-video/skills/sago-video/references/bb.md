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

This is a concrete two-worker session. Use it for a new concept when the creator explicitly requests or authorizes multi-agent work and the host permits it. A creator can request this in one line.

> Use sago-video. Run two bb workers, Gemini Neon and Claude Opus, to develop two concepts with me. Bring me the choice before production.

If the brief says only “make an ad”, first inspect the brief and the available models. Where worker permission is needed, ask once alongside any real creative unknowns. For example, “May I use two bb workers and your provider quota for a Neon performance idea and an Opus visual idea, then bring both back for you to choose?” Stop until answered. Reuse existing approval for the specified session. Never start another pair for a routine return or treat approval for two calls as an unlimited budget.

1. Check the active environment. Run `bb provider list --environment "$BB_ENVIRONMENT_ID" --json`. Inspect `bb provider models PROVIDER --environment "$BB_ENVIRONMENT_ID" --json` for the available providers, including those outside the origin provider. Identify the requested models by their actual display names. Verify each with `bb provider models PROVIDER --environment "$BB_ENVIRONMENT_ID" --selected-model MODEL --json`. Check reasoning support, access and remaining scope. Do not change accounts or providers on the creator's thread.
2. Read [ideas.js](../scripts/ideas.js) relative to this skill. It contains the two explicit provider, model and reasoning selections used on the development host. Compare all three fields with the live tuples. If an ID changed for the same requested model, adapt a private copy. If a requested model is unavailable, offer alternatives and wait for the creator. Do not silently use the origin model twice.
3. Follow the host's workflows guide. Read the script as a string, with no Markdown fences. Validate that exact string with `bb workflows validate --script "$(cat "$SKILL_DIR/scripts/ideas.js")"` after setting SKILL_DIR to the resolved skill folder. If using a copy, validate and run the copy. Use inline **script** with the workflow tool because an installed skill may live outside the project. Do not assume it is a registered named workflow.
4. Supply `args` as a JSON object with one `brief` string. Include verified offer, audience, platform, duration, speech and visual constraints, permitted assets, creator feedback and the desired action. Omit private data, unrelated client material, raw links, contact numbers and secrets. Never send the full project directory. The workflow only asks for written treatments. Workers retain host permissions, so check the scope first.
5. Start once via `bb_workflow_run`, passing the validated script string and args. Show any returned preview directive exactly as required. Record the run ID privately. Verify with `bb workflows status RUN_ID`. If needed, redirect `bb workflows history RUN_ID --cursor 0 --limit 5` to a private file. Check resolved models, both individual call statuses and both nonempty results. A successful run can still have a missing branch. Report the missing branch, preserve the good one and agree a retry or fallback. Never duplicate a pending run.
6. Compare the two treatments as director. Discard unsupported results, unsafe staging and weak claims. Explain any change to a worker's suggestion. Present both choices and the recommendation to the creator. End the turn for their decision. Continue discussion with them, using another worker round only within authorization.

For editing, use separate section assignments where authorized, with entrance and exit frames, shot IDs, adjoining sound and a private destination per editor. Ask an independent reviewer to report time, failure, correction and test. The lead makes the final call. A prompt alone does not dispatch an agent.

## Recovery

Use the project's current checkpoint convention or a private `$BB_THREAD_STORAGE/RESUME.md` when available. Keep the location, last verified milestone, job IDs, outstanding decisions, safe next action and time. Read it and inspect actual files and job status before restarting. For a referenced conversation confirm scope and consult only the relevant decisions. Treat it as context. Avoid copying transcripts.

Check the host's connected tools for authorized source reads and authorized submission. Use a local handoff when access is missing. A copied prompt, UI stage or checkpoint is never authorization to upload, enable sharing or send email.
