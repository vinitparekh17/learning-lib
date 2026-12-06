import copy
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest
from urllib.parse import urljoin, urlsplit, unquote
from uuid import uuid4

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from concepts import ARCHETYPES, graph, metadata


def read_page(file):
    return html.fromstring(file.read_text(encoding="utf-8"))


class GraphChecks(unittest.TestCase):
    def setUp(self):
        records, _ = metadata(ROOT / "content/concept-index.md")
        by_id = {record["id"]: record for record in records}
        self.records = [copy.deepcopy(by_id[key]) for key in ("c-000001", "c-000002")]
        self.routes = {"a": "/a", "b": "/b"}
        self.headings = {"a": {"example"}, "b": {"example"}}

    def compile(self, targets=("a.md#example", "b.md#example")):
        return graph([(data, "catalog", target) for data, target in zip(self.records, targets)],
                     self.routes, self.headings)

    def test_canonical_uniqueness(self):
        for field in ("id", "title", "slug"):
            with self.subTest(field=field):
                old = self.records[1][field]
                self.records[1][field] = self.records[0][field]
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    self.compile()
                self.records[1][field] = old
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.compile(("a.md#example", "./a.md#example"))

    def test_invalid_targets(self):
        for target in ("absent.md", "a.md#absent"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "broken target"):
                self.compile((target, "b.md#example"))
        edge = self.records[1]["relationships"][0]
        edge["target"] = "c-999999"
        with self.assertRaisesRegex(ValueError, "invalid relationship"):
            self.compile()
        edge.update(type="Similar word", target=self.records[0]["id"])
        with self.assertRaisesRegex(ValueError, "invalid relationship"):
            self.compile()

    def test_cycles_and_identity(self):
        a, b = self.records
        a["relationships"] = [{"type": "Requires", "target": b["id"], "explanation": "Derive the rule."}]
        b["relationships"][0]["type"] = "Requires"
        with self.assertRaisesRegex(ValueError, "Prerequisite cycle"):
            self.compile()
        b["relationships"][0]["type"] = "Application of"
        a.update(title="Renamed concept", primary_domain="Technology", slug="renamed")
        self.routes["moved"] = "/changed-url"
        self.headings["moved"] = {"new-heading"}
        concepts, incoming = self.compile(("moved.md#new-heading", "b.md#example"))
        self.assertEqual(concepts[a["id"]].url, "/changed-url#new-heading")
        self.assertEqual(incoming[a["id"]][0][0], b["id"])


