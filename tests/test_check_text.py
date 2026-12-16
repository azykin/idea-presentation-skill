import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/idea-presentation/scripts/check_text.py"


def run_check(data=b"", path="-"):
    return subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(path)],
                          input=data, capture_output=True)


class CheckTextTests(unittest.TestCase):
    def test_file_unchanged_and_advice_is_nonblocking(self):
        data = "## Выводы\nПотенциально ускорим запись.\nВ целях экономии.".encode("utf-8-sig")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "текст с пробелами.md"
            path.write_bytes(data)
            result = run_check(path=path)
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(result.returncode, 0)
        self.assertEqual([line.split(".")[0] for line in result.stdout.decode().splitlines()],
                         ["Строка 1", "Строка 2", "Строка 3"])

    def test_ignore_code_and_urls(self):
        source = """```md
## Введение
```
~~~
Возможно, в рамках проекта.
~~~
## `Выводы`
Проверяем `потенциально` и [данные](https://site/вероятно).
https://site/предположительно
"""
        result = run_check(source.encode())
        self.assertEqual((result.returncode, result.stdout), (0, b""))

    def test_long_sentence_counts_across_lines_from_first_word(self):
        source = "Тест.\n" + "слово " * 30 + ".\n" + "слово " * 15 + "\n" + "слово " * 16
        result = run_check(source.encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertIn("Строка 3.", result.stdout.decode())

    def test_invalid_input(self):
        for result in (run_check(b"\xff"), run_check(path=SCRIPT / "missing")):
            self.assertEqual(result.returncode, 2)
            self.assertIn("Не удалось прочитать", result.stderr.decode())


if __name__ == "__main__":
    unittest.main()
