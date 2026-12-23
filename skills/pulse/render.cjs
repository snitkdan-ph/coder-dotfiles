// Read one pulse as JSON on stdin. Use native details for expansion and Pals for workstreams.
const { readFileSync } = require("node:fs")
const { strict: assert } = require("node:assert")

const styles = `/* css */
* {
  box-sizing: border-box;
}
body {
  margin: 0;
  font: 14px/1.4 var(--font-sans);
  color: var(--foreground);
}
summary,
.line,
.status,
.tick,
.time {
  display: flex;
  align-items: center;
}
.line {
  justify-content: space-between;
  gap: 8px;
}
header {
  margin: 0 0 13px;
  font-size: 12px;
  color: var(--soft);
}
header b {
  color: var(--foreground);
  margin-right: 8px;
}
.tabs {
  display: flex;
  gap: 4px;
  padding: 4px;
  margin-bottom: 12px;
  background: var(--muted);
  border-radius: var(--radius);
}
.tabs label {
  flex: 1;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--soft);
  cursor: pointer;
  border-radius: calc(var(--radius) - 2px);
}
.tabs input {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  margin: 0;
  cursor: pointer;
}
.tabs label:has(:checked) {
  background: color-mix(in srgb, var(--info) 9%, var(--card));
  color: var(--foreground);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--info) 30%, transparent);
}
.tabs label:has(:checked) .count {
  background: color-mix(in srgb, var(--info) 18%, transparent);
}
.tabs label:has(:focus-visible) {
  outline: 2px solid var(--ring);
}
.tabs:has([value="turn"]:checked) ~ #rest,
.tabs:has([value="rest"]:checked) ~ #turn {
  display: none;
}
.empty {
  color: var(--soft);
  font-size: 13px;
  padding: 10px 2px;
}
summary {
  list-style: none;
  cursor: pointer;
  gap: 12px;
  min-height: 64px;
  padding: 10px 2px;
}
summary::-webkit-details-marker {
  display: none;
}
.row {
  border-bottom: 1px solid var(--border);
}
summary:hover .name {
  text-decoration: underline;
  text-underline-offset: 3px;
}
.art {
  width: 38px;
  display: grid;
  place-items: center;
  flex: none;
}
.art svg {
  width: 100%;
}
.copy {
  flex: 1;
  min-width: 0;
}
.name {
  font-weight: 620;
  font-size: 14px;
}
.desc,
.more,
.done,
.time {
  font-size: 13px;
  color: var(--soft);
}
.desc {
  display: block;
  margin-top: 2px;
}
.status,
.tick,
.time {
  gap: 6px;
}
.status {
  font-size: 11.5px;
  font-weight: 510;
  white-space: nowrap;
  color: var(--soft);
}
.status:before {
  content: "";
  background: var(--tone);
  border-radius: 50%;
  width: 7px;
  height: 7px;
}
.chev {
  width: 15px;
  flex: none;
  color: var(--soft);
}
details[open] > summary .chev {
  transform: rotate(90deg);
}
.more {
  padding: 0 20px 12px 52px;
}
.urgent {
  background: color-mix(in srgb, var(--warning) 8%, transparent);
  border: 1px solid color-mix(in srgb, var(--warning) 36%, var(--border));
  border-radius: var(--radius);
  padding: 16px;
}
.urgent summary {
  padding: 0;
  min-height: 0;
}
.urgent .more {
  padding: 9px 8px 0 50px;
}
.urgent .desc {
  color: var(--foreground);
}
.urgent .status {
  font-weight: 600;
  color: var(--foreground);
}
.urgent .status:before {
  background: var(--warning);
}
.time {
  margin-top: 5px;
  font-size: 12px;
}
.time svg {
  width: 13px;
}
.done summary {
  min-height: 46px;
  gap: 8px;
}
.tick {
  justify-content: center;
  color: var(--success);
  width: 20px;
}
.done .chev {
  margin-left: auto;
}
.done ul {
  padding: 0 8px 0 30px;
  margin: 0;
}
.done li {
  margin: 8px 0;
}
.done li::marker {
  color: var(--success);
}
.done .name {
  font-size: 13px;
  color: var(--foreground);
}
.count {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 8px;
  background: var(--muted);
}
@media (max-width: 510px) {
  .line {
    flex-wrap: wrap;
    gap: 2px 10px;
  }
  .name {
    font-size: 13.5px;
  }
  summary {
    gap: 8px;
  }
  .art {
    width: 32px;
  }
  .urgent .art {
    width: 32px;
  }
  .more,
  .urgent .more {
    padding-left: 40px;
  }
  .desc {
    font-size: 12.5px;
  }
  header b {
    display: block;
  }
  .urgent .status {
    font-size: 11px;
  }
  .status {
    font-size: 11px;
  }
  .urgent summary {
    align-items: flex-start;
  }
  .urgent .art {
    margin-top: 6px;
  }
  .urgent .chev {
    margin: auto 0;
  }
}
:root {
  --soft: color-mix(in srgb, var(--foreground) 32%, var(--muted-foreground));
}
.urgent .time {
  color: var(--foreground);
  font-weight: 550;
}
.row .time {
  color: color-mix(in srgb, var(--info) 46%, var(--foreground));
}
body {
  overflow-wrap: anywhere;
}
.urgent + .urgent {
  margin-top: 10px;
}
.time svg {
  flex: none;
}
.line {
  flex-wrap: wrap;
  row-gap: 2px;
}
summary:focus-visible {
  outline: 2px solid var(--ring);
  outline-offset: 2px;
}
`

