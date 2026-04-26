import logging

logger = logging.getLogger(__name__)


class SummaryService:
    def __init__(self):
        """
        Production-grade SOAP note generator

        Optimized for:
        - doctor-patient consultations
        - hospital deployment
        - structured medical notes
        - audit-safe summaries
        """

    def _deduplicate(self, items):
        """
        Remove duplicate text safely
        while preserving order
        """
        seen = set()
        result = []

        for item in items:
            clean = item.strip()

            if clean and clean not in seen:
                seen.add(clean)
                result.append(clean)

        return result

    def _extract_subjective(self, transcripts):
        """
        SUBJECTIVE:
        Patient complaints, symptoms, duration,
        pain descriptions, illness history
        """

        subjective_parts = []

        for segment in transcripts:
            speaker = segment.get("speaker", "")
            text = segment.get("text", "")
            entities = segment.get("entities", [])

            # Prefer patient statements
            if speaker == "Patient":
                if any(
                    e.get("type") == "Symptom"
                    for e in entities
                ):
                    subjective_parts.append(text)

        subjective_parts = self._deduplicate(
            subjective_parts
        )

        if subjective_parts:
            return " ".join(subjective_parts)

        return (
            "Patient presents for clinical evaluation. "
            "History available in consultation transcript."
        )

    def _extract_objective(self, transcripts):
        """
        OBJECTIVE:
        Vitals, examination findings,
        measurable observations
        """

        objective_parts = []

        for segment in transcripts:
            text = segment.get("text", "")
            entities = segment.get("entities", [])

            if any(
                e.get("type") == "Vital"
                for e in entities
            ):
                objective_parts.append(text)

        objective_parts = self._deduplicate(
            objective_parts
        )

        if objective_parts:
            return " ".join(objective_parts)

        return (
            "Vitals and physical examination findings "
            "to be verified from clinical records."
        )

    def _extract_assessment(self, suggestions):
        """
        ASSESSMENT:
        Probable diagnosis list
        """

        diagnoses = suggestions.get(
            "diagnoses",
            []
        )

        if not diagnoses:
            return (
                "Clinical assessment pending "
                "further evaluation and physician review."
            )

        clean_diagnoses = []

        for d in diagnoses:
            label = d.get("label", "Unknown")
            code = d.get("code", "N/A")

            clean_diagnoses.append(
                f"{label} ({code})"
            )

        clean_diagnoses = self._deduplicate(
            clean_diagnoses
        )

        return (
            "Initial clinical assessment suggests: "
            + ", ".join(clean_diagnoses)
        )

    def _extract_plan(self, suggestions):
        """
        PLAN:
        Medicines, follow-up, tests,
        physician instructions
        """

        plan = suggestions.get(
            "plan",
            []
        )

        if not plan:
            return (
                "Follow-up evaluation and treatment "
                "as per physician guidance."
            )

        plan_items = []

        for p in plan:
            name = p.get("name", "Medication")
            dosage = p.get(
                "dosage",
                "as directed"
            )

            item = f"{name} ({dosage})"
            plan_items.append(item)

        plan_items = self._deduplicate(
            plan_items
        )

        return " ; ".join(plan_items)

    def generate_soap_note(
        self,
        transcripts,
        suggestions
    ):
        """
        Final SOAP Note Generator

        Hospital-safe version:
        - structured
        - deduplicated
        - doctor-review ready
        """

        try:
            subjective = self._extract_subjective(
                transcripts
            )

            objective = self._extract_objective(
                transcripts
            )

            assessment = self._extract_assessment(
                suggestions
            )

            plan = self._extract_plan(
                suggestions
            )

            soap_note = {
                "subjective": subjective,
                "objective": objective,
                "assessment": assessment,
                "plan": plan,
                "status": "Doctor Review Required"
            }

            logger.info(
                "SOAP note generated successfully"
            )

            return soap_note

        except Exception as e:
            logger.error(
                f"SOAP generation error: {str(e)}"
            )

            return {
                "subjective": "Unable to generate summary.",
                "objective": "Clinical review required.",
                "assessment": "Pending physician evaluation.",
                "plan": "Manual review recommended.",
                "status": "Fallback Mode"
            }