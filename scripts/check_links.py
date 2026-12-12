#!/usr/bin/env python3
"""Проверка ссылок и JSON-LD разметки в index.html лендинга.

Что проверяется:
  * локальные пути из src/href (кроме http(s), //, mailto:, tel:, data:, javascript:)
    существуют на диске;
  * якоря вида "#id" указывают на существующий id в документе (в т.ч. якорь
    в другой локальной HTML-странице);
  * каждый блок <script type="application/ld+json"> парсится как валидный JSON.

Только стандартная библиотека. Код выхода: 0 — чисто, 1 — найдены ошибки.

Примеры:
    python3 scripts/check_links.py
    python3 scripts/check_links.py --html index.html --root .
"""
from __future__ import annotations

import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SKIP_SCHEMES = {
    "http", "https", "mailto", "tel", "sms", "data", "javascript", "ftp", "file",
}
LINK_ATTRS = ("href", "src", "poster", "action")


class Page(HTMLParser):
    """Собирает ссылки, id-якоря и тексты JSON-LD блоков."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str, int]] = []
        self.ids: set[str] = set()
        self.jsonld: list[tuple[int, str]] = []
        self._buf: list[str] = []
        self._start_line = 0
        self._in_jsonld = False

    def handle_starttag(self, tag, attrs):
        data = {k: (v if v is not None else "") for k, v in attrs}
        line = self.getpos()[0]
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "a" and data.get("name"):
            self.ids.add(data["name"])
        for attr in LINK_ATTRS:
            value = data.get(attr)
            if value is not None:
                self.links.append((tag, attr, value.strip(), line))
        if tag == "script" and data.get("type", "").strip().lower() == "application/ld+json":
            self._in_jsonld = True
            self._buf = []
            self._start_line = line

    def handle_endtag(self, tag):
        if tag == "script" and self._in_jsonld:
            self.jsonld.append((self._start_line, "".join(self._buf)))
            self._in_jsonld = False

    def handle_data(self, data):
        if self._in_jsonld:
            self._buf.append(data)


def parse(path: Path) -> Page:
    page = Page()
    page.feed(path.read_text(encoding="utf-8", errors="replace"))
    page.close()
    return page


def check(html_path: Path, root: Path) -> list[str]:
    errors: list[str] = []
    page = parse(html_path)

    for line, raw in page.jsonld:
        try:
            json.loads(raw.strip())
        except json.JSONDecodeError as exc:
            errors.append(
                f"{html_path.name}:{line} JSON-LD не валиден как JSON: {exc.msg} "
                f"(строка {exc.lineno}, колонка {exc.colno})"
            )

    anchor_cache: dict[Path, set[str]] = {}

    def anchors_of(target: Path) -> set[str]:
        if target not in anchor_cache:
            try:
                anchor_cache[target] = parse(target).ids
            except OSError as exc:  # pragma: no cover
                errors.append(f"{target}: не читается для проверки якорей ({exc})")
                anchor_cache[target] = set()
        return anchor_cache[target]

    for tag, attr, value, line in page.links:
        where = f"{html_path.name}:{line} <{tag} {attr}=\"{value}\">"
        if not value or value == "#":
            continue
        if value.startswith("//"):
            continue
        parts = urlsplit(value)
        if parts.scheme.lower() in SKIP_SCHEMES:
            continue

        path_part = unquote(parts.path)
        fragment = unquote(parts.fragment)

        if not path_part:
            if fragment and fragment not in page.ids:
                errors.append(f"{where}: якорь #{fragment} не найден в документе")
            continue

        # абсолютные пути ("/icons/x.png") — от корня сайта, относительные — от каталога страницы
        base = root if path_part.startswith("/") else html_path.parent
        target = base / path_part.lstrip("/")
        if not target.exists():
            errors.append(f"{where}: файл не найден — {path_part}")
            continue
        if fragment and target.suffix.lower() in {".html", ".htm"}:
            if fragment not in anchors_of(target):
                errors.append(f"{where}: якорь #{fragment} не найден в {path_part}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Проверяет локальные ссылки, внутренние якоря и JSON-LD в index.html.",
    )
    parser.add_argument("--html", default="index.html", help="страница для проверки (по умолчанию: index.html)")
    parser.add_argument("--root", default=".", help="корень сайта для путей с / в начале (по умолчанию: .)")
    args = parser.parse_args(argv)

    html_path = Path(args.html)
    root = Path(args.root)
    if not html_path.is_file():
        print(f"ОШИБКА: файл не найден: {html_path}", file=sys.stderr)
        return 2

    errors = check(html_path, root)
    if errors:
        print(f"Проверка ссылок: найдено проблем — {len(errors)}")
        for item in errors:
            print(f"  ✗ {item}")
        return 1
    print(f"Проверка ссылок: OK ({html_path}) — битых путей, якорей и JSON-LD нет")
    return 0


if __name__ == "__main__":
    sys.exit(main())
