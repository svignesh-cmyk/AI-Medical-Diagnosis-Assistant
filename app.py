from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.utils import secure_filename
import sqlite3
import os
import json

from models.xray_model import predict_xray
from models.mri_model import predict_mri
from models.blood_reports_parser import (
    extract_blood_report_values,
    analyze_blood_report

)
from models.clinical_assistant import build_clinical_answer
app = Flask(__name__)

app.secret_key = "medical_ai_secret_key"

DATABASE = "database/medical.db"


# ==============================
# DATABASE CONNECTION
# ==============================

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ==============================
# INITIALIZE DATABASE
# ==============================

def init_db():

    os.makedirs("database", exist_ok=True)

    conn = get_db()

    # Doctors table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
    """)
    
    # Patients table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            blood_group TEXT,
            phone TEXT,
            medical_history TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS imaging_reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          patient_id TEXT NOT NULL,
          scan_type TEXT NOT NULL,
          image_file TEXT NOT NULL,
          results TEXT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
       CREATE TABLE IF NOT EXISTS blood_reports (
         id INTEGER PRIMARY KEY AUTOINCREMENT,
         patient_id TEXT NOT NULL,
         report_file TEXT NOT NULL,
         extracted_data TEXT NOT NULL,
         analysis TEXT NOT NULL,
         created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Add demo doctor if not already present
    doctor = conn.execute(
        "SELECT * FROM doctors WHERE doctor_id = ?",
        ("DR001",)
    ).fetchone()
    print("DOCTOR FROM DATABASE:", dict(doctor) if doctor else None)
    if doctor is None:

        conn.execute(
            """
            INSERT INTO doctors (doctor_id, name)
            VALUES (?, ?)
            """,
            ("DR001", "Vignesh")
        )

            # Update existing doctor's name
        conn.execute(
          "UPDATE doctors SET name = ? WHERE doctor_id = ?",
         ("Dr. Vignesh", "DR001")
        )

    print("UPDATED DOCTOR:", dict(conn.execute(
    "SELECT * FROM doctors WHERE doctor_id = ?",
    ("DR001",)
     ).fetchone()))

    conn.commit()
    conn.close()


# ==============================
# LOGIN
# ==============================

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        doctor_id = request.form["doctor_id"].strip()

        conn = get_db()

        doctor = conn.execute(
            """
            SELECT * FROM doctors
            WHERE doctor_id = ?
            """,
            (doctor_id,)
        ).fetchone()

        print("DATABASE:", os.path.abspath(DATABASE))
        print("DOCTOR RECORD:", dict(doctor) if doctor else None)

        conn.close()

        if doctor:

            session["user_type"] = "doctor"
            session["user_id"] = doctor["doctor_id"]
            session["user_name"] = doctor["name"]

            return redirect(
                url_for("doctor_dashboard")
            )

        return render_template(
            "login.html",
            error="Doctor ID not found."
        )

    return render_template("login.html")

        # --------------------------
        # PATIENT LOGIN
        # --------------------------

        


# ==============================
# DOCTOR DASHBOARD
# ==============================


@app.route("/doctor/dashboard")
def doctor_dashboard():

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    patients = conn.execute("""
        SELECT * FROM patients
        ORDER BY id DESC
    """).fetchall()
    print("SESSION NAME:", session.get("user_name"))
    # Count saved reports
    imaging_count = conn.execute("""
        SELECT COUNT(*) FROM imaging_reports
    """).fetchone()[0]

    blood_count = conn.execute("""
        SELECT COUNT(*) FROM blood_reports
    """).fetchone()[0]

    total_reports = imaging_count + blood_count

    # Count saved imaging AI analyses
    ai_analyses = imaging_count

    conn.close()

    return render_template(
        "doctor_dashboard.html",
        doctor_name=session["user_name"],
        patients=patients,
        total_reports=total_reports,
        ai_analyses=ai_analyses
    )



# ==============================
# ALL PATIENTS
# ==============================

@app.route("/patients")
def patients_list():

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    patients = conn.execute("""
        SELECT * FROM patients
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "patients.html",
        patients=patients,
        doctor_name=session["user_name"]
    )


# ==============================
# PATIENT DASHBOARD
# ==============================



