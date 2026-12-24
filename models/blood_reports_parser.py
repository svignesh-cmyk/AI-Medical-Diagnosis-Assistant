import fitz
import re


# ============================================================
# PDF TEXT EXTRACTION
# ============================================================

def extract_text_from_pdf(pdf_path):

    document = fitz.open(pdf_path)

    text = ""

    for page in document:
        text += page.get_text()

    document.close()

    return text


# ============================================================
# COMMON TEST EXTRACTION
# ============================================================

def extract_test(text, test_name, unit, reference_range):

    pattern = rf"{re.escape(test_name)}\s+([\d.]+)\s*{re.escape(unit)}"

    match = re.search(pattern, text, re.IGNORECASE)

    if not match:
        return None

    value = float(match.group(1))

    return {
        "value": value,
        "unit": unit,
        "reference_range": reference_range
    }


# ============================================================
# STATUS CALCULATION
# ============================================================

def add_status(result):

    if not result:
        return None

    value = result["value"]
    reference = result["reference_range"]

    match = re.match(
        r"([\d.]+)\s*-\s*([\d.]+)",
        reference
    )

    if not match:
        result["status"] = "Unknown"
        return result

    low = float(match.group(1))
    high = float(match.group(2))

    if value < low:
        result["status"] = "Low"

    elif value > high:
        result["status"] = "High"

    else:
        result["status"] = "Normal"

    return result


# ============================================================
# KFT EXTRACTION
# ============================================================

def extract_kft_values(pdf_path):

    text = extract_text_from_pdf(pdf_path)

    # Convert multiple spaces/newlines into single spaces
    text = re.sub(r"\s+", " ", text)

    results = {}

    tests = [
        ("Urea", r"Urea .*?([\d.]+)\s*mg/dl", "mg/dl", "15 - 36"),

        (
            "BUN",
            r"Blood Urea Nitrogen .*?([\d.]+)\s*mg/dl",
            "mg/dl",
            "6 - 20"
        ),

        (
            "Creatinine",
            r"Creatinine .*?([\d.]+)\s*mg/dL",
            "mg/dL",
            "0.52 - 1.04"
        ),

        (
            "eGFR MDRD",
            r"eGFR by MDRD .*?([\d.]+)\s*ml/min",
            "ml/min/1.73 m²",
            ">= 90"
        ),

        (
            "eGFR (CKD-EPI 2021)",
            r"eGFR by CKD EPI 2021\s+([\d.]+)",
            "ml/min/1.73 m²",
            ">= 90"
        ),

        (
            "BUN/Creatinine Ratio",
            r"Bun/Creatinine Ratio .*?([\d.]+)\s*Ratio",
            "Ratio",
            "12 - 20"
        ),

        (
            "Uric Acid",
            r"Uric Acid .*?([\d.]+)\s*mg/dl",
            "mg/dl",
            "2.5 - 6.2"
        ),

        (
            "Calcium",
            r"Calcium \(Total\) .*?([\d.]+)\s*mg/dl",
            "mg/dl",
            "8.4 - 10.2"
        ),

        (
            "Sodium",
            r"Sodium .*?([\d.]+)\s*mmol/l",
            "mmol/l",
            "135 - 148"
        ),

        (
            "Potassium",
            r"Potassium .*?([\d.]+)\s*mmol/l",
            "mmol/l",
            "3.5 - 5.3"
        ),

        (
            "Chloride",
            r"Chloride .*?([\d.]+)\s*mmol/l",
            "mmol/l",
            "101 - 111"
        )
    ]

    for test_name, pattern, unit, reference in tests:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = float(match.group(1))

            result = {
                "value": value,
                "unit": unit,
                "reference_range": reference
            }

            if reference.startswith(">="):

                minimum = float(
                    reference.replace(">=", "").strip()
                )

                if value >= minimum:
                    result["status"] = "Normal"
                else:
                    result["status"] = "Low"

            else:

                add_status(result)

            results[test_name] = result

    return results


# ============================================================
# CBC EXTRACTION
# ============================================================

