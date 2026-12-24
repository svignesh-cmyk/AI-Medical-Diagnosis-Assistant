import json
def _assistant_json(value):
    """Safely decode JSON stored in SQLite."""
    if isinstance(value, (dict, list)):
        return value

    try:
        return json.loads(value) if value else {}
    except (ValueError, TypeError):
        return {}


def _format_imaging_results(results):
    """Convert model output into readable text instead of raw JSON."""
    if isinstance(results, dict):
        parts = []

        for key, value in results.items():
            label = str(key).replace("_", " ").strip().title()

            if isinstance(value, (dict, list)):
                nested = _format_imaging_results(value)
                if nested:
                    parts.append(f"{label}: {nested}")
            else:
                parts.append(f"{label}: {value}")

        return "; ".join(parts)

    if isinstance(results, list):
        return "; ".join(
            _format_imaging_results(item)
            if isinstance(item, (dict, list))
            else str(item)
            for item in results
        )

    return str(results) if results is not None else ""


def _clinical_explanation(test, status):
    """Local clinical knowledge rules; not a diagnosis."""
    name = test.lower()

    rules = [
        (("creatinine",), "high",
         "Possible explanations include dehydration, certain medicines, "
         "or altered kidney function. Review eGFR, previous results, "
         "hydration, medicines, and urine albumin when appropriate."),
        (("egfr",), "low",
         "A reduced eGFR may be associated with impaired kidney function. "
         "One result alone does not establish chronic kidney disease. "
         "Review creatinine trends, urine albumin, and whether the "
         "reduction persists."),
        (("urea", "bun"), "high",
         "Possible explanations include dehydration, protein intake, "
         "medication effects, or altered kidney function. Interpret "
         "alongside creatinine and eGFR."),
        (("hba1c", "glycated haemoglobin", "glycated hemoglobin"),
         "borderline",
         "An HbA1c of 5.7–6.4% is commonly classified as the "
         "prediabetes range. Review the full clinical context and "
         "confirmatory testing when appropriate."),
        (("hba1c", "glycated haemoglobin", "glycated hemoglobin"),
         "high",
         "An HbA1c of 6.5% or higher is in the diabetes-associated "
         "range. Diagnosis usually requires confirmation unless "
         "the clinical circumstances establish it."),
        (("glucose", "fbs", "fpg", "rbs", "rpg", "ppbs"),
         "high",
         "Glucose can be affected by fasting status, meals, illness, "
         "stress, and treatment. Review the test conditions and "
         "related glucose results."),
        (("haemoglobin", "hemoglobin", "hb"), "low",
         "Possible explanations include iron or vitamin deficiency, "
         "blood loss, or chronic illness. Review MCV, RDW, symptoms, "
         "and iron studies when appropriate."),
        (("platelet",), "low",
         "Possible explanations include infection, medication effects, "
         "immune conditions, or laboratory variation. Review the count, "
         "other CBC results, symptoms, and repeat testing if appropriate."),
        (("platelet",), "high",
         "Possible explanations include infection, inflammation, iron "
         "deficiency, or other conditions. Review the CBC and clinical "
         "history."),
        (("packed cell volume", "pcv", "hematocrit"), "low",
         "A low value may accompany anaemia or changes in blood volume. "
         "Review haemoglobin, RBC count, indices, and clinical context."),
        (("rbc count",), "low",
         "A low RBC count can occur with anaemia, blood loss, nutritional "
         "deficiency, or other conditions. Interpret alongside haemoglobin, "
         "PCV, MCV, and RDW."),
        (("total leucocyte", "tlc", "white blood"), "high",
         "An elevated white-cell count can occur with infection, "
         "inflammation, stress, or medication effects. Review the "
         "differential count and symptoms."),
        (("total leucocyte", "tlc", "white blood"), "low",
         "A low white-cell count can be associated with some infections, "
         "medicines, or other conditions. Review the differential count "
         "and clinical history."),
        (("rdw",), "high",
         "A high RDW indicates variation in red-cell size. Review "
         "haemoglobin, MCV, and iron or vitamin studies when appropriate."),
    ]

    for markers, expected_status, explanation in rules:
        if any(marker in name for marker in markers):
            if status.lower() == expected_status:
                return explanation

    return (
        "The significance depends on the value, laboratory reference "
        "range, related tests, symptoms, and medical history. "
        "Review these factors before drawing a conclusion."
    )


