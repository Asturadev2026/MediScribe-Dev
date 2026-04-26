import re
import logging

logger = logging.getLogger(__name__)

class NERService:
    def __init__(self):
        # Clinical entity patterns
        self.patterns = {
            "Vitals": r'(\d{2,3}/\d{2,3})|(\d{2,3}\s+over\s+\d{2,3})|(\d{2,3}\s+bpm)|(\d{2,3}\.?\d?\s*°F)',
            "Medication": r'(ibuprofen|paracetamol|naproxen|amlodipine|metformin|aspirin|crocin|dollo|davai|dawa)',
            "Symptom": r'(dull ache|pain|headache|dizzy|dizziness|fever|cough|shortness of breath|breathlessness|dard|bukhaar|khansi|chakkar|zukaam)',
            "Anatomy": r'(lower back|chest|head|neck|stomach|abdomen|knees|joints|sar|pet|dil|seena|peeth)',
            "Temporal": r'(\d+\s+(weeks|days|months|years|hours)|kal se|parso se)'
        }
        
        self.colors = {
            "Symptom": "Orange",
            "Vitals": "Blue",
            "Medication": "Green",
            "Anatomy": "Purple",
            "Temporal": "Grey"
        }

    def extract_entities(self, text: str):
        logger.info(f"Extracting entities from: {text}")
        entities = []
        text_lower = text.lower()
        
        for entity_type, pattern in self.patterns.items():
            matches = re.finditer(pattern, text_lower if entity_type != "Vitals" else text)
            for match in matches:
                value = match.group()
                logger.info(f"Found match: {value} ({entity_type})")
                
                # Normalization for BP
                if entity_type == "Vitals" and "over" in value:
                    normalized_value = value.replace(" over ", "/")
                else:
                    normalized_value = value
                
                entities.append({
                    "type": entity_type,
                    "value": normalized_value,
                    "color": self.colors.get(entity_type, "Grey")
                })
        
        return entities

    def normalize_text(self, text: str, entities: list):
        # Replace spoken vitals with normalized versions in the text
        normalized_text = text
        for entity in entities:
            if entity["type"] == "Vitals" and "/" in entity["value"]:
                # Find the original spoken version to replace
                spoken = entity["value"].replace("/", " over ")
                normalized_text = normalized_text.replace(spoken, entity["value"])
        return normalized_text
