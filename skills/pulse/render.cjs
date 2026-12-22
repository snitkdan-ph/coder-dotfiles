// Read one pulse as JSON on stdin. Keep all thread content out of scripts and styles.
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
header,
nav,
summary,
.line,
.status,
.tick,
.time {
  display: flex;
  align-items: center;
}
header,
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
nav {
  background: var(--muted);
  border: 1px solid var(--border);
  padding: 3px;
  border-radius: 18px;
}
button {
  font: inherit;
  cursor: pointer;
  border-radius: 15px;
  border: 0;
  padding: 4px 11px;
  background: none;
  color: inherit;
  font-weight: 550;
}
button[aria-pressed="true"] {
  background: var(--card);
  color: var(--foreground);
  box-shadow: 0 1px 3px #0002;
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
.entry {
  display: flex;
  align-items: center;
  gap: 6px;
}
.entry:has(details[open]) {
  align-items: flex-start;
}
.entry details {
  flex: 1;
  min-width: 0;
}
.check {
  cursor: pointer;
  display: grid;
  place-items: center;
  width: 28px;
  min-height: 44px;
}
.row:has(details[open]) .check {
  margin-top: 10px;
}
.check input {
  width: 17px;
  height: 17px;
  margin: 0;
  cursor: pointer;
  accent-color: var(--success);
}
.checked {
  background: var(--muted);
  border-radius: var(--radius);
  padding: 6px 12px;
  margin-bottom: 12px;
  font-size: 12px;
  color: var(--soft);
}
.checked summary {
  gap: 8px;
  min-height: 32px;
  padding: 0;
}
.checked .name {
  font-size: 13px;
  color: var(--foreground);
}
.checked label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  min-height: 34px;
  text-decoration: line-through;
}
.checked input {
  accent-color: var(--success);
}
.checked button {
  background: var(--card);
  color: var(--foreground);
  border: 1px solid var(--border);
}
.checked textarea {
  margin-top: 6px;
  width: 100%;
  background: var(--background);
  color: var(--foreground);
  font: inherit;
  border: 1px solid var(--border);
}
[hidden] {
  display: none !important;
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
.art .thin,
.simple .art svg:first-child {
  display: none;
}
.simple .art .thin {
  display: block;
  width: 23px;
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
h3 {
  font-weight: 600;
  font-size: 12px;
  margin: 18px 0 3px;
  color: var(--soft);
  letter-spacing: 0.02em;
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
nav {
  flex-shrink: 0;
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
button:focus-visible,
input:focus-visible,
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
  const thin = {
    credit: "M3 7h18v12H3zM3 11h18M6 15h4",
    mountain: "M2 20 12 4l10 16ZM8 11l4 3 4-3",
    receipt: "M5 21V3h14v18l-4-2-3 2-3-2zM9 8h6m-6 5h4",
    clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l4 2",
    code: "M7 6l-5 6 5 6M17 6l5 6-5 6M14 4l-4 16",
    lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 15v2",
    binoculars: "M2 12Q12 -2 22 12Q12 26 2 12M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  }
  assert(Object.hasOwn(shape, name), "Unknown pulse icon")
  return `<span class="art" aria-hidden="true"><svg viewBox="0 0 44 44" fill="none" stroke="${ink}" stroke-width="2.15" stroke-linecap="round" stroke-linejoin="round">${shape[name]}</svg><svg class="thin" viewBox="0 0 24 24" stroke="currentColor" stroke-linejoin="round" stroke-width="1.7" stroke-linecap="round" fill="none"><path d="${thin[name]}"/></svg></span>`
}

const chevron =
  '<svg aria-hidden="true" class="chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m6 3 5 5-5 5"/></svg>'
const clock =
  '<svg viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.4" fill="none"><circle cx="8" cy="8" r="6.4"/><path d="M8 4v4l3 2"/></svg>'
const tick =
  '<span class="tick"><svg width="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"><circle cx="9" cy="9" r="7.4"/><path d="m5.5 9 2.4 2.5 4.6-5"/></svg></span>'

const statuses = {
  urgent: ["Time-sensitive", "warning"],
  decision: ["Your turn", "warning"],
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

// T3 owns the attachment ID and session state. The sandbox only exchanges row positions.
function checklist() {
  const tray = document.querySelector(".checked")
  const restore = tray.querySelector(".restore")
  const copy = tray.querySelector("button")
  const reply = tray.querySelector("textarea")
  const heading = document.querySelector("h3")
  const selected = new Map()
  const entries = document.querySelectorAll(".entry")
  const pending = new Set()
  let connected = false

  function save(index) {
    if (index >= 1000) return
    if (!connected) {
      pending.add(index)
      return
    }
    window.parent.postMessage({ type: "t3:pulse:check:v1", index, checked: selected.has(entries[index]) }, "*")
  }

  function refresh() {
    tray.hidden = selected.size === 0
    tray.querySelector(".count").textContent = String(selected.size)
    if (heading) heading.hidden = !document.querySelector(".entry.row:not([hidden])")
    reply.value = "Pulse hide " + JSON.stringify([...selected.values()])
    reply.hidden = true
    copy.textContent = "Copy reply"
  }

  function check(index) {
    const entry = entries[index]
    const input = entry.querySelector("input")
    const title = entry.querySelector(".name").textContent
    const label = document.createElement("label")
    const undo = document.createElement("input")
    undo.type = "checkbox"
    undo.checked = true
    undo.setAttribute("aria-label", "Restore " + title)
    label.append(undo, title)
    restore.append(label)
    selected.set(entry, title)
    input.checked = true
    entry.hidden = true
    undo.onchange = () => {
      selected.delete(entry)
      input.checked = false
      entry.hidden = false
      label.remove()
      refresh()
      save(index)
      input.focus({ preventScroll: true })
    }
  }

  for (const [index, entry] of entries.entries()) {
    const input = entry.querySelector("input")
    input.onchange = () => {
      if (!input.checked) return
      const focusTray = input.matches(":focus-visible")
      check(index)
      refresh()
      save(index)
      if (focusTray) tray.querySelector("summary").focus({ preventScroll: true })
    }
  }

  function restoreChecks({ source, data }) {
    if (source !== window.parent || data?.type !== "t3:pulse:restore:v1") return
    const { checked } = data
    if (!Array.isArray(checked) || checked.length > 1000) return
    const limit = Math.min(1000, entries.length)
    if (!checked.every(i => Number.isInteger(i) && i >= 0 && i < limit)) return
    window.removeEventListener("message", restoreChecks)
    connected = true
    // A click or undo before the host finishes loading wins over its snapshot.
    for (const index of new Set(checked)) {
      if (!pending.has(index)) check(index)
    }
    for (const index of pending) save(index)
    pending.clear()
    tray.querySelector(".scope").textContent = "For future pulses, paste this reply in chat."
    refresh()
  }
  if (window.parent !== window) window.addEventListener("message", restoreChecks)

  copy.onclick = () => {
    // The frame may not have clipboard permission. Leave the text selected for manual copy.
    reply.hidden = false
    reply.select()
    try {
      if (document.execCommand("copy")) {
        reply.hidden = true
        copy.textContent = "Copied"
        copy.focus()
        return
      }
    } catch {}
    copy.textContent = "Select reply"
  }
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
    return `<div class="entry ${status === "urgent" ? "urgent" : "row"}">
    <label class="check"><input type="checkbox" autocomplete="off" aria-label="Check off ${escape(title)}"></label>
    <details>
    <summary>
      ${art(icon)}
      <span class="copy">
        <span class="line">
          <span class="name">${escape(title)}</span>
          <span class="status" style="--tone:var(--${tone})">${label}</span>
        </span>
        <span class="desc">${escape(action)}</span>
        ${time ? `<span class="time">${clock}${escape(time)}</span>` : ""}
      </span>
      ${chevron}
    </summary>
    <div class="more">${context ? escape(context) + " " : ""}Continue in thread ${ownerNumber(threads)} below.</div>
    </details>
  </div>`
  }

  const urgent = open.filter((item) => item.status === "urgent")
  const work = open.filter((item) => item.status !== "urgent")
  const rows = urgent.map(row).join("") + (work.length ? "<h3>Workstreams</h3>" : "") + work.map(row).join("")
  const checked = `<section class="checked" hidden>
    <details>
      <summary>${tick}<span class="name">Checked off</span><span class="count" aria-live="polite"></span>${chevron}</summary>
      <div class="restore"></div>
    </details>
    <div class="line">
      <span class="scope">Checks reset when you leave. Paste this reply in chat to keep them hidden.</span>
      <button type="button">Copy reply</button>
    </div>
    <textarea readonly hidden aria-label="Reply to hide checked items in future pulses"></textarea>
  </section>`
  const completed = finished.map(
    (item) => `<li>${escape(item.result)} · Thread ${ownerNumber(item.threads)}</li>`,
  )
  const toggle = `<nav aria-label="Icon style">
    <button aria-pressed="true">Pals</button>
    <button aria-pressed="false">Line</button>
  </nav>`
  const done = `<details class="done">
    <summary>${tick}<span class="name">Finished ${first ? "in the last 24 hours" : "since last check"}</span>
      <span class="count">${completed.length}</span>${chevron}
    </summary>
    <ul>${completed.join("")}</ul>
  </details>`
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>${styles}</style>
</head>
<body>
  <header><div><b>${escape(when)}</b>${escape(boxes)}</div>${open.length ? toggle : ""}</header>
  ${open.length ? checked : ""}
  ${rows}
  ${completed.length ? done : ""}
  <script>
    const buttons = document.querySelectorAll('nav button')
    buttons.forEach((button, index) => {
      button.onclick = () => {
        document.body.classList.toggle('simple', index === 1)
        buttons.forEach(other => other.setAttribute('aria-pressed', other === button))
      }
    })
    ${open.length ? ";(" + checklist.toString() + ")()" : ""}
  </script>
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
