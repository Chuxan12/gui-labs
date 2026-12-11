# Лабораторные работы по GUI

Два отдельных приложения на Python и PyQt5. Для запуска понадобится Python 3.10 или новее.

## Установка и запуск

Из корня репозитория на Linux или macOS выполните команды в терминале.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

В Windows используйте `py -m venv .venv` для создания окружения и `.venv\Scripts\Activate.ps1` для активации в PowerShell.

| Работа | Команда запуска |
| --- | --- |
| ЛР 1 · Изображение и форма окна | `python -m lab1.main` |
| ЛР 2 · Сигналы и слоты | `python -m lab2.main` |

В IDE можно запустить `lab1/main.py` или `lab2/main.py` напрямую через интерпретатор из `.venv`.

## ЛР 1 · Изображение и форма окна

Кнопка **Показать изображение** заменяет надпись в `QLabel` фотографией. Повторное нажатие возвращает надпись. По кнопке **Изменить форму окна** приложение рисует полупрозрачный PNG и использует его альфа-канал как маску окна. Кнопка **Вернуть прямоугольник** восстанавливает исходную форму.

Окно можно перетащить за заголовок и закрыть кнопкой **×** или клавишей **Esc**.

## ЛР 2 · Сигналы и слоты

Измените сумму в любом из трёх полей. Например, ввод `100` USD даст `9 000,00` RUB и `90,00` EUR. Поля принимают неотрицательные значения с двумя знаками после запятой. Для пересчёта заданы учебные курсы 1 USD = 90 RUB и 1 EUR = 100 RUB.

Сигнал `valueChanged` передаёт изменившуюся сумму в слот `CurrencyConverter.set_amount`. Конвертер считает новые суммы через рубли и отправляет их сигналом `amounts_changed`. Слот окна обновляет два остальных поля с помощью `QSignalBlocker`, чтобы обновление не запускало повторный пересчёт.

## Отправка репозитория

Для первой отправки укажите URL своего удалённого репозитория.

```bash
git remote add origin "URL_ВАШЕГО_РЕПОЗИТОРИЯ"
git push -u origin main
```

## Изображение для ЛР 1

Фотография в `lab1/assets/mountain_lake.png` создана встроенным ImageGen по запросу ниже.

> Photorealistic natural landscape photograph for an image reveal in a small desktop application. A quiet alpine lake reflects a rugged, snow-dusted mountain ridge at early morning. Cool blue shadows, pale peach light reaching the peaks, crisp clear reflections. Wide landscape framing, with the mountain and lake both readable at small sizes. No text, logos, people, or borders.
