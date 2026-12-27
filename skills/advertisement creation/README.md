# SAGO Video

The director works with you on the story, writes the screenplay and edits the footage. You can bring existing material or generate missing takes from the director’s prompts. Start in bb, Codex or Claude Code.

**Already have the voice packet?** [Go straight to the browser instructions](#generate-the-voice-in-google-ai-studio).

| What you want to do | What to use |
|---|---|
| Direct a project in bb, save a brief and resume a stage | [Set up the SAGO Video plugin](#set-up-bb) |
| Do the same production work in Codex or Claude Code | [Set up the portable skill](#set-up-codex) |
| Fill in a shared Google AI Studio tab and generate speech | [Give the browser agent the voice guide and assignment](#generate-the-voice-in-google-ai-studio) |

Choose one editor. The bb plugin includes its own skill. The `muse-video-editor` folder is the standalone version for agents outside bb. It can edit footage from any source. Muse Video 2 is optional.

## Direct a new film

Start a fresh bb thread. This example authorizes one round of three named contributors using your provider quota.

```text
Use the sago-video skill. We need a 20-second Tamil spot for a tailor.
The customer should see how the repair holds. Research this market and
ask about anything that would change the direction. Use a visible bb
child thread each for Astra, Neon and Opus. Give each the same brief.
Summarize their ideas, link the originals and let me choose.
```

Open a contributor from the summary or expand the parent in bb to see the full treatment. For a change, say “Keep Neon’s ending. Ask Neon to make the opening quieter.” The director returns to that child, checks the revision and tells you what changed. The other writers keep their work.

The lead can be Codex or any provider in bb. The [bb guide](bb-plugin-sago-video/skills/sago-video/references/bb.md#run-the-idea-session) covers live model checks, same-thread corrections and recovery. If a requested model is missing, the director should agree a fallback with you. In standalone Codex or Claude Code, use the portable skill with that host's collaboration tools.

| What you give the director | What you should get back |
|---|---|
| Brief or link | A focused conversation and relevant examples from your market, then a comparison of the original proposals with links and a recommendation. |
| Chosen direction | A script, timed screenplay and a plan for footage, reference images, performance and sound. Review it before production. |
| Approved plan | Only missing references, prompts, return names and pass criteria in dependency order. The director waits for required files. |
| Returned takes | Timecoded decisions on what to keep, trim, repair or replace. Each necessary retake comes with a revised prompt. |
| Usable footage and permission to edit | A checked film. When team editing is authorized, section editors deliver real cuts and the lead inspects the performances, joins, sound and final export. A direct edit starts at footage review. |

Use [separate ingredient references](muse-video-editor/references/tools.md#multiple-references) to keep a person, product or location consistent when the video tool supports it. A visible character can speak in the original take or lip-sync to an approved recording. The [linked example](muse-video-editor/references/tools.md#link-the-performance-to-the-shot) connects shot, words, role and timing. Skip voice generation entirely for scenes that need no separate recording.

## Set up bb

With bb and Git installed, run this in a terminal. Review the repository and plugin folder shown by bb before confirming.

```sh
bb plugin install 'git:github.com/sagomedia/sago-skills@main' --subdirectory 'skills/advertisement creation/bb-plugin-sago-video'
bb sago-video --help
```

1. Open **SAGO Video** in the bb sidebar. Enter a title, viewer, goal, language, frame shape and target length. Save a brief to resume later. Saved briefs are visible across this bb installation, so keep private files and access links in the project.
2. Choose **Source** for a new brief, **Ideas** for story options, **Production** for a voice packet, **Editing** for returned footage or **Submit** for delivery.
3. Select **Director**, preview the assignment and choose **Open in composer**. To continue in an existing conversation, use **Copy prompt** and paste it there.
4. Add the approved script or files, review the message and send it. Opening the composer leaves the decision to send with you.

You can also start directly in a bb thread with `Use the sago-video skill` followed by your request. See the [plugin guide](bb-plugin-sago-video/README.md) for local installation and CLI commands.

## Set up Codex

[Download the repository ZIP](https://github.com/sagomedia/sago-skills/archive/refs/heads/main.zip) and extract it, or use an existing copy. Copy the entire [muse-video-editor](muse-video-editor/) folder, including `SKILL.md`, `agents/`, `references/` and `scripts/`, into `~/.agents/skills/`.

On macOS or Linux, run this from the extracted repository root, the directory containing `skills/`. It leaves an existing installation in place.

```sh
src="skills/advertisement creation/muse-video-editor"
dest="$HOME/.agents/skills/muse-video-editor"
if [ ! -f "$src/SKILL.md" ]; then
  echo "Open the sago-skills repository root first."
elif [ -e "$dest" ] || [ -L "$dest" ]; then
  echo "Already present at $dest. Compare versions before replacing it."
else
  mkdir -p "$HOME/.agents/skills" && cp -R "$src" "$dest"
fi
```

Open your video project in Codex. Type `/skills` or `$` and look for `muse-video-editor`. Restart Codex if it has not appeared. Start a request with `$muse-video-editor`. See [Codex skill setup](https://developers.openai.com/codex/skills/).

**Claude Code** uses the same folder. Copy it to `~/.claude/skills/muse-video-editor/` and invoke `/muse-video-editor`. See [Claude Code skills](https://code.claude.com/docs/en/skills).

## Ask the editor for a voice packet

Use this example in Codex. In bb, replace the first line with `Use the sago-video skill.` or append the rest to your Production assignment.

```text
$muse-video-editor
Prepare a Tamil-only Google AI Studio voice packet for this approved dialogue.
Keep every word and line break. Give me a ZIP with Assignment.txt, the numbered
speech blocks and Blocks.json. Also paste the full browser assignment in chat.
Use a calm customer and a friendly shop owner. Stop after preparing the packet.

Customer
பிரிண்ட் ரெடியா?

Shop owner
ரெடி. வாங்கிக்கலாம்.
ஏழு ரூபாய் பாக்கி இருக்கு.
```

Extract the ZIP. For this example, the customer speaks first and the owner's two lines stay together.

| Output | Where it goes |
|---|---|
| `Assignment.txt` | Paste the **entire contents into the browser agent chat**. It includes who speaks, how to select the voices, the style for each block and the dialogue. |
| `01-speaker-1.txt` | Only the customer's words go into the first AI Studio speech box. |
| `02-speaker-2.txt` | Both lines from the owner go into the second speech box. |
| `Blocks.json` | Keep this structured copy for checking or rebuilding the assignment. |

**Only dialogue and approved inline expression tags belong in the speech boxes.** Pasting the whole assignment there can make the voice read the instructions aloud.

## Generate the voice in Google AI Studio

Use a browser agent such as Muse or ChatGPT **if your installed extension can control the current tab**. The [browser voice guide](browser%20agent%20automation/voice%20gen%20on%20googel%20ai%20studio.md) is a set of instructions you give that agent. You can use it without installing either editor when someone has already sent you a voice packet.

1. Sign in to [Google AI Studio → Generate speech](https://aistudio.google.com/generate-speech). Open a fresh dialog for this recording and select **Gemini 3.8 Flash TTS** if available. Check the model before proceeding.
2. Open the browser agent and grant it access to the AI Studio tab you want it to use. Keep other tabs private.
3. Send the setup prompt below in the **extension chat**. Paste the contents of the browser voice guide and `Assignment.txt` in the indicated places. If the extension accepts files, you can attach both instead. Make sure it can read the complete dialogue.

```text
Work only in the Google AI Studio tab I shared. First inspect the controls
without changing anything. Then set up the approved dialogue in the empty
dialog using the guide and assignment below. Leave any existing work intact.

Choose distinct voices using the available filters. Set a style preset on
every block. Keep the text exact, fillers off and model and temperature
unchanged. If a required option is unavailable, tell me what is missing.

Show me the speaker order, selected voices, styles and exact speech blocks
for review. Stop before Run.

VOICE GUIDE
[paste the browser voice guide here]

RECORDING ASSIGNMENT
[paste the complete Assignment.txt here]
```

4. Review the setup. In the example, **Speaker 1** asks the question and **Speaker 2** says both reply lines. Confirm the amount, voice choices and available style presets. When ready, send this separate message.

```text
I approve this setup. Click Run once and wait. Pause autoplay, report the
duration and tell me whether Download is available. If anything fails or the
result is uncertain, show me the error or current status and do not retry.
```

5. Download the original recording and listen for names, numbers, pronunciation and speaker changes. Keep the native file format.

**If your extension can only read the tab**, enter the numbered text files in order yourself. Use `Assignment.txt` to set the voices and styles. Check the blocks, run once and download the result.

## Return the audio to the editor

Go back to the original bb or Codex conversation. Attach the downloaded recording and any new footage or music. If you only needed the voice-over, the downloaded audio is your finished file. For a video, try this request.

```text
Use the attached recording as the approved Tamil voice-over. Time the cuts
and captions to the actual performance. Show the receipt when the owner
mentions the balance. Keep music below speech. Return a captioned MP4,
a clean MP4 and a Tamil SRT. Check the exported files before delivery.
```

For missing visuals, ask for a Muse Video 2 shot ZIP. For music, ask for original Lyria 4 prompts with cue placement and timing. Return the original downloads to the editor. Preparing a packet does not start a cloud job, upload a video or send an email.

## Tools and maintenance

The [production guide](sago%20video%20gen.md) covers all five stages. The [offline tools](muse-video-editor/references/tools.md) use Python 3.10+ to prepare packets. Media inspection and assembly also need FFmpeg and FFprobe. Give the editing agent access to the project files and a shell for a playable export.

<details>
<summary>For maintainers · sync, test and package both versions</summary>

Edit shared scripts and guides under `muse-video-editor/`. Run these commands from `skills/advertisement creation/`.

```sh
python3 bundle.py --sync
python3 -m unittest discover -s tests -v
python3 bundle.py --out /path/to/new-release
```

Running `python3 bundle.py` alone checks parity. Both packages include their own copies of the shared files. Run the [bb checks](bb-plugin-sago-video/README.md#develop-and-test) when changing the plugin.

</details>
