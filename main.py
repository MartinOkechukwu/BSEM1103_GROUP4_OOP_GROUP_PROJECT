import sys
from datetime import date
from decimal import Decimal, InvalidOperation

import psycopg2
from psycopg2 import sql

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QLineEdit,
    QComboBox, QTableWidget, QTableWidgetItem, QMessageBox, QFormLayout,
    QGroupBox, QHeaderView, QAbstractItemView, QScrollArea
)

from config import DB_CONFIG

APP_TITLE = "Community Health Clinic Management System"

BG = "#f3f7fc"
NAVY = "#102a43"
BLUE = "#0875d1"
GREEN = "#079b68"
PURPLE = "#6041c7"
WHITE = "#ffffff"
TEXT = "#17324d"
MUTED = "#718398"

TABLES = {
    "Patients": {
        "table": "patients", "pk": "patient_id",
        "fields": [
            ("first_name", "First name"), ("last_name", "Last name"),
            ("date_of_birth", "Date of birth (YYYY-MM-DD)"),
            ("gender", "Gender"), ("phone", "Phone"), ("email", "Email"),
            ("address", "Address"), ("blood_group", "Blood group"),
        ],
        "columns": ["patient_id", "first_name", "last_name", "date_of_birth",
                    "gender", "phone", "email", "address", "blood_group",
                    "registration_date"],
        "required": ["first_name", "last_name", "date_of_birth", "gender"],
    },
    "Doctors": {
        "table": "doctors", "pk": "doctor_id",
        "fields": [
            ("first_name", "First name"), ("last_name", "Last name"),
            ("specialization", "Specialization"), ("phone", "Phone"),
            ("email", "Email"), ("department", "Department"),
        ],
        "columns": ["doctor_id", "first_name", "last_name", "specialization",
                    "phone", "email", "department"],
        "required": ["first_name", "last_name", "specialization"],
    },
    "Appointments": {
        "table": "appointments", "pk": "appointment_id",
        "fields": [
            ("patient_id", "Patient ID"), ("doctor_id", "Doctor ID"),
            ("appointment_date", "Appointment date (YYYY-MM-DD)"),
            ("appointment_time", "Appointment time (HH:MM)"),
            ("reason", "Reason"), ("status", "Status"),
        ],
        "columns": ["appointment_id", "patient_id", "doctor_id",
                    "appointment_date", "appointment_time", "reason", "status"],
        "required": ["patient_id", "doctor_id", "appointment_date", "appointment_time"],
    },
    "Medical Records": {
        "table": "medical_records", "pk": "record_id",
        "fields": [
            ("patient_id", "Patient ID"), ("doctor_id", "Doctor ID"),
            ("symptoms", "Symptoms"), ("diagnosis", "Diagnosis"),
            ("treatment", "Treatment"), ("notes", "Notes"),
        ],
        "columns": ["record_id", "patient_id", "doctor_id", "record_date",
                    "symptoms", "diagnosis", "treatment", "notes"],
        "required": ["patient_id", "doctor_id", "symptoms", "diagnosis"],
    },
    "Prescriptions": {
        "table": "prescriptions", "pk": "prescription_id",
        "fields": [
            ("record_id", "Medical record ID"), ("medication_name", "Medication name"),
            ("dosage", "Dosage"), ("frequency", "Frequency"), ("duration", "Duration"),
        ],
        "columns": ["prescription_id", "record_id", "medication_name", "dosage",
                    "frequency", "duration", "prescription_date"],
        "required": ["record_id", "medication_name", "dosage"],
    },
    "Payments": {
        "table": "payments", "pk": "payment_id",
        "fields": [
            ("patient_id", "Patient ID"), ("first_name", "First name"),
            ("last_name", "Last name"), ("payment_reference", "Payment reference"),
            ("payment_date", "Payment date (YYYY-MM-DD)"),
            ("payment_type", "Payment type"), ("description", "Description"),
            ("amount", "Amount"), ("payment_method", "Payment method"),
            ("payment_status", "Payment status"),
        ],
        "columns": ["payment_id", "patient_id", "first_name", "last_name",
                    "payment_reference", "payment_date", "payment_type",
                    "description", "amount", "payment_method", "payment_status"],
        "required": ["first_name", "last_name", "payment_reference",
                     "payment_type", "amount", "payment_method"],
    },
}

