#!/usr/bin/env python3
"""
Builds the published website (publicar/) from the sources in fuente/.

Why it exists (Daniel, 2 Dec 2026): the site is published in Spanish, English, Portuguese and Chinese (simplified and
traditional). Writing every page by hand in each language would mean keeping about 30 copies in step, so:
  - the Spanish pages in fuente/ are the only pages anyone edits;
  - the shared blocks (icon set, top bar, header, footer) are written once, in fuente/_partes/, and included in
    every page with a line such as  <!-- incluir: cabecera -->;
  - the other languages are written from the Spanish pages with the translation files in fuente/_idiomas/
    (one JSON file per language: Spanish text -> translated text).

Run it from the repository folder:   python tools/construir.py
Preview the result by opening publicar/index.html (VS Code Live Preview). GitHub runs the same command before it
publishes, with --url set to the site's address so the language links search engines read are absolute.

The build stops with an error, and publishes nothing, when:
  - a Spanish text in a translated page has no translation in one of the languages (the list is printed);
  - a translation does not keep the numbers of its Spanish text (guarantees, doses and years must survive);
  - a page includes a block that does not exist in fuente/_partes/.

Standard library only: nothing to install beyond Python 3.10 or newer.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import urllib.parse
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
SOURCE_FOLDER = REPOSITORY / "fuente"
BLOCKS_FOLDER = SOURCE_FOLDER / "_partes"
TRANSLATIONS_FOLDER = SOURCE_FOLDER / "_idiomas"
DEFAULT_OUTPUT_FOLDER = REPOSITORY / "publicar"
DEFAULT_SITE_URL = "https://www.tecnoagro.com.py/"


@dataclass(frozen=True)
class Language:
    """One published language. The folder is where its pages live in publicar/ ("" for Spanish, at the root)."""

    code: str
    folder: str
    html_lang: str
    native_name: str
    short_name: str
    switcher_label: str
    flag: str  # fuente/img/banderas/<flag>.svg, shown in the language menu (Daniel, 2 Dec 2026)
    share_locale: str  # og:locale for link previews; Open Graph wants language_TERRITORY with an underscore


SPANISH = Language("es", "", "es", "Español", "ES", "Idioma", "es", "es_PY")
LANGUAGES = [
    SPANISH,
    Language("en", "en", "en", "English", "EN", "Language", "gb", "en_US"),
    Language("pt", "pt", "pt-BR", "Português", "PT", "Idioma", "br", "pt_BR"),
    Language("zh-hans", "zh-hans", "zh-Hans", "简体中文", "简体", "语言", "cn", "zh_CN"),
    Language("zh-hant", "zh-hant", "zh-Hant", "繁體中文", "繁體", "語言", "tw", "zh_TW"),
]
# Visitors whose browser language is none of the above get English (Daniel, 2 Dec 2026), so it is also x-default.
FALLBACK_LANGUAGE_CODE = "en"

# Pages written in every language. The jobs page stays Spanish only, as hiring is local (Daniel, 2 Dec 2026).
TRANSLATED_PAGES = [
    "index.html",
    "fertilizantes-de-base.html",
    "fertilizantes-foliares.html",
    "inoculantes.html",
    "asesoramiento-tecnico.html",
]
SPANISH_ONLY_PAGES = ["trabaja-con-nosotros.html"]
# Any other .html file at the top of fuente/ (the forwarding pages for the old Wix addresses) is copied as it is.

INCLUDE_PATTERN = re.compile(r"<!-- incluir: ([a-z-]+) -->")
SWITCHER_MARKER = "<!-- selector-idioma -->"
HOME_LINK_VARIABLE = "{{inicio}}"

# The picture shown when a page is shared on WhatsApp, Facebook, LinkedIn or X: fuente/img/compartir-<code>.jpg,
# one per language, 1200 x 630 (the size those apps crop to). Kept under 300 KB, as WhatsApp drops larger ones.
SHARE_IMAGE_WIDTH = 1200
SHARE_IMAGE_HEIGHT = 630
TITLE_PATTERN = re.compile(r"<title>(.*?)</title>", re.DOTALL)
DESCRIPTION_PATTERN = re.compile(r'<meta name="description" content="([^"]*)">')

# Elements whose content is code, not text. <title> and <textarea> are not here: recent Python versions also flag
# them in cdata_elem, but their content is text a person reads.
CODE_ELEMENTS = ("script", "style")

# Attributes whose value is text a person reads or hears.
TRANSLATABLE_ATTRIBUTES = ("alt", "aria-label", "title", "placeholder", "data-etiqueta-reproducir")
# Attributes holding addresses that must point one folder up from a language folder.
ADDRESS_ATTRIBUTES = ("href", "src", "poster")

# Text that needs no translation: numbers, units and symbols only, e-mail addresses, @handles and web addresses.
NOTHING_TO_TRANSLATE = re.compile(
    r"^(?:[\s\d.,:;%()+\-–—×/·•|©®™°ºª→←…\"'!¡?¿#&*=⁰¹²³⁴⁵⁶⁷⁸⁹]*"
    r"|\S+@\S+\.\S+|@\w+|https?://\S+)$"
)
NUMBER_PATTERN = re.compile(r"\d+")


class BuildError(Exception):
    """A problem that must stop the build; the message says what to fix."""


@dataclass
class Translations:
    """One language's translations: exact texts, plus patterns where {} stands for a product name."""

    exact: dict[str, str]
    patterns: list[tuple[re.Pattern[str], str]]

    def find(self, spanish: str) -> str | None:
        exact_match = self.exact.get(spanish)
        if exact_match is not None:
            return exact_match
        for pattern, translated_template in self.patterns:
            match = pattern.fullmatch(spanish)
            if match:
                product_name = match.group(1)
                translated_name = self.exact.get(product_name, product_name)
                return translated_template.replace("{}", translated_name)
        return None


