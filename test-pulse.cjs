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
      threads: [...threads, "[A \\_ B](t3-thread://v2/test/2)"],
    },
  ],
  finished: [{ result: "Runbook updated.", threads }],
}
const html = render(input)
assert(html.indexOf("Release") < html.indexOf("Build"))
assert(html.includes("Before &lt;script&gt;bad()&lt;/script&gt; &amp; after"))
assert(html.includes('href="t3-thread://v2/test/2">A _ B</a>'))
assert(html.includes('<details class="done">'))
assert(html.includes('aria-pressed="true">Pals'))
assert(html.includes('aria-pressed="false">Line'))
assert(html.includes("Finished since last check"))
assert(html.includes("Noon"))
assert(!render({ ...input, finished: [] }).includes('<details class="done">'))
const first = render({ ...input, first: true, open: [] })
assert(first.includes("Finished in the last 24 hours"))
assert(!first.includes("<nav") && !first.includes("<h3>"))
for (const icon of ["credit", "mountain", "receipt", "clock", "code", "lock", "binoculars"]) {
  const output = render({ ...input, open: [{ ...item, icon }] })
  assert(output.includes('class="thin"') && !output.includes("undefined"))
}
for (const invalid of [
  { threads: [] },
  { threads: ["[Link](https://example.com)"] },
  { status: "typo" },
  { icon: "missing" },
]) {
  assert.throws(() => render({ ...input, open: [{ ...item, ...invalid }] }))
}