const art = (name) => {
  const pink = "#ff9e9f",
    gold = "#ffcc5c",
    ink = "#29263a",
    white = "#fffaf2",
    mint = "#84e4bd",
    blue = "#9dcaff",
    lilac = "#c8adff"
  const face = (x, y, w = 1) =>
    `<g transform="translate(${x} ${y}) scale(${w})" fill="${ink}" stroke="none"><ellipse cx="-5" rx="1.4" ry="2.25"/><ellipse cx="5" rx="1.4" ry="2.25"/><ellipse cx="-8" cy="2.6" rx="2" ry="1.25" fill="#f48788"/><ellipse cx="8" cy="2.6" rx="2" ry="1.25" fill="#f48788"/><path d="M-2 2q2 3 4 0" stroke="${ink}" stroke-width="1.5" fill="none"/></g>`
  const spark = (x, y) =>
    `<path transform="translate(${x} ${y})" d="M0-4Q0 0 3.5 0Q0 0 0 4Q0 0 -3.5 0Q0 0 0-4Z" fill="${gold}" stroke-width="1.5"/>`
  const shape = {
    credit: `<path fill="#ee9142" d="M6 25a16 16 0 1 0 32 0a16 16 0 1 0-32 0"/><circle cx="19" cy="23" r="16" fill="${gold}"/><path d="M8 21q2-9 12-10" stroke="${white}" stroke-width="3"/>${face(19, 23, 1.14)}${spark(36, 8)}${spark(41, 15)}`,
    mountain: `<path d="M25 16V3l11 4-11 3" fill="${pink}"/><path d="M3 36 20 10q2-3 4 0l17 26q2 3-2 3H5q-4 0-2-3Z" fill="${mint}"/><path d="M12 22l8-12q2-3 4 0l8 12-6-3-4 4-4-4Z" fill="${white}"/>${face(22, 30, 0.98)}`,
    receipt: `<g transform="rotate(-8 22 22)"><path fill="${blue}" d="M9 40V10q0-5 5-5h19v30l-4 4-5-4-5 4-5-4-5 5Z"/><path d="M14 5h20q5 0 5 8H15q1-6-1-8" fill="${white}"/>${face(21, 22, 1)}<path d="M15 30h12" stroke="${white}" stroke-dasharray="2 3"/></g>`,
    clock: `<path d="m12 36-3 4m22-4 3 4" stroke-width="4"/><path fill="${lilac}" d="M7 18Q-1 14 7 6q7-6 12 2Zm30 0q8-4 0-12-7-6-12 2Z"/><circle cx="22" cy="23.5" r="16" fill="${lilac}"/><circle cx="22" cy="23.5" r="12.3" fill="${white}" stroke-width="1.4"/><path d="M22 15v5l4-2"/>${face(22, 25)}`,
    code: `<g transform="rotate(6 22 22)"><rect x="4" y="9" width="36" height="29" rx="8" fill="#58b6bb"/><rect x="4" y="5" width="36" height="28" rx="8" fill="#a4e9ee"/><path d="m12 15-4 4 4 4m20-8 4 4-4 4" fill="none"/>${face(22, 19, 0.88)}</g>`,
    lock: `<path fill="${white}" d="M11 22V14a11 11 0 0 1 22 0v8h-6v-8a5 5 0 0 0-10 0v8Z"/><rect x="6" y="17" width="32" height="23" rx="7" fill="${pink}"/>${face(22, 27, 1.14)}<path d="M15 33h14" opacity=".22"/>`,
    binoculars: `<path d="M6 26 11 10q4-5 9 0v4h4v-4q5-5 9 0l5 16Z" fill="${blue}"/><rect x="15" y="18" width="14" height="12" rx="4" fill="${lilac}"/>${[12, 32].map((cx) => `<circle cx="${cx}" cy="26" r="10" fill="${blue}"/><circle cx="${cx}" cy="26" r="7" fill="${white}"/><circle cx="${cx + 1}" cy="26" r="3.5" fill="${ink}"/><circle cx="${cx + 2}" cy="25" r="1.4" stroke="none" fill="white"/>`).join("")}<path d="M19 34q3 4 6 0" fill="none"/>`,
  }
  assert(Object.hasOwn(shape, name), "Unknown pulse icon")
  return `<span class="art" aria-hidden="true"><svg viewBox="0 0 44 44" fill="none" stroke="${ink}" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">${shape[name]}</svg></span>`
}

