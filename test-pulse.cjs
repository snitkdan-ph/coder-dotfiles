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
assert.doesNotMatch(html, /<(?:script|input|textarea|button|nav)\b|Checked off|Copy reply|t3:pulse:/)
assert.equal(html.match(/<details\b/g).length, input.open.length + 1)
assert(html.includes("Finished since last check"))
assert(html.includes("Noon"))
assert(!render({ ...input, finished: [] }).includes('<details class="done">'))
const first = render({ ...input, first: true, open: [] })
assert(first.includes("Finished in the last 24 hours"))
assert(!first.includes("<nav") && !first.includes("<h3>"))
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
