# Offline tools

Run from this skill directory or replace `scripts/` with its absolute path. Write outputs into a private project folder. Use Python 3.10 or later. Only media inspection, return checks and finishing also require FFmpeg and FFprobe on PATH. No package install, account or network is necessary for these scripts. They do not generate video, speech or music. Inspect untrusted media and archives in an appropriate local environment before use.

## Inspect and match

```sh
python3 scripts/inspect_media.py /project/incoming --hash --verify --levels --csv /project/inventory.csv
python3 scripts/check_returns.py /project/Expected.csv /project/returns
```

The CSV is an inventory of audiovisual files. Review photographs and text separately. Decode verifies readable streams. Levels use the first audio track. A hash detects exact duplicate bytes. File names alone cannot establish rights, a usable performance or a matching subject.

Extract a request packet and the returned media to separate folders. The matcher fully decodes each matched file and looks recursively for a **file stem** equal to the ID, ignoring case and extension. Preserve the original and make a named working copy if needed. It exits nonzero for a missing required take, ambiguous matches or unreadable expected media. Optional omissions, extra files and timing differences are reported for editorial judgement. A manual plan can use just these columns.

```csv
id,kind,target_seconds,required
M01,video,8,yes
V01,voice,25,yes
B02,music,30,no
```

## Prepare only what is missing

Use UTF-8 JSON. Paths are relative to the plan, inside that folder. Use unique IDs without spaces. The ordered lists determine priority. Output archives must be new. Open each finished ZIP and review the files before handing it over.

```sh
python3 scripts/packets.py muse /project/shots.json /project/Muse-v1.zip
python3 scripts/packets.py voice /project/voice.json /project/Voice-v1.zip
python3 scripts/packets.py music /project/music.json /project/Music-v1.zip
```

**shots.json** pairs each approved image or video with its motion instruction and adds Expected.csv. Shorten or replace the sample to match the actual generator. For an agreed shot that needs no reference, omit `source` and use `"text_only":true` if the chosen tool supports it. Describe the entire scene in the prompt. Never discard a required reference to get around a missing file.

```json
{"shots":[{"id":"M01","seconds":8,"aspect":"16:9","source":"refs/counter.png",
"prompt":"Eight seconds. Keep all three chairs fixed. The owner looks up once and holds. Leave one second at each end. Silent, locked camera, no titles.",
"accept":"Three chairs remain in place. Face and hands stay consistent.","required":true}]}
```

**voice.json** produces numbered speech-only text files, Blocks.json and Assignment.txt. Keep the wording intact. Supply only the styles and tags confirmed on the current page. If styles are omitted, the packet flags the default presets as provisional until checked. A continuous turn has one style. Put a speaker change in a new turn. The first role is Speaker 1. Take durations depend on the performance. Use a separate return plan when aiming for a timed slot.

```json
{"voices":{"Owner":"Warm Tamil, medium pitch","Customer":"Conversational Tamil, lower pitch"},
"available_styles":["Friendly","Calm"],"approved_tags":["<short pause>"],
"turns":[{"role":"Customer","style":"Calm","text":"தயாரா?"},
{"role":"Owner","style":"Friendly","text":"தயார். <short pause> வாங்க!"}]}
```

**music.json** makes one separate Lyria prompt and placement note per cue plus Expected.csv. The suggested filename is not a conversion request. Preserve a native MP3 if that's the return.

```json
{"cues":[{"id":"B01","seconds":30,"placement":"Opening to first decision, leave a clean tail.",
"prompt":"Original 30-second instrumental. Soft brushed percussion and sparse felt piano. Leave space for speech. Resolve at 26 seconds and decay naturally. No vocals.",
"accept":"Understands the price at normal speaking volume. No hard cut at end."}]}
```

### Multiple references

Use `inputs` in place of `source` or `text_only` for shots that need a few precise visual references. Keep the exact order of attachment. Use `subject`, `object` and `setting` for independent ingredients, `first` or `last` for frame constraints and `clip` for a video source. A supported input is a property of the chosen tool. Check its actual limits and compatible combinations. The packer only prepares files.

```json
{"shots":[{"id":"M03","seconds":4,"aspect":"16:9",
"inputs":[{"slot":"subject","file":"refs/tailor.png","use":"Indigo sleeve and wrist"},
{"slot":"object","file":"refs/cuff.jpg","use":"White button and stitching"},
{"slot":"setting","file":"refs/counter.png","use":"Window light and worktop"}],
"prompt":"Close-up at counter height. The customer flexes the repaired cuff once. Hold on the button. Match the three references. No speech or text.",
"accept":"The same button stays sewn in place. The hand and grip remain natural."}]}
```

