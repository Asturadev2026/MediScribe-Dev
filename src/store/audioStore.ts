import { create } from 'zustand';

interface TranscriptEntity {
  type: string;
  value: string;
  color: string;
}

interface TranscriptSegment {
  id: string;
  speaker: string;
  text: string;
  timestamp: number;
  entities?: TranscriptEntity[];
}

interface AudioState {
  isRecording: boolean;
  stream: MediaStream | null;
  transcripts: TranscriptSegment[];
  suggestions: {
    diagnoses: any[];
    plan: any[];
  };
  liveSoap: any;
  liveDemographics: any;
  liveVitals: any;
  volume: number;
  socket: WebSocket | null;
  language: string;
  setLanguage: (lang: string) => void;
  startRecording: (consultationId: string) => Promise<void>;
  stopRecording: () => void;
}

export const useAudioStore = create<AudioState>((set, get) => ({
  isRecording: false,
  stream: null,
  transcripts: [],
  suggestions: {
    diagnoses: [],
    plan: []
  },
  liveSoap: null,
  liveDemographics: null,
  liveVitals: null,
  volume: 0,
  socket: null as WebSocket | null,
  language: 'hi',
  setLanguage: (lang: string) => set({ language: lang }),

  startRecording: async (consultationId: string) => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true,
        },
      });

      let audioQueue: ArrayBuffer[] = [];
      let socket: WebSocket | null = null;
      
      const connect = () => {
        const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
        const wsUrl = apiUrl.replace(/^http/, 'ws');
        socket = new WebSocket(`${wsUrl}/v1/consultations/${consultationId}/audio?language=${get().language}`);
        
        socket.onopen = () => {
          console.log('WebSocket connection established');
          set({ isRecording: true, stream });
          
          // Flush buffered audio
          while (audioQueue.length > 0) {
            const chunk = audioQueue.shift();
            if (chunk) socket?.send(chunk);
          }
        };

        socket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            console.log('WebSocket Message Received:', data);
            
            if (data.type === 'transcript') {
              const newSegment: TranscriptSegment = {
                id: data.id || Math.random().toString(36).substr(2, 9),
                speaker: data.speaker || 'Patient',
                text: data.text,
                timestamp: data.timestamp || Date.now(),
                entities: data.entities || [],
              };
              
              set((state) => {
                const exists = state.transcripts.findIndex(t => t.id === newSegment.id);
                if (exists >= 0) {
                  const updated = [...state.transcripts];
                  updated[exists] = newSegment;
                  return { transcripts: updated };
                }
                return { transcripts: [...state.transcripts, newSegment] };
              });
            } else if (data.type === 'ai_suggestions') {
              set({
                suggestions: {
                  diagnoses: data.diagnoses || [],
                  plan: data.plan || []
                }
              });
            } else if (data.type === 'transcript_correction') {
              set((state) => {
                const updatedTranscripts = [...state.transcripts];
                if (data.corrections && Array.isArray(data.corrections)) {
                  data.corrections.forEach((correction: any) => {
                    const idx = updatedTranscripts.findIndex(
                      t => t.text === correction.text || (t.text && correction.text && (t.text.includes(correction.text) || correction.text.includes(t.text)))
                    );
                    if (idx !== -1) {
                      updatedTranscripts[idx] = { ...updatedTranscripts[idx], speaker: correction.role };
                    }
                  });
                }
                return {
                  transcripts: updatedTranscripts,
                  liveSoap: data.soap || state.liveSoap,
                  liveDemographics: data.reconciled_demographics || state.liveDemographics,
                  liveVitals: data.reconciled_vitals || state.liveVitals
                };
              });
            }
          } catch (err) {
            console.error('Failed to parse WebSocket message:', err);
          }
        };

        socket.onclose = () => {
          console.log('WebSocket connection closed');
          if (get().isRecording) {
            console.log('Attempting reconnection...');
            setTimeout(connect, 1000);
          }
        };

        socket.onerror = (error) => {
          console.error('WebSocket error:', error);
        };
        
        // Save socket to state
        set({ socket });
      };

      connect();
      
      // Start processing audio immediately
      const audioContext = new AudioContext({ sampleRate: 16000 });
      const source = audioContext.createMediaStreamSource(stream);
      const processor = audioContext.createScriptProcessor(512, 1, 1);

      source.connect(processor);
      processor.connect(audioContext.destination);

      processor.onaudioprocess = (e) => {
        if (!get().isRecording) return;
        
        const inputData = e.inputBuffer.getChannelData(0);
        const pcmData = new Int16Array(inputData.length);
        let sum = 0;
        for (let i = 0; i < inputData.length; i++) {
          const val = inputData[i];
          sum += val * val;
          pcmData[i] = Math.max(-1, Math.min(1, val)) * 0x7fff;
        }
        
        // Update real volume meter (roughly 10 times a second)
        if (Math.random() < 0.1) {
          const rms = Math.sqrt(sum / inputData.length);
          set({ volume: Math.min(100, rms * 500) }); // Scale for UI
        }
        
        if (socket && socket.readyState === WebSocket.OPEN) {
          socket.send(pcmData.buffer);
        } else {
          // Buffer audio if socket is not ready
          audioQueue.push(pcmData.buffer);
        }
      };

    } catch (error) {
      console.error('Error starting audio recording:', error);
    }
  },

  stopRecording: () => {
    const { stream, socket } = get();
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
    }
    if (socket && socket.readyState === WebSocket.OPEN) {
      // Send a flush command so backend finishes last transcript
      socket.send(JSON.stringify({ type: 'flush' }));
      // Give it 1.5 seconds to finish sending the final transcript back
      setTimeout(() => {
        socket.close();
        set({ socket: null });
      }, 1500);
    } else {
      set({ socket: null });
    }
    set({ isRecording: false, stream: null });
  },
}));
