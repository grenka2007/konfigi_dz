from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from translator import ConfigError, translate


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "src/main.py"), *args],
                          capture_output=True)


class LanguageTests(unittest.TestCase):
    def test_scalars_and_comments(self):
        self.assertEqual(translate("<!-- one\ntwo -->0B101"), 5)
        self.assertEqual(translate('@"<& <!-- literal -->"'),
                         "<& <!-- literal -->")
        self.assertEqual(translate('@""'), "")

    def test_nested_collections(self):
        source = "begin A_b := #(0b1 begin X := #(); end); end"
        self.assertEqual(translate(source), {"A_b": [1, {"X": []}]})
        self.assertEqual(translate("#(begin end)"), [{}])

    def test_declarations_and_expressions(self):
        source = "var N 0b11; var x ?[- N 7]; ?[chr ?[+ ?[abs x] 61]]"
        self.assertEqual(translate(source), "A")
        self.assertEqual(translate("?[- 0B101 0b1]"), 4)

    def test_invalid_syntax(self):
        for text in ["0b2", "7", "@oops", "#(0b1", "<!--", "?[* 1 1]",
                     "?[+ 0b102]", "begin x1 := 0b1; end", "var n 0b1 0b0"]:
            with self.subTest(text=text), self.assertRaisesRegex(
                    ConfigError, r"\d+:\d+"):
                translate(text)

    def test_semantic_errors(self):
        for text in ["?[+ missing 1]", "?[abs 1 2]", "?[- 1]",
                     '?[+ @"s" 1]', "?[abs #()]", "?[abs begin end]",
                     "?[chr -1]", "?[chr 0]", "?[chr 55296]",
                     "var x 0b1; var x 0b0; 0b1",
                     "begin x := 0b1; x := 0b0; end"]:
            with self.subTest(text=text), self.assertRaises(ConfigError):
                translate(text)


class CommandTests(unittest.TestCase):
    def test_examples(self):
        expected = {
            "studio": (".//entry[@key='gain']/number", "3"),
            "greenhouse": (".//entry[@key='target']/number", "22"),
            "railway": ("./dict[2]/entry[@key='platform']/string", "B"),
        }
        for name, (query, value) in expected.items():
            with self.subTest(name=name):
                result = cli("--input", ROOT / "examples" / f"{name}.cfg")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertEqual(ET.fromstring(result.stdout).findtext(query),
                                 value)

    def test_xml_text_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "данные.cfg"
            path.write_text('#(@"<&>" ?[chr 13])', encoding="utf-8-sig")
            root = ET.fromstring(cli("-i", path).stdout)
            self.assertEqual([item.text for item in root], ["<&>", "\r"])

    def test_errors_use_stderr(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.cfg"
            for content in [None, b"\xff", b"?(oops"]:
                if content is not None:
                    path.write_bytes(content)
                result = cli("-i", path)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr)
        self.assertNotEqual(cli().returncode, 0)
