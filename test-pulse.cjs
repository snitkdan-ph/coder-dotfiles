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
assert(html.includes('aria-pressed="true">Pals'))
assert(html.includes('aria-pressed="false">Line'))
assert(html.includes("Finished since last check"))
assert.equal(html.match(/class="check"/g).length, input.open.length)
assert(html.includes('class="checked" hidden'))
assert(html.includes('aria-label="Check off Release"'))
assert(html.includes("Copy reply"))
assert(!html.includes("localStorage"))
const tricky = render({ ...input, open: [{ ...item, title: 'A "quote" </script> & <b>' }] })
assert(tricky.includes('aria-label="Check off A &quot;quote&quot; &lt;/script&gt; &amp; &lt;b&gt;"'))
assert.equal(tricky.match(/<\/script>/g).length, 1)
assert.doesNotThrow(() => new Function(tricky.match(/<script>([\s\S]*?)<\/script>/)[1]))
assert(html.includes("Noon"))
assert(!render({ ...input, finished: [] }).includes('<details class="done">'))
const first = render({ ...input, first: true, open: [] })
assert(first.includes("Finished in the last 24 hours"))
assert(!first.includes("<nav") && !first.includes("<h3>"))
assert(!first.includes('type="checkbox"') && !first.includes("Copy reply"))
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
