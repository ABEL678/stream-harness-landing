#!/usr/bin/env python3
"""Сверка видимого FAQ (секция s9) с разметкой JSON-LD FAQPage.

Что именно проверяется:
  * число <details> ВНУТРИ секции id="s9" (границы — от `<section ... id="s9">`
    до соответствующего закрывающего `</section>`, с учётом вложенности
    вложенных <section>);
  * число узлов `"@type": "Question"` внутри узла JSON-LD `"@type": "FAQPage"`.

Другие <details> на странице (например, «Детали обмена» в секции s2) в сверку
НЕ попадают, поэтому они не дают ложного расхождения.

В выводе всегда показываются оба числа и путь к проверенной секции.
При расхождении — код выхода 1 с обоими числами.

Исключение допускается только через явный файл-allowlist (по умолчанию
scripts/faq_allowlist.json, формат:
    {"details": 10, "questions": 7, "reason": "почему это допустимо"}
или {"pairs": [[10, 7]], "reason": "..."}).

Примеры:
    python3 scripts/check_faq_sync.py
    python3 scripts/check_faq_sync.py --section s9 --allowlist scripts/faq_allowlist.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_ALLOWLIST = Path(__file__).with_name("faq_allowlist.json")


def section_html(html: str, section_id: str) -> tuple[str, int] | None:
    """Возвращает (html внутри секции, смещение начала) или None.

    Границы секции определяются по вложенности тегов <section>: открывающий
    тег с нужным id и парный ему закрывающий.
    """
    start = re.search(
        r"<section\b[^>]*\bid\s*=\s*[\"']%s[\"'][^>]*>" % re.escape(section_id), html, re.I
    )
    if not start:
        return None
    depth = 1
    for tag in re.finditer(r"<(/?)section\b", html[start.end():], re.I):
        depth += -1 if tag.group(1) else 1
        if depth == 0:
            return html[start.end():start.end() + tag.start()], start.start()
    return html[start.end():], start.start()


def jsonld_blocks(html: str) -> list[str]:
    return [
        m.group(1)
        for m in re.finditer(
            r"<script\b[^>]*type\s*=\s*[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
            html,
            re.I | re.S,
        )
    ]


def _questions_in(node: object) -> int:
    total = 0
    stack = [node]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            node_type = item.get("@type")
            types = node_type if isinstance(node_type, list) else [node_type]
            if "Question" in types:
                total += 1
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return total


def _has_type(node: dict, name: str) -> bool:
    node_type = node.get("@type")
    types = node_type if isinstance(node_type, list) else [node_type]
    return name in types


def count_questions(blocks: list[str]) -> tuple[int, bool, list[str]]:
    """Считает Question только внутри узлов FAQPage.

    Возвращает (число Question, найден ли FAQPage, заметки о невалидных блоках).
    Если ни одного блока FAQPage нет — считает Question во всём JSON-LD
    (обратная совместимость) и сообщает об этом в заметках.
    """
    total = 0
    found_faqpage = False
    notes: list[str] = []
    for index, raw in enumerate(blocks, start=1):
        try:
            data = json.loads(raw.strip())
        except json.JSONDecodeError as exc:
            notes.append(f"JSON-LD блок #{index} не парсится как JSON: {exc.msg} (строка {exc.lineno})")
            continue
        stack: list[object] = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if _has_type(node, "FAQPage"):
                    found_faqpage = True
                    total += _questions_in(node)
                else:
                    stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    if not found_faqpage:
        notes.append('блоку "@type": "FAQPage" не найдено — Question считается по всему JSON-LD')
        for raw in blocks:
            try:
                total += _questions_in(json.loads(raw.strip()))
            except json.JSONDecodeError:
                continue
    return total, found_faqpage, notes


def load_allowlist(path: Path | None) -> dict | None:
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ПРЕДУПРЕЖДЕНИЕ: allowlist {path} не прочитан: {exc}")
        return None
    return data if isinstance(data, dict) else None


def allowed(data: dict | None, details: int, questions: int) -> str | None:
    if not data:
        return None
    for pair in data.get("pairs", []) or []:
        if isinstance(pair, (list, tuple)) and len(pair) == 2 and list(pair) == [details, questions]:
            return str(data.get("reason", "разрешено allowlist"))
    if data.get("details") == details and data.get("questions") == questions:
        return str(data.get("reason", "разрешено allowlist"))
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Сверяет число <details> в секции FAQ с числом Question в JSON-LD FAQPage.",
    )
    parser.add_argument("--html", default="index.html", help="страница (по умолчанию: index.html)")
    parser.add_argument("--section", default="s9", help="id секции FAQ (по умолчанию: s9)")
    parser.add_argument(
        "--allowlist",
        default=str(DEFAULT_ALLOWLIST),
        help=f"файл-исключение (по умолчанию: {DEFAULT_ALLOWLIST.name}; нет файла — нет исключений)",
    )
    args = parser.parse_args(argv)

    html_path = Path(args.html)
    if not html_path.is_file():
        print(f"ОШИБКА: файл не найден: {html_path}", file=sys.stderr)
        return 2

    html = html_path.read_text(encoding="utf-8", errors="replace")
    found = section_html(html, args.section)
    if found is None:
        print(f"ОШИБКА: секция id=\"{args.section}\" не найдена в {html_path}", file=sys.stderr)
        return 1
    block, offset = found
    line_no = html.count("\n", 0, offset) + 1
    where = f"{html_path}#{args.section} (строка {line_no})"

    details = len(re.findall(r"<details\b", block, re.I))
    questions, has_faqpage, notes = count_questions(jsonld_blocks(html))
    for note in notes:
        print(f"  ! {note}")

    summary = f"{args.section}: {details} details, JSON-LD: {questions} Question"

    if details == questions:
        print(f"FAQ-синхронизация: OK — {summary}; секция {where}")
        return 0

    reason = allowed(load_allowlist(Path(args.allowlist) if args.allowlist else None), details, questions)
    if reason:
        print(f"FAQ-синхронизация: расхождение {summary} допущено allowlist ({reason}); секция {where}")
        return 0

    print(
        f"FAQ-синхронизация: РАСХОЖДЕНИЕ — {summary}; секция {where}. "
        "Добавьте вопросы в разметку или зафиксируйте исключение в allowlist.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