# ==============================
# PATIENT REGISTRATION
# ==============================

@app.route("/register-patient", methods=["GET", "POST"])
def register_patient():

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    if request.method == "POST":

        name = request.form["name"]
        age = request.form["age"]
        gender = request.form["gender"]
        blood_group = request.form["blood_group"]
        phone = request.form["phone"]
        medical_history = request.form["medical_history"]

        conn = get_db()

        # Generate Patient ID
        last_patient = conn.execute(
            """
            SELECT patient_id
            FROM patients
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        if last_patient is None:

            patient_number = 1001

        else:

            patient_number = int(
                last_patient["patient_id"].replace(
                    "PAT", ""
                )
            ) + 1

        patient_id = f"PAT{patient_number}"

        conn.execute(
            """
            INSERT INTO patients
            (
                patient_id,
                name,
                age,
                gender,
                blood_group,
                phone,
                medical_history
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                name,
                age,
                gender,
                blood_group,
                phone,
                medical_history
            )
        )

        conn.commit()
        conn.close()

        return render_template(
            "patient_register.html",
            success=True,
            patient_id=patient_id,
            patient_name=name
        )

    return render_template(
        "patient_register.html"
    )

# ==============================
# PATIENT PROFILE
# ==============================

@app.route("/patient/<patient_id>")
def patient_profile(patient_id):

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    patient = conn.execute(
        """
        SELECT * FROM patients
        WHERE patient_id = ?
        """,
        (patient_id,)
    ).fetchone()

    reports = conn.execute(
        """
        SELECT *
        FROM imaging_reports
        WHERE patient_id = ?
        ORDER BY created_at DESC
        """, (patient_id,)
    ).fetchall()

    blood_reports = conn.execute(
        """
        SELECT *
        FROM blood_reports
        WHERE patient_id = ?
        ORDER BY created_at DESC
      """, (patient_id,)
    ).fetchall()

    conn.close()

    if patient is None:
        return redirect(url_for("doctor_dashboard"))

    return render_template(
        "patient_profile.html",
        patient=patient,
         reports=reports,
         blood_reports=blood_reports

    )

@app.route("/imaging-report/<int:report_id>")
def imaging_report(report_id):

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    report = conn.execute("""
        SELECT *
        FROM imaging_reports
        WHERE id = ?
    """, (report_id,)).fetchone()

    conn.close()

    if report is None:
        return redirect(url_for("doctor_dashboard"))

    results = json.loads(report["results"])

    return render_template(
        "imaging_report.html",
        report=report,
        results=results
    )

@app.route("/blood-reports/<patient_id>", methods=["GET", "POST"])
def blood_reports(patient_id):

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    patient = conn.execute("""
        SELECT * FROM patients
        WHERE patient_id = ?
    """, (patient_id,)).fetchone()

    conn.close()

    if patient is None:
        return redirect(url_for("doctor_dashboard"))

    if request.method == "POST":

        report = request.files.get("report")

        if report and report.filename:

            upload_folder = "static/uploads"

            os.makedirs(
                upload_folder,
                exist_ok=True
            )

            filename = secure_filename(
                report.filename
            )

            filename = f"{patient_id}_{filename}"

            filepath = os.path.join(
                upload_folder,
                filename
            )

            report.save(filepath)

            # Extract all supported blood tests
            extracted_data = extract_blood_report_values(
                filepath
            )

            # Analyze all detected tests
            analysis = analyze_blood_report(
                extracted_data
            )

            # Save report
            conn = get_db()

            conn.execute("""
                INSERT INTO blood_reports
                (
                    patient_id,
                    report_file,
                    extracted_data,
                    analysis
                )
                VALUES (?, ?, ?, ?)
            """, (
                patient_id,
                filename,
                json.dumps(extracted_data),
                json.dumps(analysis)
            ))

            conn.commit()
            conn.close()

            return render_template(
                "blood_reports.html",
                patient=patient,
                uploaded=True,
                filename=filename,
                extracted_data=extracted_data,
                blood_analysis=analysis
            )

    return render_template(
        "blood_reports.html",
        patient=patient
    )
# ==============================
# MEDICAL IMAGING
# ==============================

