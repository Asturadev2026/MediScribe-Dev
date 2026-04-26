import logging

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self):
        # Mock knowledge base based on ICMR/AIIMS guidelines
        self.guidelines = {
            "lower back": {
                "diagnosis": "Non-specific Low Back Pain",
                "code": "M54.5",
                "confidence": 0.92,
                "description": "Matches temporal profile and exacerbating factors (standing). ICMR recommends conservative management initially.",
                "plan": [
                    {"type": "Medication", "name": "Naproxen 500mg", "dosage": "PO BID PRN"},
                    {"type": "Investigation", "name": "X-Ray Lumbar Spine", "priority": "Routine"}
                ]
            },
            "headache": {
                "diagnosis": "Tension-type Headache",
                "code": "G44.2",
                "confidence": 0.85,
                "description": "Bilateral, non-throbbing. Guidelines recommend NSAIDs and lifestyle modification.",
                "plan": [
                    {"type": "Medication", "name": "Paracetamol 650mg", "dosage": "PO TID PRN"},
                    {"type": "Advice", "name": "Hydration and sleep hygiene"}
                ]
            },
            "fever": {
                "diagnosis": "Viral Fever (Non-specific)",
                "code": "A92",
                "confidence": 0.78,
                "description": "Common presentation. Monitor for warning signs (Rash, Bleeding).",
                "plan": [
                    {"type": "Medication", "name": "Dolo 650", "dosage": "PO QID"},
                    {"type": "Investigation", "name": "CBC / Platelet count", "priority": "Urgent if > 3 days"}
                ]
            }
        }

    def get_suggestions(self, entities: list):
        suggestions = {
            "diagnoses": [],
            "plan": []
        }
        
        # Simple matching based on extracted symptoms or anatomy
        found_keywords = set()
        for entity in entities:
            val = entity["value"].lower()
            for key in self.guidelines.keys():
                if key in val:
                    found_keywords.add(key)
        
        for key in found_keywords:
            guide = self.guidelines[key]
            suggestions["diagnoses"].append({
                "id": f"diag_{key}",
                "code": guide["code"],
                "label": guide["diagnosis"],
                "confidence": guide["confidence"],
                "description": guide["description"]
            })
            suggestions["plan"].extend(guide["plan"])
            
        return suggestions