def extract_cbc_values(pdf_path):

    text = extract_text_from_pdf(pdf_path)

    text = re.sub(r"\s+", " ", text)

    results = {}

    tests = [
        (
            "Haemoglobin",
            r"(?:Haemoglobin|Hemoglobin|Hb)\s+.*?([\d.]+)\s*g/dl",
            "g/dl",
            "13.0 - 17.0"
        ),
        (
            "Packed Cell Volume",
            r"(?:Packed Cell Volume|PCV|Hematocrit)\s+.*?([\d.]+)\s*%",
            "%",
            "40 - 50"
        ),
        (
            "Total Leucocyte Count (TLC)",
            r"(?:Total Leucocyte Count|TLC)\s+.*?([\d.]+)",
            "10^9/L",
            "4.0 - 10.0"
        ),
        (
            "RBC Count",
            r"(?:RBC Count|RBC)\s+.*?([\d.]+)",
            "10^12/L",
            "4.5 - 5.5"
        ),
        (
            "MCV",
            r"\bMCV\b\s+.*?([\d.]+)\s*fL",
            "fL",
            "83 - 101"
        ),
        (
            "MCH",
            r"\bMCH\b\s+.*?([\d.]+)\s*pg",
            "pg",
            "27 - 32"
        ),
        (
            "MCHC",
            r"\bMCHC\b\s+.*?([\d.]+)\s*g/dl",
            "g/dl",
            "31.5 - 34.5"
        ),
        (
            "Platelet Count",
            r"(?:Platelet Count|Platelets)\s+.*?([\d.]+)",
            "10^9/L",
            "150 - 410"
        ),
        (
            "MPV",
            r"\bMPV\b\s+.*?([\d.]+)\s*fL",
            "fL",
            "7.8 - 11.2"
        ),
        (
            "RDW",
            r"\bRDW\b\s+.*?([\d.]+)\s*%",
            "%",
            "11.5 - 14.5"
        )
    ]

    for test_name, pattern, unit, reference in tests:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = float(match.group(1))

            result = {
                "value": value,
                "unit": unit,
                "reference_range": reference
            }

            add_status(result)

            results[test_name] = result

    return results
# ============================================================
# DIABETES EXTRACTION
# ============================================================

def extract_diabetes_values(pdf_path):

    text = extract_text_from_pdf(pdf_path)

    text = re.sub(r"\s+", " ", text)

    results = {}

    tests = [
        (
            "Fasting Blood Glucose",
            r"(?:Fasting Blood Glucose|Fasting Glucose|FBS|FPG)\s+.*?([\d.]+)\s*mg/dl",
            "mg/dl",
            "70 - 99"
        ),
        (
            "Random Blood Glucose",
            r"(?:Random Blood Glucose|Random Glucose|RBS|RPG)\s+.*?([\d.]+)\s*mg/dl",
            "mg/dl",
            "< 200"
        ),
        (
            "Postprandial Blood Glucose",
            r"(?:Postprandial Blood Glucose|Post Prandial Blood Glucose|PPBS)\s+.*?([\d.]+)\s*mg/dl",
            "mg/dl",
            "< 140"
        ),
        (
            "HbA1c",
            r"(?:HbA1c|Hb A1c|Glycated Haemoglobin|Glycated Hemoglobin)\s+.*?([\d.]+)\s*%",
            "%",
            "< 5.7"
        )
    ]

    for test_name, pattern, unit, reference in tests:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = float(match.group(1))

            result = {
                "value": value,
                "unit": unit,
                "reference_range": reference
            }

            add_status(result)

            results[test_name] = result

    return results


# ============================================================
# KIDNEY FUNCTION ANALYSIS
# ============================================================

def analyze_kidney_function(results):

    analysis = {
        "status": "No significant kidney-function signal detected",
        "severity": "normal",
        "message": "",
        "findings": []
    }

    creatinine = results.get("Creatinine")

    egfr = results.get(
        "eGFR (CKD-EPI 2021)"
    )

    if creatinine and creatinine["status"] == "High":

        analysis["findings"].append(
            "Creatinine is above the report's reference range."
        )

    if egfr:

        value = egfr["value"]

        if value < 15:

            analysis["severity"] = "critical"

            analysis["findings"].append(
                "eGFR is below 15 mL/min/1.73m²."
            )

        elif value < 30:

            analysis["severity"] = "high"

            analysis["findings"].append(
                "eGFR is severely reduced."
            )

        elif value < 45:

            analysis["severity"] = "moderate"

            analysis["findings"].append(
                "eGFR is moderately to severely reduced."
            )

        elif value < 60:

            analysis["severity"] = "mild"

            analysis["findings"].append(
                "eGFR is below 60 mL/min/1.73m²."
            )

    if (
        creatinine
        and creatinine["status"] == "High"
        and egfr
        and egfr["value"] < 60
    ):

        analysis["status"] = (
            "Possible impaired kidney function"
        )

        analysis["message"] = (
            "The report shows an elevated creatinine "
            "together with reduced eGFR. These findings "
            "may indicate impaired kidney function and "
            "warrant clinical evaluation."
        )

    elif egfr and egfr["value"] < 60:

        analysis["status"] = (
            "Reduced kidney function signal"
        )

        analysis["message"] = (
            "The reported eGFR is below 60 "
            "mL/min/1.73m². Clinical evaluation "
            "and correlation with previous results "
            "are recommended."
        )

    elif creatinine and creatinine["status"] == "High":

        analysis["status"] = (
            "Elevated creatinine detected"
        )

        analysis["message"] = (
            "Creatinine is above the report's "
            "reference range. Further clinical "
            "evaluation may be appropriate."
        )

    return analysis


