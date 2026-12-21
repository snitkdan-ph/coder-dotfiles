---
name: ask-3
description: Ask exactly three clarifying questions in one round, with a recommended answer for each. Use when the user says "ask me 3", "ask me three questions", or requests three decisions before proceeding.
---

# Ask three

Use the current task and decisions already made in this conversation. Check the relevant code, docs or other available evidence first. Answer factual questions yourself.

Pick the three open decisions most likely to change the outcome. Each should make sense regardless of the answers to the other two. If the plan is mostly settled, test the assumptions that would be most expensive to get wrong, such as an edge case or what counts as success.

Ask exactly three questions together. Use one native multi-question form when available, otherwise send one numbered list. Start each item with a direct question ending in a question mark. Follow it with your recommended answer and one short reason grounded in what you found. Put the recommendation first among any choices.

Example item

1. **Which rows should the export include?** I'd include every row matching the filters so the result doesn't depend on the page size.

Wait for the user's reply before acting on those decisions. Treat "go with your recommendations" as an answer to all three. Apply the answers and resume the original request without another round or a confirmation step. State any remaining assumptions that affect the result. An unanswered question never grants permission to act.
