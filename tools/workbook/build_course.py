"""Generate the whole course website (course/website) from what is written by hand in course/authoring."""
import argparse
import collections
import copy
import html
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from curriculum import ROOT, TIERS, load_curriculum

VOID = {"br", "hr", "img", "input", "meta", "link", "wbr", "source", "area", "col"}


@dataclass
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    def find(self, tag=None, attribute=None):
        result = []
        for child in self.children:
            if isinstance(child, Element):
                if (tag is None or child.tag == tag) and (attribute is None or attribute in child.attrs):
                    result.append(child)
                result.extend(child.find(tag, attribute))
        return result

    def text(self):
        return " ".join(child.text() if isinstance(child, Element) else child for child in self.children)

    def render(self):
        attrs = "".join(f' {key}="{html.escape(value, quote=True)}"' for key, value in self.attrs.items())
        inner = "".join(child.render() if isinstance(child, Element) else html.escape(child) for child in self.children)
        if self.tag == "root":
            return inner
        return f"<{self.tag}{attrs}>" + ("" if self.tag in VOID else f"{inner}</{self.tag}>")


class Fragment(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Element("root")
        self.stack = [self.root]
        self.feed(source)
        self.close()
        if len(self.stack) != 1:
            raise ValueError(f"Unclosed HTML element: {self.stack[-1].tag}")

    def handle_starttag(self, tag, attrs):
        node = Element(tag, {key: value or "" for key, value in attrs})
        if tag in {"script", "iframe", "object", "embed", "style", "html", "body"}:
            raise ValueError(f"Disallowed authored element: {tag}")
        for key, value in node.attrs.items():
            if key.startswith("on") or key == "style" or (key in {"href", "src"} and re.match(r"\s*(javascript|data):", value, re.I)):
                raise ValueError(f"Unsafe authored attribute: {key}")
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if len(self.stack) < 2 or self.stack[-1].tag != tag:
            raise ValueError(f"Mismatched closing tag: {tag}")
        self.stack.pop()

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def compact(text):
    return " ".join(text.split())


def esc(value):
    return html.escape(str(value), quote=True)


def authored(*parts):
    return ROOT.joinpath("course", "authoring", *parts)


LANGUAGES = {"en": "English", "it": "Italiano"}  # English is the source; other languages live in course/authoring/<code>/


class Locale:
    """Translate interface text. English returns the text itself; another language must define every string in its strings.json."""

    def __init__(self, lang="en"):
        data = json.loads(authored(lang, "strings.json").read_text(encoding="utf-8")) if lang != "en" else {}
        self.lang, self.folder = lang, "" if lang == "en" else f"{lang}/"
        self.site, self.tags, self.scripts = data.get("site"), data.get("tags", {}), data.get("scripts", {})

    def __call__(self, text, *args):
        if self.site is not None and text not in self.site:
            raise ValueError(f"Missing {self.lang} string in strings.json: {text!r}")
        return (text if self.site is None else self.site[text]).format(*args)

    def localize(self, chapters):
        return [chapter | {"title": self(chapter["title"]), "context": self(chapter["context"]),
                           "tags": [self.tags.get(tag, tag) for tag in chapter["tags"]]} for chapter in chapters]

    def tier(self, tier):
        code, name = tier.split(" ", 1)
        return code, self(name)


ENGLISH = Locale()


def sources_registry():
    result = {}
    for path in sorted(authored().glob("sources-t*.json")):
        for identifier, source in json.loads(path.read_text(encoding="utf-8")).items():
            if identifier in result:
                raise ValueError(f"Duplicate source ID {identifier}")
            if not source["url"].startswith("https://") or source["status"] not in {"reviewed-documentation", "curriculum-reference"}:
                raise ValueError(f"Invalid source {identifier}")
            result[identifier] = source
    return result


def validate_content(chapter, public_text, sources):
    public = Fragment(public_text).root
    topics = public.find(attribute="data-topic")
    if [topic.attrs["data-topic"] for topic in topics] != [topic["id"] for topic in chapter["topics"]]:
        raise ValueError(f"{chapter['id']}: topic order or count differs from CSV")
    for topic in topics:
        attrs = topic.attrs
        for key in ("data-title", "data-kind", "data-objective", "data-sources"):
            if not attrs.get(key):
                raise ValueError(f"{attrs['data-topic']}: missing {key}")
        if attrs["data-kind"] not in {"concept", "practice"}:
            raise ValueError(f"Invalid topic kind {attrs['data-topic']}")
        if any(identifier not in sources for identifier in attrs["data-sources"].split()):
            raise ValueError(f"Unknown source in {attrs['data-topic']}")
        slides = topic.find("article")
        if not slides:
            raise ValueError(f"No teaching slides for {attrs['data-topic']}")
        for index, slide in enumerate(slides, 1):
            identifier = f"{attrs['data-topic']}-s{index:02}"
            if slide.attrs.get("id") != identifier:
                raise ValueError(f"Expected slide ID {identifier}")
            if not slide.find("h2") or not any("claim" in node.attrs.get("class", "").split() for node in slide.find("p")):
                raise ValueError(f"Missing title/explanation in {identifier}")
            if len(slide.text().split()) < 20:
                raise ValueError(f"Slide contains too little teaching content: {identifier}")
    ids = [node.attrs["id"] for node in public.find(attribute="id")]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{chapter['id']}: duplicate HTML IDs")
    return topics


TRANSLATED_ATTRS = {"data-title", "data-objective"}


def same_structure(source, translation, where):
    """Raise unless the translation keeps every element, and structural attribute of the source; only text may differ."""
    def shape(node):
        return node.tag, {key: value for key, value in node.attrs.items() if key not in TRANSLATED_ATTRS}
    originals, translated = (elements(node) for node in (source, translation))
    if len(originals) != len(translated):
        raise ValueError(f"{where}: {len(translated)} child elements instead of {len(originals)}")
    for original, other in zip(originals, translated):
        here = f"{where} > {original.attrs.get('id') or original.attrs.get('data-topic') or original.tag}"
        if shape(original) != shape(other):
            raise ValueError(f"{here}: element or structural attributes differ from the English source")
        same_structure(original, other, here)


def source_links(topic, sources, t=ENGLISH):
    links = "".join(f'<li><a href="{esc(sources[key]["url"])}" target="_blank" rel="noopener">{esc(sources[key]["title"])}</a></li>'
                    for key in topic.attrs["data-sources"].split())
    return f'<details class="references"><summary>{esc(t("Sources and further reading"))}</summary><ul>{links}</ul></details>'


ICONS = {
    "chevron": "M6 9l6 6 6-6",
    "left": "M15 6l-6 6 6 6",
    "right": "M9 6l6 6-6 6",
    "external": "M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5",
    "fullscreen": "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
    "search": "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4",
    "theme": "M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z",
    "book": "M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 21V5M8 7h7",
    "checklist": "M10 6h10M10 12h10M10 18h10M4 6l1.5 1.5L8 5M4 12l1.5 1.5L8 11M4 18l1.5 1.5L8 17",
    "help": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.7M12 17h.01",
    "repo": "M6 3h12v14H7a2 2 0 0 0-2 2V4a1 1 0 0 1 1-1zM5 19a2 2 0 0 0 2 2h11v-4M9 7h5",
    "code": "M8 8l-4 4 4 4M16 8l4 4-4 4M14 5l-4 14",
    "play": "M3 7a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3zM10 9l5 3-5 3z",
    "chat": "M4 5h16v11H9l-5 4z",
    "cloud": "M7 18h10a4 4 0 0 0 .5-8 6 6 0 0 0-11.4 1A3.5 3.5 0 0 0 7 18z",
    "layers": "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5",
    "download": "M12 4v11M7 11l5 5 5-5M5 20h14",
    "lamp": "M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.1 1 2.1h5c0-1 .4-1.6 1-2.1A6 6 0 0 0 12 3z",
}

RESOURCES = [
    ("book", "Component Reference", "Properties and behaviour of the UI components used in the course.", "component-reference/component-reference.html"),
    ("checklist", "Post-Training Exercises", "Hands-on exercises to consolidate each tier after delivery.", "exercises/exercises.html"),
    ("help", "Online Help", "Official FactoryTalk Optix documentation.", "https://www.rockwellautomation.com/en-us/docs/factorytalk-optix/current/contents-ditamap.html"),
    ("download", "Installation Guide", "System requirements and installation of Studio and Runtime.", "https://www.rockwellautomation.com/en-us/docs/factorytalk-optix/current/installation-guide-ditamap.html"),
    ("lamp", "Knowledgebase", "Rockwell Automation support articles and FAQs. Some need a login.", "https://support.rockwellautomation.com/"),
    ("repo", "GitHub FT Optix samples", "Official sample applications, libraries and templates.", "https://github.com/orgs/FactoryTalk-Optix/repositories"),
    ("code", "NetLogic CheatSheet", "C# NetLogic patterns: threading, nodes, logging and more.", "https://github.com/FactoryTalk-Optix/NetLogic_CheatSheet"),
    ("play", "YouTube", "FactoryTalk Optix video playlist.", "https://www.youtube.com/playlist?list=PL3K_BigUXJ1M1-JpRiwIIhzJUbhwtK3yy"),
    ("chat", "Engage", "Rockwell Automation community forum.", "https://engage.rockwellautomation.com/"),
    ("cloud", "FactoryTalk Hub", "Organizations, entitlements and cloud services.", "https://home.cloud.rockwellautomation.com/"),
    ("layers", "Learning FactoryTalk Optix", "Learning hub with guides, labs and references.", "https://massimovar.github.io/LearningFTOptix/"),
]
# Main-topic chips of the home filter; every chapter must carry at least one of these tags.
FILTER_TAGS = [
    "FTOptix PRO license", "Entitlements", "UI", "Dynamic links", "Events", "OOP", "Communication", "OPC UA", "MQTT",
    "Security", "Alarms", "Database", "Datalogging", "Retentivity", "Recipes", "Report", "Localization", "NetLogic", "Templates",
    "Version control", "Deployment", "High availability", "Diagnostics",
]

def new_tab(t):
    return f'<span class="visually-hidden">{esc(t(" (opens in a new tab)"))}</span>'


def icon(name, cls="icon"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{ICONS[name]}"/></svg>'


def elements(node, tag=None):
    items = [child for child in node.children if isinstance(child, Element)]
    if tag and any(item.tag != tag for item in items):
        raise ValueError(f"Only <{tag}> items are allowed in <{node.tag}>")
    return items


def page(title, body, path, t, kind, chapter_id="", tier=None):
    """Wrap body in the site chrome. path is the page location inside its language folder."""
    up = "../" * path.count("/")
    site = up + "../" * t.folder.count("/")
    asset = f"{site}assets/"
    home = "" if kind == "home" else f"{up}index.html"
    tiers = []
    for index, name in enumerate(TIERS, 1):
        code, label = t.tier(name)
        current = ' aria-current="true"' if name == tier else ""
        tiers.append(f'<a href="{home}#tier-{index}"{current}><b>{code}</b> {esc(label)}</a>')
    languages = []
    for code, name in LANGUAGES.items():
        current = ' aria-current="true"' if code == t.lang else ""
        languages.append(f'<a href="{site}{"" if code == "en" else code + "/"}{path}" hreflang="{code}" lang="{code}" title="{name}"{current}>{code.upper()}</a>')
    suffix = "" if t.lang == "en" else f"-{t.lang}"
    scripts = (f'<script defer src="{asset}strings{suffix}.js"></script>\n' if suffix else "") + (f'<script defer src="{asset}course-data{suffix}.js"></script>\n' if kind == "home" else "") + f'<script defer src="{asset}course.js"></script>'
    footer = "" if kind == "chapter" else f'<footer class="course-footer">{esc(t("FactoryTalk Optix Technical Training · English · Documentation baseline 1.8"))}</footer>\n'
    return f'''<!doctype html>
<html lang="{t.lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | {esc(t("FactoryTalk Optix Training"))}</title>
<script src="{asset}theme.js"></script>
<link rel="stylesheet" href="{asset}course.css">
{scripts}</head>
<body class="{kind}-page" data-chapter="{esc(chapter_id)}">
<a class="skip-link" href="#main">{esc(t("Skip to content"))}</a>
<header class="site-header"><div class="header-inner">
<a class="brand" href="{up}index.html"><img src="{asset}logo_FTOptix_white.svg" alt="FactoryTalk Optix" width="68" height="38"><span><strong>{esc(t("Technical Training"))}</strong><small>{esc(t("Instructor-led course · Optix 1.8 baseline"))}</small></span></a>
<nav class="tier-nav" aria-label="{esc(t("Course tiers"))}">{"".join(tiers)}</nav>
<button class="theme-button" type="button" aria-label="{esc(t("Switch colour theme"))}" title="{esc(t("Switch colour theme"))}" data-theme-toggle>{icon("theme")}</button>
<nav class="lang-switch" aria-label="{esc(t("Language"))}">{"".join(languages)}</nav>
</div></header>
{body}
{footer}</body></html>
'''


def prerequisite_items(chapter, lookup, prefix, t=ENGLISH):
    return "".join(f'<li><a href="{prefix}{key}.html" target="_blank" rel="noopener"><span class="chapter-number">{lookup[key]["number"]}</span> {esc(lookup[key]["title"])}{new_tab(t)}</a></li>'
                   for key in chapter["prerequisites"])


def chapter_tile(chapter, lookup, t=ENGLISH):
    code = chapter["tier"].split(" ", 1)[0]
    items = prerequisite_items(chapter, lookup, "chapters/", t)
    prerequisites = f'<ul class="prereq-list">{items}</ul>' if items else f'<span class="prereq-none">{esc(t("none"))}</span>'
    tags = "".join(f'<li><button type="button" class="tag" data-tag="{esc(tag)}">{esc(tag)}</button></li>' for tag in chapter["tags"])
    count = len(chapter["topics"])
    return f'''<li class="chapter-tile" data-chapter="{chapter['id']}">
<div class="tile-head"><h3 class="tile-title"><a class="tile-link" href="chapters/{chapter['id']}.html"><span class="chapter-number">{chapter['number']}</span> {esc(chapter['title'])}</a></h3><span class="tile-tier">{code}</span><span class="tile-meta">{esc(t("{0} topic" if count == 1 else "{0} topics", count))} &middot; {esc(chapter['hours'])} h</span></div>
<div class="tile-row"><span class="context-pill"><span>{esc(t("Data context"))}</span>{esc(chapter['context'])}</span><ul class="tag-list" aria-label="{esc(t("Tags"))}">{tags}</ul></div>
<div class="tile-row tile-prereq"><span class="tile-label">{esc(t("Prerequisites"))}</span>{prerequisites}</div>
<div class="tile-row tile-matches" hidden><span class="tile-label">{esc(t("Matching topics"))}</span><ul class="match-list"></ul></div>
</li>'''


def catalog(chapters, t=ENGLISH):
    lookup = {chapter["id"]: chapter for chapter in chapters}
    site = "../" * t.folder.count("/")
    sections = []
    for index, tier in enumerate(TIERS, 1):
        members = [chapter for chapter in chapters if chapter["tier"] == tier]
        code, name = t.tier(tier)
        topics = sum(len(chapter["topics"]) for chapter in members)
        sections.append(f'''<section class="tier-block" id="tier-{index}" data-tier="{index}">
<h2 class="block-heading"><button class="block-toggle" type="button" aria-expanded="true" aria-controls="tier-{index}-list"><span class="tier-code">{code}</span><span class="block-title">{esc(name)}</span><span class="block-meta">{esc(t("{0} chapters", len(members)))} &middot; {esc(t("{0} topics", topics))}</span>{icon("chevron", "chevron")}</button></h2>
<ol class="chapter-list" id="tier-{index}-list">{"".join(chapter_tile(chapter, lookup, t) for chapter in members)}</ol></section>''')
    cards = []
    for name, title, description, url in RESOURCES:
        external = url.startswith("https://")
        target = ' target="_blank" rel="noopener"' if external else ""
        href = url if external or authored("site", t.folder, url).exists() else site + url  # untranslated pages fall back to English
        cards.append(f'<li><a class="resource-card" href="{href}"{target}>{icon(name, "resource-icon")}<span class="resource-title">{esc(t(title))}{icon("external", "external-icon") if external else ""}</span><span class="resource-desc">{esc(t(description))}</span>{new_tab(t) if external else ""}</a></li>')
    summary = " &middot; ".join(esc(t(text, count)) for text, count in (("{0} tiers", len(TIERS)), ("{0} chapters", len(chapters)), ("{0} topics", sum(len(chapter["topics"]) for chapter in chapters))))
    main = [t.tags.get(tag, tag) for tag in FILTER_TAGS]
    usage = collections.Counter(tag for chapter in chapters for tag in chapter["tags"] if tag in main)
    unreachable = [chapter["id"] for chapter in chapters if not usage.keys() & set(chapter["tags"])]
    if unreachable or len(usage) != len(main):
        raise ValueError(f"Home filter chips must cover every chapter and exist as tags: {unreachable or sorted(set(main) - set(usage))}")
    chips = "".join(f'<button type="button" class="chip" data-tag="{esc(tag)}" aria-pressed="false">{esc(tag)}<span class="chip-count">{usage[tag]}</span></button>' for tag in main)
    return page(t("Course"), f'''<main id="main" class="home">
<div class="home-bar"><h1>{esc(t("Course chapters"))}</h1><p class="search-status" data-search-status role="status" data-default="{summary}">{summary}</p>
<div class="home-actions"><button type="button" class="text-button" data-show-tags aria-pressed="false">{esc(t("Show tags"))}</button><button type="button" class="text-button" data-expand-all>{esc(t("Expand all"))}</button><button type="button" class="text-button" data-collapse-all>{esc(t("Collapse all"))}</button></div></div>
<section class="filter-area" aria-label="{esc(t("Filter chapters"))}">
<div class="filter-search"><form class="search-form" role="search" action="index.html" method="get"><label class="visually-hidden" for="course-search">{esc(t("Search chapters, topics and tags"))}</label>{icon("search", "search-icon")}<input id="course-search" name="q" type="search" placeholder="{esc(t("Search chapters, topics, tags"))}" autocomplete="off" enterkeyhint="search"><kbd aria-hidden="true">/</kbd></form>
<button type="button" class="text-button" data-clear-search hidden>{esc(t("Clear filters"))}</button></div>
<div class="chip-list" role="group" aria-label="{esc(t("Filter by tag"))}">{chips}</div></section>
<ol class="chapter-list search-list" data-search-results aria-label="{esc(t("Search results"))}" hidden></ol>
<div class="tiers">{"".join(sections)}</div>
<section class="tier-block resources-block" id="resources" data-tier="resources">
<h2 class="block-heading"><button class="block-toggle" type="button" aria-expanded="true" aria-controls="resources-list"><span class="block-title">{esc(t("Resources and useful links"))}</span><span class="block-meta">{esc(t("{0} links", len(RESOURCES)))}</span>{icon("chevron", "chevron")}</button></h2>
<ul class="resource-grid" id="resources-list">{"".join(cards)}</ul></section></main>''', "index.html", t, kind="home")


def part_badge(part, parts, t):
    return Element("span", {"class": "slide-part"}, [Element("span", {"class": "visually-hidden"}, [t(", part {0} of {1}", part, parts)]), Element("span", {"aria-hidden": "true"}, [f"{part}/{parts}"])])


def slide_titles(topic):
    """Return (slide, title, part, parts) per slide. A slide's data-title overrides the topic title; parts count slides sharing a title."""
    slides = topic.find("article")
    titles = [slide.attrs.get("data-title") or topic.attrs["data-title"] for slide in slides]
    return [(slide, title, titles[:index + 1].count(title), titles.count(title)) for index, (slide, title) in enumerate(zip(slides, titles))]


def titled_slide(slide, title, part, parts, t=ENGLISH):
    """Return a copy whose heading is the topic title; the authored heading becomes the subtitle."""
    slide = copy.deepcopy(slide)
    slide.attrs.pop("data-title", None)
    position = next((index for index, child in enumerate(slide.children) if isinstance(child, Element) and child.tag == "h2"), None)
    if position is None:
        raise ValueError(f"{slide.attrs.get('id')}: the h2 must be a direct child of the slide")
    heading = slide.children[position]
    if compact(heading.text()) != compact(title):  # a subtitle that repeats the title is not shown
        slide.children.insert(position + 1, Element("p", {"class": "slide-subtitle"}, heading.children))
    heading.children = [title] + ([part_badge(part, parts, t)] if parts > 1 else [])
    return slide


def menu_name(slide, title, parts):
    """Slides that share a title are named after their own heading, so names do not repeat. Lab slides always start with the lab title."""
    heading = compact(slide.find("h2")[0].text())
    if parts == 1 or heading == title:
        return title
    return f'{title}: {heading.split(" — ")[-1]}' if title.startswith("🛠") else heading


def slide_entries(topics):
    """Return (slide id, topic number, menu name) for every slide of a chapter."""
    return [(slide.attrs["id"], number, menu_name(slide, title, parts)) for number, topic in enumerate(topics, 1) for slide, title, _, parts in slide_titles(topic)]


def course_nav(chapters, outline, current, t=ENGLISH):
    """Side menu with every chapter; only the current tier and chapter are expanded, and the chapter owns the in-page slide links.
    Slides are numbered chapter.topic, or chapter.topic.slide when the topic spans several slides."""
    groups = []
    for tier in TIERS:
        rows = []
        for chapter in (item for item in chapters if item["tier"] == tier):
            here = chapter["id"] == current
            links = []
            totals, seen = collections.Counter(entry[1] for entry in outline[chapter["id"]]), collections.Counter()
            for sid, number, title in outline[chapter["id"]]:
                seen[number] += 1
                index = f'{chapter["number"]}.{number}' + (f".{seen[number]}" if totals[number] > 1 else "")
                target = f'href="#{sid}" data-slide-link="{sid}" title="{esc(title)}"' if here else f'href="{chapter["id"]}.html#{sid}"'
                links.append(f'<li><a {target}><span class="topic-index">{index}</span><span class="topic-title">{esc(title)}</span></a></li>')
            state = " open data-current" if here else ""
            note = f'<span class="visually-hidden"> ({esc(t("current chapter"))})</span>' if here else ""
            rows.append(f'<li><details class="nav-chapter"{state}><summary>{icon("chevron", "chevron")}<span class="nav-number">{chapter["number"]}</span><span class="nav-title">{esc(chapter["title"])}{note}</span></summary><ol class="nav-slides">{"".join(links)}</ol></details></li>')
        if rows:
            code, name = t.tier(tier)
            state = " open" if any(item["id"] == current and item["tier"] == tier for item in chapters) else ""
            groups.append(f'<li><details class="nav-tier"{state}><summary>{icon("chevron", "chevron")}<span><b>{code}</b> {esc(name)}</span></summary><ol>{"".join(rows)}</ol></details></li>')
    contents = esc(t("Course contents"))
    return f'<nav class="topic-sidebar" id="topic-sidebar" aria-label="{contents}"><h2 class="visually-hidden">{contents}</h2><ol class="nav-tiers">{"".join(groups)}</ol></nav>'


def chapter_page(chapter, topics, chapters, sources, outline, t=ENGLISH):
    lookup = {item["id"]: item for item in chapters}
    content = []
    for topic in topics:
        for entry in slide_titles(topic):
            slide = titled_slide(*entry, t)
            slide.attrs.update({"data-topic-id": topic.attrs["data-topic"], "data-topic-title": topic.attrs["data-title"], "data-kind": topic.attrs["data-kind"]})
            content.append(slide.render() + source_links(topic, sources, t))
    items = prerequisite_items(chapter, lookup, "", t)
    code, tier_name = t.tier(chapter["tier"])
    tier_index = TIERS.index(chapter["tier"]) + 1
    heading = f'<span class="chapter-number">{chapter["number"]}</span> {esc(chapter["title"])}'
    prerequisites, sources_title = esc(t("Prerequisites")), esc(t("Sources and further reading"))
    static = f'<section class="prerequisite-static"><h2>{prerequisites}</h2><ul>{items}</ul></section>' if items else ""
    dialog = f'''<dialog class="prerequisites" aria-labelledby="prerequisite-title"><form method="dialog"><h2 id="prerequisite-title">{prerequisites}</h2><p class="dialog-chapter">{heading}</p><ul class="prereq-list">{items}</ul><button class="primary-button" value="ok" autofocus>{esc(t("I understand"))}</button></form></dialog>''' if items else ""
    index = chapters.index(chapter)
    if index + 1 < len(chapters):
        following = chapters[index + 1]
        next_link = f'<a class="next-chapter" href="{following["id"]}.html" hidden>{esc(t("Next chapter:"))} {following["number"]} {esc(following["title"])}{icon("right")}</a>'
    else:
        next_link = f'<a class="next-chapter" href="../index.html" hidden>{esc(t("Back to the course"))}</a>'
    return page(f'{chapter["number"]} {chapter["title"]}', f'''<div class="chapter-bar"><a class="crumb" href="../index.html#tier-{tier_index}">{code} {esc(tier_name)}</a>{icon("right", "crumb-separator")}<h1>{heading}</h1><span class="context-pill"><span>{esc(t("Data context"))}</span>{esc(chapter["context"])}</span>
<button class="topics-toggle" type="button" aria-expanded="false" aria-controls="topic-sidebar">{esc(t("Topics"))}</button></div>
<div class="chapter-layout">{course_nav(chapters, outline, chapter["id"], t)}
<main id="main" class="deck"><div class="route-error" role="alert" hidden><h2>{esc(t("Slide not found"))}</h2><p>{esc(t("This link does not identify a slide in this chapter. Select a topic from the menu."))}</p></div>
{static}<div class="slides">{"".join(content)}</div>
<div class="slide-controls"><button type="button" class="nav-button" data-prev>{icon("left")}{esc(t("Previous"))}</button><p data-progress role="status" aria-live="polite"></p><button type="button" class="text-button" data-sources-open aria-haspopup="dialog">{esc(t("Sources"))}</button>{next_link}<button type="button" class="nav-button primary-button" data-next>{esc(t("Next"))}{icon("right")}</button><button type="button" class="nav-button fullscreen-button" data-fullscreen aria-pressed="false" aria-keyshortcuts="F" aria-label="{esc(t("Full screen"))}" title="{esc(t("Full screen"))} (F)" hidden>{icon("fullscreen")}</button></div></main></div>
<dialog class="sources-dialog" aria-labelledby="sources-title"><form method="dialog"><h2 id="sources-title">{sources_title}</h2><p class="dialog-chapter" data-sources-topic></p><ul data-sources-list></ul><button class="primary-button" value="close">{esc(t("Close"))}</button></form></dialog>
{dialog}''', f'chapters/{chapter["id"]}.html', t, kind="chapter", chapter_id=chapter["id"], tier=chapter["tier"])


def search_data(chapters, parsed, text, t=ENGLISH):
    """Chapter metadata for the home-page search; text(raw CSV topic, authored topic) returns the searchable topic body."""
    return [chapter | {"tier": " ".join(t.tier(chapter["tier"])), "topics": [
        {"id": raw["id"], "title": topic.attrs["data-title"], "text": text(raw, topic), "href": f"chapters/{chapter['id']}.html#{topic.find('article')[0].attrs['id']}"}
        for raw, topic in zip(chapter["topics"], parsed[chapter["id"]])]} for chapter in chapters]


def build():
    chapters = load_curriculum()
    sources = sources_registry()
    outputs = {}
    english = {chapter["id"]: authored("en", "chapters", f"{chapter['id']}.html").read_text(encoding="utf-8") for chapter in chapters}
    parsed = {chapter["id"]: validate_content(chapter, english[chapter["id"]], sources) for chapter in chapters}
    outline = {ch_id: slide_entries(topics) for ch_id, topics in parsed.items()}
    for chapter in chapters:
        ch_id, topics = chapter["id"], parsed[chapter["id"]]
        outputs[f"course/website/chapters/{ch_id}.html"] = chapter_page(chapter, topics, chapters, sources, outline)
    outputs["course/website/index.html"] = catalog(chapters)
    outputs["course/website/assets/course-data.js"] = "window.COURSE_DATA = " + json.dumps(search_data(chapters, parsed, lambda raw, topic: compact(raw["raw"])), ensure_ascii=True) + ";\n"
    for lang in LANGUAGES:
        if lang == "en" or not authored(lang, "strings.json").exists():
            continue
        t = Locale(lang)
        local = t.localize(chapters)
        translated = {}
        for chapter in chapters:
            ch_id = chapter["id"]
            text = authored(lang, "chapters", f"{ch_id}.html").read_text(encoding="utf-8")
            translated[ch_id] = validate_content(chapter, text, sources)
            same_structure(Fragment(english[ch_id]).root, Fragment(text).root, ch_id)
        local_outline = {ch_id: slide_entries(topics) for ch_id, topics in translated.items()}
        for chapter in local:
            outputs[f"course/website/{t.folder}chapters/{chapter['id']}.html"] = chapter_page(chapter, translated[chapter["id"]], local, sources, local_outline, t)
        outputs[f"course/website/{t.folder}index.html"] = catalog(local, t)
        topic_text = lambda raw, topic: compact(" ".join([topic.attrs["data-objective"]] + [heading.text() for heading in topic.find("h2")]))
        outputs[f"course/website/assets/course-data-{lang}.js"] = "window.COURSE_DATA = " + json.dumps(search_data(local, translated, topic_text, t), ensure_ascii=True) + ";\n"
        outputs[f"course/website/assets/strings-{lang}.js"] = "window.COURSE_STRINGS = " + json.dumps(t.scripts, ensure_ascii=True, indent=0) + ";\n"
    for file in filter(Path.is_file, authored("site").rglob("*")):
        outputs[f"course/website/{file.relative_to(authored('site')).as_posix()}"] = file.read_bytes()
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        outputs = {ROOT / name: content if isinstance(content, bytes) else content.encode("utf-8") for name, content in build().items()}
        if args.check:
            stale = [path for path, content in outputs.items() if not path.exists() or path.read_bytes() != content]
            foreign = [path for path in ROOT.joinpath("course", "website").rglob("*") if path.is_file() and path not in outputs]
            if stale or foreign:
                raise ValueError("\n".join([f"Stale: {path}" for path in stale] + [f"Not generated by the build: {path}" for path in foreign]))
        else:
            for path, content in outputs.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
        print(f"{'Checked' if args.check else 'Generated'} {len(outputs)} files; complete CSV curriculum validated.")
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Course build failed: {error}\n")


if __name__ == "__main__":
    main()
