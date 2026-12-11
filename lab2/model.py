from decimal import Decimal, ROUND_HALF_UP

from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot


RUBLES_PER_UNIT = {"USD": 90, "RUB": 1, "EUR": 100}
CENT = Decimal("0.01")


class CurrencyConverter(QObject):
    amounts_changed = pyqtSignal(dict)

    @pyqtSlot(str, float)
    def set_amount(self, currency, amount):
        rubles = Decimal(str(amount)) * RUBLES_PER_UNIT[currency]
        converted = {
            code: float((rubles / rate).quantize(CENT, rounding=ROUND_HALF_UP))
            for code, rate in RUBLES_PER_UNIT.items()
            if code != currency
        }
        self.amounts_changed.emit(converted)