def normalize(text: str) -> str:
    """The form a text is looked up by: entities decoded, every run of spaces and line breaks made one space."""
    return " ".join(html.unescape(text).split())


def load_translations(language: Language) -> Translations:
    """Reads fuente/_idiomas/<code>.json and checks that every translation keeps its numbers."""
    path = TRANSLATIONS_FOLDER / f"{language.code}.json"
    entries: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))

    exact: dict[str, str] = {}
    patterns: list[tuple[re.Pattern[str], str]] = []
    wrong_numbers: list[str] = []
    for spanish, translated in entries.items():
        if spanish.startswith("_"):
            continue  # a note for translators, not a text
        spanish_numbers = sorted(NUMBER_PATTERN.findall(spanish))
        translated_numbers = sorted(NUMBER_PATTERN.findall(translated))
        if spanish_numbers != translated_numbers:
            wrong_numbers.append(f"  {spanish!r} -> {translated!r}")
        key = normalize(spanish)
        if "{}" in key:
            pattern = re.compile(re.escape(key).replace(re.escape("{}"), "(.+)"))
            patterns.append((pattern, translated))
        else:
            exact[key] = translated

    if wrong_numbers:
        listed = "\n".join(wrong_numbers)
        raise BuildError(f"{path.name}: these translations do not keep the numbers of the Spanish text:\n{listed}")
    return Translations(exact, patterns)


def load_texts_that_stay_the_same() -> set[str]:
    """Product and brand names and other texts written the same in every language (fuente/_idiomas/iguales.txt)."""
    path = TRANSLATIONS_FOLDER / "iguales.txt"
    lines = path.read_text(encoding="utf-8").splitlines()
    return {normalize(line) for line in lines if line.strip() and not line.startswith("#")}


def expand_includes(page_html: str, page_name: str) -> str:
    """Replaces each <!-- incluir: name --> with fuente/_partes/name.html, and {{inicio}} with the home link."""

    def block_text(match: re.Match[str]) -> str:
        block_path = BLOCKS_FOLDER / f"{match.group(1)}.html"
        if not block_path.exists():
            raise BuildError(f"{page_name} includes '{match.group(1)}', but {block_path} does not exist.")
        return block_path.read_text(encoding="utf-8").rstrip("\n")

    expanded = INCLUDE_PATTERN.sub(block_text, page_html)
    # On the home page the menu jumps within the page (#productos); elsewhere it opens the home page there.
    home_link = "" if page_name == "index.html" else "index.html"
    return expanded.replace(HOME_LINK_VARIABLE, home_link)


@dataclass
class TextNode:
    start: int
    end: int


@dataclass
class StartTag:
    start: int
    end: int
    name: str
    attributes: list[tuple[str, str | None]]


