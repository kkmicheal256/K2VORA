"""Built-in, editable broadcast graphics and animated scene engine.

All backgrounds are generated in code; no external image/GIF packs are required.
"""
from dataclasses import asdict, dataclass
import json
import math
import os
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QLinearGradient, QRadialGradient, QImage,
    QPainter, QPainterPath, QPen, QBrush
)
from PySide6.QtWidgets import QWidget

# Every scene is drawn procedurally by Qt. These are built-in styles, not files.
SCENES = {
    "Aurora": {"description": "Flowing northern-light ribbons", "colors": ("#06152d", "#123c55", "#27b7a5")},
    "Neon club": {"description": "Neon beams, glowing orbs and moving light", "colors": ("#09051c", "#6d18a8", "#00d9ff")},
    "Festival lasers": {"description": "Moving laser fans and stage beams", "colors": ("#080b20", "#241052", "#ff2d95")},
    "Electric spectrum": {"description": "Animated equalizer bars and spectrum glow", "colors": ("#070d20", "#123d70", "#00e5ff")},
    "Cosmic nebula": {"description": "Deep-space stars and moving nebula clouds", "colors": ("#09051e", "#42146e", "#e05aff")},
    "Golden celebration": {"description": "Warm gold light rays and drifting particles", "colors": ("#1b1005", "#71400c", "#ffd36b")},
    "Ocean waves": {"description": "Layered flowing blue wave motion", "colors": ("#041b2c", "#075b80", "#35d4df")},
    "Digital grid": {"description": "Perspective grid with animated light pulse", "colors": ("#050b17", "#112c4d", "#00b7ff")},
    "Royal purple": {"description": "Elegant purple light and soft particles", "colors": ("#140b2b", "#4b267e", "#c69aff")},
    "Midnight blue": {"description": "Calm blue gradient with subtle moving light", "colors": ("#071a35", "#164e83", "#72c9ff")},
    "Clean charcoal": {"description": "Minimal dark studio background", "colors": ("#15191f", "#303b4b", "#a9c3dc")},
    "Forest green": {"description": "Deep green atmosphere and soft moving lights", "colors": ("#092c27", "#17634f", "#7de0b4")},
}

TRANSITIONS = ("Fade", "Wipe left", "Wipe right", "Soft reveal", "Instant")
LAYOUTS = {
    "Worship welcome": "Centered welcome title with subtitle and lower third",
    "Sermon title": "Large sermon title with speaker or series line",
    "Scripture": "Scripture-focused layout with reference line",
    "Event stage": "Bold event headline with accent treatment",
    "Announcement": "Clear announcement title and supporting line",
    "Minimal": "Clean centred title with no lower-third emphasis",
}


def compose_camera_transition(old_image, new_image, mode="Fade", progress=1.0):
    """Compose two QImages for a live camera cut, dissolve, wipe or reveal."""
    if new_image is None or new_image.isNull():
        return old_image
    progress = max(0.0, min(1.0, float(progress)))
    size = new_image.size()
    canvas = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if old_image is None or old_image.isNull() or mode == "Instant" or progress >= 1.0:
        painter.drawImage(0, 0, new_image)
    else:
        old_scaled = old_image.scaled(size, Qt.AspectRatioMode.IgnoreAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation)
        new_scaled = new_image.scaled(size, Qt.AspectRatioMode.IgnoreAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation)
        painter.drawImage(0, 0, old_scaled)
        if mode == "Fade":
            painter.setOpacity(progress)
            painter.drawImage(0, 0, new_scaled)
        elif mode == "Wipe left":
            painter.setClipRect(0, 0, int(size.width()*progress), size.height())
            painter.drawImage(0, 0, new_scaled)
        elif mode == "Wipe right":
            width = int(size.width()*progress)
            painter.setClipRect(size.width()-width, 0, width, size.height())
            painter.drawImage(0, 0, new_scaled)
        elif mode == "Soft reveal":
            radius = max(size.width(), size.height()) * progress * 0.8
            painter.setClipPath(__import__("PySide6.QtGui", fromlist=["QPainterPath"]).QPainterPath())
            from PySide6.QtGui import QPainterPath
            path = QPainterPath()
            path.addEllipse(size.width()/2-radius, size.height()/2-radius, radius*2, radius*2)
            painter.setClipPath(path)
            painter.drawImage(0, 0, new_scaled)
        else:
            painter.drawImage(0, 0, new_scaled)
    painter.end()
    return canvas

