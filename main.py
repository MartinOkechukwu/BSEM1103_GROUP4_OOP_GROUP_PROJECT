
import sys
from abc import ABC, abstractmethod
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import psycopg2
from psycopg2 import sql

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QStackedWidget, QLineEdit, QComboBox,
    QTableWidget, QTableWidgetItem, QMessageBox, QFormLayout,
    QGroupBox, QHeaderView, QAbstractItemView, QScrollArea
)

from config import DB_CONFIG


# ======================================================================
# STYLES (colours and Qt stylesheet)
# ======================================================================

BG = "#f3f7fc"
NAVY = "#102a43"
BLUE = "#0875d1"
GREEN = "#079b68"
PURPLE = "#6041c7"
WHITE = "#ffffff"
TEXT = "#17324d"
MUTED = "#718398"

STYLE = f"""
QWidget {{
    background: {BG};
    color: {TEXT};
    font-family: 'Segoe UI';
    font-size: 10pt;
}}

QFrame#Sidebar {{
    background-color: #0b1f33;
}}

QFrame#Sidebar QLabel {{
    background: transparent;
    color: #ffffff;
}}

QLabel#Brand {{
    background: transparent;
    color: #ffffff;
    font-size: 20pt;
    font-weight: bold;
}}

QLabel#Heading {{
    color: {NAVY};
    font-size: 19pt;
    font-weight: bold;
}}

QLabel#Muted {{
    color: {MUTED};
}}

QPushButton {{
    background: {BLUE};
    color: white;
    border: none;
    border-radius: 5px;
    padding: 9px 14px;
    font-weight: bold;
}}

QPushButton:hover {{
    background: #075fa8;
}}

QPushButton#Nav {{
    background: transparent;
    color: #ffffff;
    text-align: left;
    padding: 12px;
    font-weight: normal;
}}

QPushButton#Nav:hover {{
    background: #1c4c70;
}}

QPushButton#Light {{
    background: #e8eef5;
    color: {NAVY};
}}

QLineEdit, QComboBox {{
    background: white;
    border: 1px solid #cbd8e5;
    border-radius: 4px;
    padding: 7px;
}}

QTableWidget {{
    background: white;
    border: 1px solid #d5e3ef;
    gridline-color: #e5edf4;
}}

QHeaderView::section {{
    background: #e8f0f8;
    color: {NAVY};
    padding: 8px;
    font-weight: bold;
}}

QGroupBox {{
    background: white;
    border: 1px solid #d5e3ef;
    border-radius: 6px;
    margin-top: 10px;
    padding: 12px;
    font-weight: bold;
}}
"""


# ======================================================================
# MODELS (Entity classes: inheritance, polymorphism, encapsulation)
# ======================================================================

class ValidationError(ValueError):
    """Raised when an entity holds data that is not allowed."""


class FieldSpec:
    """Describes one editable field: its column name, label and choices."""

    def __init__(self, name, label, choices=None):
        self.__name = name
        self.__label = label
        self.__choices = tuple(choices) if choices else None

    @property
    def name(self):
        return self.__name

    @property
    def label(self):
        return self.__label

    @property
    def choices(self):
        return self.__choices

    @property
    def has_choices(self):
        return self.__choices is not None


class Entity(ABC):
    """Abstract parent of all database entities (base class)."""

    PAGE_NAME = ""
    TABLE = ""
    PK = ""
    FIELDS = ()
    COLUMNS = ()
    REQUIRED = ()

    def __init__(self, values=None, record=None):
        # Private data: other code cannot change these directly.
        self.__record = dict(record) if record else {}
        self.__values = {}

        source = self.__record if record else (values or {})
        for spec in self.FIELDS:
            self.__values[spec.name] = self.__clean(source.get(spec.name))

        self.__id = self.__record.get(self.PK)

    # ---------- encapsulated access ----------

    @staticmethod
    def __clean(raw):
        text = "" if raw is None else str(raw).strip()
        return text or None

    @property
    def id(self):
        return self.__id

    def get(self, field_name):
        return self.__values.get(field_name)

    def _set(self, field_name, value):
        """Protected: only the entity and its subclasses may change data."""
        self.__values[field_name] = value

    def display_row(self):
        """All columns of the saved record as text, for the table view."""
        return [
            "" if self.__record.get(column) is None
            else str(self.__record.get(column))
            for column in self.COLUMNS
        ]

    # ---------- creating objects ----------

    @classmethod
    def from_row(cls, row):
        """Build an object from one database row (tuple)."""
        return cls(record=dict(zip(cls.COLUMNS, row)))

    @classmethod
    def field_names(cls):
        return [spec.name for spec in cls.FIELDS]

    # ---------- behaviour that subclasses override ----------

    @abstractmethod
    def summary(self):
        """Short human readable description of this object."""

    def validate(self):
        """Common rule: required fields must be filled in."""
        for spec in self.FIELDS:
            if spec.name in self.REQUIRED and not self.get(spec.name):
                raise ValidationError(f"{spec.label} is required.")

    def _apply_defaults(self):
        """Hook: subclasses may fill in default values."""

    def to_db_values(self):
        """Return a clean dict ready to be saved (raises if invalid)."""
        self._apply_defaults()
        self.validate()
        return {spec.name: self.get(spec.name) for spec in self.FIELDS}

    # ---------- helpers shared by subclasses ----------

    @staticmethod
    def _parse_date(text, label):
        try:
            return datetime.strptime(text, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            raise ValidationError(f"{label} must be in YYYY-MM-DD format.")

    @staticmethod
    def _parse_time(text, label):
        for pattern in ("%H:%M", "%H:%M:%S"):
            try:
                return datetime.strptime(text, pattern).time()
            except (TypeError, ValueError):
                continue
        raise ValidationError(f"{label} must be in HH:MM format.")

    @staticmethod
    def _parse_id(text, label):
        try:
            number = int(text)
        except (TypeError, ValueError):
            raise ValidationError(f"{label} must be a whole number.")
        if number <= 0:
            raise ValidationError(f"{label} must be greater than zero.")
        return number

    def _check_email(self):
        email = self.get("email")
        if email:
            domain = email.split("@")[-1]
            if "@" not in email or "." not in domain:
                raise ValidationError("Enter a valid email address.")


class Patient(Entity):
    PAGE_NAME = "Patients"
    TABLE = "patients"
    PK = "patient_id"
    FIELDS = (
        FieldSpec("first_name", "First name"),
        FieldSpec("last_name", "Last name"),
        FieldSpec("date_of_birth", "Date of birth (YYYY-MM-DD)"),
        FieldSpec("gender", "Gender", ["", "Male", "Female", "Other"]),
        FieldSpec("phone", "Phone"),
        FieldSpec("email", "Email"),
        FieldSpec("address", "Address"),
        FieldSpec("blood_group", "Blood group"),
    )
    COLUMNS = (
        "patient_id", "first_name", "last_name", "date_of_birth",
        "gender", "phone", "email", "address", "blood_group",
        "registration_date",
    )
    REQUIRED = ("first_name", "last_name", "date_of_birth", "gender")

    def summary(self):
        return f"Patient {self.get('first_name')} {self.get('last_name')}"

    def validate(self):
        super().validate()
        birth = self._parse_date(
            self.get("date_of_birth"), "Date of birth"
        )
        if birth > date.today():
            raise ValidationError("Date of birth cannot be in the future.")
        self._check_email()


class Doctor(Entity):
    PAGE_NAME = "Doctors"
    TABLE = "doctors"
    PK = "doctor_id"
    FIELDS = (
        FieldSpec("first_name", "First name"),
        FieldSpec("last_name", "Last name"),
        FieldSpec("specialization", "Specialization"),
        FieldSpec("phone", "Phone"),
        FieldSpec("email", "Email"),
        FieldSpec("department", "Department"),
    )
    COLUMNS = (
        "doctor_id", "first_name", "last_name", "specialization",
        "phone", "email", "department",
    )
    REQUIRED = ("first_name", "last_name", "specialization")

    def summary(self):
        return (
            f"Dr. {self.get('first_name')} {self.get('last_name')} "
            f"({self.get('specialization')})"
        )

    def validate(self):
        super().validate()
        self._check_email()


class Appointment(Entity):
    PAGE_NAME = "Appointments"
    TABLE = "appointments"
    PK = "appointment_id"
    FIELDS = (
        FieldSpec("patient_id", "Patient ID"),
        FieldSpec("doctor_id", "Doctor ID"),
        FieldSpec("appointment_date", "Appointment date (YYYY-MM-DD)"),
        FieldSpec("appointment_time", "Appointment time (HH:MM)"),
        FieldSpec("reason", "Reason"),
        FieldSpec(
            "status", "Status", ["Scheduled", "Completed", "Cancelled"]
        ),
    )
    COLUMNS = (
        "appointment_id", "patient_id", "doctor_id", "appointment_date",
        "appointment_time", "reason", "status",
    )
    REQUIRED = (
        "patient_id", "doctor_id", "appointment_date", "appointment_time",
    )

    def summary(self):
        return (
            f"Appointment on {self.get('appointment_date')} "
            f"at {self.get('appointment_time')}"
        )

    def _apply_defaults(self):
        if not self.get("status"):
            self._set("status", "Scheduled")

    def validate(self):
        super().validate()
        self._parse_id(self.get("patient_id"), "Patient ID")
        self._parse_id(self.get("doctor_id"), "Doctor ID")
        self._parse_date(self.get("appointment_date"), "Appointment date")
        self._parse_time(self.get("appointment_time"), "Appointment time")


class MedicalRecord(Entity):
    PAGE_NAME = "Medical Records"
    TABLE = "medical_records"
    PK = "record_id"
    FIELDS = (
        FieldSpec("patient_id", "Patient ID"),
        FieldSpec("doctor_id", "Doctor ID"),
        FieldSpec("symptoms", "Symptoms"),
        FieldSpec("diagnosis", "Diagnosis"),
        FieldSpec("treatment", "Treatment"),
        FieldSpec("notes", "Notes"),
    )
    COLUMNS = (
        "record_id", "patient_id", "doctor_id", "record_date",
        "symptoms", "diagnosis", "treatment", "notes",
    )
    REQUIRED = ("patient_id", "doctor_id", "symptoms", "diagnosis")

    def summary(self):
        return f"Medical record for patient #{self.get('patient_id')}"

    def validate(self):
        super().validate()
        self._parse_id(self.get("patient_id"), "Patient ID")
        self._parse_id(self.get("doctor_id"), "Doctor ID")


class Prescription(Entity):
    PAGE_NAME = "Prescriptions"
    TABLE = "prescriptions"
    PK = "prescription_id"
    FIELDS = (
        FieldSpec("record_id", "Medical record ID"),
        FieldSpec("medication_name", "Medication name"),
        FieldSpec("dosage", "Dosage"),
        FieldSpec("frequency", "Frequency"),
        FieldSpec("duration", "Duration"),
    )
    COLUMNS = (
        "prescription_id", "record_id", "medication_name", "dosage",
        "frequency", "duration", "prescription_date",
    )
    REQUIRED = ("record_id", "medication_name", "dosage")

    def summary(self):
        return f"Prescription for {self.get('medication_name')}"

    def validate(self):
        super().validate()
        self._parse_id(self.get("record_id"), "Medical record ID")


class Payment(Entity):
    PAGE_NAME = "Payments"
    TABLE = "payments"
    PK = "payment_id"
    FIELDS = (
        FieldSpec("patient_id", "Patient ID"),
        FieldSpec("first_name", "First name"),
        FieldSpec("last_name", "Last name"),
        FieldSpec("payment_reference", "Payment reference"),
        FieldSpec("payment_date", "Payment date (YYYY-MM-DD)"),
        FieldSpec(
            "payment_type", "Payment type",
            ["", "Consultation", "Laboratory", "Medication",
             "Treatment", "Other"],
        ),
        FieldSpec("description", "Description"),
        FieldSpec("amount", "Amount"),
        FieldSpec(
            "payment_method", "Payment method",
            ["", "Cash", "Mobile Money", "Bank Transfer", "Card"],
        ),
        FieldSpec(
            "payment_status", "Payment status",
            ["Paid", "Pending", "Partially Paid", "Failed"],
        ),
    )
    COLUMNS = (
        "payment_id", "patient_id", "first_name", "last_name",
        "payment_reference", "payment_date", "payment_type",
        "description", "amount", "payment_method", "payment_status",
    )
    REQUIRED = (
        "first_name", "last_name", "payment_reference",
        "payment_type", "amount", "payment_method",
    )

    def summary(self):
        return f"Payment {self.get('payment_reference')}"

    def _apply_defaults(self):
        if not self.get("payment_date"):
            self._set("payment_date", date.today().isoformat())

    def __amount(self):
        try:
            amount = Decimal(self.get("amount"))
            if not amount.is_finite() or amount <= 0:
                raise ValidationError("Amount must be greater than zero.")
        except (InvalidOperation, TypeError):
            raise ValidationError("Enter a valid payment amount.")
        return amount

    def validate(self):
        super().validate()
        if self.get("patient_id"):
            self._parse_id(self.get("patient_id"), "Patient ID")
        self._parse_date(self.get("payment_date"), "Payment date")
        self.__amount()

    def to_db_values(self):
        values = super().to_db_values()
        values["amount"] = self.__amount()
        return values


# The order here is the order of the sidebar buttons.
ENTITY_CLASSES = (
    Patient, Doctor, Appointment, MedicalRecord, Prescription, Payment,
)

ENTITY_BY_PAGE = {cls.PAGE_NAME: cls for cls in ENTITY_CLASSES}



DASHBOARD = "Dashboard"


class User(ABC):
    ROLE = ""
    COLOR = BLUE
    DESCRIPTION = ""

    def __init__(self, can_edit=False):
        self.__can_edit = can_edit        # private: read via can_modify()

    @property
    def role(self):
        return self.ROLE

    def can_modify(self):
        """Only users created with can_edit=True may update or delete."""
        return self.__can_edit

    @abstractmethod
    def allowed_pages(self):
        """Names of the pages this role may open."""

    def can_access(self, page_name):
        return page_name in self.allowed_pages()

    def initial_page(self):
        return self.allowed_pages()[0]


class DoctorUser(User):
    ROLE = "Doctor"
    COLOR = BLUE
    DESCRIPTION = "View clinic information and\nwork with medical records."

    def allowed_pages(self):
        return ["Patients", "Doctors", "Appointments",
                "Medical Records", "Prescriptions"]

    def initial_page(self):
        return "Doctors"


class PatientUser(User):
    ROLE = "Patient"
    COLOR = GREEN
    DESCRIPTION = "View patient information\nand clinic records."

    def allowed_pages(self):
        return ["Patients"]


class AdminUser(User):
    ROLE = "Admin"
    COLOR = PURPLE
    DESCRIPTION = "Manage clinic records,\nincluding update and delete."

    def __init__(self):
        super().__init__(can_edit=True)

    def allowed_pages(self):
        return [DASHBOARD] + [cls.PAGE_NAME for cls in ENTITY_CLASSES]


ROLE_CLASSES = (DoctorUser, PatientUser, AdminUser)


def create_user(role):
    """Factory: build the right User object from a role name."""
    for cls in ROLE_CLASSES:
        if cls.ROLE == role:
            return cls()
    raise ValueError(f"Unknown role: {role}")


# ======================================================================
# DATABASE LAYER (Database, Repository, DashboardRepository)
# ======================================================================

class Database:
    def __init__(self, config):
        self.__config = dict(config)
        self.__conn = None
        self.__last_error = ""

    @property
    def last_error(self):
        return self.__last_error

    @property
    def is_connected(self):
        return self.__conn is not None and not self.__conn.closed

    def connect(self):
        try:
            self.__conn = psycopg2.connect(**self.__config)
            self.__conn.autocommit = False
            return True
        except Exception as exc:
            self.__conn = None
            self.__last_error = str(exc)
            return False

    def close(self):
        if self.is_connected:
            self.__conn.close()

    @contextmanager
    def transaction(self):
        """Yield a cursor; commit on success, roll back on any error."""
        if not self.is_connected:
            raise RuntimeError(
                "Database connection unavailable. Check config.py."
            )
        cur = self.__conn.cursor()
        try:
            yield cur
            self.__conn.commit()
        except Exception:
            self.__conn.rollback()
            raise
        finally:
            cur.close()


class Repository:
    """CRUD operations for one entity class (Patient, Doctor, ...)."""

    def __init__(self, db, entity_cls):
        self.__db = db
        self.__entity_cls = entity_cls

    def find_all(self, search_text=""):
        cls = self.__entity_cls
        columns = [sql.Identifier(c) for c in cls.COLUMNS]

        query = sql.SQL("SELECT {} FROM {}").format(
            sql.SQL(", ").join(columns), sql.Identifier(cls.TABLE)
        )
        params = []

        text = search_text.strip()
        if text:
            conditions = [
                sql.SQL("CAST({} AS TEXT) ILIKE %s").format(column)
                for column in columns
            ]
            query += sql.SQL(" WHERE ") + sql.SQL(" OR ").join(conditions)
            params = [f"%{text}%"] * len(columns)

        query += sql.SQL(" ORDER BY {} DESC").format(
            sql.Identifier(cls.PK)
        )

        with self.__db.transaction() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

        return [cls.from_row(row) for row in rows]

    def add(self, entity):
        values = entity.to_db_values()          # validates first
        fields = list(values)

        query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
            sql.Identifier(self.__entity_cls.TABLE),
            sql.SQL(", ").join(sql.Identifier(f) for f in fields),
            sql.SQL(", ").join(sql.Placeholder() for _ in fields),
        )
        with self.__db.transaction() as cur:
            cur.execute(query, [values[f] for f in fields])

    def update(self, entity_id, entity):
        values = entity.to_db_values()
        fields = list(values)

        query = sql.SQL("UPDATE {} SET {} WHERE {} = %s").format(
            sql.Identifier(self.__entity_cls.TABLE),
            sql.SQL(", ").join(
                sql.SQL("{} = %s").format(sql.Identifier(f))
                for f in fields
            ),
            sql.Identifier(self.__entity_cls.PK),
        )
        with self.__db.transaction() as cur:
            cur.execute(query, [values[f] for f in fields] + [entity_id])

    def delete(self, entity_id):
        query = sql.SQL("DELETE FROM {} WHERE {} = %s").format(
            sql.Identifier(self.__entity_cls.TABLE),
            sql.Identifier(self.__entity_cls.PK),
        )
        with self.__db.transaction() as cur:
            cur.execute(query, (entity_id,))


class DashboardRepository:
    COUNT_TABLES = ("patients", "doctors", "appointments", "payments")

    def __init__(self, db):
        self.__db = db

    def counts(self):
        result = {}
        with self.__db.transaction() as cur:
            for table in self.COUNT_TABLES:
                cur.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}").format(
                        sql.Identifier(table)
                    )
                )
                result[table] = cur.fetchone()[0]
        return result

    def recent_appointments(self, limit=8):
        with self.__db.transaction() as cur:
            cur.execute("""
                SELECT
                    p.first_name || ' ' || p.last_name,
                    d.first_name || ' ' || d.last_name,
                    a.appointment_date::text || ' ' ||
                    a.appointment_time::text,
                    a.status
                FROM appointments a
                LEFT JOIN patients p ON p.patient_id = a.patient_id
                LEFT JOIN doctors d ON d.doctor_id = a.doctor_id
                ORDER BY a.appointment_date DESC, a.appointment_time DESC
                LIMIT %s
            """, (limit,))
            return cur.fetchall()

    def recent_payments(self, limit=8):
        with self.__db.transaction() as cur:
            cur.execute("""
                SELECT
                    first_name || ' ' || last_name,
                    payment_reference,
                    amount,
                    payment_status
                FROM payments
                ORDER BY payment_date DESC, payment_id DESC
                LIMIT %s
            """, (limit,))
            return cur.fetchall()


