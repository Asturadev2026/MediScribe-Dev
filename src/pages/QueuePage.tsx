import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Filter, 
  SortAsc, 
  CalendarDays, 
  AlertTriangle, 
  Activity, 
  TrendingUp, 
  Mic, 
  Clock 
} from 'lucide-react';
import { usePatients } from '../services/api';
import { useSessionStore } from '../store/useSessionStore';
import { cn } from '../lib/utils';
import { Patient } from '../types';

export function QueuePage() {
  const { data: patients, isLoading } = usePatients();
  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null);
  const { startConsultation } = useSessionStore();
  const navigate = useNavigate();

  const selectedPatient = patients?.find(p => p.id === selectedPatientId) || patients?.[0];

  const handleStartConsultation = () => {
    if (selectedPatient) {
      startConsultation(selectedPatient);
      navigate(`/consultation/${selectedPatient.id}`);
    }
  };

  if (isLoading) return <div className="p-8">Loading queue...</div>;

  return (
    <div className="flex h-full w-full overflow-hidden bg-surface">
      {/* Primary Sheet: Patient Queue (66% Width) */}
      <section className="w-2/3 h-full bg-surface-container-lowest overflow-y-auto pt-8 pb-32 px-10 relative z-10 shadow-[12px_0_32px_rgba(0,24,72,0.03)]">
        <div className="flex justify-between items-end mb-8">
          <div>
            <h2 className="text-primary text-sm font-bold tracking-wider uppercase mb-1">Today's Schedule</h2>
            <h3 className="text-3xl font-bold text-on-surface tracking-tight">Patient Queue</h3>
          </div>
          <div className="flex gap-2">
            <button className="px-4 py-2 text-sm font-medium bg-surface-container rounded-lg text-on-surface-variant hover:bg-surface-container-highest transition-colors flex items-center gap-2">
              <Filter size={16} /> Filter
            </button>
            <button className="px-4 py-2 text-sm font-medium bg-surface-container rounded-lg text-on-surface-variant hover:bg-surface-container-highest transition-colors flex items-center gap-2">
              <SortAsc size={16} /> Sort
            </button>
          </div>
        </div>

        <div className="flex flex-col gap-4">
          {patients?.map((patient) => (
            <div
              key={patient.id}
              onClick={() => setSelectedPatientId(patient.id)}
              className={cn(
                "group relative bg-surface-container-lowest p-6 rounded-xl transition-all duration-300 cursor-pointer border border-transparent shadow-sm",
                selectedPatientId === patient.id || (!selectedPatientId && patient.id === '1')
                  ? "shadow-[0px_4px_16px_rgba(0,24,72,0.08)] ring-1 ring-primary-container/20 border-primary-container/10"
                  : "hover:bg-surface-bright hover:shadow-[0px_8px_24px_rgba(0,24,72,0.06)] hover:border-surface-variant mb-1 border-b-surface-variant"
              )}
            >
              {(selectedPatientId === patient.id || (!selectedPatientId && patient.id === '1')) && (
                <div className="absolute left-0 top-0 bottom-0 w-1 bg-primary rounded-l-xl" />
              )}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-6">
                  <div className={cn(
                    "w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg",
                    selectedPatientId === patient.id || (!selectedPatientId && patient.id === '1')
                      ? "bg-primary/10 text-primary"
                      : "bg-surface-container text-on-surface-variant"
                  )}>
                    {patient.name.split(' ').map(n => n[0]).join('')}
                  </div>
                  <div>
                    <h4 className="font-bold text-xl text-on-surface tracking-tight mb-1">{patient.name}</h4>
                    <div className="flex items-center gap-3 text-sm">
                      <span className="text-on-surface font-medium">{patient.age} / {patient.sex}</span>
                      <span className="w-1 h-1 rounded-full bg-outline-variant" />
                      <span className="text-on-surface-variant">UHID: <span className="font-mono text-xs">{patient.uhid}</span></span>
                    </div>
                  </div>
                </div>
                <div className="text-right">
                  <p className={cn(
                     "text-sm font-medium px-3 py-1 rounded-full inline-block mb-2",
                     patient.complaint.includes('Severe') ? "text-tertiary bg-tertiary-fixed" : "text-[#00796B] bg-[#00796B]/10"
                  )}>
                    {patient.complaint}
                  </p>
                  <div className="text-xs text-on-surface-variant flex items-center justify-end gap-1">
                    <Clock size={14} /> {patient.appointmentTime}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Secondary Panel: Patient Quick-View (33% Width) */}
      <aside className="w-1/3 h-full bg-surface-container overflow-y-auto relative pt-8 pb-32 px-8">
        <h2 className="text-primary text-sm font-bold tracking-wider uppercase mb-6 border-b border-surface-variant pb-2">Patient Quick-View</h2>
        
        {selectedPatient && (
          <div className="flex flex-col gap-8">
            <div className="flex flex-col items-center text-center">
              <div className="w-24 h-24 rounded-full bg-primary/10 flex items-center justify-center text-primary text-3xl font-bold mb-4">
                {selectedPatient.name.split(' ').map(n => n[0]).join('')}
              </div>
              <h3 className="text-2xl font-bold text-on-surface tracking-tight">{selectedPatient.name}</h3>
              <p className="text-sm text-on-surface-variant mt-1">
                DOB: {selectedPatient.dob} ({selectedPatient.age}y) • {selectedPatient.sex === 'M' ? 'Male' : 'Female'}
              </p>
            </div>

            {/* High-Visibility Alerts */}
            {selectedPatient.allergies.length > 0 && (
              <div className="bg-error-container rounded-xl p-4 flex flex-col gap-2">
                <h4 className="text-xs font-bold text-on-error-container uppercase tracking-wider flex items-center gap-2">
                   Critical Alerts
                </h4>
                <div className="flex flex-wrap gap-2">
                  {selectedPatient.allergies.map(allergy => (
                    <span key={allergy} className="bg-error text-on-error text-xs font-bold px-3 py-1.5 rounded-lg shadow-sm">
                      Allergy: {allergy}
                    </span>
                  ))}
                  <span className="bg-error/10 text-on-error-container text-xs font-bold px-3 py-1.5 rounded-lg border border-error/20">
                    Hypertension (Chronic)
                  </span>
                </div>
              </div>
            )}

            {/* Vitals Bento Grid */}
            <div>
              <h4 className="text-primary text-xs font-bold tracking-wider uppercase mb-3 flex items-center gap-2">
                Latest Vitals (Triage)
              </h4>
              <div className="grid grid-cols-2 gap-3">
                <div className="bg-surface-container-lowest p-4 rounded-xl shadow-[0_2px_8px_rgba(0,24,72,0.04)] col-span-2 flex justify-between items-center">
                  <div>
                    <p className="text-xs text-on-surface-variant font-medium mb-1">Blood Pressure</p>
                    <p className="text-2xl font-bold text-primary font-mono tracking-tight">
                      {selectedPatient.lastVitals?.bp} <span className="text-sm font-normal text-on-surface-variant">mmHg</span>
                    </p>
                  </div>
                  <TrendingUp className="text-tertiary text-opacity-80" size={20} />
                </div>
                <div className="bg-surface-container-lowest p-4 rounded-xl shadow-[0_2px_8px_rgba(0,24,72,0.04)]">
                  <p className="text-xs text-on-surface-variant font-medium mb-1">Pulse</p>
                  <p className="text-xl font-bold text-on-surface font-mono tracking-tight">
                    {selectedPatient.lastVitals?.pulse} <span className="text-xs font-normal text-on-surface-variant">bpm</span>
                  </p>
                </div>
                <div className="bg-surface-container-lowest p-4 rounded-xl shadow-[0_2px_8px_rgba(0,24,72,0.04)]">
                  <p className="text-xs text-on-surface-variant font-medium mb-1">Temp</p>
                  <p className="text-xl font-bold text-on-surface font-mono tracking-tight">
                    {selectedPatient.lastVitals?.temp} <span className="text-xs font-normal text-on-surface-variant">°F</span>
                  </p>
                </div>
              </div>
              <p className="text-[10px] text-right text-on-surface-variant mt-2">Recorded 15 mins ago by Nurse S. Lee</p>
            </div>
          </div>
        )}
      </aside>

      {/* Ambient Action Bar */}
      <div className="fixed bottom-0 right-0 w-[calc(100%-5rem)] h-24 bg-surface-container-lowest/80 backdrop-blur-[20px] border-t border-surface-variant z-30 flex items-center justify-between px-10 shadow-[0_-12px_32px_rgba(0,24,72,0.04)]">
        <div className="flex items-center gap-4">
          <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold">
             {selectedPatient?.name.split(' ').map(n => n[0]).join('')}
          </div>
          <div>
            <p className="text-xs text-on-surface-variant font-medium uppercase tracking-wider">Selected Patient</p>
            <p className="font-bold text-on-surface">{selectedPatient?.name}</p>
          </div>
        </div>
        <button 
          onClick={handleStartConsultation}
          className="primary-gradient-cta text-on-primary font-bold px-8 py-4 rounded-xl shadow-[0_8px_24px_rgba(0,61,155,0.25)] hover:shadow-[0_12px_32px_rgba(0,61,155,0.35)] transition-all duration-300 transform hover:-translate-y-1 flex items-center gap-3"
        >
          <Mic size={20} />
          Start Ambient Consultation
        </button>
      </div>
    </div>
  );
}