def build_clinical_answer(
    question, patient, blood_reports, imaging_reports
):
    """Answer doctor questions using the selected patient's saved data."""

    q = question.lower().strip()
    patient_name = patient["name"]

    if not q:
        return "Please enter a question about this patient's records."

    # -------------------------------------------------
    # PATIENT HISTORY
    # -------------------------------------------------
    if any(word in q for word in (
        "history", "medical history", "patient details",
        "patient information", "background"
    )):
        history = patient["medical_history"] or "No medical history recorded."

        return (
            f"Patient: {patient_name}\n"
            f"Patient ID: {patient['patient_id']}\n"
            f"Age: {patient['age'] or 'Not recorded'}\n"
            f"Gender: {patient['gender'] or 'Not recorded'}\n"
            f"Blood group: {patient['blood_group'] or 'Not recorded'}\n"
            f"Medical history: {history}"
        )

    # Decode saved blood reports, newest first.
    blood_data = []
    for report in blood_reports:
        blood_data.append({
            "report": report,
            "values": _assistant_json(report["extracted_data"]),
            "analysis": _assistant_json(report["analysis"])
        })

    # -------------------------------------------------
    # BLOOD REPORT SUMMARY
    # -------------------------------------------------
    
    if (
    any(word in q for word in (
        "blood report", "blood test",
        "laboratory report", "lab report"
    ))
    or (
        any(word in q for word in ("summarize", "summary"))
        and not any(word in q for word in (
            "x-ray", "xray", "mri", "imaging",
            "scan", "tumor", "tumour", "image finding"
           ))
        )
         ):
        

        if not blood_data:
            return "No saved blood reports were found for this patient."

        latest = blood_data[0]
        lines = [
            f"Latest blood report for {patient_name}:",
            f"Date: {latest['report']['created_at']}",
        ]

        analysis = latest["analysis"]
        lines.append(
            f"Overall analysis: "
            f"{analysis.get('status', 'Not available')}"
        )

        findings = analysis.get("findings", [])
        if findings:
            lines.append("Recorded findings:")
            lines.extend(f"- {item}" for item in findings)

        abnormal_values = [
            (test, data)
            for test, data in latest["values"].items()
            if data.get("status") in ("High", "Low")
        ]

        if abnormal_values:
            lines.append("Values flagged by the parser:")
            for test, data in abnormal_values:
                lines.append(
                    f"- {test}: {data.get('value')} "
                    f"{data.get('unit', '')} "
                    f"({data.get('status')}; reference: "
                    f"{data.get('reference_range', 'unavailable')})"
                )

        if not findings and not abnormal_values:
            lines.append(
                "No recorded findings or explicitly high/low values "
                "were available in the saved analysis."
            )

        return "\n".join(lines)

    # -------------------------------------------------
    # PREVIOUS VS CURRENT BLOOD REPORT
    # -------------------------------------------------
    if any(word in q for word in (
        "compare", "comparison", "previous report",
        "change", "trend", "increased", "decreased",
        "improved", "worsened"
    )):
        if len(blood_data) < 2:
            return (
                "At least two saved blood reports are needed to compare "
                "previous and current results."
            )

        current = blood_data[0]
        previous = blood_data[1]
        lines = ["Blood report changes (newest versus previous):"]

        common = [
            test for test in current["values"]
            if test in previous["values"]
        ]

        for test in common:
            new_item = current["values"][test]
            old_item = previous["values"][test]

            try:
                new_value = float(new_item["value"])
                old_value = float(old_item["value"])
            except (ValueError, TypeError, KeyError):
                continue

            if new_value > old_value:
                direction = "increased"
            elif new_value < old_value:
                direction = "decreased"
            else:
                direction = "unchanged"

            lines.append(
                f"- {test}: {old_value:g} → {new_value:g} "
                f"{new_item.get('unit', '')} ({direction})."
            )

        if not common:
            lines.append(
                "No common extracted tests were available for comparison."
            )

        lines.append(
            "A numerical change alone does not establish improvement "
            "or deterioration. Interpret values using reference ranges "
            "and clinical context."
        )
        return "\n".join(lines)

    # -------------------------------------------------
    # IMAGING SUMMARY
    # -------------------------------------------------
    if any(word in q for word in (
        "x-ray", "xray", "mri", "imaging", "scan",
        "tumor", "tumour", "image finding"
    )):
        matching = []

        for report in imaging_reports:
            scan_type = report["scan_type"]
            if "xray" in q or "x-ray" in q:
                if "x-ray" not in scan_type.lower() and "xray" not in scan_type.lower():
                    continue
            elif "mri" in q:
                if "mri" not in scan_type.lower():
                    continue

            matching.append(report)

        if not matching:
            return "No matching saved imaging reports were found for this patient."

        lines = [f"Saved imaging findings for {patient_name}:"]

        for report in matching:
            results = _assistant_json(report["results"])
            readable = _format_imaging_results(results)

            lines.append(
                f"- {report['scan_type']} ({report['created_at']}): "
                f"{readable or 'No readable result saved.'}"
            )

        lines.append(
            "These are saved model outputs, not a substitute for "
            "interpretation by a qualified radiologist or clinician."
        )
        return "\n".join(lines)

    # -------------------------------------------------
    # ABNORMALITY QUESTIONS
    # -------------------------------------------------
    if blood_data:
        latest_values = blood_data[0]["values"]

        aliases = {
            "egfr": ("egfr",),
            "kidney": ("creatinine", "egfr", "urea", "bun"),
            "creatinine": ("creatinine",),
            "urea": ("urea",),
            "bun": ("bun",),
            "hba1c": ("hba1c", "glycated haemoglobin", "glycated hemoglobin"),
            "sugar": ("glucose", "hba1c", "fbs", "fpg", "rbs", "ppbs"),
            "glucose": ("glucose", "fbs", "fpg", "rbs", "ppbs"),
            "diabetes": ("glucose", "hba1c", "fbs", "fpg", "rbs", "ppbs"),
            "haemoglobin": ("haemoglobin", "hemoglobin"),
            "hemoglobin": ("haemoglobin", "hemoglobin"),
            "pcv": ("packed cell volume", "pcv"),
            "rbc": ("rbc count",),
            "platelet": ("platelet",),
            "tlc": ("tlc", "total leucocyte"),
            "rdw": ("rdw",),
            "mcv": ("mcv",),
            "mch": ("mch",),
        }

        requested_tests = set()

        for alias, markers in aliases.items():
            if alias in q:
                for test in latest_values:
                    if any(marker in test.lower() for marker in markers):
                        requested_tests.add(test)

        # If the question says "abnormal" but no specific test,
        # show all currently flagged high/low values.
        if not requested_tests and any(word in q for word in (
            "abnormal", "high", "low", "why", "explain", "reason"
        )):
            requested_tests = {
                test for test, data in latest_values.items()
                if data.get("status") in ("High", "Low")
            }

        if requested_tests:
            lines = ["Relevant findings from the latest saved blood report:"]

            for test in latest_values:
                if test not in requested_tests:
                    continue

                data = latest_values[test]
                status = data.get("status", "Unknown")
                lines.append(
                    f"\n{test}: {data.get('value')} "
                    f"{data.get('unit', '')} — {status}. "
                    f"Reference range: "
                    f"{data.get('reference_range', 'not recorded')}."
                )

                lines.append(
                    "Possible explanation: "
                    + _clinical_explanation(test, status)
                )

            lines.append(
                "\nClinical note: possible explanations are not confirmed "
                "causes. Interpret results with the patient's history, "
                "symptoms, and other investigations."
            )
            return "\n".join(lines)

    # -------------------------------------------------
    # GENERAL PATIENT RECORD OVERVIEW
    # -------------------------------------------------
    return (
        f"Records available for {patient_name}:\n"
        f"- Medical history: "
        f"{'Recorded' if patient['medical_history'] else 'Not recorded'}\n"
        f"- Saved blood reports: {len(blood_reports)}\n"
        f"- Saved imaging reports: {len(imaging_reports)}\n\n"
        "Try asking for a blood report summary, a specific abnormality "
        "such as creatinine or HbA1c, the previous-versus-current blood "
        "comparison, an X-ray/MRI summary, or the patient's medical history."
    )