class PageReader(HTMLParser):
    """Finds where every text and every start tag sits in the page, so they can be replaced in place."""

    def __init__(self, page_html: str) -> None:
        super().__init__(convert_charrefs=True)
        self.page_html = page_html
        self.line_starts = [0]
        for index, character in enumerate(page_html):
            if character == "\n":
                self.line_starts.append(index + 1)
        self.texts: list[TextNode] = []
        self.tags: list[StartTag] = []

    def _offset(self) -> int:
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._record_tag(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._record_tag(tag, attrs)

    def _record_tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        start = self._offset()
        raw_tag = self.get_starttag_text() or ""
        self.tags.append(StartTag(start, start + len(raw_tag), tag, attrs))

    def handle_data(self, data: str) -> None:
        if self.cdata_elem in CODE_ELEMENTS:
            return
        start = self._offset()
        next_tag = self.page_html.find("<", start)
        end = len(self.page_html) if next_tag == -1 else next_tag
        if html.unescape(self.page_html[start:end]) != data:
            raise BuildError(f"Could not locate a text in the page near character {start}; the parser lost its place.")
        self.texts.append(TextNode(start, end))


def needs_translation(text: str, same_everywhere: set[str]) -> bool:
    return bool(text) and text not in same_everywhere and not NOTHING_TO_TRANSLATE.match(text)


def translate_text(text: str, translations: Translations, same_everywhere: set[str], missing: set[str]) -> str | None:
    """The translation of a text, or None when it stays as it is. A text with no translation is added to missing."""
    if not needs_translation(text, same_everywhere):
        return None
    translated = translations.find(text)
    if translated is None:
        missing.add(text)
    return translated


def address_from_language_folder(address: str) -> str:
    """Where an address in a Spanish page points to when the page is written into a language folder."""
    is_external = re.match(r"^[a-z][a-z0-9+.-]*:", address) is not None
    if not address or is_external or address.startswith(("#", "/", "//")):
        return address
    page_part = address.split("#", 1)[0].split("?", 1)[0]
    if page_part in TRANSLATED_PAGES:
        return address  # the same page exists in this language, in this folder
    return "../" + address  # shared files (css, img, js...) and Spanish-only pages live one folder up


def whatsapp_address(address: str, translations: Translations, same_everywhere: set[str], missing: set[str]) -> str:
    """Translates the message a WhatsApp link writes for the visitor (?text=...)."""
    parts = urllib.parse.urlsplit(address)
    query = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
    if "text" not in query:
        return address
    message = normalize(query["text"][0])
    translated = translate_text(message, translations, same_everywhere, missing)
    if translated is None:
        return address
    new_query = urllib.parse.urlencode({"text": translated}, quote_via=urllib.parse.quote)
    return urllib.parse.urlunsplit(parts._replace(query=new_query))


def set_attribute(raw_tag: str, name: str, value: str) -> str:
    """Rewrites one double-quoted attribute in a start tag; the tag must already have it."""
    pattern = re.compile(r'(\s' + re.escape(name) + r'=")[^"]*(")')
    escaped = html.escape(value, quote=True)
    rewritten, count = pattern.subn(lambda match: match.group(1) + escaped + match.group(2), raw_tag, count=1)
    if count != 1:
        raise BuildError(f"Expected a double-quoted {name}=\"...\" in {raw_tag[:80]}")
    return rewritten


def translate_page(
    page_html: str, language: Language, translations: Translations, same_everywhere: set[str], missing: set[str]
) -> str:
    """Writes the Spanish page in another language: its texts, its read-aloud attributes, its addresses, its lang."""
    reader = PageReader(page_html)
    reader.feed(page_html)
    reader.close()

    replacements: list[tuple[int, int, str]] = []

    for node in reader.texts:
        raw = page_html[node.start:node.end]
        text = normalize(raw)
        translated = translate_text(text, translations, same_everywhere, missing)
        if translated is None:
            continue
        leading_space = raw[: len(raw) - len(raw.lstrip())]
        trailing_space = raw[len(raw.rstrip()):]
        replacements.append((node.start, node.end, leading_space + html.escape(translated, quote=False) + trailing_space))

    for tag in reader.tags:
        raw_tag = page_html[tag.start:tag.end]
        new_tag = raw_tag
        attributes = dict(tag.attributes)

        if tag.name == "html":
            new_tag = set_attribute(new_tag, "lang", language.html_lang)

        for name in TRANSLATABLE_ATTRIBUTES:
            value = attributes.get(name)
            if value is None:
                continue
            translated = translate_text(normalize(value), translations, same_everywhere, missing)
            if translated is not None:
                new_tag = set_attribute(new_tag, name, translated)

        if tag.name == "meta" and attributes.get("name") == "description":
            translated = translate_text(normalize(attributes.get("content") or ""), translations, same_everywhere, missing)
            if translated is not None:
                new_tag = set_attribute(new_tag, "content", translated)

        for name in ADDRESS_ATTRIBUTES:
            value = attributes.get(name)
            if value is None:
                continue
            new_value = address_from_language_folder(value)
            if new_value.startswith("https://wa.me/"):
                new_value = whatsapp_address(new_value, translations, same_everywhere, missing)
            if new_value != value:
                new_tag = set_attribute(new_tag, name, new_value)

        srcset = attributes.get("srcset")
        if srcset:
            candidates = [candidate.strip().split(" ", 1) for candidate in srcset.split(",")]
            new_srcset = ", ".join(" ".join([address_from_language_folder(parts[0])] + parts[1:]) for parts in candidates)
            if new_srcset != srcset:
                new_tag = set_attribute(new_tag, "srcset", new_srcset)

        if new_tag != raw_tag:
            replacements.append((tag.start, tag.end, new_tag))

    translated_html = page_html
    for start, end, new_text in sorted(replacements, reverse=True):
        translated_html = translated_html[:start] + new_text + translated_html[end:]
    return translated_html


def page_path(page_name: str, language: Language) -> str:
    """Path of a page in a language, from the site root."""
    return f"{language.folder}/{page_name}" if language.folder else page_name


def relative_link(from_language: Language, to_path: str) -> str:
    return ("../" if from_language.folder else "") + to_path


def flag_image(current: Language, language: Language) -> str:
    """A small flag for a language; decorative, since the language name is written next to it."""
    source = relative_link(current, f"img/banderas/{language.flag}.svg")
    return f'<img class="bandera" src="{source}" alt="" width="20" height="15">'


def language_switcher(page_name: str, current: Language) -> str:
    """The language menu in the top bar: the same page in each language (the home page where a page is Spanish only)."""
    items = []
    for language in LANGUAGES:
        target_page = page_name if page_name in TRANSLATED_PAGES else "index.html"
        target = page_path(target_page, language)
        current_mark = ' aria-current="true"' if language == current else ""
        items.append(
            f'          <li><a href="{relative_link(current, target)}" hreflang="{language.html_lang}" '
            f'lang="{language.html_lang}" data-idioma="{language.code}"{current_mark}>'
            f'{flag_image(current, language)}{language.native_name}</a></li>'
        )
    item_lines = "\n".join(items)
    return (
        f'<details class="idioma">\n'
        f'      <summary aria-label="{current.switcher_label}: {current.native_name}">'
        f'{flag_image(current, current)}{current.short_name}</summary>\n'
        f'      <ul class="idioma-lista">\n{item_lines}\n      </ul>\n'
        f'    </details>'
    )


def share_tags(page_html: str, page_name: str, current: Language, site_url: str) -> list[str]:
    """Open Graph tags: the card (picture, title, text) that WhatsApp, Facebook, LinkedIn and X show for a shared link.

    The title and text are the page's own <title> and meta description, already in the page's language.
    The addresses must be absolute, as those apps read the tags without knowing the page's address.
    """
    title_match = TITLE_PATTERN.search(page_html)
    description_match = DESCRIPTION_PATTERN.search(page_html)
    if title_match is None or description_match is None:
        raise BuildError(f"{page_name} ({current.code}): the share card needs a <title> and a meta description.")
    title = html.escape(html.unescape(title_match.group(1).strip()))
    description = description_match.group(1)  # an attribute value already, so already escaped
    page_address = site_url + page_path(page_name, current)
    image_address = f"{site_url}img/compartir-{current.code}.jpg"

    properties = [
        ("og:type", "website"),
        ("og:site_name", "Tecno Agro S.R.L."),
        ("og:title", title),
        ("og:description", description),
        ("og:url", page_address),
        ("og:image", image_address),
        ("og:image:width", str(SHARE_IMAGE_WIDTH)),
        ("og:image:height", str(SHARE_IMAGE_HEIGHT)),
        ("og:locale", current.share_locale),
    ]
    if page_name in TRANSLATED_PAGES:
        other_languages = [language for language in LANGUAGES if language != current]
        properties.extend(("og:locale:alternate", language.share_locale) for language in other_languages)

    lines = [f'<meta property="{name}" content="{value}">' for name, value in properties]
    lines.append('<meta name="twitter:card" content="summary_large_image">')  # X: the large picture, not a thumbnail
    return lines


def head_additions(page_html: str, page_name: str, current: Language, site_url: str) -> str:
    """Language links for search engines, the share card, and the script that remembers and suggests the language."""
    lines = []
    if page_name in TRANSLATED_PAGES:
        for language in LANGUAGES:
            lines.append(
                f'<link rel="alternate" hreflang="{language.html_lang}" href="{site_url}{page_path(page_name, language)}">'
            )
        fallback = next(language for language in LANGUAGES if language.code == FALLBACK_LANGUAGE_CODE)
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{site_url}{page_path(page_name, fallback)}">')
    lines.extend(share_tags(page_html, page_name, current, site_url))
    lines.append(f'<script src="{relative_link(current, "js/idioma.js")}"></script>')
    return "\n".join(lines) + "\n"


def finish_page(page_html: str, page_name: str, language: Language, site_url: str) -> str:
    if SWITCHER_MARKER not in page_html:
        raise BuildError(f"{page_name}: the top bar has no {SWITCHER_MARKER} for the language menu.")
    with_switcher = page_html.replace(SWITCHER_MARKER, language_switcher(page_name, language))
    additions = head_additions(with_switcher, page_name, language, site_url)
    return with_switcher.replace("</head>", additions + "</head>", 1)


def copy_shared_files(output_folder: Path) -> None:
    """Copies css, fonts, img, js, video... (everything except pages and the _ folders) to the output root."""
    for item in SOURCE_FOLDER.iterdir():
        if item.name.startswith("_") or item.suffix == ".html":
            continue
        destination = output_folder / item.name
        if item.is_dir():
            shutil.copytree(item, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(item, destination)


def build(site_url: str, output_folder: Path) -> None:
    translations = {language.code: load_translations(language) for language in LANGUAGES if language != SPANISH}
    same_everywhere = load_texts_that_stay_the_same()

    pages: dict[str, str] = {}  # file name in publicar/ -> content
    missing: dict[str, set[str]] = {language.code: set() for language in LANGUAGES if language != SPANISH}

    for source_page in sorted(SOURCE_FOLDER.glob("*.html")):
        page_name = source_page.name
        source_html = source_page.read_text(encoding="utf-8")
        if page_name not in TRANSLATED_PAGES and page_name not in SPANISH_ONLY_PAGES:
            pages[page_name] = source_html  # forwarding page for an old Wix address
            continue

        spanish_html = expand_includes(source_html, page_name)
        pages[page_name] = finish_page(spanish_html, page_name, SPANISH, site_url)

        if page_name not in TRANSLATED_PAGES:
            continue
        for language in LANGUAGES:
            if language == SPANISH:
                continue
            translated = translate_page(
                spanish_html, language, translations[language.code], same_everywhere, missing[language.code]
            )
            pages[page_path(page_name, language)] = finish_page(translated, page_name, language, site_url)

    missing_report = [
        f"{code}.json is missing {len(texts)} texts:\n" + "\n".join(f"  {json.dumps(text, ensure_ascii=False)}" for text in sorted(texts))
        for code, texts in missing.items()
        if texts
    ]
    if missing_report:
        raise BuildError("Untranslated texts, add them to fuente/_idiomas/:\n" + "\n".join(missing_report))

    output_folder.mkdir(parents=True, exist_ok=True)
    copy_shared_files(output_folder)
    for relative_path, content in pages.items():
        destination = output_folder / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8", newline="\n")
    print(f"Built {len(pages)} pages in {output_folder}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Builds publicar/ from fuente/ in every language.")
    parser.add_argument("--url", default=DEFAULT_SITE_URL, help="Site address, ending in /, for the language links.")
    parser.add_argument("--salida", type=Path, default=DEFAULT_OUTPUT_FOLDER, help="Output folder (default publicar/).")
    arguments = parser.parse_args()
    site_url = arguments.url if arguments.url.endswith("/") else arguments.url + "/"
    try:
        build(site_url, arguments.salida)
    except BuildError as error:
        print(f"Build stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
