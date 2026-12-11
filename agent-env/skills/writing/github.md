# GitHub

## PR descriptions

- Use the repo's template. Billing's is Problem / Changes / How did you test this code?
- Problem: two or three sentences on what's wrong and what this change gets us compared with today. Ground it in the customer's report when there is one.
- Changes: a few bullets. A bold lead-in followed by new detail is fine.
- Testing: what the tests cover and what was verified for real (such as Stripe test mode). Leave out commands, pass counts and test names.
- Plain section names: Context, Trade-off, Callouts. A callout earns its place only if a reviewer must act on it, and says why it's acceptable. Never drop a real limit or risk to hit a length.
- Before/after screenshots for any visual or flow change.
- Describe the PR as it stands. No revision history, review rounds, "Fixed in this PR" or "What changed" sections, and no note of how the work was assigned.
- Link related PRs with full URLs. Leave out side-quest PRs and local notes.
- When the PR changes, update the description, and strip stale sections on PRs up the stack.
- A PR that supersedes another mirrors its title and layout and opens with "This replaces #N".

## Review comments on other people's PRs

- One point per comment, inline on the line it's about, one to three sentences.
- Open with a label (nit, suggestion, non-blocking or blocking), then the proposal ("I'd..."), then one sentence of why. Ask a question only when you don't know the answer.
- Include code only when the shape of the code is the suggestion.
- Comment only where the impact justifies it, and skip nits unless asked. Raise RFC-level design only if the user asks for it.
- Post as a COMMENT review, never "request changes".
- The user's prototype PRs are demo branches that show ideas, not work that will land.
- No callout or header naming the model.

## Replies on the user's own PRs and RFCs

- To a person: draft for approval (see [drafts.md](drafts.md)). Lead with the outcome, which is either the commit that fixes it or the reason for no change. Name the commit, file or test that proves it. One or two sentences.
- On an RFC: fact-check the claim against the code, edit the RFC and push before replying, then cite the commit. Ask open questions in the reply rather than adding them to the RFC.
- To a review bot (CodeRabbit, Greptile, Copilot, Bugbot, PostHog Review): when every comment in the thread is the bot's and you're confident, reply without approval. For a fixed finding, push the fix, then reply with the commit and one sentence, or post nothing if the bot already resolved the thread. For a rejected finding, reply with the concrete reason and evidence (the file and line that prevents it). Leave the thread open. If a person wrote in the thread, or the reply depends on an open decision, draft it for approval instead.
