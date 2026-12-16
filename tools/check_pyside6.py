"""Headless Qt runtime check used by the Windows launcher."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
print("PySide6 Qt runtime: OK")
app.quit()
