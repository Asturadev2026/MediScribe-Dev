import logging
import re

logger = logging.getLogger(__name__)


class RoleClassifier:
    def __init__(self, medicine_db_service=None):
        self.last_role = None
        self.role_lock_threshold = 0.85
        self.role_locked = False
        self.consecutive_same_role = 0   # Track how many times same role repeats
        self.MAX_SAME_ROLE_STREAK = 4    # Only apply streak penalty after 4 in a row

        self.medicine_db = medicine_db_service
        self.medicine_names = set()

        # Load medicine names
        if self.medicine_db and self.medicine_db.medicines_df is not None:
            try:
                self.medicine_names = {
                    str(med).lower().strip()
                    for med in self.medicine_db.medicines_df['Medicine'].dropna()
                }
            except Exception as e:
                logger.error(f"Medicine DB load failed: {e}")

        # -------------------------------------------------------
        # Doctor intent keywords
        # NOTE: "symptoms" removed — patients ALSO describe symptoms
        # -------------------------------------------------------
        self.DOCTOR_KEYWORDS = {
            "instruction": [
                "take", "apply", "use", "start", "stop",
                "twice daily", "once daily", "after food", "before food",
                "ek tablet", "din mein", "khana khane ke baad",
                "khane se pehle", "subah shaam", "roz lena"
            ],
            "clinical": [
                "diagnosis", "test", "report", "blood pressure",
                "sugar level", "pulse", "lungs", "prescription",
                "x-ray", "ultrasound", "blood test", "urine test",
                "ecg", "hemoglobin", "bp check", "check karo",
                "jaanch", "jaanch karni hai"
            ],
            "examination": [
                "open your mouth", "deep breath", "show me",
                "tongue out", "lie down", "aankh kholo",
                "haath utha", "gardan ghuma", "pet pe haath rakhta hoon",
                "pressure deta hoon", "theek lagta hai"
            ],
            "doctor_questions": [
                "how long", "since when", "kab se", "kitne din se",
                "kya takleef", "kya hua hai", "kya problem",
                "koi allergy", "any allergy", "pehle kuch hua",
                "family mein", "smoker ho", "sharab peetay ho",
                "kahin aur dard", "neend aati hai", "bhookh lagti hai",
                "what are your", "do you have", "have you taken",
                "pehle se koi", "koi dawai chal rahi"
            ]
        }

        # -------------------------------------------------------
        # Patient expressions — things a patient would say
        # -------------------------------------------------------
        self.PATIENT_KEYWORDS = [
            # Hindi/Hinglish complaints
            "mujhe", "mera", "meri", "hume", "humara",
            "dard", "bukhaar", "bukhar", "takleef",
            "kamzori", "chakkar", "ulti", "vomiting",
            "pet mein", "sar mein", "seene mein", "pair mein",
            "khaansi", "zukam", "naak", "gala",
            # English complaints
            "pain", "fever", "cough", "cold", "weakness",
            "headache", "stomach", "chest", "throat",
            "it hurts", "i feel", "i have", "i am feeling",
            # Addressing the doctor
            "doctor sahab", "doctor ji", "doctor saab",
            "sir mujhe", "sir mera", "sir mere",
            # Affirmations / short patient responses
            "haan doctor", "nahi doctor", "haan sir", "nahi sir",
            "ji haan", "ji nahi", "thoda", "bahut",
            "kal se", "kal raat se", "do din se", "teen din se",
            "kuch din se", "subah se", "raat se"
        ]

        # Short affirmative/negative patient responses
        self.SHORT_PATIENT_RESPONSES = [
            "haan", "yes", "nahi", "no", "thoda", "little",
            "theek hai", "ji", "ji haan", "ji nahi", "okay", "ok"
        ]

        # Regex for doctor-style questions
        self.QUESTION_PATTERNS = re.compile(
            r"(since when|how long|what happened|where.*pain|any fever|any allergy"
            r"|kab se|kya hua|kya takleef|kitne din|kahin aur|koi bhi|"
            r"pehle kuch|smoker|sharab|neend|bhookh|family mein|koi dawai)",
            re.IGNORECASE
        )

    def _normalize(self, text):
        return text.lower().strip() if text else ""

    def _contains_medicine(self, words):
        return any(word in self.medicine_names for word in words)

    def _score_doctor(self, text):
        score = 0.0
        words = text.split()

        # Medicine mention → strongest Doctor signal
        if self._contains_medicine(words):
            return 0.95

        # Instruction / clinical / examination / question keywords
        for category in self.DOCTOR_KEYWORDS.values():
            if any(kw in text for kw in category):
                score += 0.3

        # Regex doctor-question patterns
        if self.QUESTION_PATTERNS.search(text):
            score += 0.4

        # Questions in general are doctor behavior
        if "?" in text:
            score += 0.15

        # Long instructional sentences lean Doctor
        if len(text.split()) > 10 and score > 0:
            score += 0.1

        return min(score, 1.0)

    def _score_patient(self, text):
        score = 0.0

        # Symptoms / complaints / addressing doctor
        matching = [kw for kw in self.PATIENT_KEYWORDS if kw in text]
        if matching:
            score += 0.35 + min(0.15, len(matching) * 0.05)

        # Very short replies after a doctor turn → Patient bias
        # (but only mild — don't over-commit on 1-2 words)
        if len(text.split()) <= 3:
            score += 0.2

        return min(score, 1.0)

    def _apply_conversation_context(self, role, confidence, text):
        """
        Apply turn-taking logic ONLY when we're very unsure.
        
        OLD LOGIC (REMOVED): Flip role if same role repeats with low confidence.
        This was wrong — doctors ask multiple questions in a row naturally.
        
        NEW LOGIC: 
        - If confidence is very low (< 0.45) AND we've seen 4+ of the same role
          in a row AND the current text is a very short reply → bias toward other role.
        - Otherwise, trust the scorer.
        """
        # Only intervene when confidence is very low
        if confidence >= 0.5:
            return role, confidence

        # After a very long streak of the same role with low confidence,
        # apply a mild bias toward the other speaker — but only for short utterances
        if (self.consecutive_same_role >= self.MAX_SAME_ROLE_STREAK
                and role == self.last_role
                and len(text.split()) <= 4):
            other = "Patient" if role == "Doctor" else "Doctor"
            logger.debug(f"[ROLE] Streak correction: {role} → {other}")
            return other, 0.45

        return role, confidence

    def classify_role(self, text):
        try:
            text = self._normalize(text)

            if not text:
                return {"role": self.last_role or "Doctor", "confidence": 0.5}

            doctor_score = self._score_doctor(text)
            patient_score = self._score_patient(text)

            role = "Doctor" if doctor_score >= patient_score else "Patient"
            confidence = max(doctor_score, patient_score)

            # Apply conservative conversational correction
            role, confidence = self._apply_conversation_context(role, confidence, text)

            # Track consecutive same-role streak
            if role == self.last_role:
                self.consecutive_same_role += 1
            else:
                self.consecutive_same_role = 0

            # Lock role if strong confidence
            if confidence >= self.role_lock_threshold:
                self.role_locked = True

            self.last_role = role

            logger.info(f"[ROLE] {role} | conf={confidence:.2f} | text={text}")

            return {"role": role, "confidence": round(confidence, 2), "needs_llm": confidence < 0.6}

        except Exception as e:
            logger.error(f"Role classification error: {e}")
            return {"role": self.last_role or "Doctor", "confidence": 0.5, "needs_llm": True}