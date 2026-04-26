export interface Patient {
  id: string;
  uhid: string;
  abhaId?: string;
  name: string;
  age: number;
  sex: 'M' | 'F' | 'O';
  dob: string;
  complaint: string;
  status: 'In Queue' | 'In Consultation' | 'In Review' | 'Completed';
  lastVitals?: Vitals;
  allergies: string[];
  medications: Medication[];
  appointmentTime: string;
}

export interface Vitals {
  bp: string;
  pulse: number;
  temp: number;
  spo2: number;
  timestamp: string;
}

export interface Medication {
  name: string;
  strength: string;
  frequency: string;
  duration: string;
}

export interface TranscriptSegment {
  id: string;
  timestamp: string;
  speaker: 'Doctor' | 'Patient';
  text: string;
  entities: MedicalEntity[];
}

export type EntityType = 'Symptom' | 'Vital' | 'Medication' | 'Anatomy' | 'Procedure' | 'Temporal';

export interface MedicalEntity {
  id: string;
  type: EntityType;
  value: string;
  offset: [number, number];
}

export interface DiagnosisCard {
  id: string;
  code: string;
  label: string;
  confidence: number;
  description: string;
  guidelines: string;
}

export interface SoapNote {
  subjective: string;
  objective: string;
  assessment: string;
  plan: string;
}
