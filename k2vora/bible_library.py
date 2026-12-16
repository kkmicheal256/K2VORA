"""SQLite-backed Bible library with USFM/SFM, JSON, CSV and ZIP import."""
from __future__ import annotations
import csv, json, re, sqlite3, zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

@dataclass(frozen=True)
class Verse:
    book: str
    chapter: int
    verse: int
    text: str

def _clean_usfm_text(value: str) -> str:
    value = re.sub(r"\\x1f", " ", value)
    value = re.sub(r"\\[a-zA-Z0-9+*]+(?:\s+[^\\]+)?", " ", value)
    value = re.sub(r"\\[\\{}]", "", value)
    return re.sub(r"\s+", " ", value).strip()

def parse_usfm(content: str) -> Iterator[Verse]:
    book_match = re.search(r"\\id\s+([A-Za-z0-9]{3})(?:\s+([^\r\n]+))?", content)
    book = (book_match.group(2).strip() if book_match and book_match.group(2)
            else book_match.group(1) if book_match else "UNK")
    chapter, current_verse, chunks = 0, None, []
    def emit():
        if current_verse is not None and chapter > 0:
            text = _clean_usfm_text(" ".join(chunks))
            if text: return Verse(book, chapter, current_verse, text)
        return None
    tokens = re.split(r"(?=\\(?:c|v)\s)", content)
    for token in tokens:
        cm = re.match(r"\\c\s+(\d+)", token)
        vm = re.match(r"\\v\s+(\d+)(?:[-,]\d+)?\s*(.*)", token, re.S)
        if cm:
            previous = emit()
            if previous: yield previous
            chapter, current_verse, chunks = int(cm.group(1)), None, []
        elif vm:
            previous = emit()
            if previous: yield previous
            current_verse, chunks = int(vm.group(1)), [vm.group(2)]
        elif current_verse is not None:
            chunks.append(token)
    previous = emit()
    if previous: yield previous

class BibleLibrary:
    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE IF NOT EXISTS editions(
              id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
              language TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '',
              licence TEXT NOT NULL DEFAULT '', imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS verses(
              edition_id INTEGER NOT NULL REFERENCES editions(id) ON DELETE CASCADE,
              book TEXT NOT NULL, chapter INTEGER NOT NULL, verse INTEGER NOT NULL,
              text TEXT NOT NULL, PRIMARY KEY(edition_id,book,chapter,verse));
            CREATE INDEX IF NOT EXISTS verse_lookup ON verses(edition_id,book,chapter,verse);
            """)
    @contextmanager
    def connect(self):
        """Yield a connection and always close it (SQLite context managers do not close)."""
        db = sqlite3.connect(self.database)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    def editions(self):
        with self.connect() as db:
            return db.execute("SELECT e.id,e.name,e.language,e.source,e.licence,COUNT(v.verse) FROM editions e LEFT JOIN verses v ON v.edition_id=e.id GROUP BY e.id ORDER BY e.name").fetchall()
    def _save(self, name: str, verses: Iterable[Verse], language="", source="", licence=""):
        name = name.strip()
        if not name: raise ValueError("Edition name is required")
        rows = [(v.book,int(v.chapter),int(v.verse),v.text.strip()) for v in verses if v.text.strip() and v.chapter>0 and v.verse>0]
        if not rows: raise ValueError("No valid verses were found in the selected file")
        with self.connect() as db:
            db.execute("INSERT INTO editions(name,language,source,licence) VALUES(?,?,?,?) ON CONFLICT(name) DO UPDATE SET language=excluded.language,source=excluded.source,licence=excluded.licence",(name,language,source,licence))
            edition_id = db.execute("SELECT id FROM editions WHERE name=?",(name,)).fetchone()[0]
            db.execute("DELETE FROM verses WHERE edition_id=?",(edition_id,))
            db.executemany("INSERT OR REPLACE INTO verses VALUES(?,?,?,?,?)",[(edition_id,*row) for row in rows])
        return len(rows)
    def import_usfm(self,path,name,language="",licence=""):
        path=Path(path)
        return self._save(name,parse_usfm(path.read_text(encoding="utf-8-sig",errors="replace")),language,str(path),licence)
    def import_zip(self,path,name,language="",licence=""):
        path=Path(path)
        if not zipfile.is_zipfile(path): raise ValueError("The selected ZIP file is invalid")
        verses=[]
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                member=Path(info.filename)
                if info.is_dir() or member.suffix.lower() not in (".usfm",".sfm",".txt") or info.file_size>30000000 or ".." in member.parts: continue
                verses.extend(parse_usfm(archive.read(info).decode("utf-8-sig",errors="replace")))
        return self._save(name,verses,language,str(path),licence)
    def import_json(self,path,name,language="",licence=""):
        data=json.loads(Path(path).read_text(encoding="utf-8-sig"))
        records=data.get("verses",data) if isinstance(data,dict) else data
        verses=[Verse(str(x["book"]),int(x["chapter"]),int(x["verse"]),str(x["text"])) for x in records]
        return self._save(name,verses,language,str(path),licence)
    def import_csv(self,path,name,language="",licence=""):
        with Path(path).open(encoding="utf-8-sig",newline="") as handle:
            reader=csv.DictReader(handle)
            if not {"book","chapter","verse","text"}.issubset(set(reader.fieldnames or [])): raise ValueError("CSV needs book, chapter, verse and text columns")
            verses=[Verse(r["book"],int(r["chapter"]),int(r["verse"]),r["text"]) for r in reader]
        return self._save(name,verses,language,str(path),licence)
    def search(self,query,edition_id=None,limit=100):
        if not query.strip(): return []
        sql="SELECT e.name,v.book,v.chapter,v.verse,v.text FROM verses v JOIN editions e ON e.id=v.edition_id WHERE v.text LIKE ?"
        args=["%"+query.strip()+"%"]
        if edition_id is not None: sql+=" AND e.id=?"; args.append(int(edition_id))
        sql+=" ORDER BY e.name,v.book,v.chapter,v.verse LIMIT ?"; args.append(max(1,min(int(limit),500)))
        with self.connect() as db: return db.execute(sql,args).fetchall()
    def get_passage(self,edition_id,book,chapter,start_verse=1,end_verse=999):
        with self.connect() as db:
            return db.execute("SELECT verse,text FROM verses WHERE edition_id=? AND book=? AND chapter=? AND verse BETWEEN ? AND ? ORDER BY verse",(int(edition_id),book,int(chapter),int(start_verse),int(end_verse))).fetchall()

    def books(self, edition_id):
        with self.connect() as db:
            return [row[0] for row in db.execute(
                "SELECT DISTINCT book FROM verses WHERE edition_id=? ORDER BY book",
                (int(edition_id),)
            ).fetchall()]

    def chapters(self, edition_id, book):
        with self.connect() as db:
            return [row[0] for row in db.execute(
                "SELECT DISTINCT chapter FROM verses WHERE edition_id=? AND book=? ORDER BY chapter",
                (int(edition_id), book)
            ).fetchall()]