@app.route("/medical-imaging/<patient_id>", methods=["GET", "POST"])
def medical_imaging(patient_id):

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    patient = conn.execute("""
        SELECT * FROM patients
        WHERE patient_id = ?
    """, (patient_id,)).fetchone()

    conn.close()

    if patient is None:
        return redirect(url_for("doctor_dashboard"))

    if request.method == "POST":

        scan_type = request.form["scan_type"]
        image = request.files.get("image")

        if image and image.filename:

            upload_folder = "static/uploads"
            os.makedirs(upload_folder, exist_ok=True)

            filename = secure_filename(image.filename)
            filename = f"{patient_id}_{filename}"

            filepath = os.path.join(
                upload_folder,
                filename
            )

            image.save(filepath)

            # -------------------------
            # X-RAY ANALYSIS
            # -------------------------

            if scan_type == "xray":

                results = predict_xray(filepath)

                conn = get_db()

                conn.execute("""
                    INSERT INTO imaging_reports
                    (
                        patient_id,
                        scan_type,
                        image_file,
                        results
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    patient_id,
                    "X-Ray",
                    filename,
                    json.dumps(results)
                ))

                conn.commit()
                conn.close()

                return render_template(
                    "medical_imaging.html",
                    patient=patient,
                    uploaded=True,
                    filename=filename,
                    scan_type=scan_type,
                    results=results
                )

            # -------------------------
            # BRAIN MRI ANALYSIS
            # -------------------------

            elif scan_type == "mri":

                results = predict_mri(filepath)

                conn = get_db()

                conn.execute("""
                    INSERT INTO imaging_reports
                    (
                        patient_id,
                        scan_type,
                        image_file,
                        results
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    patient_id,
                    "Brain MRI",
                    filename,
                    json.dumps(results)
                ))

                conn.commit()
                conn.close()

                return render_template(
                    "medical_imaging.html",
                    patient=patient,
                    uploaded=True,
                    filename=filename,
                    scan_type=scan_type,
                    results=results
                )

    return render_template(
        "medical_imaging.html",
        patient=patient
    )

def interpret_blood_trend(test, previous, current):

    # Kidney markers
    if test.lower() in [
        "creatinine",
        "urea",
        "uric acid"
    ]:

        if current > previous:
            return "Potentially concerning ↑"

        elif current < previous:
            return "Improved ↓"

        else:
            return "Stable →"


    # eGFR
    if "egfr" in test.lower():

        if current < previous:
            return "Potentially concerning ↓"

        elif current > previous:
            return "Improved ↑"

        else:
            return "Stable →"


    # Diabetes
    if test.lower() in [
        "hba1c",
        "fasting blood glucose",
        "random blood glucose",
        "postprandial blood glucose"
    ]:

        if current > previous:
            return "Increased ↑"

        elif current < previous:
            return "Improved ↓"

        else:
            return "Stable →"


    # General fallback
    if current > previous:
        return "Increased ↑"

    elif current < previous:
        return "Decreased ↓"

    else:
        return "Stable →"

def generate_blood_trend_summary(comparison):

    findings = []

    for item in comparison:

        test = item["test"]
        trend = item["trend"]
        change = item["change"]
        unit = item["unit"]

        if "Potentially concerning" in trend:

            findings.append(
                f"{test} shows a potentially concerning "
                f"trend ({change:+g} {unit})."
            )

        elif "Improved" in trend:

            findings.append(
                f"{test} has improved compared with "
                f"the previous report ({change:+g} {unit})."
            )

        elif "Increased" in trend:

            findings.append(
                f"{test} has increased by "
                f"{change:+g} {unit} compared with "
                f"the previous report."
            )

        elif "Decreased" in trend:

            findings.append(
                f"{test} has decreased by "
                f"{abs(change):g} {unit} compared with "
                f"the previous report."
            )

    if not findings:

        return "All compared laboratory values are unchanged from the previous report. Existing abnormal findings may still require clinical evaluation."

    return " ".join(findings)  



    
