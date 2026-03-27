# 🎓 Smart Timetable Generator (AI Based)

> Automatic conflict-free timetable generation using **Constraint Satisfaction Problem (CSP)** algorithm with Backtracking + Forward Checking.

---

## 📌 Project Overview

A full-stack web application that:
- Automatically generates **conflict-free timetables**
- Uses **AI-based CSP algorithm** (Backtracking + MRV + Forward Checking)
- Provides **drag-and-drop** timetable editing
- Exports to **PDF** and **Excel**
- Shows **teacher workload analytics**

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, Vanilla JS |
| Backend | Python Flask |
| Database | MySQL |
| AI Algorithm | CSP (Backtracking + MRV + LCV) |
| Export | ReportLab (PDF), openpyxl (Excel) |

---

## 📁 Project Structure

```
smart-timetable-generator/
├── backend/
│   ├── app.py              # Flask main app
│   ├── config.py           # MySQL configuration
│   ├── models.py           # Database models
│   ├── csp_solver.py       # AI Algorithm (CSP)
│   ├── requirements.txt
│   └── routes/
│       ├── subjects.py     # Subjects API
│       ├── teachers.py     # Teachers API
│       ├── timetable.py    # Generate + View API
│       └── export.py       # PDF + Excel export
├── frontend/
│   ├── index.html          # SPA main page
│   ├── css/style.css       # Premium dark UI
│   └── js/
│       ├── api.js          # API calls
│       ├── timetable.js    # Grid + Drag-Drop
│       └── app.js          # Main app logic
├── database/
│   └── schema.sql          # DB schema + seed data
├── setup.bat               # Install dependencies
└── run_backend.bat         # Start server
```

---

## 🚀 Setup & Run

### Step 1: Database Setup
1. Start **XAMPP** → Start **MySQL**
2. Open **phpMyAdmin** → http://localhost/phpmyadmin
3. Click **Import** → Select `database/schema.sql`
4. Click **Go** (creates `smart_timetable` database with sample data)

### Step 2: Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```
Or just double-click **`setup.bat`**

### Step 3: Start Backend
```bash
cd backend
python app.py
```
Or double-click **`run_backend.bat`**

Backend runs at: **http://localhost:5000**

### Step 4: Open Frontend
Open `frontend/index.html` in your browser
*(Use VS Code Live Server for best experience)*

---

## 🧠 AI Algorithm Explained

### Constraint Satisfaction Problem (CSP)

**Variables:** Each `(day, slot)` pair in the timetable grid

**Domain:** Possible `(subject, teacher, room)` assignments

**Hard Constraints:**
1. ❌ No teacher double-booking (same teacher, same time, different class)
2. ❌ No room double-booking
3. ❌ Break slots cannot be scheduled
4. ❌ Teacher availability must be respected
5. ❌ Teacher max hours per week cannot be exceeded
6. ✅ Subject must be taught by qualified teacher only

### Algorithm: Backtracking + Forward Checking

```
function BACKTRACK(assignment, csp):
    if assignment is complete: return assignment
    var = SELECT-UNASSIGNED-VARIABLE(csp)  ← MRV Heuristic
    for each value in ORDER-DOMAIN-VALUES(var, csp):  ← LCV
        if value is consistent with constraints:
            assignment[var] = value
            FORWARD-CHECK(csp)              ← Propagate constraints
            result = BACKTRACK(assignment, csp)
            if result ≠ failure: return result
        remove assignment[var]
    return failure
```

**MRV (Minimum Remaining Values):** Select the most constrained slot/variable first to prune the search space early.

**LCV (Least Constraining Value):** Prefer teachers with fewer scheduled hours to balance workload.

**Forward Checking:** After each assignment, propagate constraints to detect failures early.

---

## 🎤 Viva Q&A

| Question | Answer |
|----------|--------|
| **CSP म्हणजे काय?** | Constraint Satisfaction Problem — variables, domains, and constraints define the problem. We find an assignment satisfying all constraints. |
| **Backtracking explain करा** | When a conflict is found, we "backtrack" to the previous decision and try an alternative value. |
| **Conflict detection कसं केलं?** | After each assignment, we check if any teacher/room is double-booked using constraint checking functions. |
| **AI कुठे वापरलं?** | MRV + LCV heuristics + Forward Checking = AI-guided search, not brute force. |
| **Manual पेक्षा फायदे?** | Automatic, instant, conflict-free, handles 100s of constraints simultaneously, exportable. |

---

## ✨ Features

- ✅ Dashboard with live stats
- ✅ Subject management (CRUD)
- ✅ Teacher management + availability grid
- ✅ AI timetable generation (CSP)
- ✅ Drag & Drop timetable editing
- ✅ Real-time conflict detection
- ✅ PDF export (ReportLab)
- ✅ Excel export (openpyxl)
- ✅ Teacher workload analytics
- ✅ Mobile responsive UI
- ✅ Premium dark mode UI

---

## 🔗 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/subjects` | List all subjects |
| POST | `/api/subjects` | Create subject |
| GET | `/api/teachers` | List all teachers |
| POST | `/api/teachers` | Create teacher |
| POST | `/api/generate` | 🧠 Generate timetable (AI) |
| GET | `/api/timetables` | List timetables |
| GET | `/api/timetables/:id` | Get timetable with entries |
| GET | `/api/export/pdf/:id` | Export as PDF |
| GET | `/api/export/excel/:id` | Export as Excel |
| GET | `/api/analytics/workload` | Teacher workload data |

---

*Built for college project — Smart Timetable Generator using AI-based CSP algorithm* 🎓
