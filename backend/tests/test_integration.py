import sys
import os
import numpy as np
import logging

# Add the backend directory to the path so we can import services
if os.path.basename(os.getcwd()) == "backend":
    sys.path.append(os.getcwd())
else:
    sys.path.append(os.path.join(os.getcwd(), "backend"))

from services.medicine_db_service import MedicineDBService
from services.diarization_service import DiarizationService
from services.rag_service import RAGService

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("IntegrationTest")

def test_database():
    logger.info("--- Testing Medicine Database Lookups ---")
    db = MedicineDBService(data_dir="backend/data")
    
    # Test symptom lookup
    test_symptoms = ["fever", "chest pain"]
    logger.info(f"Querying symptoms: {test_symptoms}")
    results = db.get_recommendations_by_symptoms(test_symptoms)
    
    if results:
        for res in results:
            logger.info(f"MATCHED: {res['label']} ({res['id']})")
            logger.info(f"  - Medicines: {res['medicines']}")
            logger.info(f"  - Tests: {res['tests']}")
    else:
        logger.error("No results found for test symptoms!")

def test_diarization():
    logger.info("--- Testing Pyannote Diarization Initialization ---")
    # This will attempt to load the model from Hugging Face
    ds = DiarizationService()
    
    # Simulate a small audio chunk (1 second of random noise)
    fake_audio = np.random.randn(16000)
    speaker, score = ds.identify_speaker(fake_audio, text="Hello doctor, I have a fever.")
    
    logger.info(f"Speaker Identification Result: {speaker} (Similarity: {score:.3f})")
    if ds.inference:
        logger.info("SUCCESS: Neural (Pyannote) model is ACTIVE.")
    else:
        logger.warning("FALLBACK: Using MFCC method (check HF_TOKEN).")

def test_rag_integration():
    logger.info("--- Testing RAG Service Integration ---")
    rag = RAGService()
    
    # Mock entities extracted by NER
    mock_entities = [
        {"type": "Symptoms", "value": "fever"},
        {"type": "Symptoms", "value": "cough"}
    ]
    
    suggestions = rag.get_suggestions(mock_entities)
    logger.info(f"Diagnoses suggested: {[d['label'] for d in suggestions['diagnoses']]}")
    logger.info(f"Plan items: {len(suggestions['plan'])}")
    
    if suggestions['diagnoses']:
        logger.info("SUCCESS: RAG is correctly pulling from the Medicine DB.")

if __name__ == "__main__":
    try:
        test_database()
        print("\n")
        test_diarization()
        print("\n")
        test_rag_integration()
        logger.info("--- ALL TESTS COMPLETED ---")
    except Exception as e:
        logger.error(f"Integration test failed: {e}")
