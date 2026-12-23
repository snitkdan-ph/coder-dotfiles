const assert = require("node:assert/strict")
const render = require("./skills/pulse/render.cjs")

const threads = ["[Review](t3-thread://v2/test/review)"]
const item = { title: "Release", icon: "code", action: "Approve?", status: "urgent", threads }
const input = {
  when: "Jun 8 · 9:15 am PT",
  boxes: "Local + Design",
  open: [
    { ...item, title: "Build", status: "running" },
    {
      ...item,
      time: "Noon",
      context: "Before <script>bad()</script> & after",
      threads: ["[A \\_ B](t3-thread://v2/test/2)", ...threads],
    },
  ],
  finished: [{ result: "Runbook updated.", threads }],
}
const html = render(input)
assert(html.indexOf("Release") < html.indexOf("Build"))
assert(html.includes("Before &lt;script&gt;bad()&lt;/script&gt; &amp; after"))
assert(!html.includes("t3-thread:") && !html.includes("<a "))
assert(html.includes("Continue in thread 1 below."))
assert(html.includes("Runbook updated. · Thread 2"))
assert.equal(render.report(input).links, "1. [A \\_ B](t3-thread://v2/test/2)\n2. " + threads[0])
assert.equal(render.report({ ...input, open: [] }).links, "1. " + threads[0])
assert.equal(render.report({ ...input, open: [], finished: [] }).links, "")
assert.equal(
  render.report({
    ...input,
    open: [item],
    finished: [{ result: "Another step", threads: ["[Renamed](t3-thread://v2/test/review)"] }],
  }).links,
  "1. " + threads[0],
)
assert(html.includes('<details class="done">'))
assert.doesNotMatch(html, /<(?:script|textarea|button|nav)\b|checkbox|Checked off|Copy reply|t3:pulse:/)
assert.equal(html.match(/<input type="radio"/g).length, 2)
assert.match(html, /aria-controls="turn" checked>/)
assert.match(html, /Your Turn<span class="count">1<\/span>/)
assert.match(html, /The Rest<span class="count">2<\/span>/)
assert.equal(html.match(/<details\b/g).length, input.open.length + 1)
assert(html.includes("Finished since last check"))
assert(html.includes("Noon"))
assert(!render({ ...input, finished: [] }).includes('<details class="done">'))
const first = render({ ...input, first: true, open: [] })
assert(first.includes("Finished in the last 24 hours"))
assert.match(first, /aria-controls="rest" checked>/)
assert(first.includes("No actions waiting on you."))

// A completed coordinator may need a decision while an external approval is pending.
const approval = ["[Approval](t3-thread://v2/test/approval)"]
const choose = { ...item, title: "Clear pause", status: "decision", threads: approval }
const mixed = render.report({
  ...input,
  open: [
    { ...item, title: "External approval", status: "blocked" },
    choose,
    { ...item, title: "Monitor", status: "watching", threads: approval },
    input.open[1],
    input.open[0],
  ],
})
const [turn, rest] = mixed.html.split('<section id="rest"')
assert.match(turn, /Your Turn<span class="count">2<\/span>/)
assert.match(turn, /Release[\s\S]*Clear pause/)
assert.doesNotMatch(turn, /External approval|Monitor|Build|Runbook updated/)
assert.match(rest, /External approval[\s\S]*Monitor[\s\S]*Build[\s\S]*Runbook updated/)
assert.doesNotMatch(rest, /Clear pause|Release/)
assert.equal(mixed.links, "1. " + input.open[1].threads[0] + "\n2. " + approval[0] + "\n3. " + threads[0])
assert.match(render({ ...input, open: [choose], finished: [] }), /aria-controls="turn" checked>/)
assert.match(render({ ...input, open: [input.open[0]] }), /aria-controls="rest" checked>/)
for (const icon of ["credit", "mountain", "receipt", "clock", "code", "lock", "binoculars"]) {
  const output = render({ ...input, open: [{ ...item, icon }] })
  const pal = output.match(/<span class="art"[^>]*>(.*?)<\/span>/)[1]
  assert.equal(pal.match(/<svg\b/g).length, 1)
  assert(pal.includes('viewBox="0 0 44 44"'))
  assert(!output.includes("undefined"))
}
for (const invalid of [
  { threads: [] },
  { threads: ["[Link](https://example.com)"] },
  { status: "typo" },
  { icon: "missing" },
]) {
  assert.throws(() => render({ ...input, open: [{ ...item, ...invalid }] }))
}
