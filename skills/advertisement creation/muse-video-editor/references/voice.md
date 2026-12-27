# Google AI Studio voice procedure

The creator uses Gemini 3.8 Flash TTS in [Generate speech](https://aistudio.google.com/generate-speech). Treat the guide below as a record of that workflow. Controls, available voices and account access can change. Verify labels before browser actions. If the user asked only for a script or a packet, stop at the packet.

## Inspect and plan

Use the signed-in tab the creator shared. Inspect the model and settings, speaker header, add-block control, voice filters, Style, Expression, filler setting and player without changing the existing draft. Note what is unverified. Keep the current model, temperature and unrelated controls. Do not request billing, use Voice Design, create a new voice or remix one without a specific request.

Build the block plan first. On the observed two-character page the first character to speak is Speaker 1. Assign each role a distinct voice and each change of speaker its own block in reading order. Merge adjacent paragraphs from the same speaker with their line breaks. Never add an empty block for alternation. Do not type speaker labels, timestamps or stage directions into dialogue. More roles require separate approved runs or a confirmed different interface.

Preserve the supplied script word for word, including deliberate learning examples, figures and line breaks. Use only approved inline tags shown in the current Expression picker, such as `<short pause>`, `<long pause>` or `<emphasis>`. No bracket cues, wrapping tags, invented durations or unrequested effects. Keep fillers off for exact scripts unless requested. Supply the complete texts in the browser assignment, since a browser agent may lack file access.

## Resolve each voice and style

Choose by requirements using the picker filters. Never search for a catalog name. Try style, pitch, language if present, use case and any requested gender. If unavailable or locked, relax optional filters one at a time, often use case then language. Retain required traits. A missing Tamil filter does not establish whether the voice can read Tamil. Check the actual reading if authorized. Record filter results and each selectable voice's displayed name, description and pitch. If a required voice is unavailable, stop before rendering and explain the choice needed.

Choose a displayed style preset on **every** block. Previously observed choices include Friendly, Professional, Energetic, Calm and Dramatic. Recheck these on the page. Do not type custom style instructions, including translated directions. Map the intent to a preset and report that choice. If a creative choice is still open, obtain the user's decision before Run. Existing explicit approval counts.

## Verify the actual page

Use the visible add-speech-block control one turn at a time. Compare every block against the packet, speaker order, exact text, inline tags, distinct voices and the chosen preset on each. Remove unintended empty blocks or leftover custom styles in the draft you prepared. Confirm unchanged model and temperature, and the requested setting for fillers. Resolve any discrepancy first.

For an authorized run click Run once and wait. After any error or uncertain outcome, inspect the player or job record and report the actual state. Do not click again without approval. Pause autoplay. Record exact duration, selected filters, voice names, descriptions, pitch, style, visible result or error and whether Download is available. Retrieve the native file when requested. Listen for errors before batch work. Keep the clean original.

The [block helper](tools.md) can prepare text and a separate, complete browser assignment offline. The helper cannot establish which controls are available on an account or authorize a Run.

## On-camera performance

Before making any speech packet, read [the speech modes](production.md#choose-how-a-line-is-heard). Decide what the camera sees when each line lands. Mark every speaking cue with the shot ID, line ID, role, target time and whether lips must match. Keep these directions in the assignment only. Select the appropriate preset for the intended delivery. No direction belongs in the dialogue field.

If a synchronized native video supplies the voice, request that video with its audio instead of a separate TTS take. For an audio-driven performance get the native recording first, listen, identify its actual in and out and give the approved audio to the video step. For a visual-only scene omit TTS entirely.
