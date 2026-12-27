"""Offline CLI regression tests. Uses only synthetic PDF and public examples."""
import io
import json
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from pypdf import PdfWriter
import handocs

SAMPLES = Path(__file__).resolve().parents[1] / "docs" / "sample"


def pdf(n, locked=False):
    writer = PdfWriter()
    for _ in range(n):
        writer.add_blank_page(width=72, height=72)
    if locked:
        writer.encrypt("demo")
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def package(path, files):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)


class CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.src = self.home / "输入 资料"
        self.src.mkdir()
        self.out = self.home / "独立 结果"
        self.zip = self.src / "手册.zip"

    def cli(self, mode, source, ok=True):
        proc = subprocess.run([sys.executable, "-B", handocs.__file__, mode,
                               str(source), str(self.out), "--json"],
                              capture_output=True, text=True, timeout=25)
        self.assertEqual(proc.returncode, 0 if ok else 1, (proc.stdout, proc.stderr))
        self.assertNotIn(str(self.home), proc.stderr + proc.stdout)
        self.assertNotIn("保密", proc.stderr + proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIs(data["ok"], ok)
        return data

    def clean(self):
        self.assertTrue(not self.out.exists() or not list(self.out.iterdir()))

    def test_directory_and_zip_match(self):
        inputs = {"资料/扉页.PDF": pdf(2), "手册.pdf": pdf(1), "locked.pdf": pdf(1, True),
                  "空白.pdf": b"", "其他/保密.pdf": b"not PDF", "略过.txt": b"skip"}
        for path, data in inputs.items():
            file = self.src / path
            file.parent.mkdir(exist_ok=True)
            file.write_bytes(data)
        (self.src / "link.pdf").symlink_to(self.src / "手册.pdf")
        stats = self.cli("inventory", self.src)
        self.assertEqual(stats, dict(ok=True, files=5, ready=2, pages=3, issues=3,
                                     skipped=1, manifest=handocs.FILENAME))
        expected = json.loads((self.out / handocs.FILENAME).read_bytes())
        self.assertEqual(expected["schema"], handocs.SCHEMA)
        self.out = self.home / "zip-results"
        package(self.zip, inputs)
        result = self.cli("inventory", self.zip)
        self.assertEqual(result, dict(stats, skipped=0))
        self.assertEqual(json.loads((self.out / handocs.FILENAME).read_bytes()), dict(expected, skipped=0))
        self.assertEqual([f.name for f in self.out.iterdir()], [handocs.FILENAME])

    def test_archive_ten_thousand_pages(self):
        one = pdf(500)
        package(self.zip, {f"文件夹/{n:02}.pdf": one for n in range(20)})
        result = self.cli("inventory", self.zip)
        self.assertEqual((result["files"], result["pages"], result["issues"]), (20, 10_000, 0))

    def test_payload_chunk_boundaries(self):
        inputs = {str(n): b"z" * n for n in (0, 1, 65535, 65536, 65537, 131072, 1048576)}
        for codec in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            with zipfile.ZipFile(self.zip, "w", compression=codec) as z:
                for name, content in inputs.items():
                    z.writestr(name, content)
            with self.zip.open("rb") as src, handocs.archive(src) as (z, files):
                for name, content in inputs.items():
                    self.assertEqual(handocs.payload(z, files[name]), content)

    def test_sample_packages(self):
        stats = self.cli("organize", SAMPLES)
        self.assertEqual(stats, dict(ok=True, batches=1, documents=3, knowledge=1, reviews=1, index="index.md"))
        index = self.out / "index.md"
        text = index.read_text(encoding="utf-8")
        for link in re.findall(r"\]\(([^)]+)\)", text):
            self.assertTrue((self.out / link).is_file(), link)
        for n, name in enumerate(("batch.zip", "knowledge.zip"), 1):
            prefix = self.out / f"package-{n:04d}"
            with zipfile.ZipFile(SAMPLES / name) as z:
                for path in z.namelist():
                    self.assertEqual((prefix / path).read_bytes(), z.read(path))
        self.assertEqual((self.out / "package-0003/review.csv").read_bytes(), (SAMPLES / "review.csv").read_bytes())
        self.cli("organize", SAMPLES, False)
        self.assertEqual(index.read_text(encoding="utf-8"), text)

    def test_single_archive(self):
        self.assertEqual(self.cli("organize", SAMPLES / "knowledge.zip")["knowledge"], 1)
        self.assertTrue((self.out / "package-0001/notes/index.md").is_file())

    def test_bad_delivery_rolls_back_all(self):
        shutil.copyfile(SAMPLES / "batch.zip", self.src / "001.zip")
        with zipfile.ZipFile(SAMPLES / "knowledge.zip") as z:
            files = {n: z.read(n) for n in z.namelist()}
        for changes in [{"notes/p0003.md": b"x" * len(files["notes/p0003.md"])},
                        {"notes/保密.md": b"unexpected"}, {"manifest.json": b'{"a":1,"a":2}'},
                        {"manifest.json": b"invalid"}, {"chunks.jsonl": b"wrong size"}]:
            package(self.zip, {**files, **changes})
            self.cli("organize", self.src, False)
            self.clean()

    def test_csv_rejects_malformed_values(self):
        file = self.src / "review.csv"
        file.write_bytes((SAMPLES / "review.csv").read_bytes().replace("样例订单".encode(), b"=A1"))
        self.cli("organize", file, False)
        self.clean()

    def test_bad_zip_paths_links_and_duplicates(self):
        link = zipfile.ZipInfo("alias.pdf")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for name in ["../escape.pdf", "/absolute.pdf", "C:/保密.pdf", "a\\b.pdf",
                     "a/../b.pdf", "a\u202e.pdf", "a//b.pdf", link]:
            package(self.zip, {name: b"hidden"})
            self.cli("inventory", self.zip, False)
            self.clean()
        with self.assertWarns(UserWarning):
            with zipfile.ZipFile(self.zip, "w") as z:
                z.writestr("a.pdf", b"1")
                z.writestr("a.pdf", b"2")
        self.cli("inventory", self.zip, False)
        self.clean()

    def test_capacity_and_forged_sizes(self):
        package(self.zip, {"a.pdf": b"x" * 500000})
        with patch.object(handocs, "MAX_TOTAL", 65536):
            with self.assertRaises(handocs.Rejected):
                handocs.run(handocs.inventory, self.zip, self.out)
        data = bytearray(self.zip.read_bytes())
        struct.pack_into("<I", data, data.rindex(b"PK\x01\x02") + 24, 1)
        self.zip.write_bytes(data)
        self.cli("inventory", self.zip, False)
        self.clean()

    def test_no_overwrite_or_symlink(self):
        self.out = self.src / "nested"
        self.cli("inventory", self.src, False)
        self.assertFalse(self.out.exists())
        self.out = self.home / "out"
        self.out.symlink_to(self.src, target_is_directory=True)
        self.cli("organize", SAMPLES / "batch.zip", False)
        self.assertEqual(list(self.src.iterdir()), [])
        self.out = self.home / "new"
        self.zip.symlink_to(SAMPLES / "knowledge.zip")
        self.cli("organize", self.zip, False)
        self.cli("organize", self.src, False)
        self.clean()
        self.out.mkdir(exist_ok=True)
        sentinel = self.out / "keep"
        sentinel.write_bytes(b"original")
        self.cli("inventory", self.src, False)
        self.assertEqual(sentinel.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main(verbosity=2)
