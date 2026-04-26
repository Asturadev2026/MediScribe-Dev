import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  Circle, 
  Pause, 
  StopCircle, 
  Stethoscope, 
  User, 
  Sparkles, 
  Plus, 
  PlusCircle, 
  FileText,
  AlertCircle,
  HelpCircle,
  Pill,
  Radio,
  Trash2
} from 'lucide-react';
import { usePatient } from '../services/api';
import { useAudioStore } from '../store/audioStore';
import { mockTranscript, mockDiagnoses } from '../utils/mockData';
import { cn } from '../lib/utils';

export function ConsultationPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: patient } = usePatient(id);
  const [timer, setTimer] = useState(0); 
  
  const [vitals, setVitals] = useState({
    bp: '', pulse: '', temp: '', spo2: ''
  });
  const [allergies, setAllergies] = useState<string[]>([]);
  const [newAllergy, setNewAllergy] = useState('');

  useEffect(() => {
    if (patient) {
      if (patient.lastVitals) {
        setVitals({
          bp: patient.lastVitals.bp || '',
          pulse: patient.lastVitals.pulse?.toString() || '',
          temp: patient.lastVitals.temp?.toString() || '',
          spo2: patient.lastVitals.spo2?.toString() || ''
        });
      }
      setAllergies(patient.allergies || []);
    }
  }, [patient]);
  
  const { isRecording, startRecording, stopRecording, transcripts, suggestions, volume } = useAudioStore();

  useEffect(() => {
    let interval: any;
    if (isRecording) {
      interval = setInterval(() => {
        setTimer(t => t + 1);
      }, 1000);
    } else {
      setTimer(0); // Reset timer when stopped
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  const formatTime = (seconds: number) => {
    const min = Math.floor(seconds / 60);
    const sec = seconds % 60;
    return `${min.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`;
  };

  const handleToggleRecording = () => {
    if (isRecording) {
      stopRecording();
    } else {
      if (id) startRecording(id);
    }
  };

  const handleGenerateDraft = () => {
    stopRecording();
    navigate(`/review/${id}`, { state: { vitals, allergies } });
  };

  return (
    <div className="flex gap-8 p-8 h-full bg-surface overflow-hidden">
      {/* Left Column: Patient History */}
      <section className="w-1/4 flex flex-col gap-6 overflow-y-auto pr-2">
        <div className="bg-surface-container-lowest rounded-xl p-6 shadow-sm border border-surface-container-low transition-colors hover:bg-surface-bright">
          <h2 className="text-2xl font-bold tracking-tight text-on-surface mb-1">{patient?.name}</h2>
          <p className="text-sm text-on-surface-variant mb-6">DOB: {patient?.dob} ({patient?.age}Y) • {patient?.sex === 'M' ? 'Female' : 'Male'}</p>
          
          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-medium text-primary mb-3">Vitals (Last Visit)</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-xs text-on-surface-variant mb-1">BP</p>
                  <input 
                    type="text" 
                    value={vitals.bp} 
                    onChange={e => setVitals({...vitals, bp: e.target.value})}
                    className="font-bold text-lg text-on-surface bg-transparent border-b border-transparent hover:border-surface-container-high focus:border-primary focus:outline-none w-full p-0 transition-colors"
                  />
                </div>
                <div>
                  <p className="text-xs text-on-surface-variant mb-1">HR</p>
                  <input 
                    type="text" 
                    value={vitals.pulse} 
                    onChange={e => setVitals({...vitals, pulse: e.target.value})}
                    className="font-bold text-lg text-on-surface bg-transparent border-b border-transparent hover:border-surface-container-high focus:border-primary focus:outline-none w-full p-0 transition-colors"
                  />
                </div>
                <div>
                  <p className="text-xs text-on-surface-variant mb-1">Temp (°F)</p>
                  <input 
                    type="text" 
                    value={vitals.temp} 
                    onChange={e => setVitals({...vitals, temp: e.target.value})}
                    className="font-bold text-lg text-on-surface bg-transparent border-b border-transparent hover:border-surface-container-high focus:border-primary focus:outline-none w-full p-0 transition-colors"
                  />
                </div>
                <div>
                  <p className="text-xs text-on-surface-variant mb-1">O2 (%)</p>
                  <input 
                    type="text" 
                    value={vitals.spo2} 
                    onChange={e => setVitals({...vitals, spo2: e.target.value})}
                    className="font-bold text-lg text-on-surface bg-transparent border-b border-transparent hover:border-surface-container-high focus:border-primary focus:outline-none w-full p-0 transition-colors"
                  />
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-sm font-medium text-primary mb-3">Active Medications</h3>
              <ul className="space-y-3">
                {patient?.medications.map((med, idx) => (
                  <li key={idx} className="flex flex-col">
                    <span className="font-bold text-sm text-on-surface">{med.name}</span>
                    <span className="text-xs text-on-surface-variant">{med.strength} • {med.frequency}</span>
                  </li>
                ))}
                {(!patient?.medications || patient.medications.length === 0) && (
                  <p className="text-xs text-on-surface-variant">No active medications recorded.</p>
                )}
              </ul>
            </div>

            <div className="bg-error/10 p-4 rounded-lg border border-error/20">
              <h3 className="text-sm font-medium text-error mb-3 flex items-center gap-2">
                <AlertCircle size={14} /> Allergies
              </h3>
              
              <div className="space-y-2 mb-4">
                {allergies.map(a => (
                  <div key={a} className="flex items-center justify-between bg-error/5 px-3 py-2 rounded-md border border-error/10">
                    <p className="font-bold text-sm text-on-surface">{a}</p>
                    <button 
                      onClick={() => setAllergies(allergies.filter(item => item !== a))} 
                      className="text-error/70 hover:text-error transition-colors"
                      title="Remove Allergy"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                ))}
                {allergies.length === 0 && (
                  <p className="text-xs text-on-surface-variant italic">No known allergies.</p>
                )}
              </div>

              <div className="flex gap-2">
                <input 
                  type="text" 
                  value={newAllergy}
                  onChange={e => setNewAllergy(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && newAllergy.trim()) {
                      if (!allergies.includes(newAllergy.trim())) {
                        setAllergies([...allergies, newAllergy.trim()]);
                      }
                      setNewAllergy('');
                    }
                  }}
                  placeholder="Add allergy..." 
                  className="flex-grow text-sm rounded bg-surface border-0 px-3 py-2 focus:ring-1 focus:ring-error shadow-sm"
                />
                <button 
                  onClick={() => {
                    if (newAllergy.trim() && !allergies.includes(newAllergy.trim())) {
                      setAllergies([...allergies, newAllergy.trim()]);
                      setNewAllergy('');
                    }
                  }}
                  className="bg-error text-white px-3 py-2 rounded hover:bg-error/90 transition-colors flex items-center justify-center"
                >
                  <Plus size={16} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Center Column: Ambient Transcript */}
      <section className="w-2/4 flex flex-col gap-6 overflow-hidden h-full">
        <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm border border-surface-container-low flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button 
              onClick={handleToggleRecording}
              className={cn(
                "rounded-full w-12 h-12 flex items-center justify-center shadow-md transition-all hover:scale-105",
                isRecording ? "bg-error text-on-error shadow-error/20" : "bg-primary text-on-primary shadow-primary/20"
              )}
            >
              {isRecording ? <StopCircle size={24} fill="currentColor" /> : <Circle size={24} fill="currentColor" />}
            </button>
            <button className="text-on-surface-variant hover:text-primary transition-colors p-2 rounded-full hover:bg-surface-container">
              <Pause size={24} />
            </button>
            <div className="flex items-center gap-2 ml-4">
              <div className={cn("w-3 h-3 rounded-full bg-error", isRecording && "animate-pulse")} />
              <span className="text-sm text-on-surface-variant font-medium">
                {isRecording ? "Recording Active" : "Mic Standby"}
              </span>
            </div>
            {/* Real Live Volume Meter */}
            {isRecording && (
              <div className="flex gap-0.5 items-end h-4 ml-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div 
                    key={i} 
                    className="w-1 bg-primary transition-all duration-100 ease-out rounded-t-sm" 
                    style={{ 
                      height: `${Math.max(10, Math.min(100, volume * (i === 3 ? 1 : i === 2 || i === 4 ? 0.7 : 0.4)))}%`
                    }} 
                  />
                ))}
              </div>
            )}
          </div>
          <div className="font-mono text-sm text-on-surface-variant">{formatTime(timer)}</div>
        </div>

        <div className="bg-[#FFF8E1] border-l-4 border-[#FFC107] p-3 rounded-r-lg flex items-start gap-3">
          <HelpCircle className="text-[#FFC107]" size={20} />
          <div>
            <p className="text-sm font-medium text-on-surface">Regional Dialect Detected</p>
            <p className="text-xs text-on-surface-variant">Confidence slightly lower for temporal descriptions. Verify duration.</p>
          </div>
        </div>

        <div className="bg-surface-container-lowest rounded-xl p-6 shadow-sm border border-surface-container-low flex-grow flex flex-col overflow-hidden relative">
          <h3 className="text-sm font-medium text-primary mb-4 sticky top-0 bg-surface-container-lowest pb-2 z-10 border-b border-surface-container-low">Live Transcript</h3>
          <div className="space-y-6 flex-grow overflow-y-auto h-0 pr-2 pb-20">
            {transcripts.length === 0 && !isRecording && (
              <div className="flex flex-col items-center justify-center h-full text-on-surface-variant opacity-50">
                <Radio className="mb-2 animate-pulse" size={48} />
                <p className="text-sm font-medium">Start recording to see live transcription</p>
              </div>
            )}
            {transcripts.map((segment) => (
              <div key={segment.id} className="flex gap-4 group animate-in fade-in slide-in-from-bottom-2 duration-300">
                <div className={cn(
                  "w-8 flex-shrink-0 pt-1",
                  segment.speaker === 'Doctor' ? "text-primary" : "text-on-surface-variant"
                )}>
                  {segment.speaker === 'Doctor' ? <Stethoscope size={20} /> : <User size={20} />}
                </div>
                <div className="flex-grow">
                  <p className="text-base text-on-surface leading-relaxed">
                    {segment.entities && segment.entities.length > 0 ? (
                      (() => {
                        // Create a regex to match any entity value
                        const sortedEntities = [...segment.entities].sort((a, b) => b.value.length - a.value.length);
                        const pattern = sortedEntities.map(e => e.value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
                        if (!pattern) return segment.text;
                        
                        const regex = new RegExp(`(${pattern})`, 'gi');
                        const parts = segment.text.split(regex);
                        
                        return parts.map((part, i) => {
                          const entity = segment.entities?.find(e => e.value.toLowerCase() === part.toLowerCase());
                          if (entity) {
                            const colorClass = 
                              entity.color === 'Orange' ? 'highlight-symptom' :
                              entity.color === 'Blue' ? 'highlight-vital' :
                              entity.color === 'Green' ? 'highlight-medication' :
                              entity.color === 'Purple' ? 'highlight-anatomy' :
                              entity.color === 'Teal' ? 'highlight-procedure' :
                              'highlight-temporal';
                            return <span key={i} className={cn(colorClass, "rounded-sm px-1 font-medium")}>{part}</span>;
                          }
                          return <span key={part + i}>{part}</span>;
                        });
                      })()
                    ) : segment.text}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Right Column: AI Draft & Actions */}
      <section className="w-1/4 flex flex-col gap-6 overflow-y-auto">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-lg font-bold text-on-surface">AI Synthesis</h2>
          <Sparkles className="text-primary fill-primary" size={20} />
        </div>

        <div className="space-y-4">
          <h3 className="text-xs uppercase tracking-wider text-on-surface-variant font-bold">Suggested Diagnoses</h3>
          {suggestions.diagnoses.length > 0 ? suggestions.diagnoses.map((diag) => (
            <div key={diag.id} className="bg-surface-container-lowest rounded-xl p-4 shadow-sm border border-surface-container-low relative overflow-hidden group">
              <div className="absolute top-0 left-0 w-1 h-full bg-primary" />
              <div className="flex justify-between items-start mb-2">
                <div>
                  <span className="bg-surface-container text-on-surface-variant text-[10px] px-2 py-1 rounded-sm font-bold">{diag.code}</span>
                  <h4 className="font-bold text-sm text-on-surface mt-1">{diag.label}</h4>
                </div>
                <span className="text-xs font-bold text-primary bg-primary/10 px-2 py-1 rounded-full">{Math.round(diag.confidence * 100)}%</span>
              </div>
              <p className="text-xs text-on-surface-variant mb-3">{diag.description}</p>
              <div className="flex items-center gap-4">
                <button className="bg-surface-container hover:bg-surface-container-highest text-on-surface text-xs font-medium px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1">
                  <Plus size={14} /> Add to Note
                </button>
              </div>
            </div>
          )) : (
            <p className="text-xs text-on-surface-variant italic">Waiting for clinical context...</p>
          )}
        </div>

        <div className="space-y-4 mt-4">
          <h3 className="text-xs uppercase tracking-wider text-on-surface-variant font-bold">Plan / Orders</h3>
          {suggestions.plan.length > 0 ? suggestions.plan.map((item, i) => (
            <div key={i} className="bg-surface-container-lowest rounded-xl p-4 border border-surface-container-low hover:bg-surface-bright transition-colors">
              <div className="flex items-start gap-3">
                {item.type === 'Medication' ? <Pill className="text-secondary mt-0.5" size={20} /> : <Radio className="text-secondary mt-0.5" size={20} />}
                <div>
                  <h4 className="font-bold text-sm text-on-surface">{item.name}</h4>
                  <p className="text-xs text-on-surface-variant">{item.dosage || item.priority}</p>
                  <button className="mt-2 text-primary text-xs font-medium flex items-center gap-1 hover:underline">
                    <PlusCircle size={14} /> Add to Rx
                  </button>
                </div>
              </div>
            </div>
          )) : (
            <p className="text-xs text-on-surface-variant italic">No suggestions yet.</p>
          )}
        </div>

        <div className="mt-auto pt-6">
          <button 
            onClick={handleGenerateDraft}
            className="w-full bg-gradient-to-r from-primary to-primary-container text-on-primary font-bold py-3 px-4 rounded-xl shadow-lg shadow-primary/20 hover:shadow-xl hover:-translate-y-0.5 transition-all flex items-center justify-center gap-2"
          >
            <FileText size={20} /> Generate Final Draft
          </button>
        </div>
      </section>
    </div>
  );
}
