import pandas as pd
import os
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class MedicineDBService:
    def __init__(self, data_dir: str = "backend/data"):
        self.data_dir = data_dir
        self.master_df = None
        self.symptoms_df = None
        self.medicines_df = None
        self.tests_df = None
        
        self.load_database()

    def load_database(self):
        """Load all CSV files from the data directory"""
        # Intelligent path detection:
        # If we are inside 'backend', the data is in 'data/'
        # If we are in the root, the data is in 'backend/data/'
        current_data_dir = self.data_dir
        if not os.path.exists(current_data_dir):
            if os.path.exists("data"):
                current_data_dir = "data"
            else:
                logger.error(f"Data directory not found at {self.data_dir} or 'data'")
                return

        try:
            self.master_df = pd.read_csv(os.path.join(current_data_dir, "Medscribe_Internal_Medicine_DB(Master_Disease_DB).csv"))
            self.symptoms_df = pd.read_csv(os.path.join(current_data_dir, "Medscribe_Internal_Medicine_DB(Symptoms_Lookup).csv"))
            self.medicines_df = pd.read_csv(os.path.join(current_data_dir, "Medscribe_Internal_Medicine_DB(Medicines_Lookup).csv"))
            self.tests_df = pd.read_csv(os.path.join(current_data_dir, "Medscribe_Internal_Medicine_DB(Tests_Lookup).csv"))
            
            logger.info(f"Medicine Database loaded successfully from {current_data_dir}")
            logger.info(f"Loaded {len(self.master_df)} diseases and {len(self.symptoms_df)} symptoms.")
        except Exception as e:
            logger.error(f"Error loading medicine database: {e}")

    def get_recommendations_by_symptoms(self, detected_symptoms: List[str]) -> List[Dict]:
        """
        Find matching diseases based on a list of symptoms.
        Returns a list of disease records with associated medicines and tests.
        """
        if self.master_df is None or self.symptoms_df is None:
            return []

        matched_disease_ids = set()
        
        # 1. Match symptoms in Symptoms_Lookup
        symptom_match_counts = {} # Disease ID -> Count
        
        for symptom in detected_symptoms:
            symptom_lower = symptom.lower()
            matches = self.symptoms_df[self.symptoms_df['Symptom'].str.contains(symptom_lower, case=False, na=False)]
            for _, row in matches.iterrows():
                d_id = str(row['Disease ID']).strip()
                symptom_match_counts[d_id] = symptom_match_counts.get(d_id, 0) + 1

        # 2. Sort disease IDs by match count (descending)
        sorted_disease_ids = sorted(symptom_match_counts.keys(), key=lambda x: symptom_match_counts[x], reverse=True)
        
        # 3. Retrieve top 2 disease details from Master_Disease_DB (Reduced from 5)
        recommendations = []
        for disease_id in sorted_disease_ids[:2]:
            disease_row = self.master_df[self.master_df['Disease ID'] == disease_id]
            if not disease_row.empty:
                row = disease_row.iloc[0]
                # Calculate simple confidence based on match count
                match_count = symptom_match_counts[disease_id]
                total_symptoms = len(detected_symptoms)
                confidence = min(0.6 + (match_count / max(total_symptoms, 1)) * 0.4, 0.95)
                
                recommendations.append({
                    "id": row['Disease ID'],
                    "label": row['Disease Name'],
                    "category": row['Category'],
                    "code": row['ICD-10 Code'],
                    "symptoms": row['Symptoms'],
                    "medicines": row['Medicines Prescribed'],
                    "tests": row['Diagnostic Tests'],
                    "precautions": row['Precautions'],
                    "confidence": confidence,
                    "match_count": match_count
                })
        
        return recommendations

    def get_recommendations_by_disease(self, disease_name: str) -> Optional[Dict]:
        """
        Directly look up a disease by name.
        """
        if self.master_df is None:
            return None

        match = self.master_df[self.master_df['Disease Name'].str.contains(disease_name, case=False, na=False)]
        if not match.empty:
            row = match.iloc[0]
            return {
                "id": row['Disease ID'],
                "label": row['Disease Name'],
                "code": row['ICD-10 Code'],
                "medicines": row['Medicines Prescribed'],
                "tests": row['Diagnostic Tests'],
                "precautions": row['Precautions']
            }
        return None
