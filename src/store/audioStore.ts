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
  volume: number;
  socket: WebSocket | null;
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
  volume: 0,
  socket: null as WebSocket | null,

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
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = import.meta.env.DEV ? 'localhost:8000' : window.location.host;
        socket = new WebSocket(`${protocol}//${host}/v1/consultations/${consultationId}/audio`);
        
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
    if (socket) {
      socket.close();
    }
    set({ isRecording: false, stream: null, socket: null });
  },
}));
