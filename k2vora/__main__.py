"""K2VORA desktop entry point."""
import os, sys
from pathlib import Path

def data_directory():
    root=Path(os.environ.get("K2VORA_DATA_DIR",Path.home()/"K2VORA"))
    root.mkdir(parents=True,exist_ok=True)
    return root

def main():
    try:
        from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QFileDialog,QTableWidget,QTableWidgetItem,QMessageBox,QTabWidget
    except ImportError:
        print("K2VORA desktop requires PySide6. Install requirements.txt first.")
        return 2
    from .bible_library import BibleLibrary
    app=QApplication(sys.argv); app.setApplicationName("K2VORA")
    library=BibleLibrary(data_directory()/"studio.db")
    window=QMainWindow(); window.setWindowTitle("K2VORA — Bible & Live Ministry Studio"); window.resize(1180,760)
    tabs=QTabWidget(); page=QWidget(); layout=QVBoxLayout(page)
    heading=QLabel("BIBLE LIBRARY"); heading.setStyleSheet("font-size:22px;font-weight:700;padding:8px"); layout.addWidget(heading)
    layout.addWidget(QLabel("Import Bible editions you are licensed to use. K2VORA does not bundle copyrighted text."))
    fields=QHBoxLayout(); name=QLineEdit(); name.setPlaceholderText("Edition name"); language=QLineEdit(); language.setPlaceholderText("Language (optional)")
    fields.addWidget(name); fields.addWidget(language); layout.addLayout(fields)
    importer=QPushButton("IMPORT USFM / SFM / ZIP / JSON / CSV"); layout.addWidget(importer)
    searchrow=QHBoxLayout(); query=QLineEdit(); query.setPlaceholderText("Search Bible text..."); search=QPushButton("SEARCH")
    searchrow.addWidget(query); searchrow.addWidget(search); layout.addLayout(searchrow)
    table=QTableWidget(0,3); table.setHorizontalHeaderLabels(["Edition","Reference","Verse text"]); table.horizontalHeader().setStretchLastSection(True); layout.addWidget(table)
    status=QLabel("Ready"); layout.addWidget(status)
    def refresh():
        editions=library.editions(); status.setText(f"{len(editions)} editions · {sum(x[5] for x in editions)} verses in local library")
    def do_import():
        path,_=QFileDialog.getOpenFileName(window,"Choose licensed Bible file","","Bible files (*.zip *.usfm *.sfm *.txt *.json *.csv)")
        if not path:return
        edition=name.text().strip() or Path(path).stem
        try:
            ext=Path(path).suffix.lower()
            fn={".zip":library.import_zip,".usfm":library.import_usfm,".sfm":library.import_usfm,".txt":library.import_usfm,".json":library.import_json,".csv":library.import_csv}.get(ext)
            if fn is None: raise ValueError("Unsupported Bible file type")
            count=fn(path,edition,language.text()); status.setText(f"Imported {count} verses into {edition}"); refresh()
        except Exception as exc: QMessageBox.critical(window,"Bible import failed",str(exc))
    def do_search():
        found=library.search(query.text(),limit=300); table.setRowCount(len(found))
        for i,(edition,book,chapter,verse,text) in enumerate(found):
            for j,value in enumerate((edition,f"{book} {chapter}:{verse}",text)): table.setItem(i,j,QTableWidgetItem(str(value)))
        status.setText(f"{len(found)} matching verses")
    importer.clicked.connect(do_import); search.clicked.connect(do_search); query.returnPressed.connect(do_search)
    tabs.addTab(page,"Bible Library")
    studio=QWidget(); sl=QVBoxLayout(studio); sl.addWidget(QLabel("K2VORA MINISTRY STUDIO"))
    sl.addWidget(QLabel("This recovery build establishes the local Bible-library foundation. Live production, camera/audio, streaming, translation and remote publishing modules still need reconstruction and acceptance."))
    tabs.addTab(studio,"Studio"); window.setCentralWidget(tabs); refresh(); window.show()
    return app.exec()

if __name__=="__main__": raise SystemExit(main())
