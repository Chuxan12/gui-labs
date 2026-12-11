import re
import sys
from pathlib import Path
from uuid import uuid4

from PyQt5 import sip
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFontDatabase, QKeySequence
from PyQt5.QtSql import QSqlDatabase, QSqlQuery, QSqlQueryModel
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


SCHEMA_QUERY = "SELECT * FROM sqlite_master"
SCHEMA_COLUMNS = ("type", "name", "tbl_name", "rootpage", "sql")
TABLES_QUERY = """
SELECT name FROM sqlite_master
WHERE type IN ('table', 'view') AND name NOT GLOB 'sqlite_*'
ORDER BY name COLLATE NOCASE
"""
SELECT_START = re.compile(r"(?:\s|--[^\n]*|/\*.*?\*/)*(SELECT|WITH)\b", re.IGNORECASE | re.DOTALL)

WINDOW_STYLE = """
QWidget#databasePanel, QDialog#queryDialog { background: #f5f8fa; }
QLabel { color: #1c3346; font-size: 14px; }
QLabel#title { font-size: 24px; font-weight: bold; }
QLabel#databasePath { color: #425b6d; }
QLabel#queryError { color: #9d2b20; }
QPushButton, QComboBox { min-height: 30px; }
QPushButton { padding: 2px 12px; }
QPushButton#sqlButton:enabled {
    background: #256277;
    border: 1px solid #256277;
    border-radius: 5px;
    color: white;
}
QPushButton#sqlButton:hover { background: #1e5163; }
QPushButton#sqlButton:focus { border-color: #102e39; }
QLineEdit#statement {
    background: #edf3f7;
    border: 1px solid #d1dfe7;
    border-radius: 4px;
    color: #254a60;
    padding: 6px 8px;
}
QTabWidget::pane { background: white; border: 1px solid #c6d6e0; }
QTabBar::tab {
    background: #e5edf3;
    border: 1px solid #c6d6e0;
    color: #314c5f;
    margin-right: 3px;
    padding: 8px 12px;
}
QTabBar::tab:selected { background: white; color: #1c3346; }
QTableView {
    alternate-background-color: #f3f7fa;
    background: white;
    border: 1px solid #d1dfe7;
    color: #1c3346;
    selection-background-color: #256277;
    selection-color: white;
}
QHeaderView::section {
    background: #edf3f7;
    border: 0;
    border-right: 1px solid #d1dfe7;
    border-bottom: 1px solid #d1dfe7;
    color: #1c3346;
    font-weight: bold;
    padding: 7px;
}
"""


class SqlError(Exception):
    pass


def execute_sql(database, statement):
    query = QSqlQuery(database)
    if not query.exec(statement):
        raise SqlError(query.lastError().text())
    return query


def select_model(database, statement):
    query = execute_sql(database, statement)
    if not query.isSelect():
        raise SqlError("Запрос должен возвращать таблицу.")

    model = QSqlQueryModel()
    model.setQuery(query)
    if model.lastError().isValid():
        raise SqlError(model.lastError().text())
    return model


def table_names(database):
    query = execute_sql(database, TABLES_QUERY)
    names = []
    while query.next():
        names.append(query.value(0))
    if query.lastError().isValid():
        raise SqlError(query.lastError().text())
    return names


class QueryTable(QTableView):
    def __init__(self):
        super().__init__()
        self.setModel(QSqlQueryModel(self))
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(28)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.horizontalHeader().setDefaultSectionSize(150)
        self.horizontalHeader().setMinimumSectionSize(80)
        self.horizontalHeader().setResizeContentsPrecision(50)
        self.horizontalHeader().setStretchLastSection(True)

    def show_model(self, model):
        previous = self.model()
        previous_selection = self.selectionModel()
        model.setParent(self)
        self.setModel(model)
        sip.delete(previous_selection)
        # Удаляем модель сразу, пока её SQL-драйвер ещё существует.
        sip.delete(previous)
        self.resizeColumnsToContents()
        for column in range(model.columnCount()):
            if self.columnWidth(column) > 360:
                self.setColumnWidth(column, 360)

    def clear_result(self):
        self.show_model(QSqlQueryModel())


class ResultPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        self.statement = QLineEdit()
        self.statement.setObjectName("statement")
        self.statement.setReadOnly(True)
        self.statement.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.statement.hide()
        self.table = QueryTable()
        layout.addWidget(self.statement)
        layout.addWidget(self.table)

    def show_result(self, statement, model):
        self.statement.setText(statement)
        self.statement.setCursorPosition(0)
        self.statement.show()
        self.table.show_model(model)

    def clear_result(self):
        self.statement.clear()
        self.statement.hide()
        self.table.clear_result()


class QueryDialog(QDialog):
    def __init__(self, connection_name, parent):
        super().__init__(parent)
        self.connection_name = connection_name
        self.setObjectName("queryDialog")
        self.setWindowTitle("SQL-запрос")
        self.resize(740, 450)

        self.editor = QPlainTextEdit(SCHEMA_QUERY)
        self.editor.setAccessibleName("Текст SQL-запроса")
        self.editor.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.editor.setMaximumHeight(130)
        self.error = QLabel()
        self.error.setObjectName("queryError")
        self.error.setTextFormat(Qt.PlainText)
        self.error.setWordWrap(True)
        self.error.hide()
        self.table = QueryTable()

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.button(QDialogButtonBox.Close).setText("Закрыть")
        run_button = buttons.addButton("Выполнить", QDialogButtonBox.ActionRole)
        run_button.clicked.connect(self.run_query)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.editor)
        layout.addWidget(self.error)
        layout.addWidget(self.table, 1)
        layout.addWidget(buttons)
        self.editor.setFocus()

    def run_query(self):
        statement = self.editor.toPlainText().strip()
        try:
            if not SELECT_START.match(statement):
                raise SqlError("Введите запрос SELECT или WITH.")
            database = QSqlDatabase.database(self.connection_name, False)
            model = select_model(database, statement)
        except SqlError as error:
            self.table.clear_result()
            self.error.setText(str(error))
            self.error.show()
            return

        self.error.hide()
        self.table.show_model(model)

    def done(self, result):
        self.table.clear_result()
        super().done(result)


class DatabaseWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.database = None
        self.setWindowTitle("ЛР 3 · Просмотр SQLite")
        self.resize(940, 680)

        menu = self.menuBar().addMenu("Меню")
        open_action = menu.addAction("Set connection…", self.choose_database)
        open_action.setShortcut(QKeySequence.Open)
        self.close_action = menu.addAction("Close connection", self.close_connection)

        panel = QWidget()
        panel.setObjectName("databasePanel")
        self.setCentralWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(22, 18, 22, 22)
        layout.setSpacing(14)

        title = QLabel("Просмотр SQLite")
        title.setObjectName("title")
        self.path_label = QLabel("Выберите файл SQLite через меню.")
        self.path_label.setObjectName("databasePath")
        self.path_label.setTextFormat(Qt.PlainText)
        self.path_label.setWordWrap(True)
        heading = QVBoxLayout()
        heading.setSpacing(3)
        heading.addWidget(title)
        heading.addWidget(self.path_label)
        self.sql_button = QPushButton("SQL-запрос…")
        self.sql_button.setObjectName("sqlButton")
        self.sql_button.clicked.connect(self.open_query_dialog)
        header = QHBoxLayout()
        header.addLayout(heading, 1)
        header.addWidget(self.sql_button)
        layout.addLayout(header)

        self.columns_combo = QComboBox()
        self.columns_combo.addItem("Выберите столбец")
        self.columns_combo.addItems(SCHEMA_COLUMNS)
        self.columns_combo.activated[str].connect(self.show_column)
        self.names_button = QPushButton("Имена объектов")
        self.names_button.clicked.connect(lambda: self.show_query(1, "SELECT name FROM sqlite_master"))
        schema_controls = QHBoxLayout()
        schema_controls.setSpacing(8)
        schema_controls.addWidget(self.columns_combo, 1)
        schema_controls.addWidget(self.names_button)

        self.tables_combo = QComboBox()
        self.table_button = QPushButton("Все строки")
        self.table_button.clicked.connect(lambda: self.show_table(3))
        self.preview_button = QPushButton("До 10 строк")
        self.preview_button.clicked.connect(lambda: self.show_table(4, limit=10))
        table_controls = QHBoxLayout()
        table_controls.setSpacing(8)
        table_controls.addWidget(self.tables_combo, 1)
        table_controls.addWidget(self.table_button)
        table_controls.addWidget(self.preview_button)

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(8)
        form.addRow("Схема", schema_controls)
        form.addRow("Таблица", table_controls)
        layout.addLayout(form)

        self.tabs = QTabWidget()
        self.pages = []
        for label in ("Схема", "Имена", "Столбец", "Таблица", "До 10 строк"):
            page = ResultPage()
            self.pages.append(page)
            self.tabs.addTab(page, f"Tab{len(self.pages)} · {label}")
        layout.addWidget(self.tabs, 1)

        self.setStyleSheet(WINDOW_STYLE)
        self.update_controls()

    def choose_database(self):
        directory = Path(__file__).resolve().parent
        if self.database is not None:
            directory = Path(self.database.databaseName()).parent
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите базу SQLite",
            str(directory),
            "Базы SQLite (*.sqlite *.sqlite3 *.db *.db3);;Все файлы (*)",
        )
        if filename:
            self.open_database(filename)

    def open_database(self, filename):
        connection_name = f"lab3-{uuid4().hex}"
        database = QSqlDatabase.addDatabase("QSQLITE", connection_name)
        database.setConnectOptions("QSQLITE_OPEN_READONLY")
        database.setDatabaseName(filename)
        try:
            if not database.open():
                raise SqlError(database.lastError().text())
            execute_sql(database, "PRAGMA query_only = ON")
            names = table_names(database)
            schema = select_model(database, SCHEMA_QUERY)
        except SqlError as error:
            message = str(error)
        else:
            self.close_connection()
            self.database = database
            self.path_label.setText(Path(filename).name)
            self.path_label.setToolTip(filename)
            self.pages[0].show_result(SCHEMA_QUERY, schema)
            self.tabs.setCurrentIndex(0)
            self.update_controls(names)
            return

        database.close()
        del database
        QSqlDatabase.removeDatabase(connection_name)
        QMessageBox.warning(self, "Ошибка открытия базы", message)

    def close_connection(self):
        if self.database is not None:
            for page in self.pages:
                page.clear_result()
            connection_name = self.database.connectionName()
            self.database.close()
            self.database = None
            QSqlDatabase.removeDatabase(connection_name)

        self.columns_combo.setCurrentIndex(0)
        self.path_label.setText("Выберите файл SQLite через меню.")
        self.path_label.setToolTip("")
        self.tabs.setCurrentIndex(0)
        self.update_controls()

    def update_controls(self, tables=()):
        connected = self.database is not None
        for control in (self.close_action, self.columns_combo, self.names_button, self.sql_button):
            control.setEnabled(connected)
        self.tables_combo.clear()
        placeholder = "Нет таблиц и представлений" if connected else "Выберите таблицу"
        self.tables_combo.addItems(tables or [placeholder])
        has_tables = bool(tables)
        for control in (self.tables_combo, self.table_button, self.preview_button):
            control.setEnabled(has_tables)

    def show_query(self, tab, statement):
        try:
            model = select_model(self.database, statement)
        except SqlError as error:
            QMessageBox.warning(self, "Ошибка запроса", str(error))
            return
        self.pages[tab].show_result(statement, model)
        self.tabs.setCurrentIndex(tab)

    def show_column(self, column):
        if column in SCHEMA_COLUMNS:
            self.show_query(2, f"SELECT {column} FROM sqlite_master")

    def show_table(self, tab, limit=None):
        name = self.tables_combo.currentText().replace('"', '""')
        statement = f'SELECT * FROM main."{name}"'
        if limit is not None:
            statement += f" LIMIT {limit}"
        self.show_query(tab, statement)

    def open_query_dialog(self):
        dialog = QueryDialog(self.database.connectionName(), self)
        dialog.exec()
        dialog.deleteLater()

    def closeEvent(self, event):
        self.close_connection()
        super().closeEvent(event)


if __name__ == "__main__":
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    window = DatabaseWindow()
    window.show()
    sys.exit(app.exec())
