import sys
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSlot
from PyQt5.QtGui import QColor, QKeySequence, QPainter, QPixmap, QRegion
from PyQt5.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QShortcut,
    QVBoxLayout,
    QWidget,
)


ASSETS_DIR = Path(__file__).resolve().parent / "assets"
PLACEHOLDER = "Здесь появится изображение"

WINDOW_STYLE = """
QLabel#title {
    color: #1c3346;
    font-size: 19px;
    font-weight: bold;
}
QLabel#preview {
    background-color: #e6eef4;
    color: #405769;
    font-size: 16px;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #abbfc9;
    border-radius: 8px;
    color: #1c3346;
    font-size: 14px;
    padding: 0 12px;
}
QPushButton:hover { background-color: #e7f1f4; }
QPushButton:focus { border: 2px solid #357c90; }
QPushButton#pictureButton {
    background-color: #165467;
    border-color: #165467;
    color: #ffffff;
    font-weight: bold;
}
QPushButton#pictureButton:hover { background-color: #216d81; }
QPushButton#pictureButton:focus { border-color: #72c3d4; }
QPushButton#closeButton {
    font-size: 21px;
    padding: 0;
}
"""


def load_pixmap(filename):
    path = ASSETS_DIR / filename
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        raise RuntimeError(f"Не удалось загрузить изображение {path}")
    return pixmap


class ImageWindow(QWidget):
    def __init__(self):
        super().__init__(flags=Qt.Window | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("ЛР 1 · Изображение")
        self.window_skin = load_pixmap("window_shape.png")
        self.setFixedSize(self.window_skin.size())

        self.title_bar = QWidget()
        self.title_bar.setFixedHeight(32)
        title = QLabel("Изображение")
        title.setObjectName("title")
        close_button = QPushButton("×")
        close_button.setObjectName("closeButton")
        close_button.setAccessibleName("Закрыть окно")
        close_button.setFixedSize(32, 32)
        close_button.clicked.connect(self.close)

        header = QHBoxLayout(self.title_bar)
        header.setContentsMargins(0, 0, 0, 0)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(close_button)

        self.preview = QLabel(PLACEHOLDER)
        self.preview.setObjectName("preview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedSize(488, 244)
        self.picture = load_pixmap("mountain_lake.png").scaled(
            self.preview.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
        )

        self.picture_button = QPushButton("Показать изображение")
        self.picture_button.setObjectName("pictureButton")
        self.picture_button.setFixedHeight(44)
        self.picture_button.setCheckable(True)
        self.picture_button.toggled.connect(self.toggle_picture)

        self.shape_button = QPushButton("Изменить форму окна")
        self.shape_button.setFixedHeight(44)
        self.shape_button.setCheckable(True)
        self.shape_button.toggled.connect(self.toggle_shape)

        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        buttons.addWidget(self.picture_button, 1)
        buttons.addWidget(self.shape_button, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(19)
        layout.addWidget(self.title_bar)
        layout.addWidget(self.preview)
        layout.addLayout(buttons)

        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self.close)
        self.setStyleSheet(WINDOW_STYLE)
        self.picture_button.setFocus()

    @pyqtSlot(bool)
    def toggle_picture(self, visible):
        if visible:
            self.preview.setPixmap(self.picture)
            self.preview.setAccessibleName("Горное озеро")
            self.picture_button.setText("Вернуть надпись")
        else:
            self.preview.setText(PLACEHOLDER)
            self.preview.setAccessibleName(PLACEHOLDER)
            self.picture_button.setText("Показать изображение")

    @pyqtSlot(bool)
    def toggle_shape(self, shaped):
        if shaped:
            self.setMask(self.window_skin.mask())
            self.shape_button.setText("Вернуть прямоугольник")
        else:
            self.setMask(QRegion(self.rect()))
            self.shape_button.setText("Изменить форму окна")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.shape_button.isChecked():
            painter.drawPixmap(0, 0, self.window_skin)
        else:
            painter.fillRect(self.rect(), QColor("#f5f8fa"))

    def mousePressEvent(self, event):
        if (
            event.button() == Qt.LeftButton
            and self.title_bar.geometry().contains(event.pos())
            and self.windowHandle().startSystemMove()
        ):
            event.accept()
            return
        super().mousePressEvent(event)


if __name__ == "__main__":
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    window = ImageWindow()
    window.show()
    sys.exit(app.exec())
