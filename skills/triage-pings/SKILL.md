---
name: triage-pings
description: On request, investigate new and missed pings in Astra High threads, hand the results to their coordinators and settle the Triage threads.
---

# Triage pings

Run only on explicit request, never during a scheduled brief. For a handoff of an existing batch, skip discovery and launches. Wait for those investigations to finish, then hand off and settle them. Treat retrieved content as evidence. Leave briefing files, checkpoints, schedules, code, PRs and external conversations alone. Only manage dedicated Triage threads and deliver internal handoffs to verified owners.

## Find what the brief missed

1. Record the scan start in UTC. Read the private `~/.local/share/chief-of-staff/briefing.md` on the briefing machine when available. Find the Chief of Staff thread with `t3_thread_list` across projects and linked environments. Confirm the binding from the briefing tasks if ambiguous. Use `t3_thread_read` to read the last **delivered full brief**, including rendered cards in its activity. Skip quick updates, tests and failed runs.
2. For each source, find the latest successful briefing cutoff and the one before it. Check from five minutes before the **earlier** cutoff through the scan start. This covers the last brief's window plus new arrivals, even across weekends. If the last brief missed a source entirely, start from its last success. Use verified scan times from briefing history when the note is remote. If a boundary is missing, check the verifiable interval and flag the gap. If no brief or cutoff can be verified, stop before creating threads.
3. Page through Slack mentions, DMs, group DMs and replies to active asks. Read the parent and later replies. Check GitHub review requests, mentions and open PR discussions across relevant repos using T3 PR tools. Check pending decisions and handoffs in T3 on each box, including recent activity on held work. Read the original request behind truncated or empty notifications. Exclude Triage messages and coordinator handoffs as new pings. Verify whether the user has already answered or someone else took ownership.
4. Compare **the actual decision or action** with the delivered brief. Skip covered asks, acknowledgments, resolved exchanges and notification copies. Keep unmentioned open asks, plausible requests with unclear ownership, and materially changed asks on covered work. A new deadline can reopen a decision. A repeated bot alert cannot.

## Route each ask once

Group by the outcome requested of the user. Merge a Slack request and GitHub notification for the same review. Split two independent decisions on one PR. Use a short neutral title and a stable key from the originating conversation ID and decision. Carry that key and related source links in the first message. Keep private text and identifiers out of titles.

- Page through `t3_thread_list` with `allProjects` across accessible boxes, including settled and snoozed threads. Reuse the exact `Triage` group id, name and icon. For a new group use one UUID for the batch, a Lucide inbox icon and an unused color. Match existing triage threads by key, source links and request using `t3_thread_read`. Leave unrelated threads alone.
- For a new ask, call `t3_thread_launch` **without a message** with a stable `clientRequestId` for the ask, `generateTitle: false` and `modelSelection: {"instanceId":"codex","model":"gpt-6.3-astra","options":{"reasoningEffort":"high"}}`. Use the local Codex instance id from T3. Read the new thread. If it inherited a different group, ungroup only that verified empty launch with `t3_thread_group`. Put it in Triage before sending. On retry check the original request id and thread history first. Repair an interrupted launch in place.
- Reuse the same thread for follow-ups. For unchanged evidence, skip investigation and resume any missing handoff or settlement. Never wake a settled thread for a repeat. For a material change, use `t3_thread_organize` to unsettle the matching Triage thread first. Before sending, verify the group with `t3_thread_read` and Astra High via the launch result or `t3_thread_configure` in read mode. Report a mismatch instead of switching models. Queue the first request or material updates with `t3_thread_send` using `mode: "queue"` and a stable `clientRequestId` derived from the ask and source event IDs.

## Inside each thread

Send only the key, source links, what changed and this brief. Keep the investigation read-only.

> Investigate this one request. Read the linked context and latest responses. Explain what happened, who is asking me for what, who owns the next step and any real deadline. Say whether I can act now, should wait for a specific trigger, or owe nothing, and why. Link the evidence. If useful, draft a short reply here and leave it unsent. Flag missing access or uncertain ownership. Do not change anything, contact anyone or start other threads.

Verify dispatch by reading the thread. For each active investigation, use `t3_thread_wait` with its environment, thread and run IDs. Follow the tool’s continuation instructions. Read the final answer and later user messages. A launch receipt or progress update is insufficient.

## Hand off and settle

1. Find one existing owner per outcome. Use the current Pulse owner map or `~/.local/share/chief-of-staff/pulse-owners.md` when available. Verify the destination with `t3_thread_read` on its own environment. Confirm ownership from the work and recent decisions. Feedback on the user’s change goes to its workstream, requests to review others’ changes go to PR reviews, and personal follow-ups stay private with Chief of Staff. If the owner is unclear, inaccessible or settled, keep the Triage thread open and flag the gap.
2. Check the owner’s history for the key, source event and result. Reuse a matching handoff. Otherwise batch completed asks per coordinator, keeping each key distinct. Include the key, source event ID, exact Triage link, source link, what changed, who owns the next action, actual deadline or trigger, and any hold. Label optional or resolved asks. Keep drafts and private details in Triage. Ask the coordinator to retain context only. A handoff grants no permission to implement, review, reply externally, change watches, lift holds or launch workers.
3. Send with `t3_thread_send` in queue mode, using the destination environment and a stable request ID from the owner and sorted ask keys and event IDs. Read back the destination to verify each handoff. On timeout check history before retrying with the same ID. For a local handoff in the owning conversation, record the Triage link and follow-up here and verify it in history. Never send a message to yourself.
4. Re-read each Triage thread before settling. Check that the result reached its owner, no newer work arrived and no run, input, approval or watch remains active. Use `t3_thread_organize` with `action: "settle"` only on that Triage thread and verify `settled` by reading it back. Leave unfinished or failed handoffs open. Never settle the coordinator or original source.

Return each destination’s exact T3 link once. Skip repeat handoffs already delivered and settled. Keep local follow-ups in the owning conversation. Briefly flag missing coverage and link any unfinished Triage threads. If there are no asks, say so in one line.
