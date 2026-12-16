import tempfile, unittest
from pathlib import Path
from k2vora.bible_library import BibleLibrary,parse_usfm

SAMPLE=r"""\id GEN Genesis
\c 1
\p
\v 1 In the beginning God created the heaven and the earth.
\v 2 And the earth was without form, and void.
\c 2
\v 1 Thus the heavens and the earth were finished.
"""

class BibleLibraryTests(unittest.TestCase):
    def test_usfm_parser(self):
        verses=list(parse_usfm(SAMPLE))
        self.assertEqual([(v.book,v.chapter,v.verse) for v in verses],[("Genesis",1,1),("Genesis",1,2),("Genesis",2,1)])
        self.assertIn("In the beginning",verses[0].text)
    def test_import_and_search(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/"gen.usfm"; source.write_text(SAMPLE,encoding="utf-8")
            library=BibleLibrary(Path(folder)/"studio.db")
            self.assertEqual(library.import_usfm(source,"Test Edition"),3)
            results=library.search("beginning")
            self.assertEqual(len(results),1); self.assertEqual(results[0][1:4],("Genesis",1,1))
    def test_empty_query_and_invalid_zip(self):
        with tempfile.TemporaryDirectory() as folder:
            library=BibleLibrary(Path(folder)/"studio.db")
            self.assertEqual(library.search("  "),[])
            with self.assertRaises(ValueError): library.import_zip(Path(folder)/"missing.zip","Broken")

if __name__=="__main__": unittest.main()
