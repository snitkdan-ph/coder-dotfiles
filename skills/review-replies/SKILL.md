---
name: review-replies
description: Work through PR review comments, draft replies or new inline comments, and let the user edit, skip or post each one. Also handles a named message thread. Use for drafting and triage, not for watching CI or listing PRs awaiting review.
---

# Review replies

Work through the requested comments one at a time. Draft in chat first, including for bots in this workflow. Keep code changes, thread resolution, approvals and requests for changes separate from posting a comment.

## Find what still needs an answer

Read the exact conversation, including earlier replies by the user. For PRs, use T3's `pull_request_read` with threads, comments and diff. Follow cursors and check for truncated discussions. Match comments by thread ID and target, since several discussions can share a line.

Check the claim against the current head, relevant tests and any stacked changes. A moved line can still have an open question. Skip resolved or already answered items unless asked to revisit them. Start with decisions blocking others, then follow review order.

Keep a short queue in this conversation with each target, last comment, checked commit and disposition. On resume, refresh outstanding items and keep earlier skips. Don't store private messages in files.

## Show one draft

Give the position in the queue, a link to the exact target and any evidence the user needs to judge the claim. For a new inline comment, identify the file, diff side and line. For a message, identify the audience and parent thread. If evidence is missing, flag the uncertainty before drafting.

Show the full proposed text as rendered prose. Use the user's writing skill when available. Lead with the fix and linked commit, or the reason for leaving the code alone. For a new review comment, propose a specific change and say why. Keep it to one to three sentences. Separate your notes from the text to post.

## Act on the user's next instruction

- **Edit** the current draft and show it in full again. **Skip** or **next** moves on without posting.
- **Post** or **send** authorizes only the displayed text at the displayed target. Recheck the destination, current code and latest replies immediately before sending. If the answer or target changed, show the updated draft for fresh approval. If someone already answered, skip it.
- Reply inline with `pull_request_respond` and the review thread ID. For a new inline comment use `pull_request_review` with a comment verdict and the checked diff location. Never substitute a top-level comment for a missing inline target. For other services, reply in the specified conversation.
- Confirm delivery and link the result before moving on. After an ambiguous failure, read the destination before retrying. If delivery is still uncertain, stop to avoid a duplicate.

At the end, summarize posted and skipped items and link any decisions still open.
