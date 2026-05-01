import os
import logging
from typing import List, Dict, Any
from .medicine_db_service import MedicineDBService

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self, db_service: MedicineDBService):
        self.db = db_service

    def get_suggestions(self, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate clinical suggestions based on extracted entities using the Internal Medicine DB.
        """
        suggestions = {
            "diagnoses": [],
            "plan": []
        }
        
        # Extract symptom values from entities
        symptoms = [e["value"] for e in entities if e["type"] in ["Symptoms", "Anatomy"]]
        
        if not symptoms:
            return suggestions

        # Get recommendations from the database
        db_results = self.db.get_recommendations_by_symptoms(symptoms)
        
        if not db_results:
            return suggestions

        # Limit 'Plan' generation to the top 2 diseases to avoid clutter.
        # But show all top 5 in 'Diagnoses'.
        seen_plan_items = set()
        
        for i, res in enumerate(db_results[:5]):
            # Add to diagnoses list (top 5)
            suggestions["diagnoses"].append({
                "id": res["id"],
                "code": res["code"],
                "label": res["label"],
                "confidence": res["confidence"],
                "description": f"Common symptoms: {res['symptoms']}"
            })
            
            # Only add to plan for the TOP 1 disease ONLY to keep it extremely concise
            if i < 1:
                # Parse medicines
                medicines = res["medicines"].split(',')
                for med in medicines:
                    name = med.strip()
                    if name and name.lower() not in seen_plan_items:
                        suggestions["plan"].append({
                            "type": "Medication",
                            "name": name,
                            "dosage": "As per protocol"
                        })
                        seen_plan_items.add(name.lower())
                
                # Parse tests
                tests = res["tests"].split(',')
                for test in tests:
                    name = test.strip()
                    if name and name.lower() not in seen_plan_items:
                        suggestions["plan"].append({
                            "type": "Investigation",
                            "name": name,
                            "priority": "Routine"
                        })
                        seen_plan_items.add(name.lower())

                # Add precautions as advice
                precautions = str(res.get("precautions", "")).split(',')
                for prec in precautions:
                    name = prec.strip()
                    if name and name.lower() not in seen_plan_items:
                        suggestions["plan"].append({
                            "type": "Advice",
                            "name": name
                        })
                        seen_plan_items.add(name.lower())
            
        return suggestions