# ============================================================
# DIABETES ANALYSIS
# ============================================================

def analyze_diabetes(results):

    analysis = {
        "status": "Normal",
        "severity": "normal",
        "message": "",
        "findings": []
    }

    classifications = []


    # -------------------------
    # HbA1c
    # -------------------------

    hba1c = results.get("HbA1c")

    if hba1c:

        value = hba1c["value"]

        if value >= 6.5:

            classifications.append("high")

            analysis["findings"].append(
                f"HbA1c is {value}%, which is in the "
                f"diabetes-associated range."
            )

        elif value >= 5.7:

            classifications.append("prediabetic")

            analysis["findings"].append(
                f"HbA1c is {value}%, which is in the "
                f"prediabetic range."
            )

        else:

            classifications.append("normal")

            analysis["findings"].append(
                f"HbA1c is {value}%, which is within "
                f"the normal range."
            )


    # -------------------------
    # Fasting Blood Glucose
    # -------------------------

    fasting = results.get(
        "Fasting Blood Glucose"
    )

    if fasting:

        value = fasting["value"]

        if value >= 126:

            classifications.append("high")

            analysis["findings"].append(
                f"Fasting blood glucose is {value} mg/dl, "
                f"which is in the diabetes-associated range."
            )

        elif value >= 100:

            classifications.append("prediabetic")

            analysis["findings"].append(
                f"Fasting blood glucose is {value} mg/dl, "
                f"which is in the prediabetic range."
            )

        else:

            classifications.append("normal")

            analysis["findings"].append(
                f"Fasting blood glucose is {value} mg/dl, "
                f"which is within the normal range."
            )


    # -------------------------
    # Postprandial Blood Glucose
    # -------------------------

    ppbs = results.get(
        "Postprandial Blood Glucose"
    )

    if ppbs:

        value = ppbs["value"]

        if value >= 200:

            classifications.append("high")

            analysis["findings"].append(
                f"Postprandial blood glucose is {value} mg/dl, "
                f"which is elevated."
            )

        elif value >= 140:

            classifications.append("prediabetic")

            analysis["findings"].append(
                f"Postprandial blood glucose is {value} mg/dl, "
                f"which is above the expected range."
            )

        else:

            classifications.append("normal")

            analysis["findings"].append(
                f"Postprandial blood glucose is {value} mg/dl, "
                f"which is within the expected range."
            )


    # -------------------------
    # Random Blood Glucose
    # -------------------------

    random_glucose = results.get(
        "Random Blood Glucose"
    )

    if random_glucose:

        value = random_glucose["value"]

        if value >= 200:

            classifications.append("high")

            analysis["findings"].append(
                f"Random blood glucose is {value} mg/dl, "
                f"which is significantly elevated."
            )

        else:

            classifications.append("normal")

            analysis["findings"].append(
                f"Random blood glucose is {value} mg/dl, "
                f"which is below the 200 mg/dl threshold."
            )


    # -------------------------
    # Overall Classification
    # -------------------------

    if "high" in classifications:

        analysis["status"] = (
            "High diabetes-related findings detected"
        )

        analysis["severity"] = "high"

        analysis["message"] = (
            "One or more diabetes-related parameters "
            "are in a high or diabetes-associated range. "
            "Clinical evaluation is recommended."
        )

    elif "prediabetic" in classifications:

        analysis["status"] = (
            "Prediabetic-range findings detected"
        )

        analysis["severity"] = "moderate"

        analysis["message"] = (
            "One or more glucose-related parameters "
            "are in a prediabetic range."
        )

    elif classifications:

        analysis["status"] = "Normal"

        analysis["severity"] = "normal"

        analysis["message"] = (
            "The detected diabetes-related parameters "
            "are within the expected ranges."
        )

    else:

        analysis["status"] = (
            "No diabetes-related values detected"
        )

        analysis["severity"] = "normal"

        analysis["message"] = (
            "No supported diabetes-related laboratory "
            "parameters were detected in this report."
        )


    return analysis