# ======================================================================
# PAGES (BasePage, DashboardPage, DataPage, PageFactory)
# ======================================================================

class BasePage(QWidget):
    """Parent class of every page."""

    def __init__(self, db, user, parent=None):
        super().__init__(parent)
        self._db = db           # protected: for subclasses only
        self._user = user

    def page_title(self):
        raise NotImplementedError("Subclasses must provide a title.")

    def refresh(self):
        raise NotImplementedError("Subclasses must reload their data.")

    def _show_error(self, heading, exc):
        QMessageBox.critical(self, heading, str(exc))

    @staticmethod
    def _fill_table(table, rows):
        table.setRowCount(0)
        for row in rows:
            index = table.rowCount()
            table.insertRow(index)
            for col, value in enumerate(row):
                table.setItem(
                    index, col,
                    QTableWidgetItem("" if value is None else str(value)),
                )


class DashboardPage(BasePage):
    STAT_CARDS = (
        ("patients", "Total Patients"),
        ("doctors", "Doctors"),
        ("appointments", "Appointments"),
        ("payments", "Payments"),
    )

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.__repo = DashboardRepository(db)
        self.__stat_labels = {}
        self.__appointments_table = self.__make_table(
            ["Patient", "Doctor", "Appointment", "Status"]
        )
        self.__payments_table = self.__make_table(
            ["Patient", "Reference", "Amount", "Status"]
        )
        self.__build()
        self.refresh()

    def page_title(self):
        return DASHBOARD

    @staticmethod
    def __make_table(headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        return table

    def __build(self):
        layout = QVBoxLayout(self)

        heading = QLabel("Clinic Dashboard")
        heading.setObjectName("Heading")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Overview of clinic records."))

        cards = QHBoxLayout()
        for key, title in self.STAT_CARDS:
            group = QGroupBox(title)
            box = QVBoxLayout(group)
            value = QLabel("0")
            value.setStyleSheet(
                f"font-size:25pt;color:{BLUE};font-weight:bold;"
            )
            box.addWidget(value)
            self.__stat_labels[key] = value
            cards.addWidget(group)
        layout.addLayout(cards)

        tables = QHBoxLayout()
        for title, table in (
            ("Recent Appointments", self.__appointments_table),
            ("Recent Payments", self.__payments_table),
        ):
            group = QGroupBox(title)
            QVBoxLayout(group).addWidget(table)
            tables.addWidget(group)
        layout.addLayout(tables, 1)

        refresh = QPushButton("Refresh dashboard")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh, alignment=Qt.AlignmentFlag.AlignRight)

    def refresh(self):
        if not self._db.is_connected:
            return
        try:
            for key, count in self.__repo.counts().items():
                self.__stat_labels[key].setText(str(count))
            self._fill_table(
                self.__appointments_table, self.__repo.recent_appointments()
            )
            self._fill_table(
                self.__payments_table, self.__repo.recent_payments()
            )
        except Exception as exc:
            self._show_error("Dashboard Error", exc)