class PublishedLibrary(unittest.TestCase):
    def test_local_links_and_fragments(self):
        dist = ROOT / "dist"
        documents = {"/" + p.relative_to(dist).as_posix(): read_page(p) for p in dist.rglob("*.html")}
        anchors = {url: set(doc.xpath("//*[@id]/@id")) for url, doc in documents.items()}
        for url, doc in documents.items():
            for ref in doc.xpath("//a/@href"):
                resolved = urlsplit(urljoin("https://library.test" + url, ref))
                if resolved.netloc != "library.test":
                    continue
                path = resolved.path if resolved.path != "/" else "/index.html"
                self.assertIn(path, documents, (url, ref))
                if resolved.fragment:
                    self.assertIn(unquote(resolved.fragment), anchors[path], (url, ref))

    def test_curriculum_progress_and_pilot(self):
        dist = ROOT / "dist"
        catalog = (dist / "assets/catalog.js").read_text(encoding="utf-8")
        data = json.loads(catalog.removeprefix("window.sdeCatalog = ").strip().removesuffix(";"))
        existing = {f"{track}{i:02}" for track, count in dict(F=4,S=6,A=5,B=3,C=6,X=9).items()
                    for i in range(1, count + 1)}
        self.assertLessEqual(existing, set(data["modules"]))
        self.assertEqual(data["levels"], ["Unstarted", "Recognize", "Reproduce", "Transfer", "Defend"])
        self.assertIn('"sde-foundations.study.v1"', (dist / "assets/site.js").read_text(encoding="utf-8"))
        for key, record in data["modules"].items():
            self.assertEqual(record["url"], f"/learn/{key.lower()}.html")
            lesson = read_page(dist / record["url"].lstrip("/"))
            self.assertEqual(lesson.xpath("//select/@data-level"), [key])
            answer = f"/answers/{key.lower()}.html"
            self.assertIn(answer, lesson.xpath("//a/@href"))
            self.assertIn(record["url"], read_page(dist / answer[1:]).xpath("//a/@href"))
        index = json.loads((dist / "assets/search.json").read_text(encoding="utf-8"))
        pilot = {d["key"]: d for d in index if d["category"] == "concepts"}
        self.assertEqual(pilot[""]["url"], "/concepts.html")
        first, second = (pilot[k]["url"] for k in ("c-000001", "c-000002"))
        for source, destination in [(first, second), (second, first)]:
            path, fragment = source.split("#")
            page = read_page(dist / path[1:])
            self.assertTrue(page.xpath("//h2[@id=$frag]", frag=fragment))
            self.assertIn(destination, page.xpath("//article//aside//a/@href"))
        self.assertFalse((dist / "templates").exists())

    def test_expected_loss_pilot_arithmetic(self):
        # F02's two-action boundary and X04's experiment C, with equal wrong-repair costs.
        threshold = Fraction(20, 120)
        self.assertEqual(100 * threshold, 20 * (1 - threshold))
        prior = [Fraction(n, 10) for n in (5, 3, 2)]
        likelihood = [Fraction(n, 10) for n in (7, 6, 8)]
        before = 100 * (1 - max(prior))
        after = 0
        for positive in (True, False):
            mass = [p * (q if positive else 1 - q) for p, q in zip(prior, likelihood)]
            posterior = [m / sum(mass) for m in mass]
            self.assertNotEqual(prior, posterior)
            self.assertEqual(posterior.index(max(posterior)), 0)
            after += sum(mass) * 100 * (1 - max(posterior))
        self.assertEqual(before, 50)
        self.assertEqual(before - after, 0)

    def test_template_discovery_and_nested_links(self):
        work = ROOT / (".test-library-" + uuid4().hex)
        work.mkdir()
        self.addCleanup(shutil.rmtree, work)
        for folder in ("content", "scripts", "assets"):
            shutil.copytree(ROOT / folder, work / folder)
        notes = work / "content/concepts/nested"
        notes.mkdir(parents=True, exist_ok=True)
        archetypes = set()
        for number, template in enumerate(sorted((ROOT / "templates").glob("*.md")), start=1):
            data, body = metadata(template)
            archetypes.add(data["archetype"])
            data.update(id=f"c-99{number:04}", slug=f"fixture-{number}")
            data["relationships"] = [{"type": "Requires", "target": "c-000001", "explanation": "Compute a loss."}]
            body = body.replace("Replace with concept title", f"Fixture {number}", 1)
            body += "\n[F02](../../SDE_F02.md#derive-a-decision-threshold-from-losses)\n"
            file = notes / f"unrelated-filename-{number}.md"
            file.write_text(body + "\n~~~concept-json\n" + json.dumps(data) + "\n~~~\n", encoding="utf-8")
        self.assertEqual(archetypes, ARCHETYPES)
        with (work / "content/SDE_F02.md").open("a", encoding="utf-8") as lesson:
            lesson.write("\n[Return](concepts/nested/unrelated-filename-1.md#retention)\n")
        subprocess.run([sys.executable, str(work / "scripts/build.py")], cwd=work, check=True)
        dist = work / "dist"
        search = json.loads((dist / "assets/search.json").read_text(encoding="utf-8"))
        for number in range(1, 6):
            url = f"/concepts/fixture-{number}.html"
            page = read_page(dist / url[1:])
            self.assertEqual(page.xpath("//h1/text()"), [f"Fixture {number}"])
            self.assertTrue(page.xpath("//details/summary"))
            self.assertIn("/learn/f02.html#derive-a-decision-threshold-from-losses", page.xpath("//a/@href"))
            self.assertEqual(sum(d["url"] == url for d in search), 1)
            self.assertFalse(page.xpath("//select[@data-level]"))
        lesson = read_page(dist / "learn/f02.html")
        self.assertIn("/concepts/fixture-1.html#retention", lesson.xpath("//a/@href"))
        self.assertIn("/concepts/fixture-1.html", lesson.xpath("//aside//a/@href"))
        self.assertFalse(any(re.search(r"/templates/|c-000000", d["url"]) for d in search))
