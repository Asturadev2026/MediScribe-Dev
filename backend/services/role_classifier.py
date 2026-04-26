import logging

logger = logging.getLogger(__name__)


class RoleClassifier:
    def __init__(self):
        """
        Production-grade Doctor vs Patient Role Classifier

        Purpose:
        - classify speaker role as Doctor or Patient
        - assign confidence score
        - reduce speaker label flipping
        - improve hospital-safe diarization

        Output:
        {
            "role": "Doctor",
            "confidence": 0.92
        }
        """

        self.last_role = None
        self.role_lock_threshold = 0.85
        self.role_locked = False

        # Strong doctor indicators
        self.DOCTOR_KEYWORDS = [
            "take this medicine",
            "prescribe",
            "tablet",
            "medicine",
            "report",
            "test",
            "how long",
            "since when",
            "what problem",
            "what happened",
            "how are you feeling",
            "blood pressure",
            "sugar level",
            "come for follow up",
            "twice daily",
            "after food",
            "before food",
            "check this",
            "i will prescribe",
            "symptoms",
            "dawa",
            "kab se",
            "kya takleef",
            "jaanch",
            "goli",
            "din mein",
            "parcha",
            "dikhao",
            "baithiye",
            "let jaiye",
            "tongue dikhao",
            "breath lo",
            "blood test",
            "x-ray",
            "next patient",
            "next",
            "prescription",
            "clinic"
        ]

        # Strong patient indicators
        self.PATIENT_KEYWORDS = [
            "doctor sahab",
            "doctor mujhe",
            "doctor",
            "doc",
            "mujhe",
            "mera",
            "pain",
            "dard",
            "bukhaar",
            "fever",
            "cough",
            "cold",
            "it hurts",
            "since yesterday",
            "kal se",
            "pet dard",
            "sar dard",
            "vomiting",
            "weakness",
            "thakan",
            "haan",
            "nahi",
            "yes",
            "no",
            "yes doctor",
            "no doctor",
            "takleef",
            "problem ho rahi",
            "chakkar",
            "khansi",
            "zukham",
            "thakan",
            "kamzori",
            "nind nahi",
            "body ache",
            "pet saaf",
            "theek nahi lag raha"
        ]

        # Question patterns usually indicate doctor
        self.DOCTOR_QUESTION_PATTERNS = [
            "since when",
            "how long",
            "what happened",
            "where is the pain",
            "do you have",
            "any fever",
            "any cough",
            "kab se",
            "kya hua",
            "kahan dard hai"
        ]

    def _normalize_text(self, text):
        if not text:
            return ""
        return text.lower().strip()

    def _score_doctor(self, text):
        """
        Calculate doctor probability score
        """
        score = 0.0

        # Exact match or distinct keywords
        words = text.split()
        if len(words) > 0:
            for keyword in self.DOCTOR_KEYWORDS:
                if keyword in text:
                    score += 0.35

            for pattern in self.DOCTOR_QUESTION_PATTERNS:
                if pattern in text:
                    score += 0.40

        # Questions often indicate doctor
        if "?" in text:
            score += 0.10

        return min(score, 1.0)

    def _score_patient(self, text):
        """
        Calculate patient probability score
        """
        score = 0.0

        for keyword in self.PATIENT_KEYWORDS:
            # Word boundary check for short words like 'doc', 'no', 'yes'
            if keyword in ["no", "yes", "doc"]:
                if f" {keyword} " in f" {text} " or text.startswith(f"{keyword} ") or text.endswith(f" {keyword}") or text == keyword:
                    score += 0.35
            elif keyword in text:
                score += 0.35

        # Short responses after doctor often indicate patient
        if len(text.split()) <= 4:
            score += 0.20

        return min(score, 1.0)

    def classify_role(self, text):
        """
        Main role classification method

        Returns:
        {
            "role": "Doctor" / "Patient",
            "confidence": float
        }
        """

        try:
            text = self._normalize_text(text)

            if not text:
                return {
                    "role": self.last_role or "Doctor",
                    "confidence": 0.50
                }

            doctor_score = self._score_doctor(text)
            patient_score = self._score_patient(text)

            # Role locking for stability
            if self.role_locked and self.last_role:
                if self.last_role == "Doctor" and doctor_score >= 0.40:
                    return {
                        "role": "Doctor",
                        "confidence": max(doctor_score, 0.85)
                    }

                if self.last_role == "Patient" and patient_score >= 0.40:
                    return {
                        "role": "Patient",
                        "confidence": max(patient_score, 0.85)
                    }

            # Final decision
            if doctor_score >= patient_score:
                role = "Doctor"
                confidence = doctor_score
            else:
                role = "Patient"
                confidence = patient_score

            # Lock role if confidence is strong
            if confidence >= self.role_lock_threshold:
                self.role_locked = True

            self.last_role = role

            logger.info(
                f"Role classified: {role} | confidence={confidence:.2f}"
            )

            return {
                "role": role,
                "confidence": round(confidence, 2)
            }

        except Exception as e:
            logger.error(
                f"Role classification error: {str(e)}"
            )

            return {
                "role": self.last_role or "Doctor",
                "confidence": 0.50
            }