class DataPage(BasePage):
    """Add / search / (admin) update / delete page for one Entity class."""

    def __init__(self, db, user, entity_cls, parent=None):
        super().__init__(db, user, parent)
        self.__entity_cls = entity_cls
        self.__repo = Repository(db, entity_cls)
        self.__inputs = {}          # field name -> QLineEdit / QComboBox
        self.__entities = []        # objects currently shown in the table
        self.__selected = None      # entity picked in the table
        self.__search = QLineEdit()
        self.__table = QTableWidget(0, len(entity_cls.COLUMNS))
        self.__build()
        self.refresh()

    def page_title(self):
        return self.__entity_cls.PAGE_NAME

    # ---------- building the screen ----------

    def __build(self):
        outer = QHBoxLayout(self)
        outer.addWidget(self.__build_form_box())
        outer.addWidget(self.__build_table_area(), 1)

    def __build_form_box(self):
        name = self.__entity_cls.PAGE_NAME
        box = QGroupBox(f"{name} Details")
        box.setFixedWidth(310)
        layout = QVBoxLayout(box)

        form_widget = QWidget()
        form = QFormLayout(form_widget)

        for spec in self.__entity_cls.FIELDS:
            if spec.has_choices:
                widget = QComboBox()
                widget.addItems(spec.choices)
            else:
                widget = QLineEdit()
            self.__inputs[spec.name] = widget
            form.addRow(spec.label, widget)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(form_widget)
        layout.addWidget(scroll, 1)

        self.__add_button(layout, "Add Record", GREEN, self.__add_record)

        # Only users whose can_modify() is True get these buttons.
        if self._user.can_modify():
            self.__add_button(
                layout, "Update Selected", BLUE, self.__update_record
            )
            self.__add_button(
                layout, "Delete Selected", "#c83e4d", self.__delete_record
            )

        clear = QPushButton("Clear Form")
        clear.setObjectName("Light")
        clear.clicked.connect(self.__clear_form)
        layout.addWidget(clear)
        return box

    @staticmethod
    def __add_button(layout, text, color, handler):
        button = QPushButton(text)
        button.setStyleSheet(f"background:{color};color:white;")
        button.clicked.connect(handler)
        layout.addWidget(button)

    def __build_table_area(self):
        area = QWidget()
        layout = QVBoxLayout(area)

        row = QHBoxLayout()
        row.addWidget(QLabel("Search:"))
        self.__search.setPlaceholderText("Search records...")
        row.addWidget(self.__search)

        search_button = QPushButton("Search")
        search_button.clicked.connect(
            lambda: self.__load(self.__search.text())
        )
        row.addWidget(search_button)

        show_all = QPushButton("Show All")
        show_all.setObjectName("Light")
        show_all.clicked.connect(self.refresh)
        row.addWidget(show_all)
        layout.addLayout(row)

        table = self.__table
        table.setHorizontalHeaderLabels([
            column.replace("_", " ").title()
            for column in self.__entity_cls.COLUMNS
        ])
        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        table.horizontalHeader().setStretchLastSection(True)
        table.itemSelectionChanged.connect(self.__select_row)
        layout.addWidget(table, 1)
        return area

    # ---------- loading data ----------

    def refresh(self):
        self.__search.clear()
        self.__load("")

    def __load(self, search_text):
        if not self._db.is_connected:
            return
        try:
            self.__entities = self.__repo.find_all(search_text)
        except Exception as exc:
            self._show_error(f"{self.page_title()} Error", exc)
            return
        self.__selected = None
        self._fill_table(
            self.__table, [e.display_row() for e in self.__entities]
        )

    # ---------- form helpers ----------

    def __read_form(self):
        """Turn what the user typed into an entity object."""
        values = {}
        for name, widget in self.__inputs.items():
            if isinstance(widget, QComboBox):
                values[name] = widget.currentText()
            else:
                values[name] = widget.text()
        return self.__entity_cls(values)

    def __clear_form(self):
        for widget in self.__inputs.values():
            if isinstance(widget, QComboBox):
                widget.setCurrentIndex(0)
            else:
                widget.clear()
        self.__selected = None
        self.__table.clearSelection()

    def __select_row(self):
        row = self.__table.currentRow()
        if row < 0 or row >= len(self.__entities):
            return
        entity = self.__entities[row]
        self.__selected = entity
        for name, widget in self.__inputs.items():
            value = entity.get(name) or ""
            if isinstance(widget, QComboBox):
                widget.setCurrentText(value)
            else:
                widget.setText(value)

    # ---------- actions ----------

    def __run(self, action, title, done_text, error_title):
        """Run a save action and show the matching message boxes."""
        try:
            action()
        except ValidationError as exc:
            QMessageBox.warning(self, "Check Details", str(exc))
            return
        except Exception as exc:
            self._show_error(error_title, exc)
            return
        self.__clear_form()
        self.refresh()
        QMessageBox.information(self, title, done_text)

    def __add_record(self):
        entity = self.__read_form()
        self.__run(
            lambda: self.__repo.add(entity),
            "Success", f"{entity.summary()} added successfully.",
            "Database Error",
        )

    def __require_edit_and_selection(self):
        if not self._user.can_modify():
            QMessageBox.warning(
                self, "Access Denied", "Only Admin can change records."
            )
            return False
        if self.__selected is None:
            QMessageBox.warning(
                self, "Select Record",
                "Select a record from the table first.",
            )
            return False
        return True

    def __update_record(self):
        if not self.__require_edit_and_selection():
            return
        record_id = self.__selected.id
        entity = self.__read_form()
        self.__run(
            lambda: self.__repo.update(record_id, entity),
            "Updated", f"{entity.summary()} updated successfully.",
            "Update Error",
        )

    def __delete_record(self):
        if not self.__require_edit_and_selection():
            return
        selected = self.__selected
        answer = QMessageBox.question(
            self, "Confirm Deletion",
            f"Are you sure you want to delete this record?\n\n"
            f"{selected.summary()}",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.__run(
            lambda: self.__repo.delete(selected.id),
            "Deleted", f"{selected.summary()} deleted successfully.",
            "Delete Error",
        )


class PageFactory:
    """Creates the right page object for a page name."""

    @staticmethod
    def create(name, db, user):
        if name == DASHBOARD:
            return DashboardPage(db, user)
        return DataPage(db, user, ENTITY_BY_PAGE[name])


# ======================================================================
# WINDOWS (WelcomePage, Workspace, MainWindow)
# ======================================================================

APP_TITLE = "Community Health Clinic Management System"


def make_sidebar(width):
    sidebar = QFrame()
    sidebar.setObjectName("Sidebar")
    sidebar.setFixedWidth(width)
    return sidebar


class WelcomePage(QWidget):
    """Role selection screen. Emits role_selected("Admin") etc."""

    role_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.__build_sidebar())
        layout.addWidget(self.__build_main(), 1)

    @staticmethod
    def __build_sidebar():
        sidebar = make_sidebar(280)
        side = QVBoxLayout(sidebar)

        brand = QLabel("♥  HealthCare Plus")
        brand.setObjectName("Brand")
        side.addWidget(brand)

        tagline = QLabel("Better Care. Healthier Lives.")
        tagline.setStyleSheet(
            "background: transparent; color: #65c7ff;"
            "font-size: 11pt; font-weight: bold;"
        )
        side.addWidget(tagline)
        side.addSpacing(25)

        for title, description in [
            ("Home", "Welcome to our clinic"),
            ("About Us", "Community healthcare"),
            ("Services", "Care and treatment"),
            ("Contact", "Get in touch"),
        ]:
            item = QLabel(f"{title}\n{description}")
            item.setStyleSheet(
                "background: transparent; color: #ffffff;"
                "font-size: 11pt; font-weight: 500; padding: 12px;"
            )
            side.addWidget(item)

        side.addStretch()
        bottom = QLabel("Quality healthcare\nfor a healthier tomorrow.")
        bottom.setStyleSheet(
            "background: transparent; color: #dceaf7;"
            "font-size: 10pt; font-weight: bold;"
        )
        side.addWidget(bottom)
        return sidebar

    def __build_main(self):
        main = QWidget()
        layout = QVBoxLayout(main)
        layout.setContentsMargins(35, 30, 35, 25)

        layout.addWidget(QLabel(
            date.today().strftime("%a, %d %b %Y"),
            alignment=Qt.AlignmentFlag.AlignRight,
        ))
        layout.addStretch()

        heart = QLabel("♥", alignment=Qt.AlignmentFlag.AlignCenter)
        heart.setStyleSheet(f"color:{BLUE};font-size:42pt;font-weight:bold;")
        layout.addWidget(heart)

        welcome = QLabel(
            "Welcome to HealthCare Plus",
            alignment=Qt.AlignmentFlag.AlignCenter,
        )
        welcome.setObjectName("Heading")
        layout.addWidget(welcome)

        message = QLabel(
            "Choose your role to continue.\n"
            "Only Admin can update and delete records.",
            alignment=Qt.AlignmentFlag.AlignCenter,
        )
        message.setObjectName("Muted")
        layout.addWidget(message)

        cards = QHBoxLayout()
        # Every role class describes itself; no per-role if/else needed.
        for role_cls in ROLE_CLASSES:
            card = QGroupBox(role_cls.ROLE)
            card_layout = QVBoxLayout(card)
            card_layout.addWidget(QLabel(
                role_cls.DESCRIPTION,
                alignment=Qt.AlignmentFlag.AlignCenter,
            ))
            button = QPushButton(f"Continue as {role_cls.ROLE}  →")
            button.setStyleSheet(f"background:{role_cls.COLOR};")
            button.clicked.connect(
                lambda checked=False, role=role_cls.ROLE:
                self.role_selected.emit(role)
            )
            card_layout.addWidget(button)
            cards.addWidget(card)
        layout.addLayout(cards)
        layout.addStretch()

        footer = QLabel(
            "© 2026 HealthCare Plus. Community Health Clinic.",
            alignment=Qt.AlignmentFlag.AlignCenter,
        )
        footer.setObjectName("Muted")
        layout.addWidget(footer)
        return main


