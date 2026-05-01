import { Patient, TranscriptSegment, DiagnosisCard } from '../types';

export const mockPatients: Patient[] = [
  {
    id: '1',
    uhid: '993-281-40',
    name: 'Elias Thorne',
    age: 42,
    sex: 'M',
    dob: '1981-10-12',
    complaint: 'Severe Migraine',
    status: 'In Queue',
    lastVitals: {
      bp: '142/90',
      pulse: 88,
      temp: 98.6,
      spo2: 98,
      timestamp: new Date().toISOString()
    },
    allergies: ['Penicillin'],
    medications: [],
    appointmentTime: '10:15 AM'
  },
  {
    id: '2',
    uhid: '882-104-55',
    name: 'Maya Reynolds',
    age: 28,
    sex: 'F',
    dob: '1996-03-24',
    complaint: 'Follow-up: Asthma',
    status: 'In Queue',
    allergies: [],
    medications: [{ name: 'Salbutamol', strength: '100mcg', frequency: 'PRN', duration: 'Ongoing' }],
    appointmentTime: '10:45 AM'
  },
  {
    id: '3',
    uhid: '771-002-91',
    name: 'Samuel Chen',
    age: 65,
    sex: 'M',
    dob: '1959-07-15',
    complaint: 'Joint Pain / Arthritis',
    status: 'In Queue',
    allergies: ['Shellfish'],
    medications: [{ name: 'Naproxen', strength: '500mg', frequency: 'BID', duration: '14 Days' }],
    appointmentTime: '11:30 AM'
  }
];

export const mockTranscript: TranscriptSegment[] = [
  {
    id: 't1',
    timestamp: '00:15',
    speaker: 'Patient',
    text: "Hello Dr. Smith. I've been having this dull ache in my lower back for about three weeks now.",
    entities: [
      { id: 'e1', type: 'Symptom', value: 'dull ache', offset: [39, 48] },
      { id: 'e2', type: 'Anatomy', value: 'lower back', offset: [55, 65] },
      { id: 'e3', type: 'Temporal', value: 'three weeks', offset: [76, 87] }
    ]
  },
  {
    id: 't2',
    timestamp: '00:45',
    speaker: 'Doctor',
    text: "I see. Does it radiate anywhere, like down your legs?",
    entities: []
  },
  {
    id: 't3',
    timestamp: '01:20',
    speaker: 'Patient',
    text: "No, just stays right there. It gets worse when I stand for a long time. I took some Ibuprofen but it only helps a little.",
    entities: [
      { id: 'e4', type: 'Symptom', value: 'stand for a long time', offset: [46, 67] },
      { id: 'e5', type: 'Medication', value: 'Ibuprofen', offset: [78, 87] }
    ]
  }
];

export const mockDiagnoses: DiagnosisCard[] = [
  {
    id: 'd1',
    code: 'M54.5',
    label: 'Low back pain',
    confidence: 0.92,
    description: 'Matches temporal profile and exacerbating factors.',
    guidelines: 'Clinical guidelines suggest conservative management with NSAIDs for initial 4-6 weeks...'
  }
];
