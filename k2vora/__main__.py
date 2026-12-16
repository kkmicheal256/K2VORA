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
        from PySide6.QtGui import QColor, QImage
        from PySide6.QtCore import QTimer, Qt
        from PySide6.QtWidgets import (
            QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
            QLabel, QLineEdit, QPushButton, QFileDialog, QTableWidget,
            QTableWidgetItem, QMessageBox, QTabWidget, QFormLayout,
            QTextEdit, QComboBox, QGroupBox, QSpinBox, QCheckBox,
            QSlider, QProgressBar
        )
    except ImportError:
        print("K2VORA desktop requires PySide6. Install requirements.txt first.")
        return 2

    from .bible_library import BibleLibrary
    from .ministry import (ChurchProfile, ChurchProfileStore, AudienceLanguageMode,
                           AudienceSettings, AudienceSettingsStore)
    from .public_portal import (PortalSettings, PortalSettingsStore, generate_public_portal,\n                                publish_audience_update)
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
            else "Multilingual mode selected. Translation providers and live delivery are not yet connected."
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
        "Choose a language or leave automatic detection selected. Speech-recognition "
        "and translation providers are not connected yet; this selection is a production setting only."
    )
    detection_note.setWordWrap(True)
    studio_layout.addWidget(detection_note)
    source_language.currentIndexChanged.connect(
        lambda: detection_note.setText(
            "Automatic detection selected. A speech-recognition provider must be connected before "
            "K2VORA can identify spoken languages."
            if source_language.currentData() == "auto"
            else f"Preferred source language: {source_language.currentText()}. "
                 "A speech-recognition provider must be connected before live detection or transcription works."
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

    # Multi-input microphone mixer. Audio monitoring is separate from RTMP
    # until the synchronized audio/video encoder path is completed.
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
    lyrics_editor = QTextEdit()
    lyrics_editor.setPlaceholderText("Enter lyrics, announcements or speaker notes…")
    lyrics_editor.setMaximumHeight(100)
    lyrics_layout.addWidget(lyrics_editor)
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
    stream_status = QLabel("Stopped. Install FFmpeg and add it to PATH to enable streaming.")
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