STYLE = f"""
QWidget {{ background: {BG}; color: {TEXT}; font-family: 'Segoe UI'; font-size: 10pt; }}
/* Keep labels transparent so they show the dark sidebar behind them. */
QLabel {{ background-color: transparent; }}
QFrame#Sidebar {{ background-color: #0b1f33; }}
QFrame#Sidebar QLabel {{ background-color: transparent; color: #ffffff; }}
QLabel#Brand {{ background-color: transparent; color: #ffffff; font-size: 20pt; font-weight: bold; }}
QLabel#SidebarTagline {{ background-color: transparent; color: #65c7ff; font-size: 11pt; font-weight: bold; }}
QLabel#SidebarItem {{ background-color: transparent; color: #ffffff; font-size: 11pt; font-weight: 600; padding: 12px; }}
QLabel#SidebarBottom {{ background-color: transparent; color: #dceaf7; font-size: 10pt; font-weight: bold; }}
QLabel#SidebarSub {{ background-color: transparent; color: #65c7ff; font-size: 9pt; font-weight: bold; }}
QLabel#Heading {{ color: {NAVY}; font-size: 19pt; font-weight: bold; }}
QLabel#Muted {{ color: {MUTED}; }}
QPushButton {{ background: {BLUE}; color: white; border: none; border-radius: 5px;
               padding: 9px 14px; font-weight: bold; }}
QPushButton:hover {{ background: #075fa8; }}
QPushButton#Nav {{ background: transparent; color: #f3f8fc; text-align: left;
                   padding: 12px; font-weight: 600; border-radius: 6px; }}
QPushButton#Nav:hover {{ background: #1c4c70; color: #ffffff; }}
QPushButton#Light {{ background: #e8eef5; color: {NAVY}; }}
QLineEdit, QComboBox {{ background: white; border: 1px solid #cbd8e5;
                         border-radius: 4px; padding: 7px; }}
QTableWidget {{ background: white; border: 1px solid #d5e3ef; gridline-color: #e5edf4; }}
QHeaderView::section {{ background: #e8f0f8; color: {NAVY}; padding: 8px; font-weight: bold; }}
QGroupBox {{ background: white; border: 1px solid #d5e3ef; border-radius: 6px;
             margin-top: 10px; padding: 12px; font-weight: bold; }}
"""

class ClinicApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1450, 900)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(STYLE)
        self.conn = None
        self.current_role = "Admin"
        self.current_page = "Dashboard"
        self.forms = {}
        self.selected_ids = {}
        self.page_stack = QStackedWidget()
        self.setCentralWidget(self.page_stack)
        self.connect_database()
        self.show_welcome_screen()

    def connect_database(self):
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            self.conn.autocommit = False
        except Exception as exc:
            self.conn = None
            QMessageBox.critical(self, "Database connection error",
                                 f"Could not connect to PostgreSQL.\n\n{exc}")

    def get_cursor(self):
        if self.conn is None or self.conn.closed:
            raise RuntimeError("Database connection unavailable. Check config.py.")
        return self.conn.cursor()

    def clear_stack(self):
        while self.page_stack.count():
            widget = self.page_stack.widget(0)
            self.page_stack.removeWidget(widget)
            widget.deleteLater()

    def show_welcome_screen(self):
        self.clear_stack()
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(260)
        side = QVBoxLayout(sidebar)
        brand = QLabel("♥  HealthCare Plus")
        brand.setObjectName("Brand")
        side.addWidget(brand)
        tagline = QLabel("Better Care. Healthier Lives.")
        tagline.setObjectName("SidebarTagline")
        side.addWidget(tagline)
        side.addSpacing(30)
        for title, desc in [
            ("Home", "Welcome to our clinic"),
            ("About Us", "Community healthcare"),
            ("Services", "Care and treatment"),
            ("Contact", "Get in touch"),
        ]:
            item = QLabel(f"   •  {title}\n      {desc}")
            item.setObjectName("SidebarItem")
            item.setWordWrap(True)
            side.addWidget(item)
        side.addStretch()
        bottom = QLabel("Quality healthcare\nfor a healthier tomorrow.")
        bottom.setObjectName("SidebarBottom")
        side.addWidget(bottom)
        layout.addWidget(sidebar)

        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(35, 30, 35, 25)
        main_layout.addWidget(QLabel(date.today().strftime("%a, %d %b %Y"), alignment=Qt.AlignmentFlag.AlignRight))
        main_layout.addStretch()
        title = QLabel("♥", alignment=Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color:{BLUE}; font-size:42pt; font-weight:bold;")
        main_layout.addWidget(title)
        welcome = QLabel("Welcome to HealthCare Plus", alignment=Qt.AlignmentFlag.AlignCenter)
        welcome.setObjectName("Heading")
        main_layout.addWidget(welcome)
        message = QLabel("Access your account to manage appointments, view records\nand more. Please select your role to continue.",
                         alignment=Qt.AlignmentFlag.AlignCenter)
        message.setObjectName("Muted")
        main_layout.addWidget(message)
        cards = QHBoxLayout()
        for role, color, description in [
            ("Doctor", BLUE, "Access patients, appointments\nand medical records."),
            ("Patient", GREEN, "Book appointments and\nview medical records."),
            ("Admin", PURPLE, "Manage users, appointments\nand clinic records."),
        ]:
            card = QGroupBox(role)
            card_layout = QVBoxLayout(card)
            info = QLabel(description, alignment=Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(info)
            button = QPushButton(f"Login as {role}  →")
            button.setStyleSheet(f"background:{color};")
            button.clicked.connect(lambda checked=False, r=role: self.enter_system(r))
            card_layout.addWidget(button)
            cards.addWidget(card)
        main_layout.addLayout(cards)
        main_layout.addStretch()
        footer = QLabel("© 2026 HealthCare Plus. Community Health Clinic.",
                        alignment=Qt.AlignmentFlag.AlignCenter)
        footer.setObjectName("Muted")
        main_layout.addWidget(footer)
        layout.addWidget(main, 1)
        self.page_stack.addWidget(page)
        self.page_stack.setCurrentWidget(page)

    def enter_system(self, role):
        # Role selection is navigation only; real authentication needs a users/login table.
        self.current_role = role
        self.build_main_system()

    def build_main_system(self):
        self.clear_stack()
        page = QWidget()
        shell = QHBoxLayout(page)
        shell.setContentsMargins(0, 0, 0, 0)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(225)
        side = QVBoxLayout(sidebar)
        brand = QLabel("♥ HealthCare Plus")
        brand.setObjectName("Brand")
        brand.setStyleSheet("color:#ffffff; font-size:17pt; font-weight:bold;")
        side.addWidget(brand)
        sub = QLabel("COMMUNITY CLINIC")
        sub.setObjectName("SidebarSub")
        side.addWidget(sub)
        side.addSpacing(18)

        all_pages = ["Dashboard"] + list(TABLES.keys())
        if self.current_role == "Patient":
            allowed = ["Patients"]
        elif self.current_role == "Doctor":
            allowed = ["Doctors", "Patients", "Appointments", "Prescriptions"]
        else:
            allowed = all_pages
        for name in all_pages:
            if name in allowed:
                button = QPushButton("   " + name)
                button.setObjectName("Nav")
                button.clicked.connect(lambda checked=False, n=name: self.show_page(n))
                side.addWidget(button)
        side.addStretch()
        role_label = QLabel(f"Signed in as: {self.current_role}")
        role_label.setStyleSheet("color:#a9c1d5;")
        side.addWidget(role_label)
        back = QPushButton("← Back to welcome")
        back.setObjectName("Nav")
        back.clicked.connect(self.show_welcome_screen)
        side.addWidget(back)
        shell.addWidget(sidebar)

        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(18, 12, 18, 12)
        top = QHBoxLayout()
        change = QPushButton("← Change role")
        change.setObjectName("Light")
        change.clicked.connect(self.show_welcome_screen)
        top.addWidget(change)
        self.page_heading = QLabel("Dashboard")
        self.page_heading.setObjectName("Heading")
        top.addWidget(self.page_heading)
        top.addStretch()
        top.addWidget(QLabel(f"{date.today():%d %B %Y}  |  {self.current_role}"))
        main_layout.addLayout(top)
        self.content = QStackedWidget()
        main_layout.addWidget(self.content, 1)
        self.status_label = QLabel("Connecting to database...")
        self.status_label.setStyleSheet("background:#e7edf4; padding:7px;")
        main_layout.addWidget(self.status_label)
        shell.addWidget(main, 1)
        self.page_stack.addWidget(page)
        self.page_stack.setCurrentWidget(page)
        self.show_page("Patients" if self.current_role == "Patient" else
                       "Doctors" if self.current_role == "Doctor" else "Dashboard")
        self.status_label.setText("Connected to PostgreSQL" if self.conn else
                                 "Not connected. Check config.py.")

    def show_page(self, name):
        if self.current_role == "Patient":
            allowed = ["Patients"]
        elif self.current_role == "Doctor":
            allowed = ["Doctors", "Patients", "Appointments", "Prescriptions"]
        else:
            allowed = ["Dashboard"] + list(TABLES.keys())
        if name not in allowed:
            QMessageBox.warning(self, "Access restricted",
                               f"The {self.current_role} role cannot access {name}.")
            return
        self.current_page = name
        self.page_heading.setText(name)
        self.clear_content()
        if name == "Dashboard":
            self.build_dashboard()
            self.refresh_dashboard()
        else:
            self.build_data_page(name)
            self.load_table(name)

    def clear_content(self):
        while self.content.count():
            widget = self.content.widget(0)
            self.content.removeWidget(widget)
            widget.deleteLater()

    def build_dashboard(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        heading = QLabel("Good day, Clinic Team")
        heading.setObjectName("Heading")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Here is the latest overview of your clinic."))
        cards = QHBoxLayout()
        self.stats = {}
        for key, title in [("patients", "Total Patients"), ("doctors", "Doctors"),
                            ("appointments", "Appointments"), ("payments", "Payments")]:
            group = QGroupBox(title)
            v = QVBoxLayout(group)
            value = QLabel("0")
            value.setStyleSheet(f"font-size:25pt; color:{BLUE}; font-weight:bold;")
            v.addWidget(value)
            self.stats[key] = value
            cards.addWidget(group)
        layout.addLayout(cards)
        tables = QHBoxLayout()
        self.appointments_table = QTableWidget(0, 4)
        self.appointments_table.setHorizontalHeaderLabels(["Patient", "Doctor", "Appointment", "Status"])
        self.payments_table = QTableWidget(0, 4)
        self.payments_table.setHorizontalHeaderLabels(["Patient", "Reference", "Amount", "Status"])
        for table in (self.appointments_table, self.payments_table):
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        left = QGroupBox("Recent Appointments")
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(self.appointments_table)
        right = QGroupBox("Recent Payments")
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(self.payments_table)
        tables.addWidget(left)
        tables.addWidget(right)
        layout.addLayout(tables, 1)
        refresh = QPushButton("Refresh dashboard")
        refresh.clicked.connect(self.refresh_dashboard)
        layout.addWidget(refresh, alignment=Qt.AlignmentFlag.AlignRight)
        self.content.addWidget(page)

    def fill_table(self, widget, rows):
        widget.setRowCount(0)
        for row in rows:
            index = widget.rowCount()
            widget.insertRow(index)
            for col, value in enumerate(row):
                item = QTableWidgetItem("" if value is None else str(value))
                widget.setItem(index, col, item)

    def refresh_dashboard(self):
        if not self.conn or self.current_page != "Dashboard":
            return
        cur = None
        try:
            cur = self.get_cursor()
            for key, table in [("patients", "patients"), ("doctors", "doctors"),
                                ("appointments", "appointments"), ("payments", "payments")]:
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                self.stats[key].setText(str(cur.fetchone()[0]))
            cur.execute("""
                SELECT p.first_name || ' ' || p.last_name,
                       d.first_name || ' ' || d.last_name,
                       a.appointment_date::text || ' ' || a.appointment_time::text,
                       a.status
                FROM appointments a
                LEFT JOIN patients p ON p.patient_id = a.patient_id
                LEFT JOIN doctors d ON d.doctor_id = a.doctor_id
                ORDER BY a.appointment_date DESC, a.appointment_time DESC LIMIT 8
            """)
            self.fill_table(self.appointments_table, cur.fetchall())
            cur.execute("""
                SELECT first_name || ' ' || last_name, payment_reference,
                       amount, payment_status
                FROM payments ORDER BY payment_date DESC, payment_id DESC LIMIT 8
            """)
            self.fill_table(self.payments_table, cur.fetchall())
            self.conn.commit()
        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            QMessageBox.critical(self, "Dashboard error", str(exc))
        finally:
            if cur:
                cur.close()

    def build_data_page(self, name):
        spec = TABLES[name]
        page = QWidget()
        outer = QHBoxLayout(page)
        form_box = QGroupBox(f"{name} Details")
        form_box.setFixedWidth(300)
        form_layout = QVBoxLayout(form_box)
        form_widget = QWidget()
        form = QFormLayout(form_widget)
        self.forms[name] = {}
        self.selected_ids[name] = None
        for field, label in spec["fields"]:
            if field == "gender":
                widget = QComboBox()
                widget.addItems(["", "Male", "Female", "Other"])
            elif field == "status":
                widget = QComboBox()
                widget.addItems(["Scheduled", "Completed", "Cancelled"])
            elif field == "payment_method":
                widget = QComboBox()
                widget.addItems(["", "Cash", "Mobile Money", "Bank Transfer", "Card"])
            elif field == "payment_status":
                widget = QComboBox()
                widget.addItems(["Paid", "Pending", "Partially Paid", "Failed"])
            elif field == "payment_type":
                widget = QComboBox()
                widget.addItems(["", "Consultation", "Laboratory", "Medication", "Treatment", "Other"])
            else:
                widget = QLineEdit()
            self.forms[name][field] = widget
            form.addRow(label, widget)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(form_widget)
        form_layout.addWidget(scroll, 1)
        for text, color, handler in [
            ("Add Record", GREEN, self.add_record),
            ("Update Selected", BLUE, self.update_record),
            ("Delete Selected", "#c83e4d", self.delete_record),
            ("Clear Form", "#e8eef5", self.clear_form),
        ]:
            button = QPushButton(text)
            button.setStyleSheet(f"background:{color}; color:{TEXT if color == '#e8eef5' else 'white'};")
            button.clicked.connect(lambda checked=False, n=name, h=handler: h(n))
            form_layout.addWidget(button)
        outer.addWidget(form_box)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Search:"))
        search = QLineEdit()
        search.setPlaceholderText("Search records...")
        self.forms[name]["_search"] = search
        search_row.addWidget(search)
        search_button = QPushButton("Search")
        search_button.clicked.connect(lambda checked=False, n=name: self.load_table(n, self.forms[n]["_search"].text()))
        search_row.addWidget(search_button)
        show_all = QPushButton("Show All")
        show_all.setObjectName("Light")
        show_all.clicked.connect(lambda checked=False, n=name: self.load_table(n))
        search_row.addWidget(show_all)
        right_layout.addLayout(search_row)
        table = QTableWidget(0, len(spec["columns"]))
        table.setHorizontalHeaderLabels([c.replace("_", " ").title() for c in spec["columns"]])
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setStretchLastSection(True)
        table.itemSelectionChanged.connect(lambda n=name: self.select_row(n))
        self.forms[name]["_table"] = table
        right_layout.addWidget(table, 1)
        outer.addWidget(right, 1)
        self.content.addWidget(page)

    def load_table(self, name, search=""):
        if not self.conn:
            return
        spec = TABLES[name]
        cur = None
        try:
            cur = self.get_cursor()
            columns = spec["columns"]
            query = sql.SQL("SELECT {} FROM {}").format(
                sql.SQL(", ").join(map(sql.Identifier, columns)),
                sql.Identifier(spec["table"]))
            params = []
            if search.strip():
                conditions = [
                    sql.SQL("CAST({} AS TEXT) ILIKE %s").format(sql.Identifier(col))
                    for col in columns
                ]
                query += sql.SQL(" WHERE ") + sql.SQL(" OR ").join(conditions)
                params = [f"%{search.strip()}%" for _ in columns]
            query += sql.SQL(" ORDER BY {} DESC").format(sql.Identifier(spec["pk"]))
            cur.execute(query, params)
            rows = cur.fetchall()
            table = self.forms[name]["_table"]
            self.fill_table(table, rows)
            self.conn.commit()
        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            QMessageBox.critical(self, f"{name} error", str(exc))
        finally:
            if cur:
                cur.close()

    def get_form_values(self, name):
        spec = TABLES[name]
        values = {}
        for field, label in spec["fields"]:
            widget = self.forms[name][field]
            value = widget.currentText().strip() if isinstance(widget, QComboBox) else widget.text().strip()
            if field in spec["required"] and not value:
                raise ValueError(f"{label} is required.")
            values[field] = value or None
        if name == "Payments":
            if not values["payment_date"]:
                values["payment_date"] = date.today().isoformat()
            if not values["patient_id"]:
                values["patient_id"] = None
            try:
                amount = Decimal(values["amount"])
                if amount <= 0:
                    raise ValueError("Amount must be greater than zero.")
                values["amount"] = amount
            except (InvalidOperation, TypeError):
                raise ValueError("Enter a valid payment amount.")
            if values["payment_status"] is None:
                values["payment_status"] = "Paid"
        if name == "Appointments" and values["status"] is None:
            values["status"] = "Scheduled"
        return values

    def add_record(self, name):
        cur = None
        try:
            values = self.get_form_values(name)
            spec = TABLES[name]
            fields = list(values)
            cur = self.get_cursor()
            query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(spec["table"]),
                sql.SQL(", ").join(map(sql.Identifier, fields)),
                sql.SQL(", ").join(sql.Placeholder() for _ in fields))
            cur.execute(query, [values[field] for field in fields])
            self.conn.commit()
            self.clear_form(name)
            self.load_table(name)
            if self.current_page == "Dashboard":
                self.refresh_dashboard()
            QMessageBox.information(self, "Success", f"{name} record added successfully.")
        except ValueError as exc:
            QMessageBox.warning(self, "Check details", str(exc))
        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            QMessageBox.critical(self, "Database error", str(exc))
        finally:
            if cur:
                cur.close()

    def select_row(self, name):
        table = self.forms[name]["_table"]
        row = table.currentRow()
        if row < 0:
            return
        spec = TABLES[name]
        values = [table.item(row, col).text() if table.item(row, col) else ""
                  for col in range(table.columnCount())]
        self.selected_ids[name] = values[0]
        index = {column: pos for pos, column in enumerate(spec["columns"])}
        for field, label in spec["fields"]:
            widget = self.forms[name][field]
            value = values[index[field]]
            if isinstance(widget, QComboBox):
                widget.setCurrentText(value)
            else:
                widget.setText("" if value == "None" else value)

    def update_record(self, name):
        record_id = self.selected_ids.get(name)
        if not record_id:
            QMessageBox.warning(self, "Select record", "Select a record from the table first.")
            return
        cur = None
        try:
            values = self.get_form_values(name)
            spec = TABLES[name]
            fields = list(values)
            assignments = sql.SQL(", ").join(
                sql.SQL("{} = %s").format(sql.Identifier(field)) for field in fields)
            query = sql.SQL("UPDATE {} SET {} WHERE {} = %s").format(
                sql.Identifier(spec["table"]), assignments, sql.Identifier(spec["pk"]))
            cur = self.get_cursor()
            cur.execute(query, [values[field] for field in fields] + [record_id])
            self.conn.commit()
            self.clear_form(name)
            self.load_table(name)
            QMessageBox.information(self, "Updated", f"{name} record updated successfully.")
        except ValueError as exc:
            QMessageBox.warning(self, "Check details", str(exc))
        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            QMessageBox.critical(self, "Update error", str(exc))
        finally:
            if cur:
                cur.close()

    def delete_record(self, name):
        record_id = self.selected_ids.get(name)
        if not record_id:
            QMessageBox.warning(self, "Select record", "Select a record from the table first.")
            return
        answer = QMessageBox.question(self, "Confirm deletion",
            f"Are you sure you want to delete this {name.lower()} record?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        cur = None
        try:
            spec = TABLES[name]
            cur = self.get_cursor()
            query = sql.SQL("DELETE FROM {} WHERE {} = %s").format(
                sql.Identifier(spec["table"]), sql.Identifier(spec["pk"]))
            cur.execute(query, (record_id,))
            self.conn.commit()
            self.clear_form(name)
            self.load_table(name)
            QMessageBox.information(self, "Deleted", f"{name} record deleted successfully.")
        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            QMessageBox.critical(self, "Delete error", str(exc))
        finally:
            if cur:
                cur.close()

    def clear_form(self, name):
        if name not in self.forms:
            return
        for field, label in TABLES[name]["fields"]:
            widget = self.forms[name][field]
            if isinstance(widget, QComboBox):
                widget.setCurrentIndex(0)
            else:
                widget.clear()
        self.selected_ids[name] = None
        table = self.forms[name].get("_table")
        if table:
            table.clearSelection()

    def closeEvent(self, event):
        if self.conn and not self.conn.closed:
            self.conn.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ClinicApp()
    window.show()
    sys.exit(app.exec())
