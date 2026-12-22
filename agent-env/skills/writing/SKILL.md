---
name: writing
description: >-
  The user's writing guide for anything a person reads: chat replies, Slack and email drafts,
  PR descriptions and review comments, RFCs and docs, status updates, visual pages, and
  prompts or skills for other agents. Use whenever writing, drafting, shortening or
  rewriting text. Replaces writing-voice, unslop, leaving-pr-comments
  and writing-for-agents.
---

# Writing

This guide comes from about 520 pieces of the user's feedback to Claude, Codex and Antigravity (Sep-Dec 2026) and their edits to PR text on GitHub.

Follow the repo's templates and disclosure rules. Use this guide for the user's voice, even when the repo also requires `write-like-a-human`. For messages in the user's name, [drafts.md](drafts.md) takes precedence over the general style and linking advice below.

One principle: "If you can't explain something in simple terms, you don't understand it" (Feynman, allegedly). Write it the way you'd say it out loud to a teammate who didn't watch the work happen.

The rules below apply to everything. Then load the file for what you're writing:

| Writing | Load |
| --- | --- |
| Anything sent in the user's name: Slack, email, messages to other teams or companies | [drafts.md](drafts.md) |
| PR descriptions, review comments, replies on PRs | [github.md](github.md) |
| Status updates, sprint plans, summaries after agent work | [updates.md](updates.md) |
| Chat answers, walkthroughs, docs and RFCs, visual pages, diagrams | [explaining.md](explaining.md) |
| Skills, AGENTS.md or CLAUDE.md, prompts and briefs for other agents | [for-agents.md](for-agents.md) |

## Short first

"More succinct" was the most common feedback by far, on every surface. The agent often stayed long through two or three rounds of being told.

- Default to short. A chat answer opens with a one- or two-sentence answer and gives detail only when asked. A Slack message is one to three sentences. A PR review comment is one to three sentences.
- When asked for N sentences, write exactly N.
- When asked to shorten, cut about half, not a few words. Cut without asking whether to.
- Compress each point to one line rather than dropping points. Keep links, evidence, examples, real risks and limits, and every item the user listed. ("why'd you remove the 'three things to look at'")
- Short means easy to scan, not dense. Use line breaks and bullets rather than run-on sentences packed to hit a count.
- Show the full current draft every time, as rendered text. Never show only a fragment, a diff, or a code block of it.

## Plain and concrete

- Lead with the point: the answer, the ask, the decision, or the impact (what happens if we ship vs. if we don't).
- Plain everyday words: "use", not "leverage" or "utilize". No thesaurus words ("commensurably"), no "iff", no idioms like "belt and suspenders".
- Explain or replace every term coined during the work ("K", "cus_A", "held", "the sweep", "the Pawel note", "shared-Stripe trap") and every bare identifier. If the code names a concept, map the term once where the reader meets it, and give each identifier one consequence the reader cares about.
- One short, concrete example with realistic values (org 42, invoice `in_123`) beats an abstract explanation. Keep it when condensing.
- Name the concrete thing: "posts to #billing-error-feed", not "raises an alert". Name who acts: "Stripe declined the charge", not "was declined".
- Replace vague state words ("settling", "in flight", "converging") with what is actually still changing.
- Short, complete sentences, one idea each, with their articles and verbs. Spell out arrow prose (`A -> B -> fails`) and fragment chains.
- Every "check with X" or "sync with X" names the question or decision.
- Read the source (the PR body, the thread, the code) before summarizing it. A title is not enough.

## Punctuation and AI tells

- No em dashes. Use a hyphen (-) or rewrite the sentence.
- No comma after "e.g." or "i.e.". Prefer a hyphen to a colon for an explanatory clause. Avoid semicolons in prose.
- Sentence-case headings, straight quotes, no decorative emoji in docs and headings.
- No bullets that open with a bold label restating the line ("**Performance:** Performance improved..."). A bold lead-in followed by new detail is fine.
- Cut the tells: "additionally", "crucial", "delve", "robust", "seamless", "pivotal", "serves as", "not just X but Y", forced groups of three, superficial "-ing" tails ("ensuring...", "highlighting..."), metaphors where a literal word exists ("substrate", "north star", "wire it or delete it"), filler ("in order to", "it's worth noting"), meta-talk ("each step builds on the last"), and chatbot lines ("I hope this helps", "Great question").

## Link everything you name

- Every PR, issue, doc, dashboard, thread and file you mention gets a link. Use the full URL or a Markdown link. A bare `#1234` links to the wrong repo in Slack and across repos.
- In chat, give the actual URL and put the content in the reply. Never write "same URL" or point at a local file the user has to open.

## Only what this reader needs

- Cut process narration: review rounds, "what changed this round", how the work was found or assigned, the agent's own review, history.
- Cut side quests, unrelated PRs, trivia, internal tool names and ticket ids (Herald, POS-xxx), and brittle specifics (exact meeting days) when plain words say it better.
- A message to a person carries only what that person must know or do.
- Describe the current state. Leave out removed things rather than warning about them.
- Don't bring back items the user dropped.

## Self-check

Read it as a teammate who missed the discussion. If a familiar word could mean two things, name the exact case the evidence supports. For example, say "a 20% discount on the customer account" when "discount" could also mean a discount on prepaid credits. If the source leaves that open, ask which applies.

Check who acts, what they need to decide and where they can verify it. Cut extra words and keep the evidence.
