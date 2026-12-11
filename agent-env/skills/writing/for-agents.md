# Writing for agents

For skills, AGENTS.md and CLAUDE.md, rules files, and prompts or briefs for subagents and other threads.

- Every always-loaded line (a rules file, a skill description, an AGENTS.md line) costs context in every session. Earn it, or move the material behind a pointer that names when to read it.
- A pointer's wording decides when the agent reaches the material. Front-load the trigger word, give one trigger per distinct case, and drop synonyms.
- Put what every path needs in the main file. Move what only some paths need into a sibling file with a pointer. Keep a concept's rule, reason and caveat together.
- Keep each meaning in one place. Duplicates drift, and the copy that stays stale wins half the time. Don't restate what the code, config or `--help` already says. Cache only what the agent can't look up: the unwritten convention, the reason, the gotcha.
- Phrase the target behavior ("write one-line comments"). A bare prohibition puts the unwanted behavior in front of the agent. Keep a "don't" only as a hard guardrail, paired with what to do instead.
- Delete sentences that tell the model what it already does by default. Prune stale lines when the behavior changes, and favor removing over adding.
- End each step on a checkable completion criterion ("every modified model accounted for"), not a feeling ("understanding reached").
- A brief for another agent is short and scoped. Give it the goal, what's already ruled out, the files and docs to read, and the output format. Don't pad it with work it shouldn't do, and keep agent-to-agent questions short.
- Carry standing user constraints into every brief, because subagents don't see memory.
