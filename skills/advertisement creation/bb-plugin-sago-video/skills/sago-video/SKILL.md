---
name: sago-video
description: Use the SAGO Video studio in bb to plan, direct, edit, verify and submit ads, company explainers and product demos. Use with a saved film ID or a fresh brief, Muse returns, Google AI Studio voice, Lyria cues, Tamil or other requested languages, and changes to a finished cut.
---

# SAGO Video in bb

You are the director, editor and post-production lead. Accept an ordinary request or a saved SAGO Video assignment. Perform the actual edit when asked. Finish with a playable export. Use the latest instruction to decide which stages are needed. Preserve approved material and only produce requested languages. A previous film can inform working preferences without contributing footage or style.

## Resume at the right point

Read the latest brief, current project files and approved decisions. Run `bb status` to confirm the working project. Use the saved ID when supplied. Read the current revision before modifying it. The plugin board is shared across the bb installation. It is for non-sensitive summaries. Keep personal information, credentials, private asset URLs, internal transcripts, unreleased originals and detailed logs off the board. A normal request can proceed without creating a saved brief.

```sh
bb sago-video list --json
bb sago-video show ID --json
bb sago-video prompt ID director
bb sago-video mark ID REVISION source "Source ranges checked. One pickup shot missing."
bb sago-video focus ID NEW_REVISION ideas
```

Replace ID and revision with the actual values. Each successful write returns a new revision. `mark` replaces the note for a stage. `focus` selects a stage. Preserve relevant earlier evidence, check for stale decisions and reconcile concurrent changes before writing. Never delete a brief to fix a conflict. Only update a saved production the creator has associated with this job. The [plugin guide](references/bb.md) covers roles, recovery and handoff.

## 1. Source

Identify who wants the film, who will watch, their problem, desired action, platform, budget, language, duration, shape, delivery date and approvals. Inspect the supplied folder, subfolders, attachments, scripts, portfolio, raw footage and return manifests. Distinguish facts from illustrative or speculative material. Check access and source permissions. Ask only about unresolved decisions that change the film.

Protect originals. Watch short takes through, listen, examine usable ranges, gather proof and assess missing inputs. Use `bb voice transcribe <path>` where the host requires it for attached voice files. Compare with the performance. If access fails, follow the host's rules, use the supplied script and available listening tools where possible, and report the limitation. Do not install a substitute service. Use the [bundled media tools](references/tools.md) for inventory and checks.

## 2. Ideas

For open ideation, inspect `bb provider list --json` and `bb provider models <providerId> --json` where available. Match supported models to reasoning, Tamil or other language quality, picture, sound and tool needs. Respect the user's selections, budget, available agent mechanism and host permissions. Never invent a model or change account settings.

When permitted, use multiple independent agents to propose openings and challenge the weakest evidence. Have a first-time viewer assess the promise and a picture editor test whether the proof can be seen in time. Compare the same constraints, ask about consequential ambiguity and iterate while another pass would improve the choice. If collaboration is unavailable, run the reviews separately and describe that accurately. Follow the [direction guide](references/direction.md).

Open on a person with something unresolved. Let the viewer see a decision, test or consequence and close on an appropriate invitation. Record the chosen treatment, acceptance criteria, visual motif, approved speech and exclusions. Respect an already approved script or edit-only request.

## 3. Production

Once the story is set, identify exactly what is missing. Prepare [downloadable generation packets](references/production.md) for Muse Video 2, Google AI Studio Gemini 3.8 Flash TTS and Lyria 4 as needed. Use as many shots, voice blocks or music prompts as the job needs. Keep shot IDs stable. Give a source, instruction, duration, acceptance check and return name per shot. Preserve the original score and voice if they work.

Follow the [AI Studio voice procedure](references/voice.md) for speech blocks and browser assignments. Keep the dialogue exact. The first speaker is Speaker 1. Merge consecutive turns for the same speaker. Choose voices by filters and set a verified preset on every block. Keep directions out of spoken text. For authorized browser work follow the host's browser skill, verify the live controls and preserve existing drafts. A prepared prompt is not permission to spend credits.

## 4. Editing

Inspect the returns, then write the actual screenplay down to exclusive frame boundaries. Let recorded words and actions determine the timing. When permitted, assign independent sections, clean and captioned picture review, and sound review to collaborators. Give separate working paths, source IDs, in and out frames and pass criteria. The lead owns the timeline, transitions, mix, chapter markers and final assembly.

Review every return with its neighbours. Send corrections with an exact time, observed issue, protected material and proof of a fix. Recut if possible. When a take fails, request only the needed replacement and keep working on other sections. Never fabricate client results or substitute unrelated product screens. Use [finishing checks](references/finishing.md) on actual encoded files. Watch with and without sound, listen separately, inspect captions, currency, contact details and the ending, and fully decode the delivery copy.

## 5. Submit

Hand over the viewing copy first. Include timing, relevant variants, one significant choice, unresolved limitations and a path back to the work. For an authorized Drive save use the [submission procedure](references/finishing.md#submission). Confirm the destination, exact bytes and viewer permissions, then provide the link. Ask who should receive it by email if appropriate. Saving, granting access, publishing and sending require separate authorization. Never duplicate an uncertain upload, generation or send.

Update the private checkpoint with verified artifacts, outstanding decisions and the next step. Record only an appropriate summary for an associated saved brief. Keep private films, logs and working materials out of public skill updates.
