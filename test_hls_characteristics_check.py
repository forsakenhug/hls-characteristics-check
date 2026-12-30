import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from hls_characteristics_check import normalize

DIALOG = "public.accessibility.transcribes-spoken-dialog"
SOUND = "public.accessibility.describes-music-and-sound"
VIDEO = "public.accessibility.describes-video"
READ = "public.easy-to-read"


def manifest(chars, nl="\n"):
    return nl.join(["#EXTM3U", f'#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="sub",NAME="English, SDH",CHARACTERISTICS="{chars}",URI="subs.m3u8"', ""])


class CharacteristicsTests(unittest.TestCase):
    def test_clean_control(self):
        data = manifest(f"{DIALOG},{SOUND}")
        self.assertEqual(normalize(data), (data, 0))

    def test_whitespace_matrix(self):
        for nl in ("\n","\r\n","\r"):
            for blank in (" ","\t"," \t "):
                with self.subTest(nl=repr(nl),blank=repr(blank)):
                    data = manifest(f"{blank}{DIALOG},{blank}{SOUND}{blank}", nl)
                    expected = manifest(f"{DIALOG},{SOUND}",nl)
                    self.assertEqual(normalize(data),(expected,1))
                    self.assertEqual(normalize(expected),(expected,0))

    def test_multiple_attributes_on_multiple_lines(self):
        data = manifest(f"{DIALOG}, {SOUND}") + manifest(f"{VIDEO}, {READ}").split("\n",1)[1]
        result,count=normalize(data)
        self.assertEqual(count,2)
        self.assertIn(f"{VIDEO},{READ}",result)

    def test_keeps_bom_and_line_endings(self):
        data = "\ufeff" + manifest(f"{DIALOG}, {SOUND}","\r\n").rstrip("\r\n")
        self.assertEqual(normalize(data), ("\ufeff"+manifest(f"{DIALOG},{SOUND}","\r\n").rstrip("\r\n"),1))

    def test_unknown_items_order_and_duplicates_preserved(self):
        self.assertEqual(normalize(manifest(f"unknown, {DIALOG}, {DIALOG}"))[0],
                         manifest(f"unknown,{DIALOG},{DIALOG}"))

    def test_other_attribute_values_unchanged(self):
        data = '#EXTM3U\n#EXT-X-MEDIA:TYPE=SUBTITLES,NAME="Contains, Commas",URI="path?CHARACTERISTICS=foo,bar"\n'
        self.assertEqual(normalize(data),(data,0))

    def test_other_tags_and_comments_unchanged(self):
        data = '#EXTM3U\n#CHARACTERISTICS="a, b"\n#EXT-X-OTHER:CHARACTERISTICS="a, b"\nmedia.m3u8\n'
        self.assertEqual(normalize(data),(data,0))

    def test_unicode_whitespace_is_not_ascii_trimmed(self):
        data=manifest("a,\u00a0b")
        self.assertEqual(normalize(data),(data,0))

    def test_empty_member_invalid(self):
        for chars in ("", "a, ", ",a", "a,,b"):
            with self.assertRaises(ValueError):
                normalize(manifest(chars))

    def test_duplicate_attribute_invalid(self):
        with self.assertRaises(ValueError):
            normalize('#EXTM3U\n#EXT-X-MEDIA:CHARACTERISTICS="a",CHARACTERISTICS="b"\n')

    def test_unclosed_quotes_invalid(self):
        with self.assertRaises(ValueError):
            normalize('#EXTM3U\n#EXT-X-MEDIA:CHARACTERISTICS="a, b\n')

    def test_unquoted_characteristics_invalid(self):
        with self.assertRaises(ValueError):
            normalize('#EXTM3U\n#EXT-X-MEDIA:CHARACTERISTICS=a\n')

    def test_invalid_header(self):
        with self.assertRaises(ValueError):
            normalize('#NOTM3U\n#EXT-X-MEDIA:CHARACTERISTICS="a, b"')

    def test_cli_preserves_bytes_and_returns_status(self):
        script=pathlib.Path(__file__).with_name("hls_characteristics_check.py")
        with tempfile.TemporaryDirectory() as directory:
            file=pathlib.Path(directory)/"media.m3u8"
            raw=manifest(f"{DIALOG}, {SOUND}","\r\n").encode()
            file.write_bytes(raw)
            def run(*args): return subprocess.run([sys.executable,str(script),*args,str(file)],capture_output=True)
            check=run("--check")
            self.assertEqual(check.returncode,1)
            self.assertEqual(json.loads(check.stdout),{"attributes_with_whitespace":1})
            normal=run()
            self.assertEqual(normal.returncode,0)
            self.assertEqual(normal.stdout,manifest(f"{DIALOG},{SOUND}","\r\n").encode())
            self.assertEqual(file.read_bytes(),raw)
            file.write_bytes(normal.stdout)
            self.assertEqual(run("--check").returncode,0)
            file.write_bytes(b"\xff")
            self.assertEqual(run().returncode,2)
            self.assertEqual(run().stdout,b"")


if __name__=="__main__":
    unittest.main()