Run `python3 scripts/packets.py muse shots.json M03-v1.zip`. Check `M03-inputs.txt` against the actual files under `inputs/M03/`, read `M03-motion.txt` and confirm `Expected.csv`. For audio-driven dialogue add a linked `sync` cue below. Its approved recording will also appear in the input map. A missing file stops this batch. Do not send a portrait or private reference to a provider without clearance.

### Link the performance to the shot

Use `lines` in place of `turns` for linked plans. A cue has an ID, shot ID, speech mode, character, words, timing and delivery. Put only the visual action in the base motion prompt. The helper appends the performance details. The two packets below use **the same plan**.

```json
{
  "voices":{"Tailor":"Tamil, warm, medium pitch"},
  "lines":[{"id":"V01","shot":"M02","mode":"sync","role":"Tailor","style":"Friendly",
    "text":"தயார். வாங்கிக்கலாம்.","timing":"Start at 0.5 seconds after the look up. Leave a half-second hold.",
    "delivery":"Natural Tamil reply to a regular customer.","audio":"V01.wav"}],
  "shots":[{"id":"M02","source":"refs/tailor.png","seconds":4,"aspect":"16:9",
    "prompt":"Locked medium close-up. Look up. Offer the shirt after the reply. Keep the same buttons.",
    "accept":"Lips visible through the last syllable. Same shirt throughout."}]
}
```

1. Save as `plan.json` alongside the reference folder. Run `python3 scripts/packets.py voice plan.json Voice-v1.zip`. The assignment carries the shot, timing and delivery. Paste only the numbered speech files into speech boxes. **Stop for the recording.**
2. Listen, check the words, measure the actual reading, and set `audio` to the verified local file or exact approved excerpt. Keep the original. Adjust target timing if needed. Confirm the video tool can use this input.
3. Run `python3 scripts/packets.py muse plan.json Motion-v1.zip`. Check the reference, `M02-V01.wav`, linked motion prompt and expected return. Missing audio for `sync` blocks the packet. **Stop for the take.** Check the returned mouth movement against that exact performance.

For `native` remove `audio`. The video carries the line and must return with an audio track. The matcher flags a missing track. Listen for actual speech and check lips manually. A native-only plan needs no voice packet. For `offscreen` or `narration` the line stays in the voice packet and the listener does not speak it. Limit `voices` and preset choices to TTS roles. For a silent film omit `lines` and skip the voice command. Supply only shots and lines from the current batch. For a revision use a new folder or versioned ID, matching each return stem to its manifest. Keep accepted originals.

### Request a separate effect

```json
{"cues":[{"id":"F01","seconds":3,"placement":"Cut to the doorway on the bell attack.",
"prompt":"One small brass doorbell close by. Leave a short lead and the complete ring. No voices or music.",
"accept":"One clear strike with a clean tail."}]}
```

Save as `effects.json` and run `python3 scripts/packets.py sfx effects.json Effects-v1.zip`. This gives the creator an isolated cue prompt, placement note and expected return. It does not run a generator.

## Join and verify

Cut, grade, compose graphics and mix **first**. The assembler joins finished sections without another picture encode. It is a focused option for integer frame rates. For fractional frame rates, HDR, alternate codecs, embedded chapters or extra tracks use an appropriate project timeline and verify its exact time base separately.

Use silent, zero-based, constant-rate, progressive H.264 MP4 parts with square pixels, yuv420p and identical encoding settings. Use one continuous mono or stereo PCM WAV at 48 kHz matching the total picture length to within one sample. Frame counts are exclusive lengths. Here the first part takes frames 0 through 24. The next starts at 25. At 24 fps, 48 frames require 96,000 samples per channel.

```json
{"fps":24,"language":"tam","parts":[{"file":"one.mp4","frames":25},{"file":"two.mp4","frames":23}],"mix":"Mix.wav"}
```

```sh
python3 scripts/finish.py assemble /project/cut.json /project/watch-v1.mp4
python3 scripts/finish.py check /project/watch-v1.mp4 --fps 24 --frames 48
```

Both commands validate the output's frame timestamps, audio packet continuity, length and full decode. They report dimensions, colour metadata, loudness, true peak and checksum. Compare to the actual brief. Silence and clipped audio can still decode correctly. Review sync, the spoken facts, visual joins, captions and end contact by eye and ear. See [finishing](finishing.md).