def analyze_cbc(results):

    analysis = {
        "status": "Normal CBC",
        "severity": "normal",
        "message": "",
        "findings": []
    }

    abnormal_count = 0

    cbc_tests = [
        "Haemoglobin",
        "Packed Cell Volume",
        "Total Leucocyte Count (TLC)",
        "RBC Count",
        "MCV",
        "MCH",
        "MCHC",
        "Platelet Count",
        "MPV",
        "RDW"
    ]

    for test in cbc_tests:

        if test not in results:
            continue

        status = results[test]["status"]
        value = results[test]["value"]
        reference = results[test]["reference_range"]

        if status == "High":

            abnormal_count += 1

            analysis["findings"].append(
                f"{test} is high ({value}), "
                f"above the reference range of {reference}."
            )

        elif status == "Low":

            abnormal_count += 1

            analysis["findings"].append(
                f"{test} is low ({value}), "
                f"below the reference range of {reference}."
            )


    # No CBC values detected

    if not any(test in results for test in cbc_tests):

        analysis["status"] = "No CBC values detected"

        analysis["message"] = (
            "No supported CBC parameters were detected "
            "in this report."
        )

        return analysis


    # Classification

    if abnormal_count == 0:

        analysis["status"] = "Normal CBC"

        analysis["severity"] = "normal"

        analysis["message"] = (
            "All detected CBC parameters are within "
            "their specified reference ranges."
        )

    elif abnormal_count <= 2:

        analysis["status"] = "Mild CBC abnormalities detected"

        analysis["severity"] = "moderate"

        analysis["message"] = (
            "A small number of CBC parameters are "
            "outside their specified reference ranges."
        )

    else:

        analysis["status"] = "Multiple CBC abnormalities detected"

        analysis["severity"] = "high"

        analysis["message"] = (
            "Multiple CBC parameters are outside "
            "their specified reference ranges and "
            "warrant clinical evaluation."
        )


    return analysis

# ============================================================
# MASTER BLOOD REPORT EXTRACTION
# ============================================================

def extract_blood_report_values(pdf_path):

    results = {}

    # KFT
    kft_results = extract_kft_values(pdf_path)

    for test, data in kft_results.items():
        results[test] = data

    # CBC
    cbc_results = extract_cbc_values(pdf_path)

    for test, data in cbc_results.items():
        results[test] = data

    # Diabetes
    diabetes_results = extract_diabetes_values(pdf_path)

    for test, data in diabetes_results.items():
        results[test] = data

    return results



