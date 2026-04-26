import re

with open('main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'async def run_pipeline' in line:
        start_idx = i
        break

# Find the end of run_pipeline
end_idx = len(lines)
for i in range(start_idx + 1, len(lines)):
    if lines[i].startswith('@app.websocket'):
        end_idx = i
        break

pipeline_code = lines[start_idx:end_idx]

new_code = '''    async def run_pipeline(self, speech_data, websocket, is_final=True, segment_id=None):
        if not is_final and self.is_transcribing:
            return
            
        self.is_transcribing = True
        try:
            async with self.semaphore:
                if not self.is_active:
                    return

                loop = asyncio.get_event_loop()

                # STEP 1 → ASR
                text = await loop.run_in_executor(
                    None,
                    asr_service.transcribe,
                    speech_data,
                    self
                )

                if not text or len(text.strip()) < 2:
                    return

                # STEP 2 → Voice-based Diarization
                voice_speaker = diarization_service.identify_speaker(
                    speech_data,
                    text
                )

                # STEP 3 → NLP Role Classification
                role_result = role_classifier.classify_role(text)

                role_speaker = role_result["role"]
                confidence = role_result["confidence"]

                # STEP 4 → Final Speaker Decision
                if confidence >= 0.75:
                    final_speaker = role_speaker
                else:
                    final_speaker = voice_speaker

                # STEP 5 → NER
                entities = ner_service.extract_entities(text)

                normalized_text = ner_service.normalize_text(
                    text,
                    entities
                )

                timestamp = int(time.time())

                final_transcript = {
                    "speaker": final_speaker,
                    "text": normalized_text,
                    "entities": entities,
                    "timestamp": timestamp,
                    "confidence": confidence
                }

                if is_final:
                    # STEP 6 → Save transcript
                    sessions[self.consultation_id][
                        "transcripts"
                    ].append(final_transcript)

                    logger.info(
                        f"{final_speaker} ({confidence}) : {normalized_text}"
                    )

                    # STEP 7 → Kafka Event
                    if producer:
                        producer.send(
                            TRANSCRIPT_TOPIC,
                            {
                                "consultation_id": self.consultation_id,
                                **final_transcript
                            }
                        )

                    # STEP 8 → AI Suggestions
                    suggestions = rag_service.get_suggestions(
                        entities
                    )

                    if suggestions["diagnoses"]:
                        sessions[self.consultation_id][
                            "suggestions"
                        ]["diagnoses"].extend(
                            suggestions["diagnoses"]
                        )

                        sessions[self.consultation_id][
                            "suggestions"
                        ]["plan"].extend(
                            suggestions["plan"]
                        )

                        await websocket.send_json({
                            "type": "ai_suggestions",
                            "id": self.consultation_id,
                            **suggestions
                        })

                # STEP 9 → Live Real-Time Transcript
                await websocket.send_json({
                    "type": "transcript",
                    "id": segment_id,
                    "is_final": is_final,
                    **final_transcript
                })

        except Exception:
            logger.error(
                f"Pipeline error:\\n{traceback.format_exc()}"
            )

            try:
                await websocket.send_json({
                    "type": "error",
                    "message": "Processing failed"
                })
            except:
                pass
        finally:
            self.is_transcribing = False

'''

lines[start_idx:end_idx] = [new_code]

with open('main.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)
