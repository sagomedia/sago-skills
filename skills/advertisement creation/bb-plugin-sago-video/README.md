# SAGO Video for bb

Open **SAGO Video** from the sidebar. Name the film, describe what the viewer should understand, set the language and frame, then pick the current stage. Select **Director** for a complete stage or assign Story, Evidence, Picture, Voice & sound or Review. Check the prompt before using **Open in composer**. An existing draft keeps its text. Use **Copy prompt** to continue in a thread you already have.

The agent using [sago-video](skills/sago-video/SKILL.md) does the creative and editing work. The studio stores briefs, shares revisions with the CLI and prepares assignments. Clicking a stage never launches jobs or sends a message. A selected stage is not approval to generate, share or publish. No Adobe application is required.

In a fresh bb conversation say “Use the sago-video skill” and give the brief. For a collaborative round add “Use Astra, Neon and Opus in visible child threads. Give them the same brief and let me choose from their ideas.” Open the original from the director's comparison. Ask for a change by author to continue in that thread. See [the crew procedure](skills/sago-video/references/bb.md#run-the-idea-session) for model discovery, the private registry, section editing and recovery.

## Install

For a compatible bb installation with Git, run the following and check the source shown on the confirmation screen.

```sh
bb plugin install 'git:github.com/sagomedia/sago-skills@main' --subdirectory 'skills/advertisement creation/bb-plugin-sago-video'
```

Alternatively, from this extracted plugin folder with npm available, run the following. Keep the folder in place for a local installation.

```sh
npm ci --omit=dev --omit=optional --ignore-scripts
bb plugin build .
bb plugin install .
```

The manifest lists the minimum bb and plugin SDK versions. Local media checks need Python 3.10+, FFmpeg and FFprobe on the machine holding the footage.

## Keep the brief current

```sh
bb sago-video list
bb sago-video start "The pickup" "Explain when the order is paid." Tamil 16:9 --json
bb sago-video show ID
bb sago-video prompt ID director
bb sago-video mark ID 1 source "Use the second take and the approved receipt."
bb sago-video focus ID 2 ideas
```

Replace ID and the example revisions with the values you receive. The first revision is 1. Every successful write advances it. If someone else edits the brief, reload and reconcile. The [studio guide](skills/sago-video/references/bb.md) lists roles and stages. `bb sago-video --help` lists commands.

Saved briefs are available throughout the same bb installation. Store only non-sensitive summaries. Use private project storage for media, transcripts, access links, personal details and detailed approvals. Stage notes are saved with the brief. A specialist's assignment scope is only in its prompt. Deleting a brief does not delete any footage.

## Develop and test

With Node 24 and a compatible bb CLI, run `npm ci --include=dev`, `npm run check`, `npm test` and `bb plugin build .`. The tests exercise the SDK host, CLI and RPC, conflicts, all stages and assignments. Shared offline helpers live in the portable skill. Run the parent folder's bundle script after changing them. Do not put client material in this plugin.
