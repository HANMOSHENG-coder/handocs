"""Run with python3 -B tools/test_inventory.py. All inputs are synthetic."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from pypdf import PdfWriter

from inventory import FILENAME, LIMIT, SCHEMA, inventory


def blank_pdf(path, count, password=None):
    writer = PdfWriter()
    for _ in range(count):
        writer.add_blank_page(width=72, height=72)
    if password:
        writer.encrypt(password)
    writer.write(path)


class InventoryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.source = self.base / "资料"
        self.source.mkdir()
        self.out = self.base / "output"

    def cli(self):
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("inventory.py")),
                               str(self.source), str(self.out)], capture_output=True, text=True)

    def read(self):
        data = (self.out / FILENAME).read_text("utf-8")
        self.assertNotIn(str(self.base), data)
        result = json.loads(data)
        self.assertEqual(result["schema"], SCHEMA)
        return result

    def test_ten_thousand_pages(self):
        # Generate the blank input once. Count 20 separate files in a fresh process.
        first = self.source / "00.pdf"
        blank_pdf(first, 500)
        for i in range(1, 20):
            shutil.copyfile(first, self.source / f"{i:02}.pdf")
        start = time.perf_counter()
        proc = self.cli()
        elapsed = time.perf_counter() - start
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = self.read()
        self.assertEqual(result["skipped"], 0)
        self.assertEqual(result["files"], [
            dict(path=f"{i:02}.pdf", pages=500, bytes=first.stat().st_size, status="ready")
            for i in range(20)
        ])
        print(f"20 × 500 blank pages, inventory only, {elapsed:.3f} s, "
              f"{first.stat().st_size * 20} bytes, no OCR")

    def test_exceptions(self):
        folder = self.source / "子目录"
        folder.mkdir()
        blank_pdf(folder / "大写.PDF", 1)
        blank_pdf(folder / "empty.pdf", 0)
        blank_pdf(folder / "encrypted.pdf", 1, "demo")
        blank_pdf(folder / "many.pdf", 1001)
        blank_pdf(folder / "limit.pdf", 1000)
        (folder / "blank.pdf").touch()
        (folder / "not.pdf").write_bytes(b"NOT_A_DOCUMENT")
        (folder / "skip.txt").touch()
        with (folder / "huge.pdf").open("wb") as f:
            f.truncate(LIMIT + 1)
        os.mkfifo(self.source / "pipe.pdf")
        (self.source / "loop").symlink_to(self.source)
        (self.source / "alias.pdf").symlink_to(folder / "大写.PDF")
        proc = self.cli()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("已跳过 3", proc.stderr)
        self.assertNotIn("NOT_A_DOCUMENT", proc.stderr + proc.stdout)
        result = self.read()
        self.assertEqual(result["skipped"], 3)
        rows = {row["path"]: (row["status"], row["pages"]) for row in result["files"]}
        self.assertEqual(rows, {
            "子目录/大写.PDF": ("ready", 1), "子目录/empty.pdf": ("empty", 0),
            "子目录/blank.pdf": ("empty", 0), "子目录/encrypted.pdf": ("encrypted", None),
            "子目录/many.pdf": ("too_many_pages", 1001),
            "子目录/limit.pdf": ("ready", 1000),
            "子目录/huge.pdf": ("too_large", None),
            "子目录/not.pdf": ("unreadable", None),
        })

    def test_denied_subdirectory(self):
        (self.source / "denied").mkdir()
        blank_pdf(self.source / "ok.pdf", 1)
        original = os.open

        def guard(name, *args, **kwargs):
            if name == "denied":
                raise PermissionError()
            return original(name, *args, **kwargs)

        with patch("inventory.os.open", side_effect=guard):
            inventory(self.source, self.out)
        result = self.read()
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(len(result["files"]), 1)

    def test_never_overwrite(self):
        self.out.mkdir()
        target = self.out / FILENAME
        target.write_bytes(b"existing")
        self.assertNotEqual(self.cli().returncode, 0)
        self.assertEqual(target.read_bytes(), b"existing")
        with self.assertRaises(ValueError):
            inventory(self.source, self.source / "should-not-exist")
        self.assertEqual(list(self.source.iterdir()), [])

    def test_never_follow_directory_link(self):
        link = self.base / "alias"
        link.symlink_to(self.source)
        with self.assertRaises(OSError):
            inventory(link, self.out)
        with self.assertRaises(OSError):
            inventory(self.source, link / "should-not-exist")
        self.assertEqual(list(self.source.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
