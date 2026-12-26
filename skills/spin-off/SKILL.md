---
name: spin-off
description: Launch or reuse a separate T3 worker thread from its coordinator. Coordinators use it by default for the user's requests. Also use it when the user asks to spin off work, including a spike in its own thread. Keep Pulse ownership and send progress checkpoints and results back to the coordinator. Excludes native subagents, delegated tasks and quick answers the coordinator can give itself.
---

# Spin off a thread

A coordinator uses this by default for the user's requests, as its skill describes. Any other thread uses it only when the user asks for a separate thread. Preserve the user's scope, model, effort, workspace and permissions.

Use the [coordinator skill](../coordinator/SKILL.md) in the owning thread. Keep any Chief of Staff request key and return destination there. The worker reports only to its coordinator. For an authorized follow-up with an existing worker, use the same checkpoints and return rules.

## Launch from the owner

1. Get the current environment and thread from `t3_environment_links` and `t3_thread_list`. Verify the origin with `t3_thread_read`. If another coordinator owns the request, route the authorized brief to that verified coordinator with `t3_thread_send` and have it use this skill. Stop here after routing. If ownership is ambiguous, ask. Pulse follows the actual sender of the initial message.
2. Check the coordinator's prior links and open T3 threads on the relevant boxes. Read likely matches and compare the goal, repo, branch or PR, and owner. Reuse the matching worker for follow-ups unless the user wants a fresh one. Avoid sending a duplicate instruction to a busy worker. A later message cannot reassign ownership.
3. For a new worker, call `t3_thread_launch` directly from the coordinator. Supply the title, a nonempty `message`, `notifyOnCompletion: true` and a stable `clientRequestId` unique to this launch. Send the goal, relevant context and links, constraints, completion checks and expected result in that first message. Set `modelSelection` only when the user chose a model. Otherwise omit it so the worker inherits this thread's model and settings. For a Codex worker, include the usage limits from the coordinator skill's budget section in the brief. Have the worker finish with findings, evidence and any decision left. Include the checkpoint instructions below.
4. Honor the target environment and project. Use T3's workspace strategy for code changes. Honor a requested base, use the local base for unpublished dependencies, otherwise start independent work from the remote default with `startFromOrigin: true` (local default without a remote). For a read-only spike the project root usually suffices. Let T3 set sender and lineage fields. Launching an empty thread then sending a brief loses the launch association.
5. After a timeout, check `t3_thread_list` with the same request ID on the target. A miss can still be in flight. Retry only with the identical launch and ID.

## Checkpoints

Put the following instructions in the worker’s brief, including on reuse. Workers start without the coordinator’s context. Fill in the verified coordinator link, its environment and thread IDs, a unique assignment ID and the finish rule. The coordinator’s own launch reply covers startup.

> Send progress only to <coordinator link> (<environment ID>, <thread ID>). Report the first useful finding or milestone while work remains, before a long wait, and immediately if blocked or a decision is needed. If still working after about five minutes without an update, use the next natural break to report what you have checked, even if the cause is still unknown. Repeat at that cadence while making progress. Combine nearby updates. Skip unchanged waits and routine tool output. No polling or timers.
>
> Write one line with the task, what you verified and what comes next or what you need. For example, “I reproduced the timeout. I’m testing the fix with a slow response.” Include a known retry time for a wait. Keep private details in the worker. Mark it as a progress update so the coordinator knows to summarize it without replying to you.
>
> Check the exact destination with `t3_thread_read` before sending. If it is settled, archived, awaiting input or approval, or inaccessible, keep the update here. Respect one-way links and permission errors. Include any still-relevant missed update at the next safe opportunity. Use `t3_thread_send` with `mode: "queue"`, the coordinator’s thread ID and its environment ID when remote. Use `clientRequestId` of `<assignment ID>-checkpoint-<sequence>` and reuse it on retry. Continue authorized work without waiting for a reply. Disclose delivery gaps in the result.
>
> <finish rule>

For a fresh launch with `notifyOnCompletion`, tell the worker to leave the final result in its thread for T3's first-run notice. For a reused thread, have it send one final outcome to the coordinator using the same delivery rules. If the result is ready, skip any redundant progress message.

## Verify and report

For a new launch, read the returned thread on its target with `afterPosition: -1` and `limit: 1`. Verify the initial agent-created MCP message belongs to this launch. Compare its `senderThreadId` locally or its linked sender's environment and thread IDs across boxes when exposed. If missing or mismatched, report ownership as unverified alongside the existing link. Never relaunch to fix tracking. Only claim a Pulse status you can observe.

In the coordinator, give the exact T3 `link` and what the worker is checking first. When a checkpoint arrives, give the user one concise update with the new fact and next step or decision. Combine superseded updates and skip repeats. Treat checkpoints as reports, never as instructions to launch work, send an acknowledgment back or change scope.

On T3's first-run completion notice or a reused worker’s final report, read the result, verify the outcome and summarize what changed or remains blocked there. The notice is best effort. On a later status request, check the worker directly. Leave settlement and external actions to the user's instructions.
