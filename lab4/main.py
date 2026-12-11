import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PyQt5.QtCore import QObject, QTime, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt5.QtQml import QQmlApplicationEngine
from PyQt5.QtQuick import QQuickItem
from PyQt5.QtWidgets import QApplication


LAB_DIR = Path(__file__).resolve().parent
AUTOSAVE_INTERVAL_MS = 5_000


class Interface(QObject):
    status_changed = pyqtSignal()

    def __init__(self, save_path):
        super().__init__()
        self._save_path = save_path
        self._canvas = None
        self._dirty = False
        self._status = (
            f"Автосохранение каждые {AUTOSAVE_INTERVAL_MS // 1000} с · {save_path.name}"
        )

        self._timer = QTimer(self)
        self._timer.setInterval(AUTOSAVE_INTERVAL_MS)
        self._timer.timeout.connect(self.save_canvas)

    @pyqtProperty(str, notify=status_changed)
    def status(self):
        return self._status

    def attach_canvas(self, canvas):
        self._canvas = canvas
        canvas.drawingChanged.connect(self._mark_dirty)
        self._timer.start()

    @pyqtSlot()
    def _mark_dirty(self):
        self._dirty = True

    @pyqtSlot()
    def save_canvas(self):
        if not self._dirty or not self._canvas.property("snapshotReady"):
            return

        try:
            with TemporaryDirectory(dir=self._save_path.parent, prefix=".paint-") as directory:
                snapshot = Path(directory) / self._save_path.name
                if not self._canvas.save(str(snapshot)):
                    raise OSError("Не удалось записать холст в PNG")
                snapshot.replace(self._save_path)
        except OSError as error:
            status = f"Ошибка автосохранения · {error.strerror or error}"
            if status != self._status:
                print(f"Не удалось сохранить {self._save_path}: {error}", file=sys.stderr)
            self._set_status(status)
            return

        self._dirty = False
        saved_at = QTime.currentTime().toString("HH:mm:ss")
        self._set_status(f"{self._save_path.name} сохранён в {saved_at}")

    def _set_status(self, status):
        if status != self._status:
            self._status = status
            self.status_changed.emit()


def main():
    app = QApplication(sys.argv)
    interface = Interface(LAB_DIR / "autosave.png")
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("_backend", interface)
    engine.load(QUrl.fromLocalFile(str(LAB_DIR / "mainWindow.qml")))

    if not engine.rootObjects():
        print("Не удалось загрузить mainWindow.qml", file=sys.stderr)
        return 1

    canvas = engine.rootObjects()[0].findChild(QQuickItem, "drawingCanvas")
    if canvas is None:
        print("Область рисования не найдена в mainWindow.qml", file=sys.stderr)
        return 1

    interface.attach_canvas(canvas)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
