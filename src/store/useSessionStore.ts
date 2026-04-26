import { create } from 'zustand';
import { Patient } from '../types';

interface SessionState {
  currentPatient: Patient | null;
  sessionId: string | null;
  isConsultationActive: boolean;
  setCurrentPatient: (patient: Patient | null) => void;
  startConsultation: (patient: Patient) => void;
  endConsultation: () => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  currentPatient: null,
  sessionId: null,
  isConsultationActive: false,
  setCurrentPatient: (patient) => set({ currentPatient: patient }),
  startConsultation: (patient) => set({ 
    currentPatient: patient, 
    sessionId: Math.random().toString(36).substring(7),
    isConsultationActive: true
  }),
  endConsultation: () => set({ 
    isConsultationActive: false,
    sessionId: null
  }),
}));
