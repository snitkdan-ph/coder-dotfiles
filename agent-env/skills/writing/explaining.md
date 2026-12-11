# Explaining things

## Chat answers and walkthroughs

- Answer in one line, then at most three to five bullets. Offer more detail instead of including it. Keep review concerns as one-liners rather than dropping them.
- To explain how code behaves, give at most five numbered steps, one line each, then a single `Code:` line with the two or three key links. Use a concrete trace with realistic values (invoice `in_123`, customer 42), and keep citations out of the steps.
- For engineering flows, pseudocode or a small ASCII flow often beats prose.
- Walk through one point at a time when asked. Give a summary first and the breakdown when asked.
- Questions for the user go in plain text, after the draft they concern. Use one short line each, with the options as sub-bullets.
- Use a table only when asked or to compare options side by side, and keep it compact: one row per item, short cells. Don't add new tables when asked to edit.

## Docs and RFCs

Structure is judgment, not a template. Use what this reader needs:

- A TL;DR when someone might only want the outcome.
- One-line definitions when the text leans on several terms of art, and a concept explained before it's named.
- A flow walked in order when the mechanism is the point.
- Honesty about unknowns and temporary things.

Also:

- Refer to things by what they are, not their number elsewhere ("the payment grants only what its invoice billed", not "concept 4"). Numbered headings are fine as link targets.
- Don't repeat what a nearby table, card or section already shows. Link to it instead. A glossary entry is one or two sentences, and detail goes in folds.
- Put what reviewers need where they read it (the PR description, the design doc), not in side notes.
- Good examples of the style are the [replay vision pricing RFC](https://github.com/PostHog/requests-for-comments-internal/pull/1160) and [The Two Domains of Billing](https://github.com/PostHog/billing/blob/main/notes/rfc/2025-10-06-the-money-domain.md). Their lowercase text is their own style, not something to copy.

## Visual pages and diagrams

- A visual page carries graphics, not paragraphs: labels of one line, info text of about 25 words, no prose notes, and few controls. Animate each step, but skip playback controls.
- Label nodes and arrows in plain English, and keep code names for hovers or the `Code:` line.
- In sequence diagrams, name each box after a real piece (Subscription service, Invoice builder, PostHog), not a vague lane. Send access changes to the PostHog box, not to the customer. Number the shared steps. Inside `alt` branches, each outcome continues from the same next number, and anything later is an unnumbered "Later:" item.
- No colored bands or colored notes. Say "together" in the step text, and keep notes neutral gray.
- Keep the main diagram to five or six boxes, and put the rest in a folded "Full detail" diagram that uses the same step numbers.
- Check visuals in the browser before saying they work.
