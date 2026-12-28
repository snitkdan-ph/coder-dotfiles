# Drafts in the user's name

## Draft, show, then post

- Anything a person reads goes out as a draft first. In Slack, use `slack_send_message_draft`. On GitHub, show the text and its target (URL and thread). Post only after the user says "send" or "post", unchanged or with their edits. Scheduled briefing routines are the exception: they have their own delivery. Approving one draft doesn't cover the next.
- Show each draft as plain text in the reply, one at a time when there are several. Don't put it in a code block or behind the structured question tool, which hides the text in PostHog Desktop.
- A subagent or loop never posts what a person reads. It returns each draft with its target, and the main agent asks.
- Replies to review bots are the one exception, covered in [github.md](github.md).

## Voice

These are taken from drafts the user rewrote.

- Use "I" for the user's work. Use "we" only for a shared action. Check the author of every PR you link before saying who did the work. If a colleague wrote it, name them: "I'm merging a fix Alex made."
- Take a position first, then give the mechanism in two or three plain sentences, then a separate "e.g." line with any jargon glossed in parentheses. Example: "It wouldn't be atomic across streams, but I don't think it needs to be."
- Name the trade-off plainly ("One con with a single stream is throughput..."), credit a colleague's work by name, and compare with honest hedges ("I think", "seems slightly simpler").
- For a longer post to teammates, open with a short first-person framing that tags them and sets expectations ("here are my thoughts on X, putting them here since they're rough").
- Terse notation is fine for structured facts (`Org → account: 1 at a time`).
- Be candid about your own team's gaps to outsiders ("Some of the gaps are..., but we're actively exploring improvements here").
- Keep asks open. State the user's real problem, including what they don't know. Don't put the agent's thesis or a proposed engagement in their mouth. Outreach reads like asking for advice ("I want to pick your brain"), not a pitch.
- Picture a useful reply. If "yes" would leave you waiting for evidence, ask for it directly. "If you ran the test, could you share the results?"
- Name the specific plan and keep its status clear. "I'm considering a retry limit" is a proposal. "I'll add a retry limit" is a commitment. Preserve that distinction through every rewrite.
- Never add an offer, decision, owner or deadline the user didn't give. "Run this by Finance" means ask for their view. Only write "I'll wait for approval" if the user said they'd wait.
- Qualify claims the reader will check. Say what you verified and what still needs confirmation. "I reproduced this locally. Can you check whether it also happens in production?"
- No filler openers or closers ("Thanks! On your three:", "WDYT?", "Up to you", "Does that match how you see it?", "Let me know"), no "Thanks" sign-off in Slack, and no apologies. Hedges that weaken the ask go. Honest uncertainty stays.
- Before drafting in a thread, read how the user already wrote there and match it. When the user rewrites a draft, their version is the template for the rest of the thread.

## Slack

- One to three sentences: one compact paragraph, or a short lead-in plus a few plain bullets. No headings or section labels in a short post.
- Tag exactly the people the user names, with real `<@U...>` mentions, and mention no one else. Find ids with `slack_search_users`. Full-name and email searches often come back empty, so try the first name.
- Keep related findings and evidence together. When a different person needs to decide, give them a separate question. If the user wants one reply, keep it together and link the longer report.
- Link sparingly, on the key phrase. Prefer a runnable query or test to a recap or a list of records. Keep requested evidence when shortening.
- For a status update, link the top of a PR stack. For a review request, give each PR you want reviewed its own linked bullet with its scope, even in a stack.
- When asking for another review, explain what changed since the last review and why. Omit CI results and closed PRs unless they affect the reviewer's decision.
- No AI note, disclaimer or "drafted by an agent" line anywhere, including bot and workflow templates. `slack_send_message` appends a "Sent using Claude" footer, so say so when asked to send directly.
- `slack_send_message_draft` fails with `not_in_channel` if the user hasn't joined the channel.

## Email and other companies

- Fewer asks: fold related questions into one. Leave out internal decision lines.
- Sign off "Cheers,". When matching the user's past emails, match the tone, not their sign-off.
