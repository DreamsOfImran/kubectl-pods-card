import io
import os
import sys
import unittest
import urllib.error
import xml.dom.minidom
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import kubectl_pods as kp  # noqa: E402

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)


def pr(state="open", merged_at=None, repo="kind", number=42, comments=3, id_=1):
    return {
        "id": id_, "number": number, "comments": comments, "state": state,
        "created_at": "2026-12-21T00:00:00Z",
        "repository_url": f"https://api.github.com/repos/o/{repo}",
        "pull_request": {"merged_at": merged_at},
    }


class Age(unittest.TestCase):
    def test_age_units(self):
        self.assertEqual(kp.age(datetime(2026, 12, 21, 21, tzinfo=timezone.utc), NOW), "3h")
        self.assertEqual(kp.age(datetime(2026, 12, 2, tzinfo=timezone.utc), NOW), "20d")
        self.assertEqual(kp.age(NOW, NOW), "0s")


class ToPod(unittest.TestCase):
    def test_to_pod_status(self):
        self.assertEqual(kp.to_pod(pr(), NOW)[1:4], ["1/1", "Running", "3"])
        self.assertEqual(kp.to_pod(pr("closed", "2026-12-21T01:00:00Z"), NOW)[2], "Completed")
        self.assertEqual(kp.to_pod(pr("closed"), NOW)[2], "Error")
        self.assertLessEqual(len(kp.to_pod(pr(repo="a-very-long-repository-name-here"), NOW)[0]), 28)


class Filter(unittest.TestCase):
    def test_filter_hides_closed_by_default(self):
        items = [pr(id_=1), pr("closed", id_=2), pr("closed", "x", id_=3)]
        self.assertEqual([p["id"] for p in kp.filter_prs(items, False, 8)], [1, 3])
        self.assertEqual(len(kp.filter_prs(items, True, 8)), 3)
        self.assertEqual(len(kp.filter_prs(items, False, 1)), 1)


class Render(unittest.TestCase):
    def test_render_escapes_and_namespace(self):
        svg = kp.render([["a<b", "1/1", "Running", "0", "1d"]], "u", "demo", "tokyonight")
        self.assertIn("a&lt;b", svg)
        self.assertNotIn("a<b", svg)
        self.assertIn("-n demo", svg)
        xml.dom.minidom.parseString(svg)

    def test_render_empty(self):
        self.assertIn("No resources found in demo namespace.", kp.render([], "u", "demo", "tokyonight"))

    def test_themes_complete(self):
        keys = {"bg", "bar", "title", "prompt", "cmd", "header", "text", "name", "Running", "Completed", "Error", "cursor"}
        self.assertEqual(set(kp.THEMES), {"tokyonight", "github-dark", "github-light"})
        for name, colors in kp.THEMES.items():
            self.assertEqual(set(colors), keys, name)
            xml.dom.minidom.parseString(kp.render([["p", "1/1", "Error", "0", "1d"]], "u", "ns", name))
        with self.assertRaises(ValueError):
            kp.render([], "u", "ns", "nope")


class Fetch(unittest.TestCase):
    def test_fetch_error_message(self):
        err = urllib.error.HTTPError("u", 403, "rate limited", {}, io.BytesIO(b""))
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
                kp.fetch_prs("u", "", False)

    def _query(self, include_own):
        seen = {}

        def fake(req, timeout):
            seen["url"] = req.full_url
            return io.BytesIO(b'{"items": []}')

        with mock.patch("urllib.request.urlopen", side_effect=fake):
            kp.fetch_prs("u", "", include_own)
        return seen["url"]

    def test_query_flags(self):
        self.assertIn("is%3Apublic", self._query(False))
        self.assertIn("-user%3Au", self._query(False))
        self.assertNotIn("-user%3Au", self._query(True))


if __name__ == "__main__":
    unittest.main()