class Workspace(QWidget):
    """Sidebar + header + content area for one logged-in user."""

    back_requested = pyqtSignal()

    def __init__(self, db, user, parent=None):
        super().__init__(parent)
        self.__db = db
        self.__user = user
        self.__page_heading = QLabel(DASHBOARD)
        self.__content = QStackedWidget()
        self.__status = QLabel()

        shell = QHBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.addWidget(self.__build_sidebar())
        shell.addWidget(self.__build_main(), 1)

        self.__status.setText(
            "Connected to PostgreSQL" if db.is_connected
            else "Not connected. Check config.py."
        )
        self.show_page(user.initial_page())

    def __build_sidebar(self):
        sidebar = make_sidebar(235)
        side = QVBoxLayout(sidebar)

        brand = QLabel("♥ HealthCare Plus")
        brand.setObjectName("Brand")
        brand.setStyleSheet(
            "background: transparent; color: white;"
            "font-size: 17pt; font-weight: bold;"
        )
        side.addWidget(brand)

        sub = QLabel("COMMUNITY CLINIC")
        sub.setStyleSheet(
            "background: transparent; color: #65c7ff;"
            "font-size: 9pt; font-weight: bold;"
        )
        side.addWidget(sub)
        side.addSpacing(18)

        for name in self.__user.allowed_pages():
            button = QPushButton("   " + name)
            button.setObjectName("Nav")
            button.clicked.connect(
                lambda checked=False, page=name: self.show_page(page)
            )
            side.addWidget(button)

        side.addStretch()

        role_label = QLabel(f"Current role: {self.__user.role}")
        role_label.setStyleSheet(
            "background: transparent; color: #dceaf7; font-weight: bold;"
        )
        side.addWidget(role_label)

        back = QPushButton("← Back to welcome")
        back.setObjectName("Nav")
        back.clicked.connect(self.back_requested.emit)
        side.addWidget(back)
        return sidebar

    def __build_main(self):
        main = QWidget()
        layout = QVBoxLayout(main)
        layout.setContentsMargins(18, 12, 18, 12)

        top = QHBoxLayout()
        change = QPushButton("← Change role")
        change.setObjectName("Light")
        change.clicked.connect(self.back_requested.emit)
        top.addWidget(change)

        self.__page_heading.setObjectName("Heading")
        top.addWidget(self.__page_heading)
        top.addStretch()
        top.addWidget(QLabel(
            f"{date.today():%d %B %Y} | {self.__user.role}"
        ))
        layout.addLayout(top)

        layout.addWidget(self.__content, 1)

        self.__status.setStyleSheet("background:#e7edf4;padding:7px;")
        layout.addWidget(self.__status)
        return main

    def show_page(self, name):
        if not self.__user.can_access(name):
            QMessageBox.warning(
                self, "Access Restricted",
                f"The {self.__user.role} role cannot access {name}.",
            )
            return

        while self.__content.count():
            old = self.__content.widget(0)
            self.__content.removeWidget(old)
            old.deleteLater()

        page = PageFactory.create(name, self.__db, self.__user)
        self.__page_heading.setText(page.page_title())
        self.__content.addWidget(page)
        self.__content.setCurrentWidget(page)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1450, 900)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(STYLE)

        self.__db = Database(DB_CONFIG)
        if not self.__db.connect():
            QMessageBox.critical(
                self, "Database Connection Error",
                f"Could not connect to PostgreSQL.\n\n"
                f"{self.__db.last_error}",
            )

        self.__stack = QStackedWidget()
        self.setCentralWidget(self.__stack)
        self.__show_welcome()

    def __set_page(self, page):
        while self.__stack.count():
            old = self.__stack.widget(0)
            self.__stack.removeWidget(old)
            old.deleteLater()
        self.__stack.addWidget(page)
        self.__stack.setCurrentWidget(page)

    def __show_welcome(self):
        welcome = WelcomePage()
        welcome.role_selected.connect(self.__enter_system)
        self.__set_page(welcome)

    def __enter_system(self, role):
        workspace = Workspace(self.__db, create_user(role))
        workspace.back_requested.connect(self.__show_welcome)
        self.__set_page(workspace)

    def closeEvent(self, event):
        self.__db.close()
        event.accept()


# ======================================================================
# ENTRY POINT
# ======================================================================

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()