@app.route("/blood-report/<int:report_id>")
def blood_report(report_id):

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    # Current report
    report = conn.execute("""
        SELECT *
        FROM blood_reports
        WHERE id = ?
    """, (report_id,)).fetchone()

    if report is None:
        conn.close()
        return redirect(url_for("doctor_dashboard"))

    # Previous report of the same patient
    previous_report = conn.execute("""
        SELECT *
        FROM blood_reports
        WHERE patient_id = ?
        AND id < ?
        ORDER BY id DESC
        LIMIT 1
    """, (
        report["patient_id"],
        report_id
    )).fetchone()

    conn.close()


    # Current report data
    extracted_data = json.loads(
        report["extracted_data"]
    )

    kidney_analysis = json.loads(
        report["analysis"]
    )
    clinical_guidance = kidney_analysis.get(
     "clinical_guidance", []
    )


    # --------------------------------
    # OLD VS NEW COMPARISON
    # --------------------------------

    comparison = []

    if previous_report:

        previous_data = json.loads(
            previous_report["extracted_data"]
        )

        common_tests = (
            set(extracted_data.keys())
            &
            set(previous_data.keys())
        )

        for test in common_tests:

            current_value = extracted_data[test]["value"]
            previous_value = previous_data[test]["value"]

            change = current_value - previous_value

            trend = interpret_blood_trend(
              test,
                previous_value,
                current_value
            )


            comparison.append({

                "test": test,

                "previous": previous_value,

                "current": current_value,

                "change": round(change, 2),

                "trend": trend,
                
                "unit": extracted_data[test].get(
                    "unit",
                    ""
                )

            })
    trend_summary = generate_blood_trend_summary(
     comparison
    )

    return render_template(
        "blood_report.html",

        report=report,

        extracted_data=extracted_data,

        kidney_analysis=kidney_analysis,

        previous_report=previous_report,

        comparison=comparison,
        trend_summary=trend_summary,
        clinical_guidance=clinical_guidance
    )

@app.route("/reports")
def reports_dashboard():

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    blood_reports = conn.execute("""
        SELECT
            blood_reports.id,
            blood_reports.patient_id,
            blood_reports.created_at,
            patients.name
        FROM blood_reports
        LEFT JOIN patients
        ON blood_reports.patient_id = patients.patient_id
        ORDER BY blood_reports.created_at DESC
    """).fetchall()

    imaging_reports = conn.execute("""
        SELECT
            imaging_reports.id,
            imaging_reports.patient_id,
            imaging_reports.scan_type,
            imaging_reports.created_at,
            patients.name
        FROM imaging_reports
        LEFT JOIN patients
        ON imaging_reports.patient_id = patients.patient_id
        ORDER BY imaging_reports.created_at DESC
    """).fetchall()

    conn.close()

    return render_template(
        "reports_dashboard.html",
        blood_reports=blood_reports,
        imaging_reports=imaging_reports
    )

@app.route("/ai-assistant", methods=["GET", "POST"])
def ai_assistant():

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    patients = conn.execute(
        "SELECT patient_id, name FROM patients ORDER BY name"
    ).fetchall()

    patient_id = (
        request.form.get("patient_id")
        or request.args.get("patient_id", "")
    )

    patient = None
    blood_reports = []
    imaging_reports = []

    if patient_id:
        patient = conn.execute(
            "SELECT * FROM patients WHERE patient_id = ?",
            (patient_id,)
        ).fetchone()

        if patient:
            blood_reports = conn.execute(
                """SELECT * FROM blood_reports
                   WHERE patient_id = ?
                   ORDER BY created_at DESC, id DESC""",
                (patient_id,)
            ).fetchall()

            imaging_reports = conn.execute(
                """SELECT * FROM imaging_reports
                   WHERE patient_id = ?
                   ORDER BY created_at DESC, id DESC""",
                (patient_id,)
            ).fetchall()

    conn.close()

    question = ""
    answer = None

    if request.method == "POST":
        question = request.form.get("question", "").strip()

        if not patient:
            answer = "Please select a valid patient."
        elif not question:
            answer = "Please enter a question."
        else:
            answer = build_clinical_answer(
                question,
                patient,
                blood_reports,
                imaging_reports
            )

    return render_template(
        "ai_assistant.html",
        patients=patients,
        patient=patient,
        patient_id=patient_id,
        blood_reports=blood_reports,
        imaging_reports=imaging_reports,
        question=question,
        answer=answer
    )


