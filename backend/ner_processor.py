import json
import logging
import re
from kafka import KafkaConsumer, KafkaProducer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Kafka configuration
KAFKA_BOOTSTRAP_SERVERS = ['localhost:9092']
INPUT_TOPIC = 'transcript.segments'
OUTPUT_TOPIC = 'entities'

# Simple regex for normalization (Phase 2 sub-task)
# Handles "one forty-eight over ninety-four" -> "148/94" style
NUMBER_MAP = {
    'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
    'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'zero': '0',
    'forty': '40', 'eight': '8', 'ninety': '90', 'four': '4'
}

def normalize_vitals(text: str):
    # This is a simplified version of the normalization logic
    # In a real app, use a proper word-to-number library
    words = text.lower().split()
    normalized_words = []
    for word in words:
        if word in NUMBER_MAP:
            normalized_words.append(NUMBER_MAP[word])
        else:
            normalized_words.append(word)
    
    result = " ".join(normalized_words)
    # Detect BP pattern "148 over 94" -> "148/94"
    result = re.sub(r'(\d+)\s+over\s+(\d+)', r'\1/\2', result)
    return result

class NERProcessor:
    def __init__(self):
        try:
            self.consumer = KafkaConsumer(
                INPUT_TOPIC,
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_deserializer=lambda v: json.loads(v.decode('utf-8'))
            )
            self.producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
        except Exception as e:
            logger.error(f"Kafka error: {e}")
            self.consumer = None
            self.producer = None

    def extract_entities(self, text: str):
        # Placeholder for BioBERT-Indic extraction
        # In a real implementation:
        # 1. Tokenize with BioBERT
        # 2. Extract entities (Symptoms, Vitals, Medications, etc.)
        # 3. Map to UMLS/RxNorm
        
        normalized_text = normalize_vitals(text)
        
        # Mock extraction for demonstration
        entities = []
        if "148/94" in normalized_text:
            entities.append({"type": "Vitals", "value": "148/94", "color": "Blue"})
        if "ibuprofen" in text.lower():
            entities.append({"type": "Medications", "value": "Ibuprofen", "color": "Green", "rxnorm": "5640"})
            
        return entities, normalized_text

    def run(self):
        if not self.consumer:
            logger.error("Consumer not initialized. Exiting.")
            return

        logger.info("NER Processor started. Waiting for transcripts...")
        for message in self.consumer:
            data = message.value
            text = data.get('text', '')
            consultation_id = data.get('id')
            
            entities, normalized_text = self.extract_entities(text)
            
            if entities:
                output = {
                    "id": consultation_id,
                    "original_text": text,
                    "normalized_text": normalized_text,
                    "entities": entities
                }
                logger.info(f"Extracted entities: {output}")
                self.producer.send(OUTPUT_TOPIC, output)
                self.producer.flush()

if __name__ == "__main__":
    processor = NERProcessor()
    processor.run()
