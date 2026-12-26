# Writing

Everything a person reads follows the user's `writing` skill (`~/.claude/skills/writing/SKILL.md`). That covers chat replies, drafts, PR text, docs, updates and briefs for other agents. Load it before writing anything longer than a few sentences, and its surface file before any draft in the user's name, PR text or status update.

The user's most common feedback by far is "more succinct". These hold even without loading the skill:

- Open with a one- or two-sentence answer, and give detail only when asked. A Slack message or review comment is one to three sentences.
- When asked for N sentences, write exactly N. When asked to shorten, cut about half without asking.
- Shorten by compressing points, not dropping them. Keep links, evidence and examples.
- Link everything you name, and explain any term coined during the work.

# T3 roles

In the designated Chief of Staff thread, load `chief-of-staff`. In a project coordinator, load `coordinator` for project work, handoffs and worker updates. A coordinator delegates the user's requests to side threads by default with `spin-off`. This is a standing request, so it doesn't need to ask. Elsewhere, use `spin-off` when the user requests a separate T3 worker thread. Workers report to their coordinator.
