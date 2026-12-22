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

// Optional integration test. Run with playwright-core on NODE_PATH and Chromium installed.
if (process.argv.includes("--browser")) {
  testRemount().catch(error => {
    console.error(error)
    process.exitCode = 1
  })
}

async function testRemount() {
  const browser = await require("playwright-core").chromium.launch()
  try {
    const page = await browser.newPage()
    page.setDefaultTimeout(4000)
    const errors = []
    page.on("pageerror", error => errors.push(error.message))
    await page.setContent(`<script>
      window.changes = []
      onmessage = event => {
        if (event.source === document.querySelector("iframe")?.contentWindow) changes.push(event.data)
      }
    </script>`)
    async function mount() {
      await page.evaluate(html => {
        const frame = document.createElement("iframe")
        frame.sandbox = "allow-scripts allow-forms"
        frame.srcdoc = html
        document.body.replaceChildren(frame)
      }, html)
      await page.frameLocator("iframe").locator(".entry").first().waitFor()
    }
    const card = page.frameLocator("iframe")
    const check = card.getByLabel("Check off Release")
    const restore = card.getByLabel("Restore Release")
    const tray = card.locator(".checked summary")
    async function snapshot(checked) {
      await page.evaluate(checked => {
        document.querySelector("iframe").contentWindow.postMessage({ type: "t3:pulse:restore:v1", checked }, "*")
      }, checked)
    }

    await mount()
    await snapshot([])
    await check.check()
    await page.waitForFunction(() => changes.length === 1)
    const saved = await page.evaluate(() => changes[0])
    assert.deepEqual(saved, { type: "t3:pulse:check:v1", index: 0, checked: true })

    await mount()
    await snapshot(["0"])
    await snapshot([saved.index, saved.index])
    await tray.click()
    assert.equal(await restore.count(), 1)
    assert.equal(await card.getByLabel("Check off Build").isVisible(), true)
    assert.equal(await card.locator("textarea").inputValue(), 'Pulse hide ["Release"]')
    await restore.click()
    await page.waitForFunction(() => changes.length === 2)
    assert.deepEqual(await page.evaluate(() => changes[1]), { ...saved, checked: false })

    await mount()
    await snapshot([])
    await card.getByText(/For future pulses/).waitFor({ state: "attached" })
    assert.equal(await check.isChecked(), false)
    assert.equal(await tray.isVisible(), false)

    // An old host never sends a snapshot. Local clicks and undo must still work.
    await mount()
    await check.check()
    await tray.click()
    await restore.click()
    await snapshot([0, 1])
    await page.waitForFunction(() => changes.length === 3)
    assert.deepEqual(await page.evaluate(() => changes[2]), { ...saved, checked: false })
    assert.equal(await check.isVisible(), true)
    assert.equal(await card.getByLabel("Restore Build").isChecked(), true)
    assert.deepEqual(errors, [])
  } finally {
    await browser.close()
  }
}
