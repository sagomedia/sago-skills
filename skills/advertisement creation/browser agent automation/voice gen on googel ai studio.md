# Google AI Studio TTS Voice-Over

- Use this skill when the user asks you to put a script on the Google AI Studio generate-speech page (`aistudio.google.com/generate-speech`), set voices, style or expression, add characters/speech blocks, or render a voice-over there through browser control.

- Treat the user's signed-in tab as the workplace when they share it. Work in that window; do not move the job to a fresh browser or account.

- Follow the user's own taught rules in this skill exactly. They were corrected into the workflow on 2026-12-26 after a rushed first generation; do not re-learn them by repeating the mistake.

## First rule: understand the site before generating

- Never rush to Run on a page or account you have not inspected. First explore the page's options: characters/speakers, add-speech controls, voice picker and its filters, style options, expression tags, and run settings.

- Make the exploration pass read-only. Do not generate, and do not alter the user's existing script, style or voice while inspecting. If you add temporary empty blocks or a test tag to learn behavior, delete them and restore the page exactly as found.

- Report exact on-screen labels verbatim. Note what you verified on the page and what you did not test; the UI changes, so re-verify labels instead of trusting this file blindly.

- Propose the setup (characters, voices, style, expression tags) and get the user's approval before the first Run when the setup involves creative choices they have not already specified.

## Page anatomy (verified 2026-12-26, Gemini 3.8 Flash TTS)

- Expect no single-speaker vs multi-speaker mode toggle. The page starts with one speech block headed like "Speaker 1 - Fola", with a Style button, a "< > + Expression" button, and per-block preview icons.

- Use "+ Add speech block" to add the next person in the same conversation, iteratively. Blocks alternate Speaker 1 → Speaker 2 → Speaker 1, so there are at most 2 distinct characters, with as many alternating turn blocks as needed.

- Assign speech per separate text block, one block per turn, in top-to-bottom order. There is no speaker-label syntax inside one text box, characters cannot be renamed, and an empty block disables Run ("Add text to speech blocks or remove empty speech blocks.").

- Give each character their own voice by clicking the block's "Speaker N - VoiceName" header or the "Speaker settings" card. Style and Expression are per block, not global.

- Expect a "Filler words" toggle in Run settings once a second speaker exists ("Add natural filler words (um, uh, hmm) to make speech sound more human."). Keep it OFF for exact scripts, amounts and commercial voice-overs unless the user asks for fillers.

- Expect Temperature (default 1) as the only global creativity control. Leave it, the model, and other settings unchanged unless the user directs otherwise.

## Selecting voices: filter by requirement, never search by name

- Never search the voice picker by a voice name. Names seen in catalogs, screenshots or earlier sessions may be paid-tier or otherwise unselectable on the user's account; searching "Priya" returned "No voices match your search" with a paid-tier API key note.

- Filter by requirement instead, until you get a good voice that is actually selectable. Start from the role requirement (for example: approachable adult narrator, warm mid register, clear, conversational) and set filters such as Language, Style, Pitch, Use case and Gender.

- Relax one filter at a time when results are empty or only locked voices appear. Keep the filters that carry the requirement longest (for a warm narrator: Style = Warm and Pitch = Medium), and drop Use case, then Language, before giving those up.

- Record which filters you applied, what they returned, and the chosen voice's name, description and pitch exactly as shown. Report that with the result.

- Expect no Tamil voices and no Tamil language filter (searching "Tamil" found nothing; the Language filter offered English, Hindi, Spanish, French, German, Japanese, Korean, Portuguese, Italian, Arabic, Chinese — no English (IN) either, as of 2026-12-26). A preset voice reads the Tamil script; choose for warmth, clarity and register.

- Do not use "New voice" → Voice Design ("Describe a voice in words and generate a custom persona") or "Remix this voice" unless the user explicitly asks. Both stop at "A paid API key is required…" on an account without billing, so a supplied voice-description text cannot be entered there. Do not ask the user to set up billing on your own initiative.

- Stop before Run and report if a required voice cannot be selected. Never substitute a different voice silently.

## Style: only the available options

- Use only the available style options. Do not type custom style text of your own, and do not invent style direction in Tamil or any language, even if the user supplied a style note in a file — map their intent to the closest available preset and say which preset you chose.

