"""K2VORA desktop entry point with first-run ministry setup."""
import os
import sys
from pathlib import Path


def data_directory():
    root = Path(os.environ.get("K2VORA_DATA_DIR", Path.home() / "K2VORA"))
    root.mkdir(parents=True, exist_ok=True)
    return root


def main():
    try:
        from PySide6.QtWidgets import (
            QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
            QLabel, QLineEdit, QPushButton, QFileDialog, QTableWidget,
            QTableWidgetItem, QMessageBox, QTabWidget, QFormLayout,
            QTextEdit, QComboBox, QGroupBox
        )
    except ImportError:
        print("K2VORA desktop requires PySide6. Install requirements.txt first.")
        return 2

    from .bible_library import BibleLibrary
    from .ministry import ChurchProfile, ChurchProfileStore, AudienceLanguageMode
    from .public_portal import PortalSettings, PortalSettingsStore, generate_public_portal

    root = data_directory()
    library = BibleLibrary(root / "studio.db")
    profile_store = ChurchProfileStore(root / "church-profile.json")
    profile = profile_store.load()
    portal_store = PortalSettingsStore(root / "portal-settings.json")
    portal_settings = portal_store.load()

    app = QApplication(sys.argv)
    app.setApplicationName("K2VORA")
    window = QMainWindow()
    window.setWindowTitle("K2VORA — Ministry Studio")
    window.resize(1180, 800)
    tabs = QTabWidget()

    # First-run setup is deliberately customer-configurable; no church is pre-filled.
    setup = QWidget()
    setup_layout = QVBoxLayout(setup)
    setup_layout.addWidget(QLabel("<h2>Welcome to K2VORA</h2>"))
    setup_layout.addWidget(QLabel(
        "Set up this installation for your church or ministry. These details are stored "
        "locally and can be changed later."
    ))
    form_box = QGroupBox("Church / ministry profile")
    form = QFormLayout(form_box)
    fields = {}
    field_specs = [
        ("church_name", "Church or ministry name"),
        ("leader_name", "Pastor / leader"),
        ("denomination", "Denomination / network"),
        ("phone", "Phone"),
        ("email", "Email"),
        ("website", "Website"),
        ("address", "Street address"),
        ("city", "City / town"),
        ("region", "District / region"),
        ("country", "Country"),
        ("service_times", "Service times"),
    ]
    for key, label in field_specs:
        widget = QLineEdit(getattr(profile, key))
        widget.setPlaceholderText(label)
        fields[key] = widget
        form.addRow(label, widget)
    logo_row = QHBoxLayout()
    logo_path = QLineEdit(profile.logo_path)
    logo_path.setPlaceholderText("Optional logo image path")
    choose_logo = QPushButton("Choose logo…")
    logo_row.addWidget(logo_path)
    logo_row.addWidget(choose_logo)
    form.addRow("Logo", logo_row)
    choose_logo.clicked.connect(lambda: logo_path.setText(
        QFileDialog.getOpenFileName(window, "Choose ministry logo", "",
                                    "Images (*.png *.jpg *.jpeg *.webp *.bmp)")[0]
        or logo_path.text()
    ))
    description = QTextEdit()
    description.setPlainText(profile.description)
    description.setPlaceholderText("Short description of this church or ministry")
    description.setMaximumHeight(100)
    form.addRow("Description", description)
    setup_layout.addWidget(form_box)
    save_profile = QPushButton("SAVE MINISTRY PROFILE")
    setup_layout.addWidget(save_profile)
    profile_status = QLabel("Profile not yet saved" if not profile.church_name else
                             f"Current profile: {profile.church_name}")
    setup_layout.addWidget(profile_status)

    def save_ministry_profile():
        try:
            values = {key: widget.text().strip() for key, widget in fields.items()}
            updated = ChurchProfile(**values, logo_path=logo_path.text().strip(),
                                    description=description.toPlainText().strip())
            profile_store.save(updated)
            window.setWindowTitle(f"K2VORA — {updated.church_name}")
            profile_status.setText(f"Saved profile: {updated.church_name}")
            QMessageBox.information(window, "Profile saved",
                                    "Your ministry profile has been saved on this computer.")
        except Exception as exc:
            QMessageBox.warning(window, "Profile not saved", str(exc))

    save_profile.clicked.connect(save_ministry_profile)
    tabs.addTab(setup, "Church Setup")

    bible = QWidget()
    layout = QVBoxLayout(bible)
    heading = QLabel("BIBLE LIBRARY")
    heading.setStyleSheet("font-size:22px;font-weight:700;padding:8px")
    layout.addWidget(heading)
    layout.addWidget(QLabel(
        "Import Bible editions you are licensed to use. K2VORA does not bundle copyrighted text."
    ))
    fields_row = QHBoxLayout()
    edition_name = QLineEdit()
    edition_name.setPlaceholderText("Edition name")
    language = QLineEdit()
    language.setPlaceholderText("Language (optional)")
    fields_row.addWidget(edition_name)
    fields_row.addWidget(language)
    layout.addLayout(fields_row)
    importer = QPushButton("IMPORT USFM / SFM / ZIP / JSON / CSV")
    layout.addWidget(importer)
    search_row = QHBoxLayout()
    query = QLineEdit()
    query.setPlaceholderText("Search Bible text…")
    search = QPushButton("SEARCH")
    search_row.addWidget(query)
    search_row.addWidget(search)
    layout.addLayout(search_row)
    table = QTableWidget(0, 3)
    table.setHorizontalHeaderLabels(["Edition", "Reference", "Verse text"])
    table.horizontalHeader().setStretchLastSection(True)
    layout.addWidget(table)
    bible_status = QLabel("Ready")
    layout.addWidget(bible_status)

    def refresh():
        editions = library.editions()
        bible_status.setText(
            f"{len(editions)} editions · {sum(x[5] for x in editions)} verses in local library"
        )

    def do_import():
        path, _ = QFileDialog.getOpenFileName(
            window, "Choose licensed Bible file", "",
            "Bible files (*.zip *.usfm *.sfm *.txt *.json *.csv)"
        )
        if not path:
            return
        edition = edition_name.text().strip() or Path(path).stem
        try:
            importer_fn = {
                ".zip": library.import_zip, ".usfm": library.import_usfm,
                ".sfm": library.import_usfm, ".txt": library.import_usfm,
                ".json": library.import_json, ".csv": library.import_csv,
            }.get(Path(path).suffix.lower())
            if importer_fn is None:
                raise ValueError("Unsupported Bible file type")
            count = importer_fn(path, edition, language.text())
            bible_status.setText(f"Imported {count} verses into {edition}")
            refresh()
        except Exception as exc:
            QMessageBox.critical(window, "Bible import failed", str(exc))

    def do_search():
        found = library.search(query.text(), limit=300)
        table.setRowCount(len(found))
        for row, (edition, book, chapter, verse, verse_text) in enumerate(found):
            for column, value in enumerate((edition, f"{book} {chapter}:{verse}", verse_text)):
                table.setItem(row, column, QTableWidgetItem(str(value)))
        bible_status.setText(f"{len(found)} matching verses")

    importer.clicked.connect(do_import)
    search.clicked.connect(do_search)
    query.returnPressed.connect(do_search)
    tabs.addTab(bible, "Bible Library")

    studio = QWidget()
    studio_layout = QVBoxLayout(studio)
    studio_layout.addWidget(QLabel("<h2>K2VORA Ministry Studio</h2>"))
    studio_layout.addWidget(QLabel(
        "The local Bible library and ministry profile are available in this recovery build. "
        "Live production, camera/audio, streaming, speech recognition and public publishing "
        "still require implementation and acceptance testing."
    ))
    studio_layout.addWidget(QLabel("Audience language mode"))
    language_mode = QComboBox()
    language_mode.addItem("No translation — keep the original language",
                          AudienceLanguageMode.NO_TRANSLATION.value)
    language_mode.addItem("Multilingual translation",
                          AudienceLanguageMode.MULTILINGUAL.value)
    studio_layout.addWidget(language_mode)
    mode_note = QLabel(
        "No-translation mode is selected: translated output is disabled in the audience payload."
    )
    studio_layout.addWidget(mode_note)
    language_mode.currentIndexChanged.connect(
        lambda: mode_note.setText(
            "No-translation mode is selected: translated output is disabled in the audience payload."
            if language_mode.currentData() == AudienceLanguageMode.NO_TRANSLATION.value
            else "Multilingual mode selected. Translation providers and live delivery are not yet connected."
        )
    )
    tabs.addTab(studio, "Studio")

    # Public portal and QR publishing workspace.
    portal_page = QWidget()
    portal_layout = QVBoxLayout(portal_page)
    portal_layout.addWidget(QLabel("<h2>Public Ministry Portal & QR Publishing</h2>"))
    portal_layout.addWidget(QLabel("Configure public HTTPS destinations, then generate a branded static portal and printable QR images. Generating files does not publish them online."))
    portal_url = QLineEdit(portal_settings.public_portal_url)
    portal_url.setPlaceholderText("https://your-ministry-domain.example")
    download_url = QLineEdit(portal_settings.public_download_url)
    download_url.setPlaceholderText("https://your-domain.example/download")
    portal_layout.addWidget(QLabel("Public ministry portal HTTPS URL"))
    portal_layout.addWidget(portal_url)
    portal_layout.addWidget(QLabel("Public K2VORA download HTTPS URL"))
    portal_layout.addWidget(download_url)
    generate_button = QPushButton("GENERATE PORTAL + BOTH QR CODES")
    portal_layout.addWidget(generate_button)
    portal_result = QLabel("No portal package generated yet.")
    portal_result.setWordWrap(True)
    portal_layout.addWidget(portal_result)
    portal_layout.addStretch(1)

    def generate_portal_package():
        try:
            current = PortalSettings(portal_url.text().strip(), download_url.text().strip())
            portal_store.save(current)
            saved_profile = profile_store.load()
            saved_profile.validate()
            paths = generate_public_portal(saved_profile, current, root / "public_portal")
            portal_result.setText("Generated in: " + str(root / "public_portal") + "\nPortal page: " + paths["portal_html"] + "\nPortal QR: " + paths["portal_qr"] + "\nDownload QR: " + paths["download_qr"] + "\nManifest: " + paths["manifest"] + "\n\nUpload the entire public_portal folder to an HTTPS host. QR codes point to the configured URLs; this app has not uploaded or hosted it.")
            QMessageBox.information(window, "Portal files generated", "The ministry portal and two QR images have been generated locally. They are not public until you upload the folder to your HTTPS hosting service.")
        except Exception as exc:
            QMessageBox.warning(window, "Could not generate portal", str(exc))

    generate_button.clicked.connect(generate_portal_package)
    tabs.addTab(portal_page, "Public Portal & QR")

    window.setCentralWidget(tabs)
    if profile.church_name:
        window.setWindowTitle(f"K2VORA — {profile.church_name}")
    refresh()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