const chevron =
  '<svg aria-hidden="true" class="chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m6 3 5 5-5 5"/></svg>'
const clock =
  '<svg viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.4" fill="none"><circle cx="8" cy="8" r="6.4"/><path d="M8 4v4l3 2"/></svg>'
const tick =
  '<span class="tick"><svg width="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"><circle cx="9" cy="9" r="7.4"/><path d="m5.5 9 2.4 2.5 4.6-5"/></svg></span>'

const statuses = {
  urgent: ["Time-sensitive", "warning"],
  decision: [],
  blocked: ["Blocked", "destructive"],
  running: ["Running", "info"],
  watching: ["Watching", "info"],
}

function escape(value) {
  assert(typeof value === "string" && value.trim(), "Expected nonempty pulse text")
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
}

// T3 handles thread links in chat Markdown. HTML frames only route web links.
function report({ when, boxes, open, finished, first = false }) {
  const owners = new Map()
  function ownerNumber(threads) {
    assert(Array.isArray(threads) && threads.length, "Missing T3 owner link")
    const [link] = threads
    const match = /^\[.+\]\((t3-thread:\/\/[^\s<>"()]+)\)$/u.exec(link)
    assert(match, "Expected a T3 Markdown thread link")
    const url = match[1]
    if (!owners.has(url)) owners.set(url, { number: owners.size + 1, link })
    return owners.get(url).number
  }

  function row({ title, status, icon, action, time, context, threads }) {
    assert(Object.hasOwn(statuses, status), "Unknown pulse status")
    const [label, tone] = statuses[status]
    return `<details class="${status === "urgent" ? "urgent" : "row"}">
    <summary>
      ${art(icon)}
      <span class="copy">
        <span class="line">
          <span class="name">${escape(title)}</span>
          ${label ? `<span class="status" style="--tone:var(--${tone})">${label}</span>` : ""}
        </span>
        <span class="desc">${escape(action)}</span>
        ${time ? `<span class="time">${clock}${escape(time)}</span>` : ""}
      </span>
      ${chevron}
    </summary>
    <div class="more">${context ? escape(context) + " " : ""}Continue in thread ${ownerNumber(threads)} below.</div>
  </details>`
  }

  const urgent = open.filter((item) => item.status === "urgent")
  const decisions = open.filter((item) => item.status === "decision")
  const work = open.filter((item) => item.status !== "urgent" && item.status !== "decision")
  // Assign owner numbers in display order, even when the input mixes workstreams.
  const turnRows = [...urgent, ...decisions].map(row).join("")
  const restRows = work.map(row).join("")
  const completed = finished.map(
    (item) => `<li>${escape(item.result)} · Thread ${ownerNumber(item.threads)}</li>`,
  )
  const done = `<details class="done">
    <summary>${tick}<span class="name">Finished ${first ? "in the last 24 hours" : "since last check"}</span>
      <span class="count">${completed.length}</span>${chevron}
    </summary>
    <ul>${completed.join("")}</ul>
  </details>`
  const tab = (id, title, count, active) => `<label>
    <input type="radio" name="view" value="${id}" aria-controls="${id}"${active ? " checked" : ""}>
    ${title}<span class="count">${count}</span>
  </label>`
  const tabs = `<div class="tabs" role="radiogroup" aria-label="Pulse view">
    ${tab("turn", "Your Turn", urgent.length + decisions.length, !!turnRows)}
    ${tab("rest", "The Rest", work.length + completed.length, !turnRows)}
  </div>`
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>${styles}</style>
</head>
<body>
  <header><b>${escape(when)}</b>${escape(boxes)}</header>
  ${tabs}
  <section id="turn" aria-label="Your Turn">
    ${turnRows || '<p class="empty">No actions waiting on you.</p>'}
  </section>
  <section id="rest" aria-label="The Rest">
    ${restRows}
    ${completed.length ? done : ""}
    ${!restRows && !completed.length ? '<p class="empty">No other updates.</p>' : ""}
  </section>
</body>
</html>`
  const links = Array.from(owners.values(), ({ number, link }) => `${number}. ${link}`).join("\n")
  return { html, links }
}

const render = (data) => report(data).html
if (require.main === module) {
  const result = report(JSON.parse(readFileSync(0, "utf8")))
  process.stdout.write(process.argv.includes("--report") ? JSON.stringify(result) : result.html)
}
render.report = report
module.exports = render
