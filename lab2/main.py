import sys
from functools import partial

from PyQt5.QtCore import QLocale, QSignalBlocker, Qt, pyqtSlot
from PyQt5.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

if __package__:
    from .model import RUBLES_PER_UNIT, CurrencyConverter
else:
    from model import RUBLES_PER_UNIT, CurrencyConverter


CURRENCY_LABELS = {
    "USD": "Доллар США",
    "RUB": "Российский рубль",
    "EUR": "Евро",
}
MAX_RUBLES = 90_000_000

WINDOW_STYLE = """
QWidget#converter { background-color: #f5f8fa; }
QLabel { color: #1c3346; font-size: 14px; }
QLabel#title { font-size: 22px; font-weight: bold; }
QLabel#rates { color: #405769; }
QDoubleSpinBox {
    background-color: #ffffff;
    border: 1px solid #abbfc9;
    border-radius: 6px;
    color: #1c3346;
    font-size: 15px;
    padding: 5px 8px;
}
QDoubleSpinBox:focus { border-color: #357c90; }
"""


class CurrencyWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ЛР 2 · Сигналы и слоты")
        self.setMinimumWidth(420)
        self.converter = CurrencyConverter(self)
        self.fields = {}

        content = QWidget()
        content.setObjectName("converter")
        self.setCentralWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        title = QLabel("Конвертер валют")
        title.setObjectName("title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(10)
        form.setLabelAlignment(Qt.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)

        locale = QLocale(QLocale.Russian, QLocale.Russia)
        for currency, label in CURRENCY_LABELS.items():
            field = QDoubleSpinBox()
            field.setLocale(locale)
            field.setDecimals(2)
            field.setRange(0, MAX_RUBLES / RUBLES_PER_UNIT[currency])
            field.setGroupSeparatorShown(True)
            field.setSuffix(f" {currency}")
            field.setButtonSymbols(QDoubleSpinBox.NoButtons)
            field.setAlignment(Qt.AlignRight)
            field.setMinimumHeight(40)
            field.valueChanged.connect(partial(self.converter.set_amount, currency))
            form.addRow(label, field)
            self.fields[currency] = field

        layout.addLayout(form)
        rates = QLabel(
            "Учебные курсы\n"
            f"1 USD = {RUBLES_PER_UNIT['USD']} RUB   ·   "
            f"1 EUR = {RUBLES_PER_UNIT['EUR']} RUB"
        )
        rates.setObjectName("rates")
        layout.addWidget(rates)
        layout.addStretch()

        self.setStyleSheet(WINDOW_STYLE)
        self.converter.amounts_changed.connect(self.update_amounts)
        self.fields["USD"].setValue(100)
        self.fields["USD"].setFocus()

    @pyqtSlot(dict)
    def update_amounts(self, amounts):
        for currency, amount in amounts.items():
            field = self.fields[currency]
            with QSignalBlocker(field):
                field.setValue(amount)


if __name__ == "__main__":
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    window = CurrencyWindow()
    window.show()
    sys.exit(app.exec())
