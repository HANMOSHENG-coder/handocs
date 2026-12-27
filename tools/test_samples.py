"""Offline checks for the public delivery examples. No JavaScript execution or OCR."""
import csv
import hashlib
import json
from pathlib import Path
import re
import unittest
from zipfile import ZipFile


SAMPLES = Path(__file__).resolve().parents[1] / "docs" / "sample"


def digest(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


class SampleTest(unittest.TestCase):
    def archive(self, name, members):
        with ZipFile(SAMPLES / name) as z:
            self.assertCountEqual(z.namelist(), [*members, "manifest.json"])
            return json.loads(z.read("manifest.json")), {key: z.read(key) for key in members}

    def test_batch_matches_preview(self):
        script = (SAMPLES / "pages.js").read_text(encoding="utf-8")
        match = re.fullmatch(r"const sampleBooks\s*=\s*(\[.*\]);\n", script, re.S)
        self.assertIsNotNone(match)
        books = json.loads(match[1])
        self.assertEqual(len(books), 3)
        self.assertEqual(books[0]["id"], "A000000001")
        ids = [book["id"] for book in books]
        for oid, letter in zip(ids, "ABC"):
            self.assertRegex(oid, rf"^{letter}[0-9A-F]{{9}}$")
        manifest, files = self.archive("batch.zip", [oid + ".md" for oid in ids])
        items = []
        for book in books:
            oid = book["id"]
            raw = files[oid + ".md"]
            self.assertTrue(raw == book["text"].encode("utf-8"), f"{oid}: preview differs from ZIP")
            pages = re.findall(r"^## 第 (\d+) 页$", book["text"], re.M)
            self.assertEqual(pages, [str(n) for n in range(1, 101)], oid)
            items.append(dict(id=oid, pages=100, **digest(raw)))
        self.assertEqual(manifest, dict(schema="handocs.batch/1", items=items))

    def test_knowledge_and_review(self):
        names = ["original/accepted.md", "chunks.jsonl", "notes/index.md"]
        names.extend(f"notes/p{n:04d}.md" for n in range(1, 4))
        meta, files = self.archive("knowledge.zip", names)
        self.assertEqual(meta["schema"], "handocs.knowledge/1")
        self.assertEqual(meta["files"], {name: digest(data) for name, data in files.items()})
        self.assertEqual((meta["pages"], meta["parts"]), (3, 6))
        self.assertEqual(len(meta["rows"]), 3)
        chunks = [json.loads(line) for line in files["chunks.jsonl"].splitlines()]
        self.assertEqual(len(chunks), 6)
        actions = {"edited": "已修订", "checked": "已核对", "unmarked": "未标记"}
        expected = [["订单号", "原页码", "处理方", "核对要求", "系统提示", "客户操作"]]
        pages = []
        offset = 0
        for page, row in enumerate(meta["rows"], 1):
            self.assertEqual(row["page"], page)
            expected.append(["样例订单", str(page), "外协" if row["external"] else "平台本机",
                             "必核" if row["required"] else "选核", "有" if row["flagged"] else "无",
                             actions[row["review"]]])
            text = ""
            for part in range(1, row["parts"] + 1):
                chunk = chunks[offset]
                offset += 1
                self.assertEqual((chunk["page"], chunk["part"], chunk["start"]), (page, part, len(text)))
                text += chunk["text"]
                self.assertEqual(chunk["end"], len(text))
            pages.append(f"## 第 {page} 页\n\n{text}")
            note = f"p{page:04d}.md"
            self.assertIn(f"[第 {page} 页]({note})", files["notes/index.md"].decode())
            self.assertIn(text, files["notes/" + note].decode())
        self.assertEqual(offset, len(chunks))
        self.assertEqual("\n\n".join(pages) + "\n", files["original/accepted.md"].decode())
        with (SAMPLES / "review.csv").open(encoding="utf-8-sig", newline="") as source:
            self.assertEqual(list(csv.reader(source)), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
