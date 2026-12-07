import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from decimal import Decimal, InvalidOperation

import psycopg2
from psycopg2 import sql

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


# Database tables and their fields
TABLES = {
    "Patients": {
        "table": "patients",
        "pk": "patient_id",
        "fields": [
            ("first_name", "First name"),
            ("last_name", "Last name"),
            ("date_of_birth", "Date of birth (YYYY-MM-DD)"),
            ("gender", "Gender"),
            ("phone", "Phone"),
            ("email", "Email"),
            ("address", "Address"),
            ("blood_group", "Blood group"),
        ],
        "columns": [
            "patient_id", "first_name", "last_name",
            "date_of_birth", "gender", "phone", "email",
            "address", "blood_group", "registration_date"
        ],
        "required": [
            "first_name", "last_name", "date_of_birth", "gender"
        ],
    },

    "Doctors": {
        "table": "doctors",
        "pk": "doctor_id",
        "fields": [
            ("first_name", "First name"),
            ("last_name", "Last name"),
            ("specialization", "Specialization"),
            ("phone", "Phone"),
            ("email", "Email"),
            ("department", "Department"),
        ],
        "columns": [
            "doctor_id", "first_name", "last_name",
            "specialization", "phone", "email", "department"
        ],
        "required": ["first_name", "last_name", "specialization"],
    },

    "Appointments": {
        "table": "appointments",
        "pk": "appointment_id",
        "fields": [
            ("patient_id", "Patient ID"),
            ("doctor_id", "Doctor ID"),
            ("appointment_date", "Appointment date (YYYY-MM-DD)"),
            ("appointment_time", "Appointment time (HH:MM)"),
            ("reason", "Reason"),
            ("status", "Status"),
        ],
        "columns": [
            "appointment_id", "patient_id", "doctor_id",
            "appointment_date", "appointment_time", "reason", "status"
        ],
        "required": [
            "patient_id", "doctor_id",
            "appointment_date", "appointment_time"
        ],
    },

    "Medical Records": {
        "table": "medical_records",
        "pk": "record_id",
        "fields": [
            ("patient_id", "Patient ID"),
            ("doctor_id", "Doctor ID"),
            ("symptoms", "Symptoms"),
            ("diagnosis", "Diagnosis"),
            ("treatment", "Treatment"),
            ("notes", "Notes"),
        ],
        "columns": [
            "record_id", "patient_id", "doctor_id", "record_date",
            "symptoms", "diagnosis", "treatment", "notes"
        ],
        "required": [
            "patient_id", "doctor_id", "symptoms", "diagnosis"
        ],
    },

    "Prescriptions": {
        "table": "prescriptions",
        "pk": "prescription_id",
        "fields": [
            ("record_id", "Medical record ID"),
            ("medication_name", "Medication name"),
            ("dosage", "Dosage"),
            ("frequency", "Frequency"),
            ("duration", "Duration"),
        ],
        "columns": [
            "prescription_id", "record_id", "medication_name",
            "dosage", "frequency", "duration", "prescription_date"
        ],
        "required": ["record_id", "medication_name", "dosage"],
    },

    "Payments": {
        "table": "payments",
        "pk": "payment_id",
        "fields": [
            ("patient_id", "Patient ID"),
            ("first_name", "First name"),
            ("last_name", "Last name"),
            ("payment_reference", "Payment reference"),
            ("payment_date", "Payment date (YYYY-MM-DD)"),
            ("payment_type", "Payment type"),
            ("description", "Description"),
            ("amount", "Amount"),
            ("payment_method", "Payment method"),
            ("payment_status", "Payment status"),
        ],
        "columns": [
            "payment_id", "patient_id", "first_name", "last_name",
            "payment_reference", "payment_date", "payment_type",
            "description", "amount", "payment_method", "payment_status"
        ],
        "required": [
            "first_name", "last_name", "payment_reference",
            "payment_type", "amount", "payment_method"
        ],
    },
}


