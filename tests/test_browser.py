"""Run explicitly with Playwright and an available Chromium. No live IDE needed."""
import os
from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = "Symbol.for('org.heat-core.antigravity-rtl.session.v2')"
SCRIPT = (ROOT / "scripts/devtools-snippet.js").read_text(encoding="utf-8")


class RenderFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=os.getenv("RTL_CHROMIUM") or None)
        print("Chromium:", cls.browser.version)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width":920,"height":665}, offline=True, color_scheme="light")
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.remote = []
        self.page.on("request", lambda r: self.remote.append(r.url) if r.url.startswith(("http:", "https:")) else None)
        self.page.goto((ROOT / "docs/demo.html").as_uri())

    def turn(self, enabled=True):
        self.page.locator("#toggle").click()
        self.page.wait_for_function("enabled => document.getElementById('toggle').getAttribute('aria-pressed') === String(enabled)", arg=enabled)

    def direction(self, selector):
        return self.page.locator(selector).first.evaluate("e => getComputedStyle(e).direction")

    def test_bilingual_rendering_and_no_network(self):
        count = self.page.locator("main").inner_text()
        self.assertEqual(self.direction("p[lang=fa]"), "ltr")
        prefix = os.getenv("RTL_CAPTURE_DIR")
        if prefix:
            self.page.screenshot(path=str(Path(prefix) / "demo-before.png"))
        self.turn()
        self.assertEqual(self.direction("p[lang=fa]"), "rtl")
        self.assertEqual(self.direction("p[lang=ar]"), "rtl")
        self.assertEqual(self.direction("main p:not([lang])"), "ltr")
        self.assertEqual(self.direction("code"), "ltr")
        self.assertEqual(self.direction("pre"), "ltr")
        self.assertEqual(self.direction("ul"), "rtl")
        self.assertEqual(self.direction("li:last-child"), "ltr")
        if prefix:
            self.page.screenshot(path=str(Path(prefix) / "demo-after.png"))
        self.assertEqual(count, self.page.locator("main").inner_text())
        self.assertEqual(self.remote, [])

    def test_round_trip_removes_every_owned_change(self):
        html = self.page.locator("main").inner_html()
        self.turn(); self.turn(False)
        self.assertEqual(self.page.locator("main").inner_html(), html)
        self.assertEqual(self.page.locator("#antigravity-rtl-session-v2").count(), 0)
        self.assertFalse(self.page.evaluate("Boolean(window[" + KEY + "])"))

    def test_live_insert_edit_and_move_outside_chat(self):
        self.turn()
        self.page.locator("main").evaluate("e => e.insertAdjacentHTML('beforeend', '<p id=later>یک پیام</p>')")
        self.page.wait_for_selector("#later[dir=auto]")
        self.assertEqual(self.direction("#later"), "rtl")
        self.page.locator("#later").evaluate("e => e.textContent='English now'")
        self.assertEqual(self.direction("#later"), "ltr")
        self.page.locator("#later").evaluate("e => document.body.appendChild(e)")
        self.page.wait_for_function("!document.querySelector('#later').hasAttribute('dir')")

    def test_existing_direction_editor_and_unrelated_text_preserved(self):
        self.page.locator("main").evaluate("""e => e.insertAdjacentHTML("beforeend", '<div dir="ltr"><p id="explicit">پیام</p></div><div contenteditable><p id="edit">پیام</p></div>')""")
        self.turn()
        self.assertIsNone(self.page.locator("#explicit").get_attribute("dir"))
        self.assertIsNone(self.page.locator("#edit").get_attribute("dir"))
        self.assertIsNone(self.page.locator("#result").get_attribute("dir"))
        self.page.locator("p[lang=fa]").evaluate("e => e.setAttribute('dir','ltr')")
        self.turn(False)
        self.assertEqual(self.page.locator("p[lang=fa]").get_attribute("dir"), "ltr")

    def test_unknown_layout_and_foreign_style_refused_without_changes(self):
        self.page.set_content("<p>plain document</p>")
        before = self.page.content()
        self.assertIn("Unsupported", self.page.evaluate(SCRIPT))
        self.assertEqual(self.page.content(), before)
        self.page.set_content('<style id="antigravity-rtl-style">p{color:blue}</style><main class="rendered-markdown"><p>سلام</p></main>')
        before = self.page.content()
        self.assertIn("Conflicting", self.page.evaluate(SCRIPT))
        self.assertEqual(self.page.content(), before)


if __name__ == "__main__":
    unittest.main()
