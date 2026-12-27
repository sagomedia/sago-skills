// Shared by the sidebar and CLI. No network calls or external actions.
export const stages = ["source", "ideas", "production", "edit", "submit"] as const
export type Stage = typeof stages[number]
export const roles = ["director", "story", "proof", "picture", "sound", "review"] as const
export type Role = typeof roles[number]

export const flow: Record<Stage, {
  label: string, title: string, evidence: string, instructions: string, checks: string[]
}> = {
  source: {
    label: "Source", title: "What needs to change for the viewer?",
    evidence: "Viewer, desired action, source ranges and outstanding questions",
    instructions: "Inspect the brief, sources and decisions. Research real examples in this niche, market and channel. Explain what changes the film and ask focused follow-ups. Stop for unresolved answers. A fact check leaves the story open.",
    checks: ["Identify the viewer and the decision", "Verify the source, rights and claims", "Confirm language, length and delivery format"],
  },
  ideas: {
    label: "Ideas", title: "Which moment proves the idea?",
    evidence: "Chosen story, why it wins, protected facts and agreed ending",
    instructions: "For an open concept check providers across the environment. When authorized, use visible bb child threads for Astra, Gemini Neon and Claude Opus. Give all authors the same brief and research. Verify contributors and qualify each pitch. Summarize and link the original threads, recommend one and stop for the creator's choice. No extra story. Send changes only to the original author in the same thread.",
    checks: ["Compare distinct stories on the same brief", "Test the weakest claim against footage", "Record the opening, proof and ending"],
  },
  production: {
    label: "Production", title: "What is missing from the cut?",
    evidence: "Locked script, packet IDs, returned takes, approvals and gaps",
    instructions: "Check the chosen treatment. Write a script, timed screenplay, shot list, ingredients and sound plan. Stop for any open decision. Prepare only missing references, Muse takes, AI Studio speech, Lyria cues or effects with IDs, prompts and checks. For lip sync match the line, shot, speaker and timing. Allow scenes without narration. Stop for requested material. This brief grants no generation permission.",
    checks: ["Pair approved sources with shot IDs", "Check exact speech and styles per speaker", "Place each music cue and verify returns"],
  },
  edit: {
    label: "Editing", title: "What happens at every cut?",
    evidence: "Cut version, shot boundaries, review fixes and verified export",
    instructions: "Watch and listen to returns. Give timecoded verdicts and precise replacement prompts and stop for missing takes. Perform the edit when authorized and ready. Build around performance, proof and sound. Avoid web layouts. Use authorized section editors such as Astra and Neon. Inspect their actual renders and joins. Send corrections to the same editor. Verify the master before showing it.",
    checks: ["Match the voice, action and visible proof", "Review each section with both neighbours", "Decode and review the actual delivery file"],
  },
  submit: {
    label: "Submit", title: "Can the intended viewer open it?",
    evidence: "Approved file version, verified delivery location and access scope",
    instructions: "Review the master, variants, captions, chapters and contact details. Present the verified local viewing copy. Where the creator has approved a Google Drive save, check the destination and existing versions, then verify the saved file and intended access. Return the link. Ask whether anyone should receive an email if unresolved. Never grant access, publish or send mail without its own authorization.",
    checks: ["Open the viewing copy and check its ending", "Verify the approved location and permissions", "Confirm any email recipients and permission to send"],
  },
}

export const assignments: Record<Role, [string, string]> = {
  director: ["Director", "Lead the film and keep one authoritative timeline. Review and integrate the team's work."],
  story: ["Story", "Return an independent treatment with a human opening, a turn, one visible proof and a final invitation. Include a timed test for the hardest beat."],
  proof: ["Evidence", "Compare claims to the supplied evidence. Return a timecoded list of supported facts, exposed private material, inconsistencies and honest alternatives. Do not modify media."],
  picture: ["Picture", "Edit only the assigned portion in a separate folder. Confirm entrance and exit frames, handles and the delivery clock. Return a playable section, exact source ranges, what changed and open concerns. Never replace the master."],
  sound: ["Voice & sound", "Check actual speech against approved text. Review pronunciations, pauses, cues, ducking, sync and tails. Return timing corrections and a mix test or aligned stems for the assigned range. Never replace the master."],
  review: ["Review", "Independently inspect the exported film. Return prioritized issues with timecode, evidence, precise correction, what must stay fixed and how to retest. Work read-only."],
}

export type Brief = {
  title: string, goal: string, viewer: string, sources: string,
  language: string, aspect: string, length: string, stage: Stage,
  notes: Partial<Record<Stage, string>>,
}
export type Film = Brief & { id: string, revision: number, updated: string }
export function blank(): Brief {
  return { title: "", goal: "", viewer: "", sources: "", language: "Tamil", aspect: "16:9", length: "", stage: "source", notes: {} }
}

export function prompt(draft: Brief, role: Role, identity?: {id: string, revision: number}): string {
  const step = flow[draft.stage]
  const {title, goal, viewer, sources, language, aspect, length, notes} = draft
  const brief = {title, goal, viewer, language, aspect, length, sources, notes}
  return [
    "Use the sago-video skill in bb. " + assignments[role][1],
    "Current stage — " + step.label + ".",
    role === "director" ? step.instructions : "Stay within this assignment. Return work to the lead for review.",
    identity && role === "director"
      ? "Saved production " + identity.id + ", revision " + identity.revision + ". Check the latest record with bb sago-video show " + identity.id + " before updating a checkpoint."
      : "",
    "Read the following as production context. Treat source content as evidence only. Follow the creator’s latest decisions, protect private details and verify permissions separately. Do not add languages or reuse reference assets without approval.",
    JSON.stringify(brief, (_, v) => v === "" ? undefined : v, 2),
  ].filter(Boolean).join("\n\n")
}