class ClinicApp:

    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1450x900")
        self.root.minsize(1100, 700)
        self.root.configure(bg=BG)

        self.conn = None
        self.current_role = "Admin"
        self.current_page = None

        self.forms = {}
        self.selected_ids = {}
        self.page_frames = {}
        self.stats = {}

        self.setup_styles()
        self.connect_database()
        self.show_welcome_screen()

    

    def connect_database(self):
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            self.conn.autocommit = False
        except Exception as exc:
            self.conn = None
            messagebox.showerror(
                "Database connection error",
                f"Could not connect to PostgreSQL.\n\n{exc}"
            )

    def get_cursor(self):
        if self.conn is None or self.conn.closed:
            raise RuntimeError(
                "Database connection is not available. "
                "Check config.py and restart the application."
            )
        return self.conn.cursor()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=WHITE,
            foreground=TEXT,
            rowheight=32,
            fieldbackground=WHITE,
            font=("Segoe UI", 9)
        )

        style.configure(
            "Treeview.Heading",
            background="#e8f0f8",
            foreground=NAVY,
            font=("Segoe UI", 9, "bold"),
            padding=9
        )

        style.map(
            "Treeview",
            background=[("selected", "#cce5ff")],
            foreground=[("selected", NAVY)]
        )

    

    def show_welcome_screen(self):
        self.clear_window()

        self.root.configure(bg=BG)

        sidebar = tk.Frame(self.root, bg=NAVY, width=270)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="♥  HealthCare Plus",
            bg=NAVY,
            fg="white",
            font=("Segoe UI", 19, "bold")
        ).pack(anchor="w", padx=20, pady=(30, 5))

        tk.Label(
            sidebar,
            text="Better Care. Healthier Lives.",
            bg=NAVY,
            fg="#8ecbff",
            font=("Segoe UI", 10)
        ).pack(anchor="w", padx=24)

        for item, symbol in [
            ("Home", "⌂"),
            ("About Us", "ⓘ"),
            ("Services", "✚"),
            ("Contact", "☎")
        ]:
            tk.Label(
                sidebar,
                text=f"   {symbol}    {item}",
                bg=NAVY,
                fg="#d7e5f2",
                font=("Segoe UI", 12),
                anchor="w",
                padx=15,
                pady=17
            ).pack(fill="x", padx=10, pady=3)

        tk.Label(
            sidebar,
            text="Quality healthcare\nfor a healthier\ntomorrow.",
            bg=NAVY,
            fg="#b8cadd",
            font=("Segoe UI", 11),
            justify="left"
        ).pack(side="bottom", anchor="w", padx=25, pady=35)

        main = tk.Frame(self.root, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        top = tk.Frame(main, bg=WHITE, height=75)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top,
            text=date.today().strftime("%a, %d %b %Y"),
            bg=WHITE,
            fg=NAVY,
            font=("Segoe UI", 10)
        ).pack(side="right", padx=35, pady=25)

        content = tk.Frame(main, bg=BG)
        content.pack(fill="both", expand=True)

        tk.Label(
            content,
            text="♥",
            bg=BG,
            fg=BLUE,
            font=("Segoe UI", 42, "bold")
        ).pack(pady=(10, 0))

        tk.Label(
            content,
            text="Welcome to HealthCare Plus",
            bg=BG,
            fg="#0b3261",
            font=("Segoe UI", 25, "bold")
        ).pack(pady=(0, 5))

        tk.Label(
            content,
            text=(
                "Access your account to manage appointments, view records\n"
                "and more. Please select your role to continue."
            ),
            bg=BG,
            fg="#45627f",
            font=("Segoe UI", 11),
            justify="center"
        ).pack(pady=(0, 14))

        cards = tk.Frame(content, bg=BG)
        cards.pack(fill="x", padx=45)

        self.create_role_card(
            cards, "Doctor",
            "Login to access your patients,\nmanage appointments and\nmedical records.",
            BLUE, "#e9f4ff", "Doctor"
        )

        self.create_role_card(
            cards, "Patient",
            "Login to book appointments,\nview your medical records\nand check results.",
            GREEN, "#eafaf2", "Patient"
        )

        self.create_role_card(
            cards, "Admin",
            "Login to manage users,\nappointments, reports and\nsystem settings.",
            PURPLE, "#f1edff", "Admin"
        )

        tk.Label(
            content,
            text="© 2026 HealthCare Plus. Community Health Clinic.",
            bg=BG,
            fg="#526a83",
            font=("Segoe UI", 9)
        ).pack(side="bottom", pady=10)

    def create_role_card(self, parent, title, description, color, card_bg, role):
        card = tk.Frame(
            parent,
            bg=card_bg,
            highlightbackground="#d5e3ef",
            highlightthickness=1,
            padx=15,
            pady=12
        )
        card.pack(side="left", fill="both", expand=True, padx=10)

        symbol = {"Doctor": "✚", "Patient": "●", "Admin": "⚙"}[title]

        tk.Label(
            card,
            text=symbol,
            bg=card_bg,
            fg=color,
            font=("Segoe UI", 30, "bold")
        ).pack(pady=(0, 5))

        tk.Label(
            card,
            text=title,
            bg=card_bg,
            fg=color,
            font=("Segoe UI", 18, "bold")
        ).pack()

        tk.Label(
            card,
            text=description,
            bg=card_bg,
            fg=NAVY,
            font=("Segoe UI", 9),
            justify="center"
        ).pack(pady=8)

        tk.Button(
            card,
            text="Login   →",
            bg=color,
            fg=WHITE,
            activebackground=color,
            activeforeground=WHITE,
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 11, "bold"),
            padx=20,
            pady=8,
            command=lambda: self.enter_system(role)
        ).pack(fill="x", pady=(3, 0))

    def enter_system(self, role):
        # Role selection is a welcome-screen navigation choice.
        # Actual account authentication requires a users/login table.
        self.current_role = role
        self.build_main_system()

  

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def build_main_system(self):
        self.clear_window()
        self.root.configure(bg=BG)

        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=NAVY, width=225)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="♥  HealthCare Plus",
            bg=NAVY,
            fg=WHITE,
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w", padx=17, pady=(25, 4))

        tk.Label(
            sidebar,
            text="COMMUNITY CLINIC",
            bg=NAVY,
            fg="#8eb5d4",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=22, pady=(0, 25))

    
        all_navigation = [
            ("Dashboard", "Dashboard"),
            ("Patients", "Patients"),
            ("Doctors", "Doctors"),
            ("Appointments", "Appointments"),
            ("Medical Records", "Medical Records"),
            ("Prescriptions", "Prescriptions"),
            ("Payments", "Payments"),
        ]

        if self.current_role == "Patient":
            allowed_pages = ["Patients"]
        elif self.current_role == "Doctor":
            allowed_pages = [
                "Doctors", "Patients", "Appointments", "Prescriptions"
            ]
        else:  # Admin can access every page.
            allowed_pages = [page for label, page in all_navigation]

        navigation = [
            (label, page)
            for label, page in all_navigation
            if page in allowed_pages
        ]

        for label, page in navigation:
            tk.Button(
                sidebar,
                text="   " + label,
                anchor="w",
                bg=NAVY,
                fg="#d9e7f3",
                activebackground="#1c4c70",
                activeforeground=WHITE,
                relief="flat",
                bd=0,
                font=("Segoe UI", 10),
                padx=10,
                pady=12,
                cursor="hand2",
                command=lambda p=page: self.show_page(p)
            ).pack(fill="x", padx=10, pady=2)

        tk.Frame(sidebar, bg="#31516b", height=1).pack(
            fill="x", padx=18, pady=(20, 12)
        )

        tk.Label(
            sidebar,
            text=f"Signed in as: {self.current_role}",
            bg=NAVY,
            fg="#a9c1d5",
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=20, pady=5)

        tk.Button(
            sidebar,
            text="←  Back to welcome",
            bg=NAVY,
            fg="white",
            relief="flat",
            anchor="w",
            padx=20,
            pady=12,
            command=self.show_welcome_screen
        ).pack(side="bottom", fill="x", pady=15)

        main = tk.Frame(shell, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        top = tk.Frame(main, bg=WHITE, height=70)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Button(
            top,
            text="← Change role",
            bg="#e8f0f8",
            fg=NAVY,
            activebackground="#d5e5f3",
            activeforeground=NAVY,
            relief="flat",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=9,
            cursor="hand2",
            command=self.show_welcome_screen
        ).pack(side="left", padx=(18, 10))

        self.page_heading = tk.Label(
            top,
            text="Dashboard",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 18, "bold")
        )
        self.page_heading.pack(side="left", padx=10)

        tk.Label(
            top,
            text=f"{date.today().strftime('%d %B %Y')}   |   {self.current_role}",
            bg=WHITE,
            fg=MUTED,
            font=("Segoe UI", 10)
        ).pack(side="right", padx=25)

        self.content = tk.Frame(main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=18, pady=15)

        self.status = tk.StringVar(value="Connecting to database...")
        tk.Label(
            main,
            textvariable=self.status,
            bg="#e7edf4",
            fg="#31475b",
            anchor="w",
            padx=12,
            pady=7
        ).pack(side="bottom", fill="x")

        
        if self.current_role == "Patient":
            first_page = "Patients"
        elif self.current_role == "Doctor":
            first_page = "Doctors"
        else:
            first_page = "Dashboard"

        self.show_page(first_page)

        if self.conn:
            self.status.set("Connected to PostgreSQL")
        else:
            self.status.set("Not connected. Check config.py.")

    

    def show_page(self, name):
        # Enforce role permissions even if show_page is called directly.
        if self.current_role == "Patient":
            allowed_pages = ["Patients"]
        elif self.current_role == "Doctor":
            allowed_pages = [
                "Doctors", "Patients", "Appointments", "Prescriptions"
            ]
        else:
            allowed_pages = ["Dashboard"] + list(TABLES.keys())

        if name not in allowed_pages:
            messagebox.showwarning(
                "Access restricted",
                f"The {self.current_role} role cannot access {name}."
            )
            return

        self.current_page = name
        self.page_heading.config(text=name)

        for frame in self.content.winfo_children():
            frame.destroy()

        if name == "Dashboard":
            self.build_dashboard()
        elif name in TABLES:
            self.build_data_page(name)
        else:
            return

        if name == "Dashboard":
            self.refresh_dashboard()
        elif name in TABLES:
            self.load_table(name)



    def build_dashboard(self):
        tk.Label(
            self.content,
            text="Good day, Clinic Team",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 22, "bold")
        ).pack(anchor="w")

        tk.Label(
            self.content,
            text="Here is the latest overview of your clinic.",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(3, 18))

        cards = tk.Frame(self.content, bg=BG)
        cards.pack(fill="x")

        self.stats = {}

        specifications = [
            ("patients", "Total Patients", "#e7f1ff", BLUE, "●"),
            ("doctors", "Doctors", "#e6f7f1", GREEN, "✚"),
            ("appointments", "Appointments", "#fff3df", "#c17a17", "▣"),
            ("payments", "Payments", "#f0eaff", PURPLE, "$"),
        ]

        for index, (key, title, card_bg, color, symbol) in enumerate(specifications):
            card = tk.Frame(
                cards,
                bg=WHITE,
                padx=18,
                pady=17,
                highlightbackground="#e0e8f0",
                highlightthickness=1
            )
            card.grid(row=0, column=index, sticky="nsew",
                      padx=(0 if index == 0 else 10, 0))
            cards.columnconfigure(index, weight=1)

            tk.Label(
                card,
                text=symbol,
                bg=card_bg,
                fg=color,
                font=("Segoe UI", 17, "bold"),
                width=3
            ).pack(anchor="w")

            tk.Label(
                card,
                text=title,
                bg=WHITE,
                fg=MUTED,
                font=("Segoe UI", 9)
            ).pack(anchor="w", pady=(12, 2))

            value = tk.Label(
                card,
                text="0",
                bg=WHITE,
                fg=TEXT,
                font=("Segoe UI", 25, "bold")
            )
            value.pack(anchor="w")

            self.stats[key] = value

       
        lower = tk.Frame(self.content, bg=BG)
        lower.pack(fill="both", expand=True, pady=(20, 0))

        left = tk.Frame(
            lower,
            bg=WHITE,
            padx=15,
            pady=15,
            highlightbackground="#e0e8f0",
            highlightthickness=1
        )
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(
            left,
            text="Recent Appointments",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 12))

        self.appointments_tree = ttk.Treeview(
            left,
            columns=("patient", "doctor", "date", "status"),
            show="headings",
            height=8
        )

        for col, heading in [
            ("patient", "Patient"),
            ("doctor", "Doctor"),
            ("date", "Appointment"),
            ("status", "Status")
        ]:
            self.appointments_tree.heading(col, text=heading)
            self.appointments_tree.column(col, width=130)

        self.appointments_tree.pack(fill="both", expand=True)

        right = tk.Frame(
            lower,
            bg=WHITE,
            padx=15,
            pady=15,
            highlightbackground="#e0e8f0",
            highlightthickness=1
        )
        right.pack(side="left", fill="both", expand=True)

        tk.Label(
            right,
            text="Recent Payments",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 12))

        self.payments_tree = ttk.Treeview(
            right,
            columns=("patient", "reference", "amount", "status"),
            show="headings",
            height=8
        )

        for col, heading in [
            ("patient", "Patient"),
            ("reference", "Reference"),
            ("amount", "Amount"),
            ("status", "Status")
        ]:
            self.payments_tree.heading(col, text=heading)
            self.payments_tree.column(col, width=120)

        self.payments_tree.pack(fill="both", expand=True)

        tk.Button(
            self.content,
            text="Refresh dashboard",
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=18,
            pady=9,
            cursor="hand2",
            command=self.refresh_dashboard
        ).pack(anchor="e", pady=(12, 0))

    def refresh_dashboard(self):
        if not self.conn or self.current_page != "Dashboard":
            return

        cur = None

        try:
            cur = self.get_cursor()

            count_queries = {
                "patients": "SELECT COUNT(*) FROM patients",
                "doctors": "SELECT COUNT(*) FROM doctors",
                "appointments": "SELECT COUNT(*) FROM appointments",
                "payments": "SELECT COUNT(*) FROM payments",
            }

            for key, query in count_queries.items():
                cur.execute(query)
                self.stats[key].config(text=str(cur.fetchone()[0]))

            # Recent appointments
            self.appointments_tree.delete(
                *self.appointments_tree.get_children()
            )

            cur.execute("""
                SELECT
                    p.first_name || ' ' || p.last_name,
                    d.first_name || ' ' || d.last_name,
                    a.appointment_date::text || ' ' ||
                    a.appointment_time::text,
                    a.status
                FROM appointments a
                LEFT JOIN patients p
                    ON p.patient_id = a.patient_id
                LEFT JOIN doctors d
                    ON d.doctor_id = a.doctor_id
                ORDER BY a.appointment_date DESC,
                         a.appointment_time DESC
                LIMIT 8
            """)

            for row in cur.fetchall():
                self.appointments_tree.insert("", "end", values=row)

            # Recent payments: use the actual payments table.
            self.payments_tree.delete(
                *self.payments_tree.get_children()
            )

            cur.execute("""
                SELECT
                    first_name || ' ' || last_name,
                    payment_reference,
                    amount,
                    payment_status
                FROM payments
                ORDER BY payment_date DESC, payment_id DESC
                LIMIT 8
            """)

            for row in cur.fetchall():
                self.payments_tree.insert("", "end", values=row)

            self.conn.commit()

        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            messagebox.showerror("Dashboard error", str(exc))

        finally:
            if cur:
                cur.close()

   

    def build_data_page(self, name):
        spec = TABLES[name]

        outer = tk.Frame(self.content, bg=BG)
        outer.pack(fill="both", expand=True)

        form_panel = tk.Frame(
            outer,
            bg=WHITE,
            padx=15,
            pady=15,
            highlightbackground="#e0e8f0",
            highlightthickness=1
        )
        form_panel.pack(side="left", fill="y", padx=(0, 12))

        tk.Label(
            form_panel,
            text=f"{name} Details",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(0, 12))

        form = {}
        self.forms[name] = form
        self.selected_ids[name] = None

        for field, label in spec["fields"]:
            tk.Label(
                form_panel,
                text=label,
                bg=WHITE,
                fg=TEXT,
                font=("Segoe UI", 9)
            ).pack(anchor="w", pady=(5, 2))

            if field == "gender":
                widget = ttk.Combobox(
                    form_panel,
                    values=["Male", "Female", "Other"],
                    width=28
                )
            elif field == "status":
                widget = ttk.Combobox(
                    form_panel,
                    values=["Scheduled", "Completed", "Cancelled"],
                    width=28
                )
                widget.set("Scheduled")
            elif field == "payment_method":
                widget = ttk.Combobox(
                    form_panel,
                    values=["Cash", "Mobile Money", "Bank Transfer", "Card"],
                    width=28
                )
            elif field == "payment_status":
                widget = ttk.Combobox(
                    form_panel,
                    values=["Paid", "Pending", "Partially Paid", "Failed"],
                    width=28
                )
                widget.set("Paid")
            elif field == "payment_type":
                widget = ttk.Combobox(
                    form_panel,
                    values=[
                        "Consultation", "Laboratory",
                        "Medication", "Treatment", "Other"
                    ],
                    width=28
                )
            else:
                widget = ttk.Entry(form_panel, width=31)

            widget.pack(fill="x", pady=(0, 3))
            form[field] = widget

        buttons = tk.Frame(form_panel, bg=WHITE)
        buttons.pack(fill="x", pady=14)

        tk.Button(
            buttons,
            text="Add Record",
            bg=GREEN,
            fg=WHITE,
            relief="flat",
            pady=8,
            command=lambda n=name: self.add_record(n)
        ).pack(fill="x", pady=3)

        tk.Button(
            buttons,
            text="Update Selected",
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            pady=8,
            command=lambda n=name: self.update_record(n)
        ).pack(fill="x", pady=3)

        tk.Button(
            buttons,
            text="Delete Selected",
            bg="#c83e4d",
            fg=WHITE,
            relief="flat",
            pady=8,
            command=lambda n=name: self.delete_record(n)
        ).pack(fill="x", pady=3)

        tk.Button(
            buttons,
            text="Clear Form",
            bg="#e8eef5",
            fg=TEXT,
            relief="flat",
            pady=8,
            command=lambda n=name: self.clear_form(n)
        ).pack(fill="x", pady=3)

        # Table area
        right = tk.Frame(outer, bg=WHITE, padx=12, pady=12)
        right.pack(side="left", fill="both", expand=True)

        search_area = tk.Frame(right, bg=WHITE)
        search_area.pack(fill="x", pady=(0, 12))

        tk.Label(
            search_area,
            text="Search:",
            bg=WHITE,
            fg=TEXT
        ).pack(side="left")

        search_var = tk.StringVar()

        ttk.Entry(
            search_area,
            textvariable=search_var,
            width=30
        ).pack(side="left", padx=8)

        tk.Button(
            search_area,
            text="Search",
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=12,
            command=lambda n=name, v=search_var: self.load_table(n, v.get())
        ).pack(side="left")

        tk.Button(
            search_area,
            text="Show All",
            bg="#e8eef5",
            fg=TEXT,
            relief="flat",
            padx=12,
            command=lambda n=name: self.load_table(n)
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(right, bg=WHITE)
        tree_frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(
            tree_frame,
            columns=spec["columns"],
            show="headings"
        )

        form["_tree"] = tree

        yscroll = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=tree.yview
        )

        xscroll = ttk.Scrollbar(
            right,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=yscroll.set,
            xscrollcommand=xscroll.set
        )

        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.pack(fill="x")

        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        for column in spec["columns"]:
            tree.heading(
                column,
                text=column.replace("_", " ").title()
            )
            tree.column(column, width=135, minwidth=90)

        tree.bind(
            "<<TreeviewSelect>>",
            lambda event, n=name: self.select_row(n)
        )



    def load_table(self, name, search=""):
        if not self.conn:
            return

        spec = TABLES[name]
        tree = self.forms[name]["_tree"]
        cur = None

        try:
            cur = self.get_cursor()

            columns = spec["columns"]

            query = sql.SQL("SELECT {} FROM {}").format(
                sql.SQL(", ").join(map(sql.Identifier, columns)),
                sql.Identifier(spec["table"])
            )

            params = []

            if search.strip():
                conditions = [
                    sql.SQL("CAST({} AS TEXT) ILIKE %s").format(
                        sql.Identifier(column)
                    )
                    for column in columns
                ]

                query += sql.SQL(" WHERE ") + sql.SQL(" OR ").join(conditions)

                params = [
                    f"%{search.strip()}%"
                    for _ in columns
                ]

            query += sql.SQL(" ORDER BY {} DESC").format(
                sql.Identifier(spec["pk"])
            )

            cur.execute(query, params)
            rows = cur.fetchall()

            tree.delete(*tree.get_children())

            for row in rows:
                tree.insert(
                    "",
                    "end",
                    values=[
                        "" if value is None else str(value)
                        for value in row
                    ]
                )

            self.conn.commit()

        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            messagebox.showerror(f"{name} error", str(exc))

        finally:
            if cur:
                cur.close()

  
    def get_form_values(self, name):
        spec = TABLES[name]
        values = {}

        for field, label in spec["fields"]:
            value = self.forms[name][field].get().strip()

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

        if name == "Appointments":
            if values["status"] is None:
                values["status"] = "Scheduled"

        return values

  
    def add_record(self, name):
        cur = None

        try:
            values = self.get_form_values(name)
            spec = TABLES[name]

            fields = list(values.keys())

            cur = self.get_cursor()

            query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({})"
            ).format(
                sql.Identifier(spec["table"]),
                sql.SQL(", ").join(map(sql.Identifier, fields)),
                sql.SQL(", ").join(sql.Placeholder() for _ in fields)
            )

            cur.execute(query, [values[field] for field in fields])

            self.conn.commit()

            self.clear_form(name)
            self.load_table(name)

            if name == "Payments":
                self.refresh_dashboard()
            else:
                self.refresh_dashboard()

            messagebox.showinfo(
                "Success",
                f"{name} record added successfully."
            )

        except ValueError as exc:
            messagebox.showwarning("Check details", str(exc))

        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            messagebox.showerror("Database error", str(exc))

        finally:
            if cur:
                cur.close()


    def select_row(self, name):
        tree = self.forms[name]["_tree"]
        selected = tree.selection()

        if not selected:
            return

        row = tree.item(selected[0], "values")
        spec = TABLES[name]

        self.selected_ids[name] = row[0]

        index = {
            column: position
            for position, column in enumerate(spec["columns"])
        }

        for field, label in spec["fields"]:
            widget = self.forms[name][field]
            value = row[index[field]]

            widget.configure(state="normal")

            widget.delete(0, "end")

            if value and value != "None":
                widget.insert(0, value)

   
    def update_record(self, name):
        record_id = self.selected_ids.get(name)

        if not record_id:
            messagebox.showwarning(
                "Select record",
                "Select a record from the table first."
            )
            return

        cur = None

        try:
            values = self.get_form_values(name)
            spec = TABLES[name]

            fields = list(values.keys())

            assignments = sql.SQL(", ").join(
                sql.SQL("{} = %s").format(sql.Identifier(field))
                for field in fields
            )

            query = sql.SQL(
                "UPDATE {} SET {} WHERE {} = %s"
            ).format(
                sql.Identifier(spec["table"]),
                assignments,
                sql.Identifier(spec["pk"])
            )

            cur = self.get_cursor()

            cur.execute(
                query,
                [values[field] for field in fields] + [record_id]
            )

            self.conn.commit()

            self.clear_form(name)
            self.load_table(name)
            self.refresh_dashboard()

            messagebox.showinfo(
                "Updated",
                f"{name} record updated successfully."
            )

        except ValueError as exc:
            messagebox.showwarning("Check details", str(exc))

        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            messagebox.showerror("Update error", str(exc))

        finally:
            if cur:
                cur.close()

   

    def delete_record(self, name):
        record_id = self.selected_ids.get(name)

        if not record_id:
            messagebox.showwarning(
                "Select record",
                "Select a record from the table first."
            )
            return

        confirm = messagebox.askyesno(
            "Confirm deletion",
            f"Are you sure you want to delete this {name.lower()} record?"
        )

        if not confirm:
            return

        spec = TABLES[name]
        cur = None

        try:
            cur = self.get_cursor()

            query = sql.SQL(
                "DELETE FROM {} WHERE {} = %s"
            ).format(
                sql.Identifier(spec["table"]),
                sql.Identifier(spec["pk"])
            )

            cur.execute(query, (record_id,))
            self.conn.commit()

            self.clear_form(name)
            self.load_table(name)
            self.refresh_dashboard()

            messagebox.showinfo(
                "Deleted",
                f"{name} record deleted successfully."
            )

        except Exception as exc:
            if self.conn:
                self.conn.rollback()
            messagebox.showerror("Delete error", str(exc))

        finally:
            if cur:
                cur.close()

    def clear_form(self, name):
        if name not in self.forms:
            return

        for field, label in TABLES[name]["fields"]:
            widget = self.forms[name][field]
            widget.configure(state="normal")
            widget.delete(0, "end")

            if field == "status":
                widget.set("Scheduled")

            if field == "payment_status":
                widget.set("Paid")

        self.selected_ids[name] = None

        tree = self.forms[name]["_tree"]

        for item in tree.selection():
            tree.selection_remove(item)



    def close(self):
        if self.conn and not self.conn.closed:
            self.conn.close()

        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ClinicApp(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()