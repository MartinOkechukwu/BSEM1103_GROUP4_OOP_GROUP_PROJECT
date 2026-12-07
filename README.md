Community Health Clinic Management System
A Python desktop application project for organising community clinic
information, including patients, doctors, appointments, medical records,
prescriptions and user accounts.
Overview
The application uses Python and object-oriented programming principles,
PostgreSQL as the backend database, psycopg2 for database
connectivity, and Tkinter/ttk for the graphical interface.
Main Features
- Patient record management
- Doctor information management
- Appointment scheduling
- Medical records and patient history
- Prescription records
- User account and role information
- Relational database tables with primary and foreign keys
- Database views for patient information, appointments and medical
  history
- Trigger to help prevent doctor appointment conflicts
Technology Stack
- Python 3
- PostgreSQL
- psycopg2
- Tkinter / ttk
- SQL
Database
Database name: patient_record_system

Tables included in the supplied database:

  Table               Purpose
  patients          Patient demographics and registration
doctors           Doctor details, specialization and department
appointments      Appointment details linking patients and doctors
medical_records   Symptoms, diagnosis, treatment and notes
prescriptions     Medication details linked to medical records
users             Username, password hash, role and account creation date

The database also contains these views:
- view_patient_information
- view_appointment_details
- view_medical_history
The trigger trg_prevent_double_booking uses the function
prevent_double_booking() to check for conflicting active appointments
for a doctor.

Backup format: The supplied database backup is PostgreSQL custom
format. Restore it using pgAdmin's Restore function or pg_restore.
It is not a plain-text SQL script for direct execution in Query Tool.
Requirements
Install Python 3 and PostgreSQL. pgAdmin is recommended for restoring
and managing the database.
Installation and Setup
1. Open the project folder
Open PowerShell or Command Prompt in the project directory.
2. Create and activate a virtual environment
Windows PowerShell:
python -m venv .venv
.\.venv\Scripts\Activate.ps1
If PowerShell blocks activation, use Command Prompt:
.venv\Scripts\activate.bat
3. Install the database driver
python -m pip install psycopg2-binary
If the project has a requirements.txt file, install its packages with:
python -m pip install -r requirements.txt
4. Restore the database
In pgAdmin, restore the provided PostgreSQL backup into the database
patient_record_system. Confirm that the tables and views appear under
the public schema.
5. Configure the database connection
Update the connection settings in the project's configuration file (such
as config.py) to match your PostgreSQL installation:
DB_CONFIG = {
    "host": "localhost",
    "database": "patient_record_system",
    "user": "postgres",
    "password": "YOUR_DATABASE_PASSWORD",
    "port": 5432
}
Use the exact configuration structure expected by your code. Keep real
database passwords private and do not upload them to a public
repository.
6. Run the application
With the virtual environment activated:
python main.py
If your main application file has another name, run that file instead.
Database Relationships
- One patient can have many appointments.
- One doctor can have many appointments.
- A patient can have multiple medical records.
- A doctor can have multiple medical records.
- One medical record can have multiple prescriptions.
- The users table stores account information independently.
Troubleshooting
ModuleNotFoundError: No module named 'psycopg2'
Activate the virtual environment and run:
python -m pip install psycopg2-binary
Database connection error
Check that PostgreSQL is running and that the host, port, database name,
username and password are correct.
Table or relation does not exist
Check that the backup was restored to the correct database and schema.
Payments module
The supplied database backup does not contain a payments table,
although the application interface may include a Payments module. Add
and test a corresponding table and backend operations before using the
feature to store payment data.
Security Notes
- Store password hashes, not plain-text passwords.
- Validate user roles and permissions in the backend.
- Use parameterised SQL queries.
- Keep database credentials private.
- Use fictional or authorised data for demonstrations.
- Back up the database regularly.
Project Purpose
This educational project demonstrates Python programming,
object-oriented design, relational database modelling, SQL, database
constraints, views, triggers and application-to-database connectivity.
It supports the broader objective of SDG 3: Good Health and
Well-being by improving the organisation of healthcare information.
