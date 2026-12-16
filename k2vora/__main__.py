"""K2VORA desktop entry point with first-run ministry setup."""
import os
import sys
import threading
import queue
import wave
import tempfile
import csv
import json
from urllib.parse import quote
from pathlib import Path


def data_directory():
    root = Path(os.environ.get("K2VORA_DATA_DIR", Path.home() / "K2VORA"))
    root.mkdir(parents=True, exist_ok=True)
    return root


def main():
    try:
        from PySide6.QtGui import QColor, QImage
        from PySide6.QtCore import QTimer, Qt
        from PySide6.QtWidgets import (
            QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
            QLabel, QLineEdit, QPushButton, QFileDialog, QTableWidget,
            QTableWidgetItem, QMessageBox, QTabWidget, QFormLayout,
            QTextEdit, QComboBox, QGroupBox, QSpinBox, QCheckBox,
            QSlider, QProgressBar, QInputDialog, QListWidget, QListWidgetItem
        )
    except ImportError:
        print("K2VORA desktop requires PySide6. Install requirements.txt first.")
        return 2

    from .bible_library import BibleLibrary
    from .ministry import (ChurchProfile, ChurchProfileStore, AudienceLanguageMode,
                           AudienceSettings, AudienceSettingsStore)
    from .public_portal import (PortalSettings, PortalSettingsStore, generate_public_portal,
                                publish_audience_update)
    from .graphics import GraphicsSettings, GraphicsSettingsStore, BroadcastCanvas, BroadcastOutput, SCENES, TRANSITIONS, LAYOUTS, compose_camera_transition
    from .production import MediaAssetLibrary, CameraInput, CameraSwitcher, FFmpegStreamOutput, VideoStreamClock
    from .audio import AudioInputMixer, AudioStreamClock

    root = data_directory()
    library = BibleLibrary(root / "studio.db")
    profile_store = ChurchProfileStore(root / "church-profile.json")
    profile = profile_store.load()
    audience_store = AudienceSettingsStore(root / "audience-settings.json")
    audience_settings = audience_store.load()
    portal_store = PortalSettingsStore(root / "portal-settings.json")
    portal_settings = portal_store.load()
    graphics_store = GraphicsSettingsStore(root / "graphics-settings.json")
    graphics_settings = graphics_store.load()

    app = QApplication(sys.argv)
    app.setApplicationName("K2VORA")
    from .auth import AuthStore, ROLES
    smoke_test = os.environ.get("K2VORA_SMOKE_TEST") == "1"
    auth_store = AuthStore(root / "users.sqlite")
    if smoke_test:
        if not auth_store.has_users():
            auth_store.create_user("smoke_admin", "K2VORA-Smoke-Test-2026!", "admin")
        auth_user = auth_store.authenticate("smoke_admin", "K2VORA-Smoke-Test-2026!")
    elif not auth_store.has_users():
        username, ok = QInputDialog.getText(None, "K2VORA first-time setup",
                                            "Create administrator username:")
        if not ok:
            return 0
        password, ok = QInputDialog.getText(None, "K2VORA first-time setup",
                                             "Create a strong password (12+ characters):",
                                             QLineEdit.EchoMode.Password)
        if not ok:
            return 0
        confirm, ok = QInputDialog.getText(None, "K2VORA first-time setup",
                                            "Confirm administrator password:",
                                            QLineEdit.EchoMode.Password)
        if not ok or password != confirm:
            QMessageBox.warning(None, "Account setup", "Passwords did not match. Start K2VORA again to retry.")
            return 1
        try:
            auth_store.create_user(username, password, "admin")
        except Exception as exc:
            QMessageBox.warning(None, "Account setup failed", str(exc))
            return 1
        auth_user = auth_store.authenticate(username, password)
    else:
        auth_user = None
        for attempt in range(3):
            username, ok = QInputDialog.getText(None, "K2VORA sign in", "Username:")
            if not ok:
                return 0
            password, ok = QInputDialog.getText(None, "K2VORA sign in", "Password:",
                                                 QLineEdit.EchoMode.Password)
            if not ok:
                return 0
            auth_user = auth_store.authenticate(username, password)
            if auth_user:
                break
            QMessageBox.warning(None, "Sign in failed", "Incorrect username or password, or account disabled.")
        if not auth_user:
            return 1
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
        "The Bible library, production studio, camera/audio tools, speech recognition and public publishing "
        "are integrated in this application. Connect your devices and service credentials in their respective "
        "settings, then perform the physical acceptance tests on this computer."
    ))
    studio_layout.addWidget(QLabel("Audience language mode"))
    language_mode = QComboBox()
    language_mode.addItem("No translation — keep the original language",
                          AudienceLanguageMode.NO_TRANSLATION.value)
    language_mode.addItem("Multilingual translation",
                          AudienceLanguageMode.MULTILINGUAL.value)
    language_mode.setCurrentIndex(max(0, language_mode.findData(audience_settings.mode)))
    studio_layout.addWidget(language_mode)
    mode_note = QLabel(
        "No-translation mode is selected: translated output is disabled in the audience payload."
    )
    studio_layout.addWidget(mode_note)
    language_mode.currentIndexChanged.connect(
        lambda: mode_note.setText(
            "No-translation mode is selected: translated output is disabled in the audience payload."
            if language_mode.currentData() == AudienceLanguageMode.NO_TRANSLATION.value
            else "Multilingual mode selected. Live recognition uses the configured translation provider and publishes selected audience languages when a transcript is recognized."
        )
    )
    studio_layout.addWidget(QLabel("Spoken language detection / source language"))
    source_language = QComboBox()
    source_language.addItem("Automatic language detection", "auto")
    for language_name, language_code in [
        ("English", "en"), ("Luganda", "lg"), ("Swahili", "sw"),
        ("Runyankole", "nyn"), ("Lusoga", "xog"), ("Acholi", "ach"),
        ("Ateso", "teo"), ("Arabic", "ar"), ("French", "fr"),
        ("Portuguese", "pt"), ("Spanish", "es"), ("Chinese", "zh"),
        ("Hindi", "hi"), ("Other / provider-defined", "other")
    ]:
        source_language.addItem(language_name, language_code)
    source_language.setCurrentIndex(max(0, source_language.findData(audience_settings.source_language)))
    studio_layout.addWidget(source_language)
    detection_note = QLabel(
        "Choose a preferred spoken language or automatic detection. This setting is shared with Voice Recognition and controls the live transcription input."
    )
    detection_note.setWordWrap(True)
    studio_layout.addWidget(detection_note)
    source_language.currentIndexChanged.connect(
        lambda: detection_note.setText(
            "Automatic detection selected. The configured recognition provider will attempt to identify the spoken language."
            if source_language.currentData() == "auto"
            else f"Preferred source language: {source_language.currentText()}. Voice Recognition will use this language preference."
        )
    )
    save_language_settings = QPushButton("SAVE LANGUAGE SETTINGS")
    language_settings_status = QLabel("Language preferences are loaded from this computer.")
    def persist_language_settings():
        try:
            audience_store.save(AudienceSettings(
                mode=str(language_mode.currentData()),
                source_language=str(source_language.currentData())
            ))
            language_settings_status.setText("Saved. These choices will be restored next time K2VORA opens.")
        except Exception as exc:
            QMessageBox.warning(window, "Language settings not saved", str(exc))
    save_language_settings.clicked.connect(persist_language_settings)
    studio_layout.addWidget(save_language_settings)
    studio_layout.addWidget(language_settings_status)
    tabs.addTab(studio, "Studio")

    # Built-in graphics library: procedural animated scenes; no uploaded packs required.
    graphics_page = QWidget()
    graphics_layout = QVBoxLayout(graphics_page)
    graphics_layout.addWidget(QLabel("<h2>Built-in Broadcast Graphics Studio</h2>"))
    graphics_layout.addWidget(QLabel("All backgrounds, light effects and animations are generated inside K2VORA. Choose a scene, edit every text layer and send it to the separate live program output."))
    graphics_preview = BroadcastCanvas()
    graphics_layout.addWidget(graphics_preview, 1)
    graphics_form = QFormLayout()
    scene_choice = QComboBox()
    for scene_name, scene_info in SCENES.items():
        scene_choice.addItem(scene_name + " — " + scene_info["description"], scene_name)
    scene_choice.setCurrentIndex(max(0, scene_choice.findData(graphics_settings.scene)))
    layout_choice = QComboBox()
    layout_choice.addItems(list(LAYOUTS.keys()))
    layout_choice.setCurrentText(graphics_settings.layout)
    title_text = QLineEdit(graphics_settings.title)
    subtitle_text = QLineEdit(graphics_settings.subtitle)
    font_choice = QComboBox()
    font_choice.addItems(["Arial", "Aptos", "Calibri", "Georgia", "Tahoma", "Verdana", "Trebuchet MS"])
    font_choice.setCurrentText(graphics_settings.font_family)
    font_size = QSpinBox()
    font_size.setRange(16, 120)
    font_size.setValue(graphics_settings.font_size)
    text_color = QLineEdit(graphics_settings.text_color)
    accent_color = QLineEdit(graphics_settings.accent_color)
    outline_color = QLineEdit(graphics_settings.outline_color)
    outline_width = QSpinBox()
    outline_width.setRange(0, 12)
    outline_width.setValue(graphics_settings.outline_width)
    bold_text = QCheckBox("Bold text")
    bold_text.setChecked(graphics_settings.bold)
    shadow_text = QCheckBox("Text shadow")
    shadow_text.setChecked(graphics_settings.shadow)
    show_lower = QCheckBox("Show editable lower-third graphic")
    show_lower.setChecked(graphics_settings.show_lower_third)
    lower_label = QLineEdit(graphics_settings.lower_third_label)
    animation_speed = QSpinBox()
    animation_speed.setRange(1, 10)
    animation_speed.setValue(graphics_settings.animation_speed)
    transition_choice = QComboBox()
    transition_choice.addItems(list(TRANSITIONS))
    transition_choice.setCurrentText(graphics_settings.transition)
    graphics_form.addRow("Built-in animated background", scene_choice)
    graphics_form.addRow("Graphic layout template", layout_choice)
    graphics_form.addRow("Main title / lyric", title_text)
    graphics_form.addRow("Subtitle / second line", subtitle_text)
    graphics_form.addRow("Font family", font_choice)
    graphics_form.addRow("Font size", font_size)
    graphics_form.addRow("Text colour (hex)", text_color)
    graphics_form.addRow("Accent colour (hex)", accent_color)
    graphics_form.addRow("Outline colour (hex)", outline_color)
    graphics_form.addRow("Outline thickness", outline_width)
    graphics_form.addRow("", bold_text)
    graphics_form.addRow("", shadow_text)
    graphics_form.addRow("", show_lower)
    graphics_form.addRow("Lower-third text", lower_label)
    graphics_form.addRow("Animation speed", animation_speed)
    graphics_form.addRow("Scene transition", transition_choice)
    graphics_layout.addLayout(graphics_form)

    def current_graphics_settings():
        return GraphicsSettings(
            scene=scene_choice.currentData(),
            layout=layout_choice.currentText(),
            title=title_text.text(),
            subtitle=subtitle_text.text(),
            font_family=font_choice.currentText(),
            font_size=font_size.value(),
            text_color=text_color.text().strip() or "#ffffff",
            accent_color=accent_color.text().strip() or "#62e7ff",
            outline_color=outline_color.text().strip() or "#07111f",
            outline_width=outline_width.value(),
            shadow=shadow_text.isChecked(),
            bold=bold_text.isChecked(),
            show_lower_third=show_lower.isChecked(),
            lower_third_label=lower_label.text(),
            animation_speed=animation_speed.value(),
            transition=transition_choice.currentText(),
        )

    graphics_status = QLabel("Built-in scene preview is running.")
    graphics_layout.addWidget(graphics_status)
    output = BroadcastOutput()
    output_open = QPushButton("OPEN LIVE PROGRAM OUTPUT")
    apply_output = QPushButton("APPLY GRAPHICS TO LIVE OUTPUT")
    run_transition = QPushButton("PLAY TRANSITION")
    fullscreen_output = QPushButton("FULL SCREEN OUTPUT")

    def refresh_graphics_preview(*_args):
        settings = current_graphics_settings()
        graphics_preview.set_settings(settings)
        graphics_status.setText("Live preview · " + settings.scene)

    def save_graphics_style():
        try:
            settings = current_graphics_settings()
            for label, value in (("Text",settings.text_color),("Accent",settings.accent_color),("Outline",settings.outline_color)):
                if not QColor(value).isValid():
                    raise ValueError(label + " colour must be a valid hex colour, for example #ffffff.")
            graphics_store.save(settings)
            graphics_status.setText("Saved built-in graphics style on this computer.")
        except Exception as exc:
            QMessageBox.warning(window, "Graphics style not saved", str(exc))

    def open_output():
        output.set_settings(current_graphics_settings())
        output.show()
        output.showNormal()

    def apply_output_settings():
        settings=current_graphics_settings()
        output.set_settings(settings)
        if not output.isVisible():
            output.show()
        graphics_status.setText("Graphics sent to K2VORA program output.")

    def play_output_transition():
        output.set_settings(current_graphics_settings())
        output.transition()
        if not output.isVisible():
            output.show()

    output_open.clicked.connect(open_output)
    apply_output.clicked.connect(apply_output_settings)
    run_transition.clicked.connect(play_output_transition)
    fullscreen_output.clicked.connect(lambda: (output.set_settings(current_graphics_settings()), output.show_program()))
    output_row=QHBoxLayout()
    for widget in (output_open,apply_output,run_transition,fullscreen_output):
        output_row.addWidget(widget)
    graphics_layout.addLayout(output_row)

    save_graphics = QPushButton("SAVE GRAPHICS TEMPLATE")
    save_graphics.clicked.connect(save_graphics_style)
    graphics_layout.addWidget(save_graphics)


    # Importable media, camera input, lyrics and stream controls.
    media_box = QGroupBox("Media Assets & Camera Input")
    media_form = QFormLayout(media_box)
    media_choice = QComboBox()
    media_choice.addItem("Built-in animated scene", "")
    media_import = QPushButton("IMPORT IMAGE / VIDEO FROM COMPUTER…")
    media_form.addRow("Imported media", media_choice)
    media_form.addRow(media_import)
    camera_choice = QComboBox()
    for camera_index in range(4):
        camera_choice.addItem("Camera " + str(camera_index), camera_index)
    camera_start = QPushButton("START CAMERA")
    camera_stop = QPushButton("STOP CAMERA / VIDEO")
    camera_row = QHBoxLayout()
    camera_row.addWidget(camera_choice)
    camera_row.addWidget(camera_start)
    camera_row.addWidget(camera_stop)
    media_form.addRow("Live camera", camera_row)
    take_preview_button = QPushButton("TAKE PREVIEW TO PROGRAM")
    media_form.addRow(take_preview_button)
    graphics_layout.addWidget(media_box)
    camera_input = CameraInput()
    camera_switcher = CameraSwitcher()
    media_library = MediaAssetLibrary(root / "media")
    media_timer = QTimer(window)
    media_timer.setInterval(33)
    latest_media_image = None
    program_media_live = False
    program_camera_index = None
    camera_transition_from = None
    camera_transition_progress = 1.0
    camera_transition_timer = QTimer(window)
    camera_transition_timer.setInterval(33)

    def refresh_media_choices():
        selected = media_choice.currentData()
        media_choice.blockSignals(True)
        media_choice.clear()
        media_choice.addItem("Built-in animated scene", "")
        for asset in media_library.list_assets():
            media_choice.addItem(asset.name, str(asset))
        media_choice.setCurrentIndex(max(0, media_choice.findData(selected)))
        media_choice.blockSignals(False)

    def clear_media():
        nonlocal latest_media_image, program_media_live, program_camera_index
        media_timer.stop()
        camera_input.close()
        camera_switcher.close()
        latest_media_image = None
        program_media_live = False
        program_camera_index = None
        camera_transition_timer.stop()
        camera_transition_from = None
        camera_transition_progress = 1.0
        graphics_preview.set_media_image(None)
        graphics_status.setText("Using built-in animated scene.")

    def import_media_asset():
        path, _ = QFileDialog.getOpenFileName(window, "Import graphic or video", "",
            "Media (*.png *.jpg *.jpeg *.webp *.bmp *.mp4 *.mov *.mkv *.avi *.webm)")
        if not path:
            return
        try:
            saved = media_library.import_file(path)
            refresh_media_choices()
            media_choice.setCurrentIndex(media_choice.findData(str(saved)))
        except Exception as exc:
            QMessageBox.warning(window, "Media import failed", str(exc))

    def select_media(*_args):
        path = media_choice.currentData()
        if not path:
            clear_media()
            return
        media_timer.stop()
        camera_input.close()
        camera_switcher.close()
        if Path(path).suffix.lower() in MediaAssetLibrary.IMAGE_SUFFIXES:
            image = QImage(path)
            if image.isNull():
                QMessageBox.warning(window, "Graphic unavailable", "Could not read this image.")
                return
            nonlocal latest_media_image
            latest_media_image = image
            graphics_preview.set_media_image(image)
            graphics_status.setText("Imported graphic loaded: " + Path(path).name)
        else:
            try:
                camera_input.open(path)
                media_timer.start()
                graphics_status.setText("Video background playing: " + Path(path).name)
            except Exception as exc:
                QMessageBox.warning(window, "Video unavailable", str(exc))

    def start_camera():
        try:
            media_choice.setCurrentIndex(0)
            camera_input.close()
            camera_switcher.close()
            available = camera_switcher.open_cameras(range(4))
            camera_choice.blockSignals(True)
            camera_choice.clear()
            for index in available:
                camera_choice.addItem("Camera " + str(index), index)
            camera_choice.blockSignals(False)
            camera_choice.setCurrentIndex(0)
            media_timer.start()
            graphics_status.setText("Live cameras active: " + ", ".join(str(i) for i in available))
        except Exception as exc:
            QMessageBox.warning(window, "Camera unavailable", str(exc))

    def update_media_frame():
        nonlocal latest_media_image
        frame = camera_switcher.read_frame() if camera_switcher.captures else camera_input.read_frame()
        if frame is None:
            return
        height, width, channels = frame.shape
        image = QImage(frame.data, width, height, channels * width, QImage.Format.Format_BGR888).copy()
        latest_media_image = image
        graphics_preview.set_media_image(image)
        if program_media_live:
            program_image = image
            if program_camera_index is not None and camera_switcher.captures:
                program_frame = camera_switcher.read_frame(program_camera_index)
                if program_frame is not None:
                    ph, pw, pc = program_frame.shape
                    program_image = QImage(program_frame.data, pw, ph, pc * pw,
                                           QImage.Format.Format_BGR888).copy()
            if camera_transition_progress < 1.0 and camera_transition_from is not None:
                transition_mode = current_graphics_settings().transition
                program_image = compose_camera_transition(
                    camera_transition_from, program_image, transition_mode, camera_transition_progress
                )
            output.canvas.set_media_image(program_image)

    def take_preview_to_program():
        nonlocal program_media_live, program_camera_index, camera_transition_from, camera_transition_progress
        program_media_live = True
        program_camera_index = camera_choice.currentData() if camera_switcher.captures else None
        output.set_settings(current_graphics_settings())
        camera_transition_from = output.canvas.media_image
        if camera_switcher.captures and latest_media_image is not None and camera_transition_from is not None:
            camera_transition_progress = 0.0
            transition_mode = current_graphics_settings().transition
            output.canvas.set_media_image(compose_camera_transition(
                camera_transition_from, latest_media_image, transition_mode, camera_transition_progress
            ))
            camera_transition_timer.start()
        else:
            output.canvas.set_media_image(latest_media_image)
            output.transition()
        if not output.isVisible():
            output.show()
        graphics_status.setText("Preview taken to program output. Program source is now locked until the next TAKE.")

    take_preview_button.clicked.connect(take_preview_to_program)
    media_import.clicked.connect(import_media_asset)
    media_choice.currentIndexChanged.connect(select_media)
    camera_start.clicked.connect(start_camera)
    def select_live_camera():
        index = camera_choice.currentData()
        if not camera_switcher.captures or index is None:
            return
        try:
            camera_switcher.select(index)
            graphics_status.setText("Camera preview changed. Press TAKE PREVIEW TO PROGRAM to put it on air.")
        except Exception as exc:
            QMessageBox.warning(window, "Camera switch failed", str(exc))

    def advance_camera_transition():
        nonlocal camera_transition_progress, camera_transition_from
        camera_transition_progress = min(1.0, camera_transition_progress + 0.06)
        if camera_transition_progress >= 1.0:
            camera_transition_timer.stop()
            camera_transition_from = None

    camera_choice.currentIndexChanged.connect(select_live_camera)
    camera_transition_timer.timeout.connect(advance_camera_transition)
    camera_stop.clicked.connect(clear_media)
    media_timer.timeout.connect(update_media_frame)
    refresh_media_choices()

    # Multi-input microphone mixer. Started inputs feed both local monitoring
    # and the integrated FFmpeg audio/video stream output.
    audio_box = QGroupBox("Audio Mixer — Microphone Inputs")
    audio_layout = QFormLayout(audio_box)
    audio_device_choice = QComboBox()
    audio_refresh = QPushButton("REFRESH AUDIO DEVICES")
    audio_add = QPushButton("ADD SELECTED INPUT")
    audio_row = QHBoxLayout()
    audio_row.addWidget(audio_device_choice)
    audio_row.addWidget(audio_refresh)
    audio_row.addWidget(audio_add)
    audio_layout.addRow("Available input devices", audio_row)
    audio_channel_choice = QComboBox()
    audio_gain = QSlider(Qt.Orientation.Horizontal)
    audio_gain.setRange(0, 400)
    audio_gain.setValue(100)
    audio_mute = QCheckBox("Mute selected input")
    audio_start = QPushButton("START ALL INPUTS")
    audio_stop = QPushButton("STOP ALL INPUTS")
    audio_monitor_start = QPushButton("MONITOR MIX")
    audio_monitor_stop = QPushButton("STOP MONITOR")
    audio_meter = QProgressBar()
    audio_meter.setRange(0, 100)
    audio_meter.setFormat("Input level %p%")
    audio_layout.addRow("Mixer channel", audio_channel_choice)
    audio_layout.addRow("Gain (0–400%)", audio_gain)
    audio_layout.addRow("", audio_mute)
    audio_layout.addRow("Peak meter", audio_meter)
    audio_controls = QHBoxLayout()
    audio_controls.addWidget(audio_start)
    audio_controls.addWidget(audio_stop)
    audio_controls.addWidget(audio_monitor_start)
    audio_controls.addWidget(audio_monitor_stop)
    audio_layout.addRow(audio_controls)
    audio_status = QLabel("Audio inputs stopped. Connect a microphone or audio interface.")
    audio_layout.addRow(audio_status)
    graphics_layout.addWidget(audio_box)
    audio_mixer = AudioInputMixer()
    audio_meter_timer = QTimer(window)
    audio_meter_timer.setInterval(100)

    def refresh_audio_devices():
        audio_device_choice.clear()
        try:
            for device_index, device in enumerate(AudioInputMixer.list_input_devices()):
                audio_device_choice.addItem(
                    f"{device_index}: {device['name']} ({device['max_input_channels']} inputs)",
                    device_index
                )
            audio_status.setText("Found " + str(audio_device_choice.count()) + " audio input devices.")
        except Exception as exc:
            audio_status.setText("Audio device scan failed: " + str(exc))

    def add_audio_input():
        device = audio_device_choice.currentData()
        if device is None:
            QMessageBox.information(window, "Audio input", "No audio input device is selected.")
            return
        name = "Input " + str(len(audio_mixer.inputs) + 1)
        try:
            audio_mixer.add_input(name, device=device)
            audio_channel_choice.addItem(name, name)
            audio_status.setText(name + " added to the mixer.")
        except Exception as exc:
            QMessageBox.warning(window, "Could not add audio input", str(exc))

    def configure_audio_channel():
        name = audio_channel_choice.currentData()
        if name in audio_mixer.inputs:
            audio_mixer.configure(name, gain=audio_gain.value() / 100.0,
                                   muted=audio_mute.isChecked())

    def load_audio_channel():
        name = audio_channel_choice.currentData()
        if name in audio_mixer.inputs:
            channel = audio_mixer.inputs[name]
            audio_gain.blockSignals(True)
            audio_gain.setValue(int(channel.gain * 100))
            audio_mute.setChecked(channel.muted)
            audio_gain.blockSignals(False)

    def update_audio_meter():
        levels = audio_mixer.meters()
        name = audio_channel_choice.currentData()
        peak = levels.get(name, 0.0)
        audio_meter.setValue(max(0, min(100, int(peak * 100))))

    def start_audio_inputs():
        try:
            if not audio_mixer.inputs:
                add_audio_input()
            audio_mixer.start_all()
            audio_meter_timer.start()
            audio_status.setText("Microphone inputs running. Adjust gain and mute per channel.")
        except Exception as exc:
            audio_mixer.stop_all()
            QMessageBox.warning(window, "Audio mixer could not start", str(exc))

    def stop_audio_inputs():
        audio_meter_timer.stop()
        audio_mixer.stop_all()
        audio_meter.setValue(0)
        audio_status.setText("Audio inputs stopped.")

    def start_audio_monitor():
        try:
            audio_mixer.start_monitor()
            audio_status.setText("Monitoring the combined microphone mix through the selected system output.")
        except Exception as exc:
            QMessageBox.warning(window, "Audio monitor unavailable", str(exc))

    def stop_audio_monitor():
        audio_mixer.stop_monitor()
        audio_status.setText("Audio monitor stopped.")

    audio_refresh.clicked.connect(refresh_audio_devices)
    audio_add.clicked.connect(add_audio_input)
    audio_gain.valueChanged.connect(configure_audio_channel)
    audio_mute.toggled.connect(configure_audio_channel)
    audio_channel_choice.currentIndexChanged.connect(load_audio_channel)
    audio_start.clicked.connect(start_audio_inputs)
    audio_stop.clicked.connect(stop_audio_inputs)
    audio_monitor_start.clicked.connect(start_audio_monitor)
    audio_monitor_stop.clicked.connect(stop_audio_monitor)
    audio_meter_timer.timeout.connect(update_audio_meter)
    refresh_audio_devices()

    lyrics_box = QGroupBox("Lyrics / Text Overlay")
    lyrics_layout = QVBoxLayout(lyrics_box)
    from .lyrics import LyricsLibrary
    lyrics_library = LyricsLibrary(root / "lyrics.sqlite")
    lyrics_title = QLineEdit()
    lyrics_title.setPlaceholderText("Song title or presentation name")
    lyrics_saved_choice = QComboBox()
    lyrics_saved_choice.addItem("Choose saved song / presentation…", None)
    lyrics_layout.addWidget(lyrics_title)
    saved_lyrics_row = QHBoxLayout()
    saved_lyrics_row.addWidget(lyrics_saved_choice, 1)
    lyrics_save_button = QPushButton("SAVE / UPDATE")
    lyrics_load_button = QPushButton("LOAD")
    lyrics_delete_button = QPushButton("DELETE")
    saved_lyrics_row.addWidget(lyrics_save_button)
    saved_lyrics_row.addWidget(lyrics_load_button)
    saved_lyrics_row.addWidget(lyrics_delete_button)
    lyrics_layout.addLayout(saved_lyrics_row)
    lyrics_editor = QTextEdit()
    lyrics_editor.setPlaceholderText("Enter lyrics, announcements or speaker notes…")
    lyrics_editor.setMaximumHeight(100)
    lyrics_layout.addWidget(lyrics_editor)

    def refresh_saved_lyrics(selected_id=None):
        lyrics_saved_choice.blockSignals(True)
        lyrics_saved_choice.clear()
        lyrics_saved_choice.addItem("Choose saved song / presentation…", None)
        for song_id, song_title in lyrics_library.list_songs():
            lyrics_saved_choice.addItem(song_title, song_id)
        if selected_id is not None:
            index = lyrics_saved_choice.findData(selected_id)
            if index >= 0:
                lyrics_saved_choice.setCurrentIndex(index)
        lyrics_saved_choice.blockSignals(False)

    def save_lyrics_song():
        try:
            song_id = lyrics_library.save(lyrics_title.text(), lyrics_editor.toPlainText())
            refresh_saved_lyrics(song_id)
            graphics_status.setText("Saved lyrics: " + lyrics_title.text().strip())
        except Exception as exc:
            QMessageBox.warning(window, "Lyrics not saved", str(exc))

    def load_lyrics_song():
        song_id = lyrics_saved_choice.currentData()
        if song_id is None:
            return
        song = lyrics_library.get(song_id)
        if song:
            lyrics_title.setText(song[0])
            lyrics_editor.setPlainText(song[1])

    def delete_lyrics_song():
        song_id = lyrics_saved_choice.currentData()
        if song_id is None:
            return
        if lyrics_library.delete(song_id):
            lyrics_title.clear()
            lyrics_editor.clear()
            refresh_saved_lyrics()
            graphics_status.setText("Saved lyrics deleted.")

    lyrics_save_button.clicked.connect(save_lyrics_song)
    lyrics_load_button.clicked.connect(load_lyrics_song)
    lyrics_delete_button.clicked.connect(delete_lyrics_song)
    refresh_saved_lyrics()
    lyrics_row = QHBoxLayout()
    lyrics_preview_button = QPushButton("SHOW LYRICS IN PREVIEW")
    lyrics_program_button = QPushButton("TAKE LYRICS TO PROGRAM")
    lyrics_row.addWidget(lyrics_preview_button)
    lyrics_row.addWidget(lyrics_program_button)
    lyrics_layout.addLayout(lyrics_row)
    graphics_layout.addWidget(lyrics_box)

    def apply_lyrics(canvas, take_program=False):
        lines = [line.strip() for line in lyrics_editor.toPlainText().splitlines() if line.strip()]
        if not lines:
            QMessageBox.information(window, "Lyrics", "Enter lyrics first.")
            return
        settings = current_graphics_settings()
        settings.title = "   ".join(lines[:4])
        settings.subtitle = ""
        settings.show_lower_third = False
        canvas.set_settings(settings)
        if take_program:
            output.transition()
            if not output.isVisible():
                output.show()

    lyrics_preview_button.clicked.connect(lambda: apply_lyrics(graphics_preview))
    lyrics_program_button.clicked.connect(lambda: apply_lyrics(output.canvas, True))

    stream_box = QGroupBox("Stream Output — FFmpeg / RTMP")
    stream_form = QFormLayout(stream_box)
    stream_url = QLineEdit()
    stream_url.setPlaceholderText("rtmp:// or rtmps:// stream URL and key")
    stream_status = QLabel("Stopped. K2VORA will use its packaged FFmpeg encoder when the stream starts.")
    stream_start = QPushButton("START STREAM")
    stream_stop = QPushButton("STOP STREAM")
    stream_row = QHBoxLayout()
    stream_row.addWidget(stream_start)
    stream_row.addWidget(stream_stop)
    stream_form.addRow("Destination", stream_url)
    stream_form.addRow(stream_row)
    stream_form.addRow(stream_status)
    graphics_layout.addWidget(stream_box)
    stream_output = FFmpegStreamOutput()
    stream_timer = QTimer(window)
    stream_timer.setInterval(33)
    audio_stream_clock = None
    video_stream_clock = None

    def push_stream_frame():
        if audio_stream_clock is not None and audio_stream_clock.last_error is not None:
            error = audio_stream_clock.last_error
            stream_timer.stop()
            audio_stream_clock.stop()
            if video_stream_clock is not None:
                video_stream_clock.stop()
            stream_output.stop()
            stream_status.setText("Audio stream clock failed: " + str(error))
            return
        if video_stream_clock is not None and video_stream_clock.last_error is not None:
            error = video_stream_clock.last_error
            stream_timer.stop()
            video_stream_clock.stop()
            if audio_stream_clock is not None:
                audio_stream_clock.stop()
            stream_output.stop()
            stream_status.setText("Video stream clock failed: " + str(error))
            return
        if not stream_output.running:
            stream_timer.stop()
            stream_status.setText("FFmpeg stream stopped.")
            return
        frame = output.canvas.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
        try:
            video_stream_clock.submit(frame.bits().tobytes())
        except Exception as exc:
            stream_timer.stop()
            if video_stream_clock is not None:
                video_stream_clock.stop()
            stream_output.stop()
            stream_status.setText("Stream error: " + str(exc))

    def start_stream():
        nonlocal audio_stream_clock, video_stream_clock
        try:
            output.show()
            frame = output.canvas.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
            first_frame = frame.bits().tobytes()
            audio_active = any(channel.stream is not None for channel in audio_mixer.inputs.values())
            if audio_active:
                stream_output.start_av(stream_url.text().strip(), frame.width(), frame.height(),
                                       fps=25, samplerate=audio_mixer.samplerate,
                                       audio_channels=audio_mixer.channels)
                audio_stream_clock = AudioStreamClock(
                    audio_mixer,
                    lambda mixed: stream_output.write_audio(mixed.astype("float32", copy=False).tobytes()),
                    interval=0.02,
                )
                audio_stream_clock.start()
                stream_status.setText("Streaming program video and mixed microphone audio to RTMP.")
            else:
                stream_output.start(stream_url.text().strip(), frame.width(), frame.height(), fps=25)
                stream_status.setText("Streaming program video only. Start audio inputs before streaming to include audio.")
            video_stream_clock = VideoStreamClock(
                stream_output.write_frame, fps=25, initial_frame=first_frame, queue_size=4
            )
            video_stream_clock.start()
            stream_timer.start()
        except Exception as exc:
            if video_stream_clock is not None:
                video_stream_clock.stop()
                video_stream_clock = None
            if audio_stream_clock is not None:
                audio_stream_clock.stop()
                audio_stream_clock = None
            stream_output.stop()
            QMessageBox.warning(window, "Stream could not start", str(exc))
            stream_status.setText("Not streaming: " + str(exc))

    def stop_stream():
        nonlocal audio_stream_clock, video_stream_clock
        stream_timer.stop()
        video_written = video_repeated = video_dropped = 0
        if video_stream_clock is not None:
            video_stream_clock.stop()
            video_written = video_stream_clock.frames_written
            video_repeated = video_stream_clock.frames_repeated
            video_dropped = video_stream_clock.frames_dropped
            video_stream_clock = None
        if audio_stream_clock is not None:
            audio_stream_clock.stop()
            audio_stream_clock = None
        sent = stream_output.audio_chunks_sent
        dropped = stream_output.audio_chunks_dropped
        high_water = stream_output.audio_queue_high_water
        stream_output.stop()
        stream_status.setText(
            f"Stream stopped · video frames: {video_written} · repeated: {video_repeated} · video dropped: {video_dropped} · audio sent: {sent} · audio dropped: {dropped} · audio queue peak: {high_water}"
        )

    stream_start.clicked.connect(start_stream)
    stream_stop.clicked.connect(stop_stream)
    window.destroyed.connect(lambda: (media_timer.stop(), camera_input.close(), camera_switcher.close(), camera_transition_timer.stop(), stream_timer.stop(), (video_stream_clock.stop() if video_stream_clock is not None else None), (audio_stream_clock.stop() if audio_stream_clock is not None else None), stream_output.stop(), audio_meter_timer.stop(), audio_mixer.stop_all(), audio_mixer.stop_monitor()))

    # Direct Bible-library connection: select a licensed local edition and send a verse.
    bible_box=QGroupBox("Bible Library → Live Broadcast")
    bible_form=QFormLayout(bible_box)
    bible_edition=QComboBox()
    bible_book=QComboBox()
    bible_chapter=QComboBox()
    bible_verse=QComboBox()
    for edition in library.editions():
        bible_edition.addItem(edition[1],edition[0])
    bible_form.addRow("Bible edition",bible_edition)
    bible_form.addRow("Book",bible_book)
    bible_form.addRow("Chapter",bible_chapter)
    bible_form.addRow("Verse",bible_verse)
    bible_send=QPushButton("SEND SELECTED VERSE TO LIVE OUTPUT")
    bible_form.addRow(bible_send)

    def refresh_bible_books(*_args):
        bible_book.clear()
        edition_id=bible_edition.currentData()
        if edition_id is not None:
            bible_book.addItems(library.books(edition_id))
        refresh_bible_chapters()

    def refresh_bible_chapters(*_args):
        bible_chapter.clear()
        edition_id=bible_edition.currentData()
        book_name=bible_book.currentText()
        if edition_id is not None and book_name:
            for chapter_no in library.chapters(edition_id,book_name):
                bible_chapter.addItem(str(chapter_no),chapter_no)
        refresh_bible_verses()

    def refresh_bible_verses(*_args):
        bible_verse.clear()
        edition_id=bible_edition.currentData()
        book_name=bible_book.currentText()
        chapter_no=bible_chapter.currentData()
        if edition_id is not None and book_name and chapter_no is not None:
            for verse_no,_verse_text in library.get_passage(edition_id,book_name,chapter_no):
                bible_verse.addItem(str(verse_no),verse_no)

    def send_bible_verse():
        edition_id=bible_edition.currentData()
        book_name=bible_book.currentText()
        chapter_no=bible_chapter.currentData()
        verse_no=bible_verse.currentData()
        if edition_id is None or not book_name or chapter_no is None or verse_no is None:
            QMessageBox.information(window,"Bible Library","Import or select a Bible edition and choose a verse first.")
            return
        rows=library.get_passage(edition_id,book_name,chapter_no,verse_no,verse_no)
        if not rows:
            return
        verse_text=rows[0][1]
        settings=current_graphics_settings()
        settings.title=verse_text
        settings.subtitle=f"{book_name} {chapter_no}:{verse_no} · {bible_edition.currentText()}"
        settings.show_lower_third=True
        settings.lower_third_label="SCRIPTURE"
        output.set_settings(settings)
        output.transition()
        if not output.isVisible():
            output.show()
        graphics_status.setText(f"Sent {book_name} {chapter_no}:{verse_no} to live program output.")

    bible_edition.currentIndexChanged.connect(refresh_bible_books)
    bible_book.currentIndexChanged.connect(refresh_bible_chapters)
    bible_chapter.currentIndexChanged.connect(refresh_bible_verses)
    bible_send.clicked.connect(send_bible_verse)
    refresh_bible_books()
    graphics_layout.addWidget(bible_box)

    for control in (scene_choice,layout_choice,font_choice,transition_choice):
        control.currentIndexChanged.connect(refresh_graphics_preview)
    for control in (title_text,subtitle_text,text_color,accent_color,outline_color,lower_label):
        control.textChanged.connect(refresh_graphics_preview)
    for control in (font_size,outline_width,animation_speed):
        control.valueChanged.connect(refresh_graphics_preview)
    for control in (bold_text,shadow_text,show_lower):
        control.toggled.connect(refresh_graphics_preview)
    refresh_graphics_preview()
    tabs.addTab(graphics_page, "Graphics & Backgrounds")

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

    sftp_box = QGroupBox("Publish portal and live viewer to your HTTPS host (SFTP)")
    sftp_form = QFormLayout(sftp_box)
    sftp_settings_path = root / "sftp-settings.json"
    try:
        sftp_saved = json.loads(sftp_settings_path.read_text(encoding="utf-8"))
    except Exception:
        sftp_saved = {}
    sftp_host = QLineEdit(str(sftp_saved.get("host", "")))
    sftp_host.setPlaceholderText("Hosting server hostname")
    sftp_port = QSpinBox()
    sftp_port.setRange(1, 65535)
    sftp_port.setValue(int(sftp_saved.get("port", 22)))
    sftp_username = QLineEdit(str(sftp_saved.get("username", "")))
    sftp_password = QLineEdit()
    sftp_password.setEchoMode(QLineEdit.EchoMode.Password)
    sftp_key = QLineEdit(str(sftp_saved.get("key_filename", "")))
    sftp_key_button = QPushButton("CHOOSE PRIVATE KEY…")
    sftp_key_row = QHBoxLayout()
    sftp_key_row.addWidget(sftp_key)
    sftp_key_row.addWidget(sftp_key_button)
    sftp_remote = QLineEdit()
    sftp_remote.setText(str(sftp_saved.get("remote_directory", "")))
    sftp_remote.setPlaceholderText("/home/account/public_html")
    sftp_form.addRow("SFTP host", sftp_host)
    sftp_form.addRow("Port", sftp_port)
    sftp_form.addRow("Username", sftp_username)
    sftp_form.addRow("Password (stored securely)", sftp_password)
    sftp_form.addRow("Private key (optional)", sftp_key_row)
    sftp_form.addRow("Remote website folder", sftp_remote)
    sftp_installer_file = QLineEdit()
    sftp_installer_file.setPlaceholderText("Choose the Windows K2VORA installer (.exe)")
    sftp_installer_button = QPushButton("CHOOSE INSTALLER…")
    sftp_installer_row = QHBoxLayout()
    sftp_installer_row.addWidget(sftp_installer_file)
    sftp_installer_row.addWidget(sftp_installer_button)
    sftp_download_remote = QLineEdit()
    sftp_download_remote.setText(str(sftp_saved.get("download_directory", "")))
    sftp_download_remote.setPlaceholderText("/home/account/public_html/downloads")
    sftp_form.addRow("Windows installer file", sftp_installer_row)
    sftp_form.addRow("Remote download folder", sftp_download_remote)
    sftp_upload_installer = QPushButton("UPLOAD WINDOWS INSTALLER")
    sftp_form.addRow(sftp_upload_installer)
    sftp_upload = QPushButton("UPLOAD PORTAL + LIVE VIEWER")
    sftp_auto_sync = QCheckBox("Automatically synchronize each new live transcript")
    sftp_auto_sync.setChecked(bool(sftp_saved.get("auto_sync", False)))
    sftp_status = QLabel("Add this server's SSH host key to your Windows .ssh/known_hosts file before connecting.")
    sftp_status.setWordWrap(True)
    sftp_form.addRow(sftp_upload)
    sftp_form.addRow(sftp_auto_sync)
    sftp_form.addRow(sftp_status)
    portal_layout.addWidget(sftp_box)
    def choose_sftp_installer():
        path, _ = QFileDialog.getOpenFileName(window, "Choose K2VORA Windows installer", "", "Windows installer (*.exe)")
        if path:
            sftp_installer_file.setText(path)
    def upload_installer_sftp():
        try:
            from .remote_publish import publish_file_sftp
            host = sftp_host.text().strip()
            username = sftp_username.text().strip()
            password = sftp_password.text()
            key_name = f"{host}:{sftp_port.value()}:{username}"
            if password:
                import keyring
                keyring.set_password("K2VORA-SFTP", key_name, password)
                sftp_password.clear()
            else:
                try:
                    import keyring
                    password = keyring.get_password("K2VORA-SFTP", key_name) or ""
                except Exception:
                    password = ""
            remote = publish_file_sftp(
                sftp_installer_file.text().strip(), host, username,
                sftp_download_remote.text().strip(), port=sftp_port.value(),
                password=password, key_filename=sftp_key.text().strip() or None
            )
            sftp_status.setText("Windows installer uploaded to " + remote)
            QMessageBox.information(window, "Installer uploaded", "The installer was uploaded. Set the public download URL to its HTTPS address.")
        except Exception as exc:
            sftp_status.setText("Installer upload failed: " + str(exc))
            QMessageBox.warning(window, "Installer upload failed", str(exc))
    def choose_sftp_key():
        path, _ = QFileDialog.getOpenFileName(window, "Choose SSH private key", str(Path.home() / ".ssh"))
        if path:
            sftp_key.setText(path)
    def upload_portal_sftp():
        try:
            from .remote_publish import publish_directory_sftp
            host = sftp_host.text().strip()
            username = sftp_username.text().strip()
            password = sftp_password.text()
            key_name = f"{host}:{sftp_port.value()}:{username}"
            if password:
                import keyring
                keyring.set_password("K2VORA-SFTP", key_name, password)
                sftp_password.clear()
            else:
                try:
                    import keyring
                    password = keyring.get_password("K2VORA-SFTP", key_name) or ""
                except Exception:
                    password = ""
            count = publish_directory_sftp(
                root / "public_portal", host, username, sftp_remote.text().strip(),
                port=sftp_port.value(), password=password,
                key_filename=sftp_key.text().strip() or None
            )
            sftp_status.setText(f"Uploaded {count} files. Check the configured HTTPS portal URL in a browser.")
            QMessageBox.information(window, "Portal uploaded", f"Uploaded {count} portal files to the SFTP server.")
        except Exception as exc:
            sftp_status.setText("Upload failed: " + str(exc))
            QMessageBox.warning(window, "SFTP upload failed", str(exc))
    def save_sftp_settings(*_args):
        try:
            sftp_settings_path.write_text(json.dumps({
                "host": sftp_host.text().strip(), "port": sftp_port.value(),
                "username": sftp_username.text().strip(),
                "remote_directory": sftp_remote.text().strip(),
                "download_directory": sftp_download_remote.text().strip(),
                "key_filename": sftp_key.text().strip(),
                "auto_sync": sftp_auto_sync.isChecked(),
            }, indent=2), encoding="utf-8")
        except Exception as exc:
            sftp_status.setText("Could not save SFTP settings: " + str(exc))
    for control in (sftp_host, sftp_username, sftp_remote, sftp_download_remote, sftp_key):
        control.textChanged.connect(save_sftp_settings)
    sftp_port.valueChanged.connect(save_sftp_settings)
    sftp_auto_sync.toggled.connect(save_sftp_settings)
    sftp_key_button.clicked.connect(choose_sftp_key)
    sftp_installer_button.clicked.connect(choose_sftp_installer)
    sftp_upload_installer.clicked.connect(upload_installer_sftp)
    sftp_upload.clicked.connect(upload_portal_sftp)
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


    # Voice Recognition & Live Captions — real microphone capture with provider adapters.
    from .voice import (MicrophoneCapture, OpenAIWhisperTranscriber, VoskTranscriber,
                        FasterWhisperTranscriber, OpenAITextTranslator, detect_bible_reference, get_openai_api_key)
    from .finance import MinistryDatabase

    voice_page = QWidget()
    voice_layout = QVBoxLayout(voice_page)
    voice_layout.addWidget(QLabel("<h2>Voice Recognition & Live Captions</h2>"))
    voice_layout.addWidget(QLabel(
        "Capture a live microphone, transcribe short speech segments, detect language where "
        "the selected provider supports it, and publish the original transcript to the audience viewer."
    ))
    voice_form = QFormLayout()
    voice_settings_path = root / "voice-settings.json"
    try:
        voice_saved = json.loads(voice_settings_path.read_text(encoding="utf-8"))
    except Exception:
        voice_saved = {}
    voice_provider = QComboBox()
    voice_provider.addItem("Online — OpenAI Whisper", "openai")
    voice_provider.addItem("Offline — Vosk model", "vosk")
    voice_provider.addItem("Offline — Whisper (faster-whisper)", "faster_whisper")
    voice_provider.setCurrentIndex(max(0, voice_provider.findData(voice_saved.get("provider", "openai"))))
    voice_form.addRow("Recognition provider", voice_provider)
    voice_device = QComboBox()
    voice_refresh_devices = QPushButton("REFRESH MICROPHONES")
    voice_device_row = QHBoxLayout()
    voice_device_row.addWidget(voice_device)
    voice_device_row.addWidget(voice_refresh_devices)
    voice_form.addRow("Microphone", voice_device_row)
    voice_language = QComboBox()
    for label, code in [
        ("Automatic detection", "auto"), ("English", "en"), ("Luganda", "lg"),
        ("Swahili", "sw"), ("Runyankole", "nyn"), ("Lusoga", "xog"),
        ("Acholi", "ach"), ("Ateso", "teo"), ("Tajik", "tg"),
        ("Arabic", "ar"), ("French", "fr"), ("Portuguese", "pt"),
        ("Spanish", "es"), ("Chinese", "zh"), ("Hindi", "hi")
    ]:
        voice_language.addItem(label, code)
    voice_language.addItem("Other / provider-defined", "other")
    voice_language.setCurrentIndex(max(0, voice_language.findData(audience_settings.source_language)))
    voice_form.addRow("Spoken language", voice_language)

    # Studio and live voice must share one source-language selection.
    def sync_voice_language_from_studio():
        index = voice_language.findData(source_language.currentData())
        if index >= 0 and voice_language.currentIndex() != index:
            voice_language.setCurrentIndex(index)

    def sync_studio_language_from_voice():
        index = source_language.findData(voice_language.currentData())
        if index >= 0 and source_language.currentIndex() != index:
            source_language.setCurrentIndex(index)

    source_language.currentIndexChanged.connect(sync_voice_language_from_studio)
    voice_language.currentIndexChanged.connect(sync_studio_language_from_voice)
    source_language.currentIndexChanged.connect(persist_language_settings)
    language_mode.currentIndexChanged.connect(persist_language_settings)

    saved_targets = voice_saved.get("target_languages", ["en", "lg", "sw"])
    if isinstance(saved_targets, str):
        saved_targets = [code.strip() for code in saved_targets.split(",") if code.strip()]
    saved_targets = {str(code).strip().lower() for code in saved_targets}
    voice_targets = QListWidget()
    voice_targets.setMaximumHeight(150)
    target_language_options = [
        ("English", "en"), ("Luganda", "lg"), ("Swahili", "sw"),
        ("Runyankole", "nyn"), ("Lusoga", "xog"), ("Acholi", "ach"),
        ("Ateso", "teo"), ("Tajik", "tg"), ("Arabic", "ar"),
        ("French", "fr"), ("Portuguese", "pt"), ("Spanish", "es"),
        ("Chinese", "zh"), ("Hindi", "hi")
    ]
    for language_label, language_code in target_language_options:
        item = QListWidgetItem(language_label)
        item.setData(Qt.ItemDataRole.UserRole, language_code)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked if language_code in saved_targets
                           else Qt.CheckState.Unchecked)
        voice_targets.addItem(item)
    voice_form.addRow("Select audience translation languages", voice_targets)

    def selected_target_languages():
        return [
            str(voice_targets.item(index).data(Qt.ItemDataRole.UserRole))
            for index in range(voice_targets.count())
            if voice_targets.item(index).checkState() == Qt.CheckState.Checked
        ]
    openai_key = QLineEdit()
    openai_key.setEchoMode(QLineEdit.EchoMode.Password)
    openai_key.setPlaceholderText("Paste OpenAI API key — stored in Windows Credential Manager")
    voice_form.addRow("OpenAI API key", openai_key)
    vosk_path = QLineEdit(str(voice_saved.get("vosk_model_path", root / "voice-models" / "vosk")))
    vosk_choose = QPushButton("CHOOSE VOSK MODEL FOLDER…")
    vosk_row = QHBoxLayout()
    vosk_row.addWidget(vosk_path)
    vosk_row.addWidget(vosk_choose)
    voice_form.addRow("Offline Vosk model", vosk_row)
    whisper_model = QComboBox()
    whisper_model.addItems(["tiny", "base", "small", "medium"])
    whisper_model.setCurrentText(str(voice_saved.get("whisper_model", "small")))
    voice_form.addRow("Offline Whisper model", whisper_model)
    tts_voice = QComboBox()
    tts_refresh = QPushButton("REFRESH SPEAKING VOICES")
    tts_rate = QSpinBox()
    tts_rate.setRange(90, 240)
    tts_rate.setValue(int(voice_saved.get("speech_rate", 165)))
    tts_row = QHBoxLayout()
    tts_row.addWidget(tts_voice, 1)
    tts_row.addWidget(tts_refresh)
    voice_form.addRow("Spoken output voice", tts_row)
    voice_form.addRow("Speech rate", tts_rate)
    voice_layout.addLayout(voice_form)
    voice_controls = QHBoxLayout()
    voice_start = QPushButton("START LIVE RECOGNITION")
    voice_stop = QPushButton("STOP RECOGNITION")
    voice_stop.setEnabled(False)
    voice_controls.addWidget(voice_start)
    voice_controls.addWidget(voice_stop)
    voice_layout.addLayout(voice_controls)
    voice_status = QLabel("Ready. Select a provider and microphone. Online mode requires an API key.")
    voice_status.setWordWrap(True)
    voice_layout.addWidget(voice_status)
    voice_transcript = QTextEdit()
    voice_transcript.setPlaceholderText("Live transcript will appear here…")
    voice_transcript.setMinimumHeight(150)
    voice_layout.addWidget(voice_transcript, 1)
    voice_actions = QHBoxLayout()
    voice_to_graphics = QPushButton("SEND TRANSCRIPT TO GRAPHICS / LYRICS")
    voice_publish = QPushButton("PUBLISH TO AUDIENCE VIEWER")
    voice_speak = QPushButton("READ TRANSCRIPT ALOUD")
    voice_actions.addWidget(voice_to_graphics)
    voice_actions.addWidget(voice_publish)
    voice_actions.addWidget(voice_speak)
    voice_layout.addLayout(voice_actions)
    voice_layout.addWidget(QLabel(
        "Recognition runs in short audio windows on a background worker. First use of an offline "
        "Whisper model may download model files; Vosk needs a separately installed language model. "
        "Single-language mode never calls a translation provider."
    ))
    tabs.addTab(voice_page, "Voice Recognition")

    voice_capture = None
    voice_timer = QTimer(window)
    voice_timer.setInterval(100)
    voice_chunks = []
    voice_busy = [False]
    voice_results = queue.Queue()
    sftp_sync_results = queue.Queue()
    voice_transcriber = [None]
    voice_temp_files = []
    voice_last_language = [str(voice_language.currentData() or "auto")]
    voice_translations = [{}]
    voice_reference_pending = [None]
    session_api_key = [get_openai_api_key()]
    voice_reference_label = QLabel("Bible reference detection: waiting for speech")
    voice_reference_load = QPushButton("LOAD DETECTED VERSE INTO BIBLE CONTROLS")
    voice_reference_load.setEnabled(False)
    voice_layout.addWidget(voice_reference_label)
    voice_layout.addWidget(voice_reference_load)

    def refresh_voice_devices():
        voice_device.clear()
        try:
            import sounddevice as sd
            for index, device in enumerate(sd.query_devices()):
                if int(device.get("max_input_channels", 0)) > 0:
                    voice_device.addItem(f"{index}: {device['name']}", index)
            voice_status.setText(f"Microphones available: {voice_device.count()}")
        except Exception as exc:
            voice_status.setText("Microphone scan failed: " + str(exc))

    def choose_vosk_model():
        folder = QFileDialog.getExistingDirectory(window, "Choose unpacked Vosk model folder", vosk_path.text())
        if folder:
            vosk_path.setText(folder)

    def save_voice_api_key():
        key = openai_key.text().strip()
        if not key:
            QMessageBox.information(window, "OpenAI key", "Enter a key first.")
            return
        try:
            import keyring
            keyring.set_password("K2VORA", "openai", key)
            session_api_key[0] = key
            openai_key.clear()
            voice_status.setText("OpenAI key saved in Windows Credential Manager and connected to Voice Recognition and K2VORA AI.")
        except Exception as exc:
            QMessageBox.warning(window, "Secure storage unavailable",
                                "Could not save the key securely. Set K2VORA_OPENAI_API_KEY in the environment instead. " + str(exc))

    def make_voice_transcriber():
        provider = voice_provider.currentData()
        if provider == "openai":
            entered_key = openai_key.text().strip()
            if entered_key:
                session_api_key[0] = entered_key
                try:
                    import keyring
                    keyring.set_password("K2VORA", "openai", entered_key)
                    openai_key.clear()
                    voice_status.setText("OpenAI key saved securely in Windows Credential Manager.")
                except Exception:
                    voice_status.setText("Secure key storage unavailable; using the entered key for this session only.")
                return OpenAIWhisperTranscriber(api_key=entered_key, model="whisper-1")
            session_api_key[0] = get_openai_api_key()
            transcriber = OpenAIWhisperTranscriber(model="whisper-1")
            if not transcriber.api_key:
                raise RuntimeError("Save an OpenAI API key in the box above before starting online recognition.")
            return transcriber
        if provider == "vosk":
            model_dir = Path(vosk_path.text().strip())
            if not model_dir.is_dir():
                raise RuntimeError("Choose an unpacked Vosk language model folder first.")
            if str(voice_language.currentData()) == "auto":
                raise RuntimeError("Vosk models recognize one installed language. Select the language that matches this Vosk model; use Whisper for automatic language detection.")
            return VoskTranscriber(model_dir)
        if provider == "faster_whisper":
            try:
                import faster_whisper
            except ImportError as exc:
                raise RuntimeError("Offline Whisper is not installed. Install K2VORA with its full requirements first.") from exc
            return FasterWhisperTranscriber(model_size=whisper_model.currentText())
        raise ValueError("Select OpenAI, Vosk or offline Whisper as the recognition provider.")

    def finish_voice_segment(audio_bytes):
        if voice_busy[0]:
            voice_status.setText("Recognition is catching up; one audio window was skipped to keep latency bounded.")
            return
        try:
            import numpy as np
            samples = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
            rms_level = float(np.sqrt(np.mean(samples * samples))) if samples.size else 0.0
        except Exception:
            rms_level = 0.0
        if rms_level < 65.0:
            voice_status.setText("Microphone active · waiting for audible speech (silence filtered).")
            return
        voice_busy[0] = True
        handle = tempfile.NamedTemporaryFile(prefix="k2vora-voice-", suffix=".wav", delete=False)
        path = handle.name
        handle.close()
        voice_temp_files.append(path)
        with wave.open(path, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(16000)
            wav.writeframes(audio_bytes)
        transcriber = voice_transcriber[0]
        lang = str(voice_language.currentData() or "auto")
        selected_mode = str(language_mode.currentData())
        targets = selected_target_languages()
        def run_transcription():
            try:
                result = transcriber.transcribe(path, lang)
                translations = {}
                if selected_mode == AudienceLanguageMode.MULTILINGUAL.value:
                    translator = OpenAITextTranslator(api_key=session_api_key[0] or getattr(transcriber, "api_key", None))
                    translations = translator.translate(result.text, result.language, targets)
                voice_results.put(("ok", (result, translations), path))
            except Exception as exc:
                voice_results.put(("error", str(exc), path))
        threading.Thread(target=run_transcription, daemon=True, name="K2VORA-VoiceWorker").start()
        voice_status.setText("Transcribing captured speech…")

    def poll_voice():
        nonlocal voice_capture
        if voice_capture is not None:
            if voice_capture.last_error:
                voice_status.setText("Microphone warning: " + str(voice_capture.last_error))
            try:
                while len(voice_chunks) < 50:
                    voice_chunks.append(voice_capture.read_chunk(timeout=0.001))
            except queue.Empty:
                pass
            if len(voice_chunks) >= 50:
                segment = b"".join(voice_chunks[:50])
                del voice_chunks[:45]  # retain 0.5 seconds of overlap so words are not cut at segment edges
                finish_voice_segment(segment)
        try:
            while True:
                kind, payload, path = voice_results.get_nowait()
                voice_busy[0] = False
                try:
                    Path(path).unlink(missing_ok=True)
                except Exception:
                    pass
                if kind == "ok":
                    transcript, translations = payload
                    existing = voice_transcript.toPlainText().strip()
                    voice_transcript.setPlainText((existing + "\n" if existing else "") + transcript.text)
                    voice_last_language[0] = (transcript.language if transcript.language not in ("", "und")
                                              else str(voice_language.currentData() or "und"))
                    voice_translations[0] = translations
                    reference = detect_bible_reference(transcript.text)
                    if reference:
                        book, chapter, verse = reference
                        voice_reference_pending[0] = reference
                        voice_reference_load.setEnabled(True)
                        voice_reference_label.setText(f"Bible reference detected: {book} {chapter}:{verse} · load it, review the verse, then send it to program.")
                    else:
                        voice_reference_pending[0] = None
                        voice_reference_load.setEnabled(False)
                        voice_reference_label.setText("Bible reference detection: no numeric reference in this segment")
                    voice_status.setText(
                        f"Recognized · language: {voice_last_language[0]} · provider: {transcript.provider} · "
                        f"translations: {len(translations)} · microphone dropped chunks: {voice_capture.dropped_chunks if voice_capture else 0}"
                    )
                    try:
                        mode = str(language_mode.currentData())
                        publish_audience_update(root / "public_portal", transcript.text,
                                                 voice_last_language[0], mode, translations)
                    except Exception as exc:
                        voice_status.setText("Transcript recognized; audience publish failed: " + str(exc))
                    if sftp_auto_sync.isChecked():
                        host = sftp_host.text().strip()
                        username = sftp_username.text().strip()
                        password = sftp_password.text()
                        key_name = f"{host}:{sftp_port.value()}:{username}"
                        if password:
                            try:
                                import keyring
                                keyring.set_password("K2VORA-SFTP", key_name, password)
                                sftp_password.clear()
                            except Exception:
                                pass
                        if not password:
                            try:
                                import keyring
                                password = keyring.get_password("K2VORA-SFTP", key_name) or ""
                            except Exception:
                                password = ""
                        key_file = sftp_key.text().strip() or None
                        remote_folder = sftp_remote.text().strip()
                        remote_port = sftp_port.value()
                        def sync_live_file():
                            try:
                                from .remote_publish import publish_file_sftp
                                destination = publish_file_sftp(
                                    root / "public_portal" / "audience-live.json", host, username,
                                    remote_folder, port=remote_port, password=password,
                                    key_filename=key_file
                                )
                                sftp_sync_results.put(("ok", destination))
                            except Exception as sync_error:
                                sftp_sync_results.put(("error", str(sync_error)))
                        threading.Thread(target=sync_live_file, daemon=True, name="K2VORA-LiveSFTPSync").start()
                else:
                    voice_status.setText("Recognition error: " + str(payload))
        except queue.Empty:
            pass
        try:
            sync_kind, sync_message = sftp_sync_results.get_nowait()
            if sync_kind == "ok":
                voice_status.setText("Live audience file synchronized to " + sync_message)
            else:
                voice_status.setText("Live SFTP synchronization failed: " + sync_message)
        except queue.Empty:
            pass

    def start_voice():
        nonlocal voice_capture
        try:
            voice_transcriber[0] = make_voice_transcriber()
            device = voice_device.currentData()
            voice_capture = MicrophoneCapture(sample_rate=16000, channels=1, max_chunks=120, device=device)
            voice_capture.start()
            voice_chunks.clear()
            voice_timer.start()
            voice_start.setEnabled(False)
            voice_stop.setEnabled(True)
            voice_status.setText("Microphone is live. Capturing speech in five-second windows…")
        except Exception as exc:
            voice_capture = None
            QMessageBox.warning(window, "Voice recognition could not start", str(exc))
            voice_status.setText("Not listening: " + str(exc))

    def stop_voice():
        nonlocal voice_capture
        voice_timer.stop()
        if voice_capture is not None:
            voice_capture.stop()
            voice_capture = None
        voice_chunks.clear()
        voice_start.setEnabled(True)
        voice_stop.setEnabled(False)
        voice_status.setText("Microphone stopped. Completed transcription jobs may still finish.")

    def load_detected_bible_reference():
        reference = voice_reference_pending[0]
        if not reference:
            return
        book, chapter, verse = reference
        for edition_index in range(bible_edition.count()):
            edition_id = bible_edition.itemData(edition_index)
            names = library.books(edition_id)
            matched = next((name for name in names if name.casefold() == book.casefold()), None)
            if not matched:
                continue
            bible_edition.setCurrentIndex(edition_index)
            bible_book.setCurrentText(matched)
            chapter_index = bible_chapter.findData(chapter)
            if chapter_index < 0:
                voice_reference_label.setText(f"{book} {chapter}:{verse} not found in this edition.")
                return
            bible_chapter.setCurrentIndex(chapter_index)
            verse_index = bible_verse.findData(verse)
            if verse_index < 0:
                voice_reference_label.setText(f"{book} {chapter}:{verse} is not present in this edition.")
                return
            bible_verse.setCurrentIndex(verse_index)
            voice_reference_label.setText(f"Loaded {book} {chapter}:{verse} from {bible_edition.currentText()}. Review it and use SEND SELECTED VERSE TO LIVE OUTPUT.")
            return
        voice_reference_label.setText(f"{book} was not found in the imported Bible editions.")

    voice_reference_load.clicked.connect(load_detected_bible_reference)

    def send_voice_to_graphics():
        text = voice_transcript.toPlainText().strip()
        if not text:
            QMessageBox.information(window, "Voice captions", "No transcript is available yet.")
            return
        title_text.setText(text[-500:])
        subtitle_text.setText("LIVE TRANSCRIPTION")
        settings = current_graphics_settings()
        settings.title = text[-500:]
        settings.subtitle = "LIVE TRANSCRIPTION"
        output.set_settings(settings)
        output.transition()
        if not output.isVisible():
            output.show()
        graphics_status.setText("Live voice transcript sent to program graphics.")

    def publish_voice_transcript():
        text = voice_transcript.toPlainText().strip()
        if not text:
            QMessageBox.information(window, "Audience viewer", "No transcript is available yet.")
            return
        try:
            publish_audience_update(root / "public_portal", text, voice_last_language[0],
                                    str(language_mode.currentData()), voice_translations[0])
            voice_status.setText("Transcript published to local audience-live.json. Upload/sync the portal folder to make it public.")
        except Exception as exc:
            QMessageBox.warning(window, "Audience publish failed", str(exc))

    def refresh_tts_voices():
        tts_voice.clear()
        try:
            import pyttsx3
            engine = pyttsx3.init()
            for voice in engine.getProperty("voices"):
                tts_voice.addItem(voice.name, voice.id)
            engine.stop()
            voice_status.setText(f"Available speaking voices: {tts_voice.count()}")
        except Exception as exc:
            voice_status.setText("Could not load system speaking voices: " + str(exc))

    def speak_voice_transcript():
        text = voice_transcript.toPlainText().strip()
        if not text:
            return
        selected_voice = tts_voice.currentData()
        selected_rate = tts_rate.value()
        def speak():
            try:
                import pyttsx3
                engine = pyttsx3.init()
                if selected_voice:
                    engine.setProperty("voice", selected_voice)
                engine.setProperty("rate", selected_rate)
                engine.say(text)
                engine.runAndWait()
            except Exception as exc:
                voice_results.put(("error", "Voice playback failed: " + str(exc), ""))
        threading.Thread(target=speak, daemon=True, name="K2VORA-VoicePlayback").start()

    voice_refresh_devices.clicked.connect(refresh_voice_devices)
    vosk_choose.clicked.connect(choose_vosk_model)
    voice_start.clicked.connect(start_voice)
    voice_stop.clicked.connect(stop_voice)
    voice_to_graphics.clicked.connect(send_voice_to_graphics)
    voice_publish.clicked.connect(publish_voice_transcript)
    voice_speak.clicked.connect(speak_voice_transcript)
    tts_refresh.clicked.connect(refresh_tts_voices)
    voice_timer.timeout.connect(poll_voice)
    def save_voice_settings(*_args):
        try:
            voice_settings_path.write_text(json.dumps({
                "provider": str(voice_provider.currentData() or "openai"),
                "target_languages": selected_target_languages(),
                "vosk_model_path": vosk_path.text().strip(),
                "whisper_model": whisper_model.currentText(),
                "speech_rate": tts_rate.value(),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            voice_status.setText("Could not save voice preferences: " + str(exc))
    voice_provider.currentIndexChanged.connect(save_voice_settings)
    voice_targets.itemChanged.connect(save_voice_settings)
    vosk_path.textChanged.connect(save_voice_settings)
    whisper_model.currentTextChanged.connect(save_voice_settings)
    tts_rate.valueChanged.connect(save_voice_settings)
    refresh_voice_devices()
    refresh_tts_voices()
    save_voice_settings()
    window.destroyed.connect(lambda: (voice_timer.stop(), voice_capture.stop() if voice_capture is not None else None))

    # Ministry administration and finance workspace, persisted in the local ministry database.
    admin_page = QWidget()
    admin_layout = QVBoxLayout(admin_page)
    admin_layout.addWidget(QLabel("<h2>Church Administration & Finance</h2>"))
    admin_layout.addWidget(QLabel("Manage members, departments, attendance, events, income and expenses. Transactions are locally recorded; this is not a bank or mobile-money payment gateway."))
    ministry_db = MinistryDatabase(root / "ministry.sqlite")
    admin_tabs = QTabWidget()
    member_page = QWidget()
    member_layout = QVBoxLayout(member_page)
    member_form = QFormLayout()
    member_name = QLineEdit()
    member_number = QLineEdit()
    member_phone = QLineEdit()
    member_email = QLineEdit()
    member_form.addRow("Full name", member_name)
    member_form.addRow("Member number", member_number)
    member_form.addRow("Phone", member_phone)
    member_form.addRow("Email", member_email)
    member_add = QPushButton("ADD MEMBER")
    member_form.addRow(member_add)
    member_layout.addLayout(member_form)
    member_table = QTableWidget(0, 5)
    member_table.setHorizontalHeaderLabels(["ID", "Member no.", "Name", "Phone", "Email"])
    member_table.horizontalHeader().setStretchLastSection(True)
    member_layout.addWidget(member_table)
    def refresh_members():
        with ministry_db.session() as db:
            rows = db.execute("SELECT id,member_no,full_name,phone,email FROM members ORDER BY full_name").fetchall()
        member_table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for col, value in enumerate(row):
                member_table.setItem(row_index, col, QTableWidgetItem(str(value or "")))
    def add_member_ui():
        try:
            ministry_db.add_member(member_name.text(), member_number.text(), member_phone.text(), member_email.text())
            member_name.clear(); member_number.clear(); member_phone.clear(); member_email.clear()
            refresh_members()
            refresh_attendance_members()
            refresh_assignments()
        except Exception as exc:
            QMessageBox.warning(window, "Member not saved", str(exc))
    member_add.clicked.connect(add_member_ui)
    admin_tabs.addTab(member_page, "Members")

    dept_page = QWidget()
    dept_layout = QVBoxLayout(dept_page)
    dept_form = QFormLayout()
    dept_name = QLineEdit()
    dept_description = QLineEdit()
    dept_form.addRow("Department name", dept_name)
    dept_form.addRow("Description", dept_description)
    dept_add = QPushButton("ADD DEPARTMENT")
    dept_form.addRow(dept_add)
    dept_layout.addLayout(dept_form)
    dept_table = QTableWidget(0, 3)
    dept_table.setHorizontalHeaderLabels(["ID", "Department", "Description"])
    dept_layout.addWidget(dept_table)
    def refresh_departments():
        with ministry_db.session() as db:
            rows = db.execute("SELECT id,name,description FROM departments ORDER BY name").fetchall()
        dept_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                dept_table.setItem(i, j, QTableWidgetItem(str(value or "")))
    def add_department_ui():
        try:
            ministry_db.add_department(dept_name.text(), dept_description.text())
            dept_name.clear(); dept_description.clear(); refresh_departments()
            refresh_assignments()
        except Exception as exc:
            QMessageBox.warning(window, "Department not saved", str(exc))
    dept_add.clicked.connect(add_department_ui)
    admin_tabs.addTab(dept_page, "Departments")

    assignment_page = QWidget()
    assignment_layout = QVBoxLayout(assignment_page)
    assignment_form = QFormLayout()
    assignment_member = QComboBox()
    assignment_department = QComboBox()
    assignment_role = QLineEdit("member")
    assignment_form.addRow("Member", assignment_member)
    assignment_form.addRow("Department", assignment_department)
    assignment_form.addRow("Department role", assignment_role)
    assignment_add = QPushButton("ASSIGN MEMBER TO DEPARTMENT")
    assignment_form.addRow(assignment_add)
    assignment_layout.addLayout(assignment_form)
    assignment_table = QTableWidget(0, 4)
    assignment_table.setHorizontalHeaderLabels(["Member", "Department", "Role", "Member ID"])
    assignment_layout.addWidget(assignment_table)
    def refresh_assignments():
        with ministry_db.session() as db:
            members = db.execute("SELECT id,full_name FROM members ORDER BY full_name").fetchall()
            departments = db.execute("SELECT id,name FROM departments ORDER BY name").fetchall()
            rows = db.execute("""SELECT m.full_name,d.name,md.role,m.id
                FROM member_departments md JOIN members m ON m.id=md.member_id
                JOIN departments d ON d.id=md.department_id ORDER BY d.name,m.full_name""").fetchall()
        assignment_member.clear()
        for member in members:
            assignment_member.addItem(member["full_name"], member["id"])
        assignment_department.clear()
        for department in departments:
            assignment_department.addItem(department["name"], department["id"])
        assignment_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                assignment_table.setItem(i, j, QTableWidgetItem(str(value)))
    def assign_member_ui():
        try:
            member_id = assignment_member.currentData()
            department_id = assignment_department.currentData()
            if member_id is None or department_id is None:
                raise ValueError("Add at least one member and one department first.")
            ministry_db.assign_member(member_id, department_id, assignment_role.text())
            refresh_assignments()
        except Exception as exc:
            QMessageBox.warning(window, "Assignment not saved", str(exc))
    assignment_add.clicked.connect(assign_member_ui)
    admin_tabs.addTab(assignment_page, "Assignments")

    attendance_page = QWidget()
    attendance_layout = QVBoxLayout(attendance_page)
    attendance_form = QFormLayout()
    attendee_name = QLineEdit()
    attendance_member = QComboBox()
    attendance_member.addItem("Guest / not linked to a member", None)
    service_name = QLineEdit()
    attendance_form.addRow("Attendee name", attendee_name)
    attendance_form.addRow("Link to member (optional)", attendance_member)
    attendance_form.addRow("Service / meeting", service_name)
    attendance_add = QPushButton("RECORD ATTENDANCE")
    attendance_form.addRow(attendance_add)
    attendance_table = QTableWidget(0, 4)
    attendance_table.setHorizontalHeaderLabels(["ID", "Attendee", "Service", "Date/time"])
    attendance_layout.addLayout(attendance_form)
    attendance_layout.addWidget(attendance_table)
    def refresh_attendance_members():
        selected = attendance_member.currentData()
        attendance_member.clear()
        attendance_member.addItem("Guest / not linked to a member", None)
        with ministry_db.session() as db:
            members = db.execute("SELECT id,full_name FROM members ORDER BY full_name").fetchall()
        for member in members:
            attendance_member.addItem(member["full_name"], member["id"])
        if selected is not None:
            index = attendance_member.findData(selected)
            if index >= 0:
                attendance_member.setCurrentIndex(index)
    def refresh_attendance():
        with ministry_db.session() as db:
            rows = db.execute("SELECT id,attendee_name,service_name,attended_at FROM attendance ORDER BY id DESC LIMIT 500").fetchall()
        attendance_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                attendance_table.setItem(i, j, QTableWidgetItem(str(value or "")))
    def add_attendance_ui():
        try:
            selected_name = attendance_member.currentText() if attendance_member.currentData() is not None else ""
            name = attendee_name.text().strip() or selected_name
            ministry_db.record_attendance(name, service_name.text(), attendance_member.currentData())
            attendee_name.clear(); refresh_attendance()
        except Exception as exc:
            QMessageBox.warning(window, "Attendance not saved", str(exc))
    attendance_add.clicked.connect(add_attendance_ui)
    admin_tabs.addTab(attendance_page, "Attendance")

    events_page = QWidget()
    events_layout = QVBoxLayout(events_page)
    events_form = QFormLayout()
    event_title = QLineEdit()
    event_start = QLineEdit()
    event_start.setPlaceholderText("YYYY-MM-DD HH:MM")
    event_location = QLineEdit()
    events_form.addRow("Event title", event_title)
    events_form.addRow("Start date/time", event_start)
    events_form.addRow("Location", event_location)
    event_add = QPushButton("ADD EVENT")
    events_form.addRow(event_add)
    events_table = QTableWidget(0, 4)
    events_table.setHorizontalHeaderLabels(["ID", "Event", "Starts", "Location"])
    events_layout.addLayout(events_form)
    events_layout.addWidget(events_table)
    def refresh_events():
        with ministry_db.session() as db:
            rows = db.execute("SELECT id,title,starts_at,location FROM events ORDER BY starts_at").fetchall()
        events_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                events_table.setItem(i, j, QTableWidgetItem(str(value or "")))
    def add_event_ui():
        try:
            ministry_db.add_event(event_title.text(), event_start.text(), event_location.text())
            event_title.clear(); refresh_events()
        except Exception as exc:
            QMessageBox.warning(window, "Event not saved", str(exc))
    event_add.clicked.connect(add_event_ui)
    admin_tabs.addTab(events_page, "Events")

    finance_page = QWidget()
    finance_layout = QVBoxLayout(finance_page)
    finance_form = QFormLayout()
    finance_kind = QComboBox()
    finance_kind.addItem("Income / offering / donation", "income")
    finance_kind.addItem("Expense", "expense")
    finance_category = QLineEdit()
    finance_category.setPlaceholderText("Offering, tithe, donation, transport…")
    finance_amount = QLineEdit()
    finance_amount.setPlaceholderText("Amount e.g. 25000.00")
    finance_currency = QComboBox()
    finance_currency.addItems(["UGX", "USD", "KES", "TZS", "RWF", "EUR", "GBP"])
    finance_reference = QLineEdit()
    finance_actor = QLineEdit(auth_user["username"])
    finance_description = QLineEdit()
    finance_form.addRow("Transaction type", finance_kind)
    finance_form.addRow("Category", finance_category)
    finance_form.addRow("Amount", finance_amount)
    finance_form.addRow("Currency", finance_currency)
    finance_form.addRow("Receipt / reference", finance_reference)
    finance_form.addRow("Recorded by", finance_actor)
    finance_form.addRow("Description", finance_description)
    finance_add = QPushButton("RECORD TRANSACTION")
    finance_form.addRow(finance_add)
    finance_summary = QLabel("Income: — · Expenses: — · Balance: —")
    finance_layout.addLayout(finance_form)
    finance_layout.addWidget(finance_summary)
    finance_export = QPushButton("EXPORT TRANSACTIONS TO CSV")
    finance_receipt_button = QPushButton("SAVE LAST RECEIPT")
    finance_receipt_button.setEnabled(False)
    finance_actions = QHBoxLayout()
    finance_actions.addWidget(finance_export)
    finance_actions.addWidget(finance_receipt_button)
    finance_layout.addLayout(finance_actions)
    finance_last_receipt = [None]
    finance_table = QTableWidget(0, 7)
    finance_table.setHorizontalHeaderLabels(["ID", "Type", "Category", "Amount", "Currency", "Reference", "Date"])
    finance_table.horizontalHeader().setStretchLastSection(True)
    finance_layout.addWidget(finance_table)
    finance_layout.addWidget(QLabel("Transaction audit history"))
    finance_audit_table = QTableWidget(0, 5)
    finance_audit_table.setHorizontalHeaderLabels(["Audit ID", "Transaction ID", "Action", "Recorded by", "Timestamp"])
    finance_audit_table.horizontalHeader().setStretchLastSection(True)
    finance_layout.addWidget(finance_audit_table)
    def refresh_finance():
        currency = finance_currency.currentText()
        summary = ministry_db.financial_summary(currency)
        finance_summary.setText(
            f"{currency} · Income: {summary['income_minor']/100:,.2f} · "
            f"Expenses: {summary['expense_minor']/100:,.2f} · Balance: {summary['balance_minor']/100:,.2f}"
        )
        rows = ministry_db.list_transactions()
        finance_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            values = [row["id"], row["kind"], row["category"], f"{row['amount_minor']/100:,.2f}",
                      row["currency"], row["reference"], row["occurred_at"]]
            for j, value in enumerate(values):
                finance_table.setItem(i, j, QTableWidgetItem(str(value or "")))
        with ministry_db.session() as db:
            audit_rows = db.execute(
                "SELECT id,transaction_id,action,actor,created_at FROM finance_audit ORDER BY id DESC LIMIT 500"
            ).fetchall()
        finance_audit_table.setRowCount(len(audit_rows))
        for i, row in enumerate(audit_rows):
            for j, value in enumerate(row):
                finance_audit_table.setItem(i, j, QTableWidgetItem(str(value or "")))
    def save_finance_receipt():
        receipt = finance_last_receipt[0]
        if not receipt:
            return
        path, _ = QFileDialog.getSaveFileName(window, "Save transaction receipt", "K2VORA-receipt.txt", "Text files (*.txt)")
        if not path:
            return
        try:
            Path(path).write_text(receipt, encoding="utf-8")
            QMessageBox.information(window, "Receipt saved", path)
        except Exception as exc:
            QMessageBox.warning(window, "Receipt not saved", str(exc))
    def add_finance_ui():
        try:
            transaction_id = ministry_db.record_transaction(finance_kind.currentData(), finance_category.text(),
                finance_amount.text(), finance_currency.currentText(), finance_actor.text(),
                finance_reference.text(), finance_description.text())
            receipt = (
                "K2VORA MINISTRY TRANSACTION RECEIPT\n"
                f"Receipt number: K2V-{transaction_id:08d}\n"
                f"Type: {finance_kind.currentData()}\n"
                f"Category: {finance_category.text().strip()}\n"
                f"Amount: {finance_amount.text().strip()} {finance_currency.currentText()}\n"
                f"Reference: {finance_reference.text().strip()}\n"
                f"Recorded by: {finance_actor.text().strip()}\n"
                f"Description: {finance_description.text().strip()}\n"
            )
            finance_last_receipt[0] = receipt
            finance_receipt_button.setEnabled(True)
            finance_category.clear(); finance_amount.clear(); finance_reference.clear()
            refresh_finance()
            QMessageBox.information(window, "Transaction recorded", receipt)
        except Exception as exc:
            QMessageBox.warning(window, "Transaction not saved", str(exc))
    finance_add.clicked.connect(add_finance_ui)
    finance_receipt_button.clicked.connect(save_finance_receipt)
    finance_currency.currentIndexChanged.connect(refresh_finance)
    def export_finance_csv():
        path, _ = QFileDialog.getSaveFileName(window, "Export finance transactions", "k2vora-transactions.csv", "CSV files (*.csv)")
        if not path:
            return
        try:
            rows = ministry_db.list_transactions(1000)
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                fields = ["id", "kind", "category", "amount_minor", "currency", "reference",
                          "description", "occurred_at", "created_by", "created_at"]
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            QMessageBox.information(window, "Export complete", f"Exported {len(rows)} transactions to {path}")
        except Exception as exc:
            QMessageBox.warning(window, "Export failed", str(exc))
    finance_export.clicked.connect(export_finance_csv)
    admin_tabs.addTab(finance_page, "Finance")

    users_page = QWidget()
    users_layout = QVBoxLayout(users_page)
    users_form = QFormLayout()
    new_username = QLineEdit()
    new_password = QLineEdit()
    new_password.setEchoMode(QLineEdit.EchoMode.Password)
    new_role = QComboBox()
    new_role.addItems(list(ROLES))
    users_form.addRow("Username", new_username)
    users_form.addRow("Temporary password (12+ characters)", new_password)
    users_form.addRow("Role", new_role)
    create_user_button = QPushButton("CREATE USER")
    users_form.addRow(create_user_button)
    users_layout.addLayout(users_form)
    users_table = QTableWidget(0, 4)
    users_table.setHorizontalHeaderLabels(["ID", "Username", "Role", "Active"])
    users_layout.addWidget(users_table)
    def refresh_users():
        rows = auth_store.list_users()
        users_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate((row["id"], row["username"], row["role"], row["active"])):
                users_table.setItem(i, j, QTableWidgetItem(str(value)))
    def create_user_ui():
        try:
            auth_store.create_user(new_username.text(), new_password.text(), new_role.currentText())
            new_username.clear(); new_password.clear()
            refresh_users()
        except Exception as exc:
            QMessageBox.warning(window, "User not created", str(exc))
    create_user_button.clicked.connect(create_user_ui)
    admin_tabs.addTab(users_page, "Users & Roles")
    admin_tabs.setTabEnabled(admin_tabs.indexOf(users_page), auth_user["role"] == "admin")
    refresh_users()
    admin_layout.addWidget(admin_tabs, 1)
    backup_box = QHBoxLayout()
    backup_button = QPushButton("CREATE FULL K2VORA BACKUP")
    backup_status = QLabel("Backup includes ministry database, settings, imported Bible library and local portal files.")
    backup_box.addWidget(backup_button)
    backup_box.addWidget(backup_status, 1)
    admin_layout.addLayout(backup_box)
    def create_full_backup():
        from .backup import create_backup
        suggested = str(root / "K2VORA-backup.zip")
        path, _ = QFileDialog.getSaveFileName(window, "Create K2VORA backup", suggested, "ZIP archive (*.zip)")
        if not path:
            return
        try:
            create_backup(root, path)
            backup_status.setText("Backup created: " + path)
            QMessageBox.information(window, "Backup complete", "Your K2VORA data backup has been created.")
        except Exception as exc:
            QMessageBox.warning(window, "Backup failed", str(exc))
    backup_button.clicked.connect(create_full_backup)
    tabs.addTab(admin_page, "Administration & Finance")
    refresh_members()
    refresh_attendance_members()
    refresh_departments()
    refresh_assignments()
    refresh_attendance()
    refresh_events()
    refresh_finance()

    # Embedded online Bible reader. Copyrighted editions are displayed by their licensed publisher;
    # K2VORA does not download or bundle the publisher's text.
    online_bible_page = QWidget()
    online_bible_layout = QVBoxLayout(online_bible_page)
    online_bible_layout.addWidget(QLabel("<h2>Bible Gateway Reader</h2>"))
    online_bible_layout.addWidget(QLabel("Read online Bible editions inside K2VORA. Availability and access are controlled by the publisher."))
    online_bible_controls = QHBoxLayout()
    online_bible_query = QLineEdit("John 3:16")
    online_bible_query.setPlaceholderText("Passage or reference, e.g. John 3:16")
    online_bible_version = QComboBox()
    online_bible_version.addItems(["NIV", "ESV", "KJV", "NKJV", "NLT", "NASB", "CSB", "AMP", "MSG", "NRSVUE"])
    online_bible_open = QPushButton("OPEN PASSAGE")
    online_bible_controls.addWidget(online_bible_query, 1)
    online_bible_controls.addWidget(online_bible_version)
    online_bible_controls.addWidget(online_bible_open)
    online_bible_layout.addLayout(online_bible_controls)
    try:
        if smoke_test:
            raise ImportError("WebEngine disabled during desktop smoke test")
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtCore import QUrl
        online_bible_view = QWebEngineView()
        online_bible_layout.addWidget(online_bible_view, 1)
        def open_online_bible():
            passage = quote(online_bible_query.text().strip())
            version = quote(online_bible_version.currentText())
            if not passage:
                return
            online_bible_view.setUrl(QUrl(
                f"https://www.biblegateway.com/passage/?search={passage}&version={version}"
            ))
        online_bible_open.clicked.connect(open_online_bible)
        online_bible_query.returnPressed.connect(open_online_bible)
    except ImportError:
        fallback = QLabel("The embedded web reader is unavailable in this installation. Install the PySide6 WebEngine component to enable it.")
        fallback.setWordWrap(True)
        online_bible_layout.addWidget(fallback)
    tabs.addTab(online_bible_page, "Bible Gateway Reader")

    # Built-in AI assistant uses the same securely stored API credential and desktop session.
    from .ai_assistant import K2VORAAssistant
    assistant_page = QWidget()
    assistant_layout = QVBoxLayout(assistant_page)
    assistant_layout.addWidget(QLabel("<h2>K2VORA AI Assistant</h2>"))
    assistant_layout.addWidget(QLabel(
        "Ask for sermon outlines, service plans, Bible-study help, announcements, production guidance "
        "or administration assistance. Requests are sent to OpenAI; do not include sensitive member or financial details."
    ))
    assistant_context = (
        f"Ministry name: {profile.church_name}. Leader: {profile.leader_name}. "
        f"Location: {profile.city}, {profile.country}. Service times: {profile.service_times}."
    )
    assistant_client = K2VORAAssistant()
    assistant_prompt = QTextEdit()
    assistant_prompt.setPlaceholderText("Ask K2VORA AI to help with your ministry or live production…")
    assistant_prompt.setMaximumHeight(100)
    assistant_layout.addWidget(assistant_prompt)
    assistant_ask = QPushButton("ASK K2VORA AI")
    assistant_layout.addWidget(assistant_ask)
    assistant_status = QLabel("Ready. Save your OpenAI key in Voice Recognition settings to enable AI.")
    assistant_layout.addWidget(assistant_status)
    assistant_answer = QTextEdit()
    assistant_answer.setReadOnly(True)
    assistant_answer.setPlaceholderText("AI responses will appear here…")
    assistant_layout.addWidget(assistant_answer, 1)
    assistant_to_graphics = QPushButton("SEND AI RESPONSE TO GRAPHICS")
    assistant_layout.addWidget(assistant_to_graphics)
    assistant_results = queue.Queue()
    assistant_timer = QTimer(window)
    assistant_timer.setInterval(150)
    def ask_assistant():
        prompt = assistant_prompt.toPlainText().strip()
        if not prompt:
            return
        assistant_ask.setEnabled(False)
        assistant_status.setText("K2VORA AI is preparing a response…")
        def worker():
            try:
                result = K2VORAAssistant(api_key=session_api_key[0]).ask(prompt, assistant_context)
                assistant_results.put(("ok", result))
            except Exception as exc:
                assistant_results.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True, name="K2VORA-AIAssistant").start()
        assistant_timer.start()
    def poll_assistant():
        try:
            kind, value = assistant_results.get_nowait()
            assistant_timer.stop()
            assistant_ask.setEnabled(True)
            if kind == "ok":
                assistant_answer.setPlainText(value)
                assistant_status.setText("Response ready.")
            else:
                assistant_status.setText(value)
        except queue.Empty:
            pass
    def assistant_to_program():
        answer = assistant_answer.toPlainText().strip()
        if not answer:
            return
        title_text.setText(answer[:500])
        subtitle_text.setText("K2VORA AI")
        settings = current_graphics_settings()
        settings.title = answer[:500]
        settings.subtitle = "K2VORA AI"
        output.set_settings(settings)
        output.transition()
        if not output.isVisible():
            output.show()
    assistant_ask.clicked.connect(ask_assistant)
    assistant_timer.timeout.connect(poll_assistant)
    assistant_to_graphics.clicked.connect(assistant_to_program)
    tabs.addTab(assistant_page, "AI Assistant")
    window.destroyed.connect(assistant_timer.stop)

    allowed_tabs = {
        "admin": None,
        "operator": {"Church Setup", "Bible Library", "Bible Gateway Reader", "Studio", "Graphics & Backgrounds",
                     "Public Portal & QR", "Voice Recognition", "AI Assistant"},
        "finance": {"Church Setup", "Administration & Finance"},
        "viewer": {"Church Setup", "Bible Library", "Bible Gateway Reader", "Graphics & Backgrounds", "Public Portal & QR"},
    }
    allowed = allowed_tabs.get(auth_user["role"], set())
    for tab_index in range(tabs.count()):
        if allowed is not None:
            tabs.setTabEnabled(tab_index, tabs.tabText(tab_index) in allowed)
    window.setWindowTitle(f"K2VORA — {profile.church_name or 'Ministry Studio'} · {auth_user['username']}")
    window.setCentralWidget(tabs)
    if profile.church_name:
        window.setWindowTitle(f"K2VORA — {profile.church_name}")
    refresh()
    window.show()
    if smoke_test:
        QTimer.singleShot(1200, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