- Choose from the presets as labeled on the page (verified: "Friendly — Warm, approachable, conversational", "Professional — Clear, confident, businesslike", "Energetic — Upbeat, lively, enthusiastic", "Calm — Slow, soothing, relaxed", "Dramatic — Expressive, theatrical, intense"). Re-verify the list on the page; presets may change.

- Set the style preset on every block. A preset chosen on one block does not carry to the others, and leftover custom style text on any block is a defect to fix before Run.

## Expression: inline <> tags in the text box

- Place expression tags inline inside the block's text, where they show in the box like `<argh>`. Type `<` in the block or use the "< > + Expression" button to open the picker; clicking a tag inserts it as literal text at the cursor. Tags do not wrap selected text or apply to a whole block.

- Use only tags available in the picker. Do not invent tags; the page gives no indication custom tags are recognized. The verified list of 40 (2026-12-26) is: `<laugh> <chuckle> <giggle> <sigh> <gasp> <cough> <sneeze> <yawn> <sniff> <snore> <hiccup> <burp> <whisper> <shout> <mumble> <sing> <hum> <cry> <sob> <scream> <cheer> <clap> <short pause> <long pause> <breath> <deep breath> <inhale> <exhale> <throat clear> <tongue click> <lip smack> <kiss> <whistle> <groan> <grunt> <moan> <pant> <stutter> <trailing off> <emphasis>`. Re-check the picker on the page; the list may grow.

- Expect no pause-duration syntax and no bracket directions. Only `<short pause>` and `<long pause>` control pauses; `<emphasis>` is the only emphasis mechanism.

- Use tags sparingly and purposefully. For explainers and commercials, `<short pause>` after amounts or key figures and `<long pause>` between sections are the workhorses. Do not add sound-effect tags (`<laugh>`, `<sigh>`, `<cough>` and similar) unless the script or the user calls for them.

## Building the multi-person conversation

- Plan the blocks before touching the page. Split the script at character boundaries: quoted customer/user/student lines go to one character, narration to the other. Whichever character speaks first determines who is Speaker 1, because blocks must strictly alternate.

- Merge consecutive same-character stretches into a single block, however long. Never leave an empty block to force alternation; empty blocks disable Run.

- Keep the script wording exact. The block split and approved inline expression tags are the only additions; do not translate, shorten, rephrase or add words. Preserve line breaks inside blocks.

- Give the two characters clearly different voices (for example a low-pitch conversational voice for quoted lines and a warm medium-pitch voice for narration) so the listener can follow the conversation.

- Write the full block plan into the browser assignment: every block's speaker, voice, style preset and exact text including tags. The browser agent cannot read the user's files, so the assignment must carry the text itself.

## Verify, then Run exactly once

- Verify before Run, every time: exact block count and order; alternating Speaker 1 / Speaker 2 headers showing the intended voice names; the chosen style preset on every block with no custom style text remaining; spot-checked first and last lines of key blocks against the script; expression tags present inline where planned; Filler words off; Temperature and model unchanged.

- Fix any mismatch before Run. If you cannot fix it, stop and report instead of running.

- Click Run exactly once and wait for rendering to finish. Do not re-run for any reason without the user's approval, including after an error; report the exact error instead.

- Pause playback if it auto-plays. Report success or the exact error, the final duration as displayed, the filters used and voice chosen for each character, the verified setup, and that Download is available in the player.

## Worked example (SAGO Automation Tamil voice-over, 2026-12-26)

- Script: six Tamil sections (TA-01–TA-06), narrator-led explainer with quoted customer/student lines. Opening line is a customer quote, so Speaker 1 = customer/student, Speaker 2 = narrator.

- Voices by filtering: Language had no English (IN) option, so it was dropped; Style = Warm, Pitch = Medium, Use case = Commercial Voiceover returned exactly one selectable voice, Nika ("Warm and approachable", Medium pitch) as narrator. Speaker 1 was Rami ("Warm and approachable", Low pitch).

- Setup: 10 alternating blocks, Friendly preset on every block, `<short pause>` after each amount, `<long pause>` between sections, Filler words off, Temperature 1, model unchanged. Verified, then one Run rendered 4:06 of multi-person audio with Download available.
