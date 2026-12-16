"""Broadcast graphics settings and a live PySide6 preview canvas."""
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QMovie, QFontMetrics
from PySide6.QtWidgets import QWidget

THEMES = {
    "Midnight blue": ("#071a35", "#164e83"),
    "Royal purple": ("#170d35", "#633b91"),
    "Warm sunrise": ("#351b2b", "#b85d36"),
    "Forest green": ("#092c27", "#26735a"),
    "Clean charcoal": ("#15191f", "#39424e"),
    "Animated blue": ("#06152b", "#1765a8"),
    "Animated purple": ("#1b1038", "#7947a8"),
}

@dataclass
class GraphicsSettings:
    theme: str = "Midnight blue"
    background_path: str = ""
    text: str = "Welcome to worship"
    font_family: str = "Arial"
    font_size: int = 42
    text_color: str = "#ffffff"
    outline_color: str = "#101820"
    outline_width: int = 3
    shadow: bool = True
    bold: bool = True

class GraphicsSettingsStore:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return GraphicsSettings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            allowed = GraphicsSettings.__dataclass_fields__
            return GraphicsSettings(**{k: v for k, v in data.items() if k in allowed})
        except (OSError, ValueError, TypeError):
            return GraphicsSettings()

    def save(self, settings):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
        os.replace(temp, self.path)

class BroadcastCanvas(QWidget):
    """Preview for still/GIF backgrounds with legible, outlined broadcast text."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = GraphicsSettings()
        self.setMinimumSize(640, 360)
        self._movie = None
        self._pixmap = QPixmap()
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(50)

    def _animate(self):
        if self.settings.theme.startswith("Animated") and self._movie is None:
            self._phase = (self._phase + 2) % 360
            self.update()

    def set_settings(self, settings):
        self.settings = settings
        self._movie = None
        self._pixmap = QPixmap()
        path = settings.background_path
        if path and Path(path).is_file():
            if Path(path).suffix.lower() == ".gif":
                movie = QMovie(path)
                if movie.isValid():
                    self._movie = movie
                    movie.frameChanged.connect(lambda _frame: self.update())
                    movie.start()
            else:
                self._pixmap = QPixmap(path)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#07111f"))
        if self._movie is not None:
            frame = self._movie.currentPixmap()
            if not frame.isNull():
                painter.drawPixmap(self.rect(), frame)
        elif not self._pixmap.isNull():
            scaled = self._pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                         Qt.TransformationMode.SmoothTransformation)
            x = (scaled.width() - self.width()) // 2
            y = (scaled.height() - self.height()) // 2
            painter.drawPixmap(0, 0, scaled, x, y, self.width(), self.height())
        else:
            colors = THEMES.get(self.settings.theme, THEMES["Midnight blue"])
            gradient = QLinearGradient(0, 0, self.width(), self.height())
            if self.settings.theme.startswith("Animated"):
                import math
                shift = (math.sin(self._phase * 0.0174533) + 1) / 2
                gradient.setColorAt(0, QColor(colors[0]).lighter(int(100 + shift * 30)))
                gradient.setColorAt(1, QColor(colors[1]).darker(int(100 + (1-shift) * 25)))
            else:
                gradient.setColorAt(0, QColor(colors[0]))
                gradient.setColorAt(1, QColor(colors[1]))
            painter.fillRect(self.rect(), gradient)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 45))
        if self.settings.text:
            font = QFont(self.settings.font_family, self.settings.font_size)
            font.setBold(self.settings.bold)
            metrics = QFontMetrics(font)
            words = self.settings.text.split()
            lines = []
            line = ""
            max_width = max(100, int(self.width() * 0.88))
            for word in words:
                candidate = (line + " " + word).strip()
                if line and metrics.horizontalAdvance(candidate) > max_width:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            if line:
                lines.append(line)
            # Automatically reduce font size if a single long word cannot fit.
            while lines and max(metrics.horizontalAdvance(item) for item in lines) > max_width and font.pointSize() > 12:
                font.setPointSize(font.pointSize() - 1)
                metrics = QFontMetrics(font)
            painter.setFont(font)
            line_height = metrics.lineSpacing()
            total_height = line_height * len(lines)
            baseline = (self.height() - total_height) / 2 + metrics.ascent()
            for item in lines:
                path = QPainterPath()
                path.addText(0, 0, font, item)
                bounds = path.boundingRect()
                x = (self.width() - bounds.width()) / 2 - bounds.left()
                positioned = QPainterPath(path)
                positioned.translate(x, baseline - bounds.top())
                if self.settings.shadow:
                    shadow = QPainterPath(positioned)
                    shadow.translate(3, 4)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor(0, 0, 0, 190))
                    painter.drawPath(shadow)
                if self.settings.outline_width > 0:
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.setPen(QPen(QColor(self.settings.outline_color),
                                        self.settings.outline_width * 2,
                                        Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                        Qt.PenJoinStyle.RoundJoin))
                    painter.drawPath(positioned)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(self.settings.text_color))
                painter.drawPath(positioned)
                baseline += line_height
        painter.end()