@app.route("/analytics")
def analytics():

    if session.get("user_type") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()

    total_patients = conn.execute(
        "SELECT COUNT(*) FROM patients"
    ).fetchone()[0]

    total_blood_reports = conn.execute(
        "SELECT COUNT(*) FROM blood_reports"
    ).fetchone()[0]

    total_imaging_reports = conn.execute(
        "SELECT COUNT(*) FROM imaging_reports"
    ).fetchone()[0]

    patients_with_blood = conn.execute(
        "SELECT COUNT(DISTINCT patient_id) FROM blood_reports"
    ).fetchone()[0]

    patients_with_imaging = conn.execute(
        "SELECT COUNT(DISTINCT patient_id) FROM imaging_reports"
    ).fetchone()[0]

    blood_rows = conn.execute(
        "SELECT extracted_data, created_at FROM blood_reports"
    ).fetchall()

    imaging_rows = conn.execute(
        "SELECT scan_type, results, created_at FROM imaging_reports"
    ).fetchall()

    monthly_blood = conn.execute("""
        SELECT strftime('%Y-%m', created_at) AS month,
               COUNT(*) AS total
        FROM blood_reports
        GROUP BY month
        ORDER BY month
    """).fetchall()

    monthly_imaging = conn.execute("""
        SELECT strftime('%Y-%m', created_at) AS month,
               COUNT(*) AS total
        FROM imaging_reports
        GROUP BY month
        ORDER BY month
    """).fetchall()

    conn.close()

    # Count blood tests flagged High or Low in saved parser data.
    import json
    from collections import Counter

    flagged_tests = Counter()
    flagged_reports = 0

    for row in blood_rows:
        try:
            values = json.loads(row["extracted_data"] or "{}")
        except (json.JSONDecodeError, TypeError):
            continue

        report_has_abnormality = False

        if isinstance(values, dict):
            for test, data in values.items():
                if not isinstance(data, dict):
                    continue

                if data.get("status") in ("High", "Low"):
                    flagged_tests[test] += 1
                    report_has_abnormality = True

        if report_has_abnormality:
            flagged_reports += 1

    # Count imaging reports by scan type.
    imaging_types = Counter(
        (row["scan_type"] or "Unknown") for row in imaging_rows
    )

    # Combine monthly blood and imaging uploads.
    monthly_counts = {}

    for row in monthly_blood:
        month = row["month"] or "Unknown"
        monthly_counts.setdefault(month, {
            "month": month, "blood": 0, "imaging": 0
        })
        monthly_counts[month]["blood"] = row["total"]

    for row in monthly_imaging:
        month = row["month"] or "Unknown"
        monthly_counts.setdefault(month, {
            "month": month, "blood": 0, "imaging": 0
        })
        monthly_counts[month]["imaging"] = row["total"]

    monthly_data = [
        monthly_counts[month]
        for month in sorted(monthly_counts)
    ]

    #patients_with_any_report = conn = None
    # The database connection is already closed.
    # Compute the union using the saved report patient IDs separately below.
    conn = get_db()
    patients_with_any_report = conn.execute("""
        SELECT COUNT(*) FROM patients p
        WHERE EXISTS (
            SELECT 1 FROM blood_reports b
            WHERE b.patient_id = p.patient_id
        )
        OR EXISTS (
            SELECT 1 FROM imaging_reports i
            WHERE i.patient_id = p.patient_id
        )
    """).fetchone()[0]
    conn.close()

    return render_template(
        "analytics.html",
        total_patients=total_patients,
        total_blood_reports=total_blood_reports,
        total_imaging_reports=total_imaging_reports,
        patients_with_blood=patients_with_blood,
        patients_with_imaging=patients_with_imaging,
        patients_with_any_report=patients_with_any_report,
        patients_without_reports=max(
            total_patients - patients_with_any_report, 0
        ),
        flagged_reports=flagged_reports,
        flagged_tests=flagged_tests.most_common(8),
        imaging_types=imaging_types.most_common(),
        monthly_data=monthly_data
    )

# ==============================
# LOGOUT
# ==============================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# ==============================
# START
# ==============================

if __name__ == "__main__":

    init_db()

    app.run(debug=True)