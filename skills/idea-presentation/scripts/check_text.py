"""Подсказать, где перечитать русский текст. Факты и смысл проверяет редактор."""

import argparse
import re
import sys
from pathlib import Path


RULES = (
    (re.compile(r"\b(потенциально|предположительно|возможно|вероятно|может позволить|не исключено)\b", re.I),
     "Для замера укажите результат и условия. Для прогноза сохраните оговорку и назовите допущения."),
    (re.compile(r"\b(осуществля\w*|осуществление|в целях|в рамках|на сегодняшний день|стоит отметить|обеспечивается возможность)\b", re.I),
     "Уберите вводные слова или скажите прямо, кто что делает."),
)
VAGUE = {"", "введение", "обзор", "преимущества", "результаты", "вывод", "выводы", "итоги", "заключение"}
WORD_OR_END = re.compile(r"\w+(?:[-.,]\w+)*|[.!?…]")


def check(text):
    fence = None
    words = 0
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if fence:
            if line.startswith(fence) and not line.strip(fence[0]):
                fence = None
            continue
        marker = re.match(r"`{3,}|~{3,}", line)
        if marker:
            fence = marker.group()
            words = 0
            continue

        line = re.sub(r"`+[^`]+`+", " ◊ ", line)
        line = re.sub(r"!?\[([^]]*)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"https?://\S+", " ◊ ", line)
        heading = re.match(r"#{1,6}(?:\s|$)", line)
        if heading and line.strip(" #*_.:").casefold() in VAGUE:
            yield number, "Вынесите в заголовок вывод раздела или конкретный вопрос."
        for pattern, hint in RULES:
            match = pattern.search(line)
            if match:
                yield number, f"«{match.group()}». {hint}"

        if heading or not line.strip() or line.startswith("|"):
            words = 0
            continue
        if re.match(r"(?:[-*+] |\d+[.)] )", line):
            words = 0
        for token in WORD_OR_END.findall(line):
            if token in ".!?…":
                words = 0
                continue
            if not words:
                start = number
            words += 1
            if words == 31:
                yield start, "В предложении больше 30 слов. Проверьте, можно ли разделить его на две мысли."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Файл Markdown или текста в UTF-8. Для стандартного ввода укажите -")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.path == "-" else Path(args.path).read_bytes()
        text = data.decode("utf-8-sig")
    except (OSError, UnicodeError) as error:
        parser.error(f"Не удалось прочитать {args.path} в UTF-8. {error}")
    for line, hint in check(text):
        print(f"Строка {line}. {hint}")


if __name__ == "__main__":
    main()
