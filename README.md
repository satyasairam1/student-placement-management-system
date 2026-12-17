# Student Placement Management System (CampusPlace)

A complete, full-stack, role-based web application built with **Python Django**, **SQLite** (with optional MySQL support), **Bootstrap 5**, **Chart.js**, **ReportLab (PDF)**, and **OpenPyXL (Excel)**.

## Running in VS Code (SQLite)

1. **Open the Project Folder in VS Code**
   - Click **File -> Open Folder...** and select `student_placement_management_system`.
   - VS Code will automatically detect `.vscode/settings.json` (virtual environment) and `.vscode/launch.json`.

2. **Open the Integrated Terminal in VS Code (`Ctrl + ~`)**
   Activate the virtual environment:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   *(If you haven't created/installed `venv` yet, run `python -m venv venv` and `.\venv\Scripts\pip install -r requirements.txt`.)*

3. **Apply Migrations & Seed Sample Data**
   ```powershell
   python manage.py migrate
   python manage.py seed_data
   ```
   This creates `db.sqlite3` with all 10 relational tables and sample Student, Officer, and Admin records.

4. **Start the Application**
   - **Option A (Terminal):**
     ```powershell
     python manage.py runserver
     ```
   - **Option B (VS Code Debugger):**
     Press **F5** (or open **Run and Debug** -> select **Django: Run Server (SQLite)**).

5. **Open in Browser**
   Visit `http://127.0.0.1:8000/`.

## Demo Login Credentials

- **Administrator:** `admin` / `Admin@123`
- **Placement Officer:** `officer1` / `Officer@123`
- **Student (Eligible & Selected):** `student1` / `Student@123`
- **Student (Ineligible Example):** `student3` / `Student@123`

## Running Automated Tests

```powershell
python manage.py test -v 2
```
