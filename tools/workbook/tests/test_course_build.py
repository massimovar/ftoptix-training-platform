import sys
import unittest
import contextlib
import copy
import io
import json
import re
import tempfile
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_course import Fragment, validate_content, chapter_page, catalog, slide_entries, slide_titles
import build_course

CHAPTER = {
    "id": "ch01", "number": 1, "tier": "T1 Essentials", "context": "Foundations",
    "title": "A chapter", "hours": "0.5", "tags": ["HMI"], "prerequisites": [],
    "topics": [{"id": "ch01-t01"}],
}
SOURCES = {"test": {"title": "Documentation", "url": "https://example.com/doc", "version": "1.8", "status": "reviewed-documentation"}}
PUBLIC = '''<section data-topic="ch01-t01" data-title="First idea" data-kind="practice" data-objective="Explain cause and effect" data-sources="test">
<article class="slide" id="ch01-t01-s01"><h2>One idea</h2><p class="claim">A source value changes a displayed value through a configured connection. The screen is not the source of the process value.</p><p class="takeaway">Check the direction.</p></article></section>'''
SECOND = CHAPTER | {"id": "ch02", "number": 2, "title": "Second chapter", "prerequisites": ["ch01"], "topics": [{"id": "ch02-t01"}]}
ARTICLE = PUBLIC[PUBLIC.index("<article") + len("<article"):PUBLIC.index("</article>")]


def between(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def rejection(content):
    try:
        validate_content(CHAPTER, content, SOURCES)
    except ValueError as error:
        return str(error)
    return ""


@patch.object(build_course, "FILTER_TAGS", ["HMI"])
class BuildTests(unittest.TestCase):
    def test_prerequisite_dialog_has_one_button_and_new_tab_links(self):
        topics = validate_content(CHAPTER, PUBLIC, SOURCES)
        outline = {"ch01": slide_entries(topics), "ch02": []}
        first = chapter_page(CHAPTER, topics, [CHAPTER, SECOND], SOURCES, outline)
        second = chapter_page(SECOND, topics, [CHAPTER, SECOND], SOURCES, outline)
        self.assertNotIn("<dialog class=\"prerequisites\"", first)
        dialog = between(second, '<dialog class="prerequisites"', "</dialog>")
        self.assertEqual(dialog.count("<button"), 1)
        self.assertIn(">I understand</button>", dialog)
        self.assertIn('href="ch01.html" target="_blank" rel="noopener"', dialog)
        home = catalog([CHAPTER, SECOND])
        self.assertIn('href="chapters/ch01.html" target="_blank" rel="noopener"', home)
        self.assertIn("1 topic &middot;", home)

    def test_every_slide_gets_a_menu_item_and_the_topic_title_as_heading(self):
        content = PUBLIC.replace("</section>", f'<article{ARTICLE.replace("-s01", "-s02").replace("One idea", "Second idea")}</article></section>')
        topics = validate_content(CHAPTER, content, SOURCES)
        outline = {"ch01": slide_entries(topics)}
        page = chapter_page(CHAPTER, topics, [CHAPTER], SOURCES, outline)
        self.assertEqual(page, chapter_page(CHAPTER, topics, [CHAPTER], SOURCES, outline))
        self.assertIn('data-slide-link="ch01-t01-s01"', page)
        self.assertIn('data-slide-link="ch01-t01-s02"', page)
        self.assertEqual(re.findall(r'class="topic-index">([^<]*)<', page), ["1.1.1", "1.1.2"])
        self.assertEqual(re.findall(r'class="topic-title">([^<]*)<', page), ["One idea", "Second idea"])
        self.assertNotIn("topic-part", page)
        for part, subtitle in ((1, "One idea"), (2, "Second idea")):
            slide = between(page, f'id="ch01-t01-s0{part}"', "</article>")
            heading = between(slide, "<h2>", "</h2>")
            self.assertTrue(heading.startswith("First idea"))
            self.assertIn(f"{part}/2", heading)
            self.assertIn(f'<p class="slide-subtitle">{subtitle}</p>', slide)

    def test_side_menu_lists_every_chapter_and_expands_the_current_one(self):
        topics = validate_content(CHAPTER, PUBLIC, SOURCES)
        outline = {"ch01": slide_entries(topics), "ch02": [("ch02-t01-s01", 1, "Other idea")]}
        nav = between(chapter_page(SECOND, topics, [CHAPTER, SECOND], SOURCES, outline), '<nav class="topic-sidebar"', "</nav>")
        self.assertEqual(nav.count('<details class="nav-chapter"'), 2)
        self.assertEqual(nav.count(" open data-current"), 1)
        self.assertIn('href="ch01.html#ch01-t01-s01"><span', nav)
        self.assertIn('href="#ch02-t01-s01" data-slide-link="ch02-t01-s01"', nav)
        self.assertNotIn('data-slide-link="ch01', nav)
        self.assertEqual(re.findall(r'class="(?:nav-number|topic-index)">([^<]*)<', nav), ["1", "1.1", "2", "2.1"])
        self.assertNotIn("nav-count", nav)

    def test_menu_names_of_lab_slides_start_with_the_lab_title(self):
        content = PUBLIC.replace('data-title="First idea"', 'data-title="🛠 Hands-on Lab"').replace("One idea", "Exercise 1 — Install")
        content = content.replace("</article>", "</article><article" + ARTICLE.replace("s01", "s02").replace("One idea", "Exercise 2 — Sizing") + "</article>", 1)
        names = [name for _, _, name in slide_entries(validate_content(CHAPTER, content, SOURCES))]
        self.assertEqual(names, ["🛠 Hands-on Lab: Install", "🛠 Hands-on Lab: Sizing"])

    def test_menu_names_do_not_repeat_within_a_chapter(self):
        pages = list((Path(__file__).resolve().parents[3] / "course" / "website").glob("**/chapters/ch*.html"))
        self.assertEqual(len(pages), 84)
        for page in pages:
            names = re.findall(r'data-slide-link="[^"]*" title="([^"]*)"', page.read_text(encoding="utf-8"))
            self.assertEqual(sorted(set(names)), sorted(names), page)

    def test_side_menu_opens_only_the_current_tier(self):
        topics = validate_content(CHAPTER, PUBLIC, SOURCES)
        other = SECOND | {"tier": "T2 Developer"}
        outline = {"ch01": slide_entries(topics), "ch02": []}
        for chapter, expected in ((CHAPTER, [" open", ""]), (other, ["", " open"])):
            page = chapter_page(chapter, topics, [CHAPTER, other], SOURCES, outline)
            self.assertEqual(re.findall(r'<details class="nav-tier"([^>]*)>', page), expected)

    def test_chapter_numbers_have_no_leading_zero(self):
        topics = validate_content(CHAPTER, PUBLIC, SOURCES)
        outline = {"ch01": slide_entries(topics), "ch02": []}
        first, second = (chapter_page(chapter, topics, [CHAPTER, SECOND], SOURCES, outline) for chapter in (CHAPTER, SECOND))
        self.assertIn("<title>1 ", first)
        self.assertIn("Next chapter: 2 ", first)
        for page, numbers in ((first, {"1"}), (second, {"1", "2"})):
            self.assertEqual(set(re.findall(r'class="chapter-number">([^<]*)<', page)), numbers)

    def test_slide_title_override_names_one_slide_and_keeps_part_counts(self):
        content = PUBLIC.replace('<article class="slide" id="ch01-t01-s01">', '<article class="slide" id="ch01-t01-s01" data-title="Setup">')
        content = content.replace("</article>", "</article><article" + ARTICLE.replace("s01", "s02") + "</article><article" + ARTICLE.replace("s01", "s03") + "</article>", 1)
        topics = validate_content(CHAPTER, content, SOURCES)
        self.assertEqual([titled[1:] for titled in slide_titles(topics[0])], [("Setup", 1, 1), ("First idea", 1, 2), ("First idea", 2, 2)])
        page = chapter_page(CHAPTER, topics, [CHAPTER], SOURCES, {"ch01": slide_entries(topics)})
        self.assertIn("<h2>Setup</h2>", page)
        self.assertNotIn('data-title="Setup"', page)
        self.assertEqual(re.findall(r'class="topic-index">([^<]*)<', page), ["1.1.1", "1.1.2", "1.1.3"])

    def test_wrong_identity_and_unregistered_sources_fail(self):
        for old, new in (("ch01-t01", "ch01-t02"), ('data-sources="test"', 'data-sources="unknown"')):
            with self.subTest(old=old):
                self.assertTrue(rejection(PUBLIC.replace(old, new)))

    def test_no_scripts_event_handlers_or_unclosed_markup(self):
        for content in ('<script>alert(1)</script>', '<p onclick="alert(1)">bad</p>', '<p>open', '<a href="javascript:bad()">bad</a>'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                Fragment(content)

    def test_encoded_code_and_attributes_roundtrip(self):
        fragment = Fragment('<pre><code>Get&lt;Folder&gt;("Model")</code></pre><p title="a &amp; b">C#</p>')
        self.assertIn('Get&lt;Folder&gt;', fragment.root.render())
        self.assertIn('title="a &amp; b"', fragment.root.render())

    def test_complete_generation_is_deterministic(self):
        chapter = copy.deepcopy(CHAPTER)
        chapter["topics"][0]["raw"] = "Source and destination"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, content in {
                "course/authoring/en/chapters/ch01.html": PUBLIC,
                "course/authoring/site/assets/course.css": "body {color: black;}",
            }.items():
                file = root.joinpath(*name.split("/"))
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(content, encoding="utf-8")
            with patch.object(build_course, "ROOT", root), patch.object(build_course, "load_curriculum", return_value=[chapter]), patch.object(build_course, "sources_registry", return_value=SOURCES):
                outputs = build_course.build()
                self.assertEqual(outputs, build_course.build())
                self.assertEqual(outputs["course/website/assets/course.css"], b"body {color: black;}")
                home, chapter_page = outputs["course/website/index.html"], outputs["course/website/chapters/ch01.html"]
                self.assertIn('<button type="button" class="chip" data-tag="HMI" aria-pressed="false">HMI<span class="chip-count">1</span></button>', home)
                self.assertIn('<button type="button" class="tag" data-tag="HMI">HMI</button>', home)
                self.assertNotIn("course-search", chapter_page)
                with patch.object(build_course, "FILTER_TAGS", ["HMI", "Alarms"]), self.assertRaisesRegex(ValueError, "Home filter chips"):
                    build_course.build()
                with patch.object(build_course, "FILTER_TAGS", ["Alarms"]), self.assertRaisesRegex(ValueError, r"\['ch01'\]"):
                    build_course.build()
                search_data = outputs["course/website/assets/course-data.js"]
                self.assertIn("First idea", search_data)
                self.assertNotIn("configured connection", search_data)

    def test_translation_builds_localized_pages_and_rejects_drift(self):
        chapter = copy.deepcopy(CHAPTER)
        chapter["topics"][0]["raw"] = "Source"
        strings = json.loads(Path(build_course.ROOT, "course", "authoring", "it", "strings.json").read_text(encoding="utf-8"))
        strings["site"]["A chapter"] = "Un capitolo"
        italian = PUBLIC.replace('data-title="First idea"', 'data-title="Prima idea"').replace("Check the direction.", "Controlla la direzione.")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def write(name, content):
                file = root.joinpath(*name.split("/"))
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(content, encoding="utf-8")

            for name, content in {"course/authoring/en/chapters/ch01.html": PUBLIC,
                                  "course/authoring/it/chapters/ch01.html": italian, "course/authoring/it/strings.json": json.dumps(strings)}.items():
                write(name, content)
            with patch.object(build_course, "ROOT", root), patch.object(build_course, "load_curriculum", return_value=[chapter]), patch.object(build_course, "sources_registry", return_value=SOURCES):
                outputs = build_course.build()
                page = outputs["course/website/it/chapters/ch01.html"]
                self.assertIn('<html lang="it">', page)
                self.assertIn("Un capitolo", page)
                self.assertIn("<h2>Prima idea", page)
                self.assertIn('<a href="../../chapters/ch01.html" hreflang="en"', page)
                self.assertIn('src="../../assets/strings-it.js"', page)
                self.assertIn('<a href="../it/chapters/ch01.html" hreflang="it"', outputs["course/website/chapters/ch01.html"])
                self.assertIn("Prima idea", outputs["course/website/assets/course-data-it.js"])
                for name, content, error in (
                    ("it/chapters/ch01.html", italian.replace('<h2>One idea</h2>', '<h2 class="lead">One idea</h2>'), "differ from the English source"),
                    ("it/chapters/ch01.html", italian.replace('<p class="takeaway">', '<p class="note">'), "differ from the English source"),
                    ("it/strings.json", json.dumps(strings | {"site": {key: value for key, value in strings["site"].items() if key != "Previous"}}), "Missing it string"),
                ):
                    with self.subTest(error=error):
                        write(f"course/authoring/{name}", content)
                        with self.assertRaisesRegex(ValueError, error):
                            build_course.build()
                        write("course/authoring/it/chapters/ch01.html", italian)
                        write("course/authoring/it/strings.json", json.dumps(strings))

    def test_check_reports_stale_and_foreign_website_files(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(build_course, "ROOT", Path(directory)), patch.object(build_course, "build", return_value={"course/website/index.html": "page"}):
            def run(*arguments):
                with patch.object(sys, "argv", ["build_course.py", *arguments]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
                    try:
                        build_course.main()
                    except SystemExit:
                        pass
                return errors.getvalue()
            self.assertIn("Stale", run("--check"))
            self.assertEqual(run() + run("--check"), "")
            Path(directory, "course", "website", "by-hand.css").write_text("body {}", encoding="utf-8")
            self.assertRegex(run("--check"), "Not generated by the build: .*by-hand.css")

    def test_scripts_translate_every_interface_string(self):
        assets = build_course.authored("site", "assets")
        used = set()
        for name in ("course.js",):
            used |= set(re.findall(r"\bt\('((?:[^'\\]|\\.)*)'", (assets / name).read_text(encoding="utf-8")))
        scripts = json.loads(Path(build_course.ROOT, "course", "authoring", "it", "strings.json").read_text(encoding="utf-8"))["scripts"]
        self.assertTrue(used)
        self.assertEqual(used - set(scripts), set())


if __name__ == "__main__":
    unittest.main()