def generate_clinical_guidance(results):
    guidance = []

    rules = {
        "Creatinine": {
            "High": (
                "Possible explanations include dehydration, certain "
                "medications, or altered kidney function.",
                "Review eGFR, previous creatinine values, hydration, "
                "medications, and urine albumin when appropriate."
            ),
            "Low": (
                "A low value can be associated with lower muscle mass "
                "and other factors; it does not by itself indicate "
                "kidney disease.",
                "Consider muscle mass, nutritional context, and other "
                "clinical findings."
            )
        },
        "Urea": {
            "High": (
                "Possible explanations include dehydration, higher "
                "protein intake, medication effects, or altered kidney "
                "function.",
                "Review creatinine, eGFR, hydration, and clinical context."
            )
        },
        "eGFR (CKD-EPI 2021)": {
            "Low": (
                "A reduced value can be associated with impaired kidney "
                "function, but one result alone does not establish "
                "chronic kidney disease.",
                "Review creatinine trends, urine albumin, previous "
                "results, and whether the reduction persists."
            )
        },
        "Haemoglobin": {
            "Low": (
                "Possible explanations include iron deficiency, vitamin "
                "B12 or folate deficiency, blood loss, or chronic illness.",
                "Review MCV, RDW, RBC count, symptoms, and iron studies "
                "when clinically appropriate."
            ),
            "High": (
                "Possible explanations include dehydration, smoking, "
                "or increased red-cell production.",
                "Review hydration, oxygen-related history, and other "
                "CBC findings."
            )
        },
        "Platelet Count": {
            "Low": (
                "Possible explanations include recent infection, "
                "medication effects, immune conditions, or laboratory "
                "variation.",
                "Review the degree of reduction, other CBC findings, "
                "symptoms, and whether repeat testing is needed."
            ),
            "High": (
                "Possible explanations include recent infection, "
                "inflammation, iron deficiency, or other conditions.",
                "Review the CBC pattern, clinical history, and whether "
                "the elevation persists."
            )
        },
        "Total Leucocyte Count (TLC)": {
            "Low": (
                "Possible explanations include some infections, "
                "medication effects, or bone-marrow-related conditions.",
                "Review the differential white-cell count, medications, "
                "symptoms, and other CBC results."
            ),
            "High": (
                "Possible explanations include infection, inflammation, "
                "stress responses, or medication effects.",
                "Review the differential count, symptoms, and clinical "
                "history."
            )
        },
        "Fasting Blood Glucose": {
            "High": (
                "Possible explanations include impaired glucose "
                "regulation, illness, stress, or treatment-related factors.",
                "Confirm fasting conditions and review HbA1c, symptoms, "
                "and relevant treatment history."
            )
        },
        "HbA1c": {
            "Unknown": (
                "Interpret using the reported value and an appropriate "
                "clinical threshold; the extractor may not classify "
                "this test's reference format automatically.",
                "Review the HbA1c value, relevant conditions affecting "
                "its reliability, and confirmatory testing when indicated."
            )
        }
    }

    for test, result in results.items():
        status = result.get("status", "Unknown")
        value = result.get("value")

        # HbA1c uses clinical thresholds because its extracted
        # reference format may not be a numeric lower-upper range.
        if test == "HbA1c" and value is not None:
            if value >= 6.5:
                status = "High"
            elif value >= 5.7:
                status = "Borderline"
            else:
                continue

        test_rules = rules.get(test, {})
        explanation = test_rules.get(status)

        if not explanation and status == "Borderline":
            explanation = (
                "This result falls in a range that may warrant further "
                "assessment; it is not a diagnosis by itself.",
                "Review the reported value, testing conditions, and "
                "other glucose-related results."
            )

        if explanation:
            possible_reasons, recommended_review = explanation

            guidance.append({
                "test": test,
                "value": value,
                "unit": result.get("unit", ""),
                "status": status,
                "possible_reasons": possible_reasons,
                "recommended_review": recommended_review
            })

    return guidance

# ============================================================
# MASTER BLOOD REPORT ANALYSIS
# ============================================================

def analyze_blood_report(results):

    analysis = {
        "status": "No significant abnormality detected",
        "severity": "normal",
        "findings": [],
        "sections": [],
        "clinical_guidance": generate_clinical_guidance(results)
    }

    # -------------------------
    # Kidney Function
    # -------------------------

    kidney_analysis = analyze_kidney_function(results)

    if kidney_analysis["findings"]:

        analysis["sections"].append({
            "name": "Kidney Function",
            "status": kidney_analysis["status"],
            "message": kidney_analysis["message"],
            "findings": kidney_analysis["findings"]
        })

        analysis["findings"].extend(
            kidney_analysis["findings"]
        )


    # -------------------------
    # Diabetes
    # -------------------------

    diabetes_analysis = analyze_diabetes(results)

    if diabetes_analysis["findings"]:

        analysis["sections"].append({
            "name": "Diabetes Screening",
            "status": diabetes_analysis["status"],
            "message": diabetes_analysis["message"],
            "findings": diabetes_analysis["findings"]
        })

        analysis["findings"].extend(
            diabetes_analysis["findings"]
        )


    # -------------------------
    # CBC
    # -------------------------

    # -------------------------
# CBC
# -------------------------

    cbc_analysis = analyze_cbc(results)

    if any(
     test in results
      for test in [
          "Haemoglobin",
          "Packed Cell Volume",
          "Total Leucocyte Count (TLC)",
          "RBC Count",
          "MCV",
         "MCH",
         "MCHC",
         "Platelet Count",
         "MPV",
         "RDW"
        ]
    ):

        analysis["sections"].append({
          "name": "CBC",
         "status": cbc_analysis["status"],
         "message": cbc_analysis["message"],
         "findings": cbc_analysis["findings"]
        })

        analysis["findings"].extend(
        cbc_analysis["findings"]
        )


    # -------------------------
    # Overall Result
    # -------------------------

    # -------------------------
# Overall Result
# -------------------------

    if analysis["sections"]:

        analysis["status"] = "Abnormal findings detected"
        analysis["severity"] = "moderate"

    else:

       analysis["status"] = "No significant abnormality detected"
       analysis["severity"] = "normal"


    return analysis