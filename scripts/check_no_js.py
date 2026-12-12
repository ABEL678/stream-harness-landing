#!/usr/bin/env python3
"""Проверка «без JS страница не пустая».

Требования:
  1. CSS-правило `.reveal{opacity:0...}` существует ТОЛЬКО с префиксом `.js`
     (то есть `.js .reveal{opacity:0...}`), иначе без JS контент невидим.
  2. Внутри <head> есть скрипт, добавляющий класс `js` (documentElement/
     classList), иначе правило сработает только… никогда.

При нарушении — код выхода 1 со списком проблем.

Примеры:
    python3 scripts/check_no_js.py
    python3 scripts/check_no_js.py --html index.html
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REVEAL_HIDE = re.compile(r"\.reveal\s*\{\s*opacity\s*:\s*0", re.I)
JS_PREFIX = re.compile(r"\.js\s+$", re.I)
HEAD_BLOCK = re.compile(r"<head\b[^>]*>(.*?)</head>", re.I | re.S)
HEAD_SCRIPT = re.compile(r"<script\b(?![^>]*\bsrc\s*=)[^>]*>(.*?)</script>", re.I | re.S)
ADDS_JS = re.compile(
    r"(classList\s*\.\s*add\s*\(\s*['\"]js['\"]"
    r"|(?:documentElement|document\.documentElement|<html)[^;]{0,120}['\"]js['\"])",
    re.I,
)


def check(html: str) -> list[str]:
    problems: list[str] = []

    occurrences = list(REVEAL_HIDE.finditer(html))
    if not occurrences:
        print("  i правило .reveal{opacity:0 не найдено — скрытия контента нет (проверка пройдена)")
    for match in occurrences:
        line = html.count("\n", 0, match.start()) + 1
        prefix = html[max(0, match.start() - 40):match.start()]
        if not JS_PREFIX.search(prefix):
            problems.append(
                f"index.html:{line} правило `.reveal{{opacity:0…}}` без префикса `.js` — "
                "без JavaScript контент останется невидимым"
            )

    head = HEAD_BLOCK.search(html)
    if not head:
        problems.append("index.html: не найден <head>")
    else:
        head_start = head.start(1)
        head_line = html.count("\n", 0, head_start) + 1
        found = False
        for script in HEAD_SCRIPT.finditer(head.group(1)):
            if ADDS_JS.search(script.group(1)):
                found = True
                break
        if not found:
            problems.append(
                f"index.html:~{head_line} в <head> нет инлайн-скрипта, добавляющего класс `js` "
                "(document.documentElement.classList.add('js'))"
            )

    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Проверяет, что без JavaScript страница не пустая (JS-gated анимация появления).",
    )
    parser.add_argument("--html", default="index.html", help="страница (по умолчанию: index.html)")
    args = parser.parse_args(argv)

    html_path = Path(args.html)
    if not html_path.is_file():
        print(f"ОШИБКА: файл не найден: {html_path}", file=sys.stderr)
        return 2

    problems = check(html_path.read_text(encoding="utf-8", errors="replace"))
    if problems:
        print(f"No-JS проверка: найдено проблем — {len(problems)}")
        for item in problems:
            print(f"  ✗ {item}")
        return 1
    print(f"No-JS проверка: OK ({html_path}) — скрытие .reveal включается только классом .js из <head>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
