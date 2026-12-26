# SAGO Video

A production workflow for ads, product demos and longer company films. Start with a brief, a folder of footage, a locked script or an edit that needs fixing. The lead agent makes the cut, checks it and hands back playable media. You can operate Muse, Google AI Studio and Lyria yourself using the prepared packets.

| Where you work | Install | Start |
|---|---|---|
| bb | [SAGO Video plugin](bb-plugin-sago-video/README.md) | Open **SAGO Video** or ask for the **sago-video** skill |
| Codex | [Portable skill](muse-video-editor/SKILL.md) in `~/.agents/skills/muse-video-editor/` | `$muse-video-editor` |
| Claude Code | [Same portable skill](muse-video-editor/SKILL.md) in `~/.claude/skills/muse-video-editor/` | `/muse-video-editor` |
| Other agents | Open the portable `SKILL.md` with its folder intact | Request the relevant stage in chat |

## Install in bb

```sh
bb plugin install 'git:github.com/sagomedia/sago-skills@main' --subdirectory 'skills/advertisement creation/bb-plugin-sago-video'
```

The sidebar and `bb sago-video` CLI share versioned briefs. Choose the stage you need, save a non-sensitive summary, preview the assignment and open it in the composer. You control when to send. The [plugin guide](bb-plugin-sago-video/README.md) also covers installation from a folder.

## Install in Codex or Claude Code

From the repository root, run the line for the host you use. These POSIX examples leave existing installations untouched. To update, compare your local changes before replacing the folder. A project-only installation uses the corresponding directory under the project root.

```sh
src='skills/advertisement creation/muse-video-editor'

# Codex
mkdir -p "$HOME/.agents/skills" && test ! -e "$HOME/.agents/skills/muse-video-editor" && cp -R "$src" "$HOME/.agents/skills/"

# Claude Code
mkdir -p "$HOME/.claude/skills" && test ! -e "$HOME/.claude/skills/muse-video-editor" && cp -R "$src" "$HOME/.claude/skills/"
```

For an extracted ZIP, copy the entire `muse-video-editor` directory, including its references and scripts. Start a new session if the host has not picked it up. See [Codex skills](https://developers.openai.com/codex/skills/) and [Claude Code skills](https://code.claude.com/docs/en/skills) for discovery and invocation.

## Try it

> Use the video skill to edit a Tamil-only 30-second shop ad from these takes. Show the difference between an order being ready and payment arriving. Use the approved voices and the receipt from the same order. Deliver a captioned film and a clean copy. Send only the missing shot requests.

The [production guide](sago%20video%20gen.md) covers the five stages. The [original AI Studio notes](browser%20agent%20automation/voice%20gen%20on%20googel%20ai%20studio.md) remain available. Both packages include the [offline tools](muse-video-editor/references/tools.md). They can prepare ZIPs using Python 3.10+ alone. Media checks and frame-accurate assembly also need FFmpeg and FFprobe. Use an agent with file and shell access for an actual edit.

No cloud account is required for local work. Nothing here automatically runs generation, uploads a film, changes link access or sends an email. Confirm each external action with the creator. Keep client material out of this repository.

## Maintain the two versions

The two entry points are independent. Edit shared scripts and guides under `muse-video-editor/`. Run these commands from this folder. Both packages include their own copy so the installed skill never needs a sibling folder.

```sh
python3 bundle.py --sync
python3 -m unittest discover -s tests -v
python3 bundle.py --out /path/to/new-release
```

Running `python3 bundle.py` alone only checks parity. The release command packages an explicit list of source files. Run the [bb checks](bb-plugin-sago-video/README.md#develop-and-test) when changing the plugin.