@dataclass
class GraphicsSettings:
    scene: str = "Aurora"
    layout: str = "Worship welcome"
    title: str = "WELCOME"
    subtitle: str = "WE ARE GLAD YOU ARE HERE"
    font_family: str = "Arial"
    font_size: int = 46
    text_color: str = "#ffffff"
    accent_color: str = "#62e7ff"
    outline_color: str = "#07111f"
    outline_width: int = 2
    shadow: bool = True
    bold: bool = True
    show_lower_third: bool = True
    lower_third_label: str = "K2VORA LIVE"
    animation_speed: int = 5
    transition: str = "Fade"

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
    """Procedural animated canvas shared by preview and program output."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = GraphicsSettings()
        self.media_image = None
        self._tick = 0.0
        self._transition_progress = 1.0
        self._transition_from = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(33)
        self.setMinimumSize(640, 360)

    def set_settings(self, settings):
        self.settings = settings
        self.update()

    def set_media_image(self, image):
        """Set an optional imported graphic or live camera/video frame."""
        self.media_image = image
        self.update()

    def play_transition(self):
        self._transition_progress = 0.0
        self._transition_from = self.settings.transition
        self.update()

    def _animate(self):
        self._tick += 0.018 * max(1, min(10, self.settings.animation_speed))
        if self._transition_progress < 1.0:
            self._transition_progress = min(1.0, self._transition_progress + 0.035)
        self.update()

    def _background(self, p, w, h):
        scene = self.settings.scene if self.settings.scene in SCENES else "Aurora"
        c0, c1, accent = [QColor(x) for x in SCENES[scene]["colors"]]
        grad = QLinearGradient(0, 0, w, h)
        grad.setColorAt(0, c0)
        grad.setColorAt(1, c1)
        p.fillRect(QRectF(0, 0, w, h), grad)
        t = self._tick
        # A broad moving radial glow is the base layer for all scenes.
        glow = QRadialGradient(QPointF(w*(0.5+0.24*math.sin(t*.7)), h*(0.42+0.18*math.cos(t*.55))), max(w,h)*.72)
        glow.setColorAt(0, QColor(accent.red(), accent.green(), accent.blue(), 72))
        glow.setColorAt(1, QColor(accent.red(), accent.green(), accent.blue(), 0))
        p.fillRect(QRectF(0, 0, w, h), QBrush(glow))
        p.save()
        p.setClipRect(QRectF(0, 0, w, h))
        if scene in ("Aurora", "Ocean waves", "Royal purple", "Midnight blue", "Forest green"):
            self._waves(p, w, h, accent, t, scene == "Aurora")
        elif scene in ("Neon club", "Festival lasers"):
            self._lasers(p, w, h, accent, t, scene == "Festival lasers")
        elif scene == "Electric spectrum":
            self._equalizer(p, w, h, accent, t)
        elif scene == "Cosmic nebula":
            self._stars(p, w, h, accent, t)
        elif scene == "Golden celebration":
            self._gold(p, w, h, accent, t)
        elif scene == "Digital grid":
            self._grid(p, w, h, accent, t)
        else:
            self._particles(p, w, h, accent, t, 34)
        p.restore()

    def _waves(self, p, w, h, color, t, ribbons):
        for n in range(5 if ribbons else 3):
            path = QPainterPath()
            base = h*(.42+n*.105)
            path.moveTo(0, base)
            for x in range(0, w+16, 16):
                y = base + math.sin(x/w*math.tau*1.15+t+n*.8)*h*(.055+n*.008)
                y += math.sin(x/w*math.tau*2.1-t*.7+n)*h*.018
                path.lineTo(x, y)
            path.lineTo(w, h)
            path.lineTo(0, h)
            path.closeSubpath()
            col = QColor(color)
            col.setAlpha(24 + n*9)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawPath(path)
            if ribbons:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 75), 2))
                p.drawPath(path)

    def _lasers(self, p, w, h, color, t, fan):
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        cx, cy = w*.5, h*.42
        count = 16 if fan else 12
        for i in range(count):
            a = (i/(count-1)-.5)*1.9 + math.sin(t*.6)*.2
            end = QPointF(cx+math.sin(a)*w*.9, cy+math.cos(a)*h*.9)
            col = QColor(color if i%3 else "#ff3dbb")
            col.setAlpha(105)
            p.setPen(QPen(col, 2 if i%3 else 4))
            p.drawLine(QPointF(cx, cy), end)
        for i in range(7):
            x = (i*.19 + (t*.055)%1.0)*w
            y = h*(.18+.62*(.5+.5*math.sin(t+i*1.8)))
            radius = 10 + 13*(.5+.5*math.sin(t*1.7+i))
            glow = QRadialGradient(QPointF(x,y), radius*3)
            glow.setColorAt(0, QColor(color.red(),color.green(),color.blue(),190))
            glow.setColorAt(1, QColor(color.red(),color.green(),color.blue(),0))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(glow))
            p.drawEllipse(QPointF(x,y),radius*3,radius*3)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    def _equalizer(self, p, w, h, color, t):
        count = 64
        gap = max(2, w*.004)
        bw = (w-(count-1)*gap)/count
        for i in range(count):
            envelope = .12 + .72*(.5+.5*math.sin(i*.31+t*2.2))*abs(math.sin(i*.13-t*.8))
            bh = h*.65*envelope
            x = i*(bw+gap)
            grad = QLinearGradient(x,h-bh,x,h)
            grad.setColorAt(0,QColor("#f14dff"))
            grad.setColorAt(.55,color)
            grad.setColorAt(1,QColor("#176bff"))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(grad))
            p.drawRoundedRect(QRectF(x,h-bh,bw,bh),bw*.35,bw*.35)

    def _stars(self, p, w, h, color, t):
        for i in range(100):
            x = ((i*73.7 + math.sin(t*.18+i)*18) % w)
            y = ((i*41.3 + t*(8+i%5)) % h)
            r = 1 + (i%4)*.65
            alpha = int(80+100*(.5+.5*math.sin(t*1.4+i)))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color.red(),color.green(),color.blue(),alpha))
            p.drawEllipse(QPointF(x,y),r,r)
        for i in range(3):
            x = w*(.22+i*.29)+math.sin(t*.25+i)*w*.08
            y = h*(.28+i*.2)+math.cos(t*.2+i)*h*.08
            rg=QRadialGradient(QPointF(x,y),w*.22)
            rg.setColorAt(0,QColor(color.red(),color.green(),color.blue(),65))
            rg.setColorAt(1,QColor(color.red(),color.green(),color.blue(),0))
            p.fillRect(QRectF(0,0,w,h),QBrush(rg))

    def _gold(self, p, w, h, color, t):
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        for i in range(14):
            x=w*(i/13)
            a=math.sin(t*.3+i*.4)*.18
            path=QPainterPath(QPointF(w*.5,h*.08))
            path.lineTo(x+math.sin(a)*w*.2,h)
            path.lineTo(x+22+math.sin(a)*w*.2,h)
            path.closeSubpath()
            c=QColor(color); c.setAlpha(13+(i%4)*5)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawPath(path)
        self._particles(p,w,h,color,t,70)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    def _grid(self, p, w, h, color, t):
        horizon=h*.42
        p.setPen(QPen(QColor(color.red(),color.green(),color.blue(),95),1))
        for i in range(-14,15):
            x=w*.5+i*w*.075
            p.drawLine(QPointF(w*.5,horizon),QPointF(x,h))
        for j in range(1,18):
            progress=((j/18 + (t*.12)%1.0)%1.0)
            y=horizon+(h-horizon)*progress*progress
            p.drawLine(QPointF(0,y),QPointF(w,y))
        x=w*(.5+.38*math.sin(t*.7))
        p.setPen(QPen(QColor(color.red(),color.green(),color.blue(),170),3))
        p.drawLine(QPointF(x,horizon),QPointF(x,h))

    def _particles(self,p,w,h,color,t,count):
        for i in range(count):
            x=(i*97.31 + math.sin(t*.5+i*2.1)*32) % w
            y=(i*53.17 - t*(10+i%9)) % h
            r=1.5+(i%5)*1.1
            alpha=45+(i%5)*24
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color.red(),color.green(),color.blue(),alpha))
            p.drawEllipse(QPointF(x,y),r,r)

    def _text(self, p, text, y, size, color, align_center=True):
        if not text:
            return
        font=QFont(self.settings.font_family,size)
        font.setBold(self.settings.bold)
        p.setFont(font)
        metrics=QFontMetrics(font)
        max_width=int(self.width()*.88)
        words=text.split()
        lines=[]; line=""
        for word in words:
            candidate=(line+" "+word).strip()
            if line and metrics.horizontalAdvance(candidate)>max_width:
                lines.append(line); line=word
            else: line=candidate
        if line: lines.append(line)
        while lines and max(metrics.horizontalAdvance(s) for s in lines)>max_width and font.pointSize()>12:
            font.setPointSize(font.pointSize()-1); metrics=QFontMetrics(font)
        p.setFont(font)
        line_height=metrics.lineSpacing()
        start=y-(len(lines)-1)*line_height/2
        for line in lines:
            path=QPainterPath()
            bounds=metrics.boundingRect(line)
            x=(self.width()-metrics.horizontalAdvance(line))/2 if align_center else self.width()*.08
            baseline=start+metrics.ascent()
            path.addText(x,baseline,font,line)
            if self.settings.shadow:
                shadow=QPainterPath(path); shadow.translate(3,4)
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0,0,0,210)); p.drawPath(shadow)
            if self.settings.outline_width:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(self.settings.outline_color),self.settings.outline_width*2,
                              Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
                p.drawPath(path)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color)); p.drawPath(path)
            start+=line_height

    def paintEvent(self, event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height()
        self._background(p,w,h)
        if self.media_image is not None and not self.media_image.isNull():
            p.drawImage(QRectF(0, 0, w, h), self.media_image)
        # Soft dark text-safe centre strip; still lets animated background show through.
        veil=QLinearGradient(0,h*.25,0,h*.78)
        veil.setColorAt(0,QColor(0,0,0,0)); veil.setColorAt(.5,QColor(0,0,0,75)); veil.setColorAt(1,QColor(0,0,0,0))
        p.fillRect(QRectF(0,h*.2,w,h*.62),QBrush(veil))
        title_y = h*.42 if self.settings.layout in ("Sermon title", "Event stage") else h*.47
        subtitle_y = h*.61 if self.settings.layout != "Scripture" else h*.70
        self._text(p,self.settings.title,title_y,self.settings.font_size,self.settings.text_color)
        self._text(p,self.settings.subtitle,subtitle_y,max(15,int(self.settings.font_size*.42)),self.settings.accent_color)
        if self.settings.show_lower_third and self.settings.lower_third_label:
            band=QRectF(w*.045,h*.84,w*.48,h*.105)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(3,9,24,210)); p.drawRoundedRect(band,8,8)
            accent=QRectF(band.left(),band.top(),6,band.height())
            p.setBrush(QColor(self.settings.accent_color)); p.drawRoundedRect(accent,3,3)
            p.setFont(QFont(self.settings.font_family,max(12,int(h*.027)),QFont.Weight.Bold))
            p.setPen(QColor("#ffffff"))
            p.drawText(band.adjusted(22,0,-8,0),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,self.settings.lower_third_label)
        if self._transition_progress < 1.0 and self._transition_from != "Instant":
            progress=self._transition_progress
            p.setPen(Qt.PenStyle.NoPen)
            if self._transition_from == "Fade":
                p.setBrush(QColor(0,0,0,int(255*(1-progress))))
                p.drawRect(self.rect())
            elif self._transition_from in ("Wipe left","Wipe right"):
                width=int(w*(1-progress))
                x=0 if self._transition_from=="Wipe left" else w-width
                p.setBrush(QColor(0,0,0,220)); p.drawRect(QRectF(x,0,width,h))
            else:
                radius=max(w,h)*progress
                p.setBrush(QColor(0,0,0,180)); p.drawEllipse(QPointF(w/2,h/2),radius,radius)
        p.end()

class BroadcastOutput(QWidget):
    """Independent, full-screen-capable program output surface."""
    def __init__(self, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QVBoxLayout, QLabel
        self.setWindowTitle("K2VORA — Live Program Output")
        self.canvas=BroadcastCanvas(self)
        layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0)
        layout.addWidget(self.canvas)
        self.canvas.set_settings(GraphicsSettings())
        self._status=QLabel("K2VORA PROGRAM OUTPUT")
        self._status.setStyleSheet("color:#ffffff;background:#111827;padding:3px;")
        self._status.hide()
        self.canvas.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_settings(self, settings):
        self.canvas.set_settings(settings)

    def transition(self):
        self.canvas.play_transition()

    def show_program(self):
        self.show()
        self.showFullScreen()
