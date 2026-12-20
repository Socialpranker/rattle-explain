import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

import rattle_explain  # noqa: E402

FIXTURES = HERE / "fixtures"
CRATE = FIXTURES / "shop"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def section(text, title):
    start = text.index(title)
    end = text.find("\n#### ", start + 1)
    return text[start:end if end != -1 else None]


class Report(unittest.TestCase):
    def test_zero_fill_leads_and_boundary_is_set_apart(self):
        t = rattle_explain.TEXT["ru"]
        text = rattle_explain.report(None, fixture("mutate.json"), CRATE, "ru")
        check = section(text, t["check"])
        rows = [line for line in check.splitlines() if line.startswith("| <code>")]
        self.assertIn("нулями", rows[0])
        self.assertIn("specs.Sorted items.new", rows[0])
        self.assertIn("просто вернуть <code>Some(n)</code>", check)
        self.assertNotIn("&lt;=", check)
        self.assertIn("&lt;=", section(text, t["maybe_same"]))
        self.assertIn("twice", section(text, t["internal"]))
        self.assertNotIn("items.sort();", text, "a refused mutant is not a finding")
        self.assertLess(text.index(t["maybe_same"]), text.index(t["internal"]))

    def test_weaker_promise_fails_and_a_rename_passes(self):
        weaker, rename = fixture("audit_weaker.json"), fixture("audit_rename.json")
        self.assertIn("no longer promises", rattle_explain.report(weaker, None, CRATE, "en"))
        self.assertTrue(rattle_explain.needs_review(weaker))
        self.assertFalse(rattle_explain.needs_review(rename))
        self.assertIn(rattle_explain.TEXT["en"]["nothing_audit"], rattle_explain.report(rename, None, CRATE, "en"))

    def test_contract_text_cannot_break_the_table(self):
        self.assertEqual(rattle_explain.code("a | <b>"), "<code>a &#124; &lt;b&gt;</code>")
        hostile = "<img src=x>|`"
        audit = [dict(fixture("audit_weaker.json")[0], contracts=[], meanings=[{"kind": hostile, "name": hostile, "file": "a.rt", "line": 1, "affects": [hostile]}],
                      warnings=[{"check": hostile, "severity": "warning", "name": hostile, "file": "a.rt", "line": 1, "detail": hostile}])]
        mutate = {"mutants": [{"function": hostile, "file": "a.rt", "line": 1, "what": "the whole body is 0", "public": True, "status": "survived"}]}
        out = rattle_explain.report(audit, mutate, CRATE, "en")
        self.assertNotIn("<img", out)
        self.assertNotIn("|`", out)


class Touched(unittest.TestCase):
    def test_diff_picks_the_functions_it_touches(self):
        listing = "\n".join([
            "sort  src/lib.rt:10  the whole body is items.fill(0);",
            "cap  src/lib.rt:15  the whole body is Some(n)",
            "cap  src/lib.rt:16  `<` is `<=`",
            "contains  src/lib.rt:22  the whole body is true",
        ])
        diff = "\n".join([
            "diff --git a/crates/shop/src/lib.rt b/crates/shop/src/lib.rt",
            "--- a/crates/shop/src/lib.rt",
            "+++ b/crates/shop/src/lib.rt",
            "@@ -16 +16 @@ pub fn cap(n: u32) -> Option<u32>",
            "-    Some(if n <= LIMIT { n } else { LIMIT })",
            "+    Some(if n < LIMIT { n } else { LIMIT })",
        ])
        self.assertEqual(rattle_explain.touched_functions(listing, diff, "crates/shop"), ["cap"])
        self.assertEqual(rattle_explain.touched_functions(listing, diff, "other"), [])


class Comment(unittest.TestCase):
    def test_comment_pings_nobody_and_fits_the_limit(self):
        row = "| <code>f</code> | cc @octocat |\n"
        body = rattle_explain.comment_body(row * 3000, "crates/shop", "en", "https://example.invalid/run")
        self.assertTrue(body.startswith(rattle_explain.comment_marker("crates/shop") + "\n"))
        self.assertNotIn("@", body)
        self.assertLess(len(body), 65536)
        self.assertIn("https://example.invalid/run", body)
        self.assertNotEqual(rattle_explain.comment_marker("crates/shop"), rattle_explain.comment_marker("crates/other"))


if __name__ == "__main__":
    unittest.main()
