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




  const [draft, setDraft] = useState<{
    subjective: string;
    objective: string;
    assessment: string;
    plan: string;
    medications: any[];
  } | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);

  const handleGenerateDraft = async () => {
    setIsGenerating(true);
    try {
      const host = import.meta.env.VITE_API_URL || 'http://localhost:8000';
      const response = await fetch(`${host}/v1/consultations/${id}/note`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          current_vitals: vitals,
          allergies: allergies
        })
      });
      const data = await response.json();
      
      const suggestedMeds = suggestions.plan
        .filter(item => item.type === 'Medication')
        .map((item, idx) => ({
          id: Date.now() + idx,
          name: item.name,
          strength: (item.dosage || '').split(' ')[0] || '500mg',
          freq: (item.dosage || '').split(' ').slice(1).join(' ') || 'PO OD',
        }));

      setDraft({
        ...data,
        medications: suggestedMeds
      });

      if (data.reconciled_vitals) {
        setVitals(prev => ({
          ...prev,
          ...data.reconciled_vitals
        }));
      }
    } catch (err) {
      console.error("Draft generation failed:", err);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleFinalReview = () => {
    stopRecording();
    navigate(`/review/${id}`, { state: { vitals, allergies, draft } });
  };

  return (
    <div className="flex gap-6 p-6 h-full bg-surface overflow-hidden">
      {/* Left Column: Patient History (20%) */}
      <section className="w-[20%] flex flex-col gap-6 overflow-y-auto pr-2">
        <div className="bg-surface-container-lowest rounded-xl p-5 shadow-sm border border-surface-container-low">
          <h2 className="text-xl font-bold tracking-tight text-on-surface mb-1">{patient?.name}</h2>
          <p className="text-xs text-on-surface-variant mb-6">{patient?.age}Y • {patient?.sex === 'M' ? 'Male' : 'Female'}</p>
          
          <div className="space-y-6">
            <div>
              <h3 className="text-[10px] font-bold text-primary uppercase tracking-widest mb-3">Vitals</h3>
              <div className="grid grid-cols-2 gap-3">
                {['bp', 'pulse', 'temp', 'spo2'].map(v => (
                  <div key={v}>
                    <p className="text-[10px] text-on-surface-variant uppercase mb-1">{v}</p>
                    <input 
                      type="text" 
                      value={(vitals as any)[v]} 
                      onChange={e => setVitals({...vitals, [v]: e.target.value})}
                      className="font-bold text-base text-on-surface bg-transparent border-b border-surface-container focus:border-primary focus:outline-none w-full p-0"
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-error/5 p-4 rounded-lg border border-error/10">
              <h3 className="text-[10px] font-bold text-error uppercase tracking-widest mb-3 flex items-center gap-2">
                <AlertCircle size={12} /> Allergies
              </h3>
              <div className="flex flex-wrap gap-2 mb-3">
                {allergies.map(a => (
                  <span key={a} className="bg-error/10 text-error text-[10px] font-bold px-2 py-1 rounded flex items-center gap-1">
                    {a}
                    <button 
                      onClick={() => setAllergies(allergies.filter(item => item !== a))}
                      className="hover:text-error/70 focus:outline-none"
                    >
                      <Trash2 size={10} />
                    </button>
                  </span>
                ))}
                {allergies.length === 0 && <p className="text-[10px] italic opacity-50">None</p>}
              </div>
              <div className="flex gap-2">
                <input 
                  type="text" 
                  value={newAllergy}
                  onChange={(e) => setNewAllergy(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && newAllergy.trim() !== '') {
                      if (!allergies.includes(newAllergy.trim())) {
                        setAllergies([...allergies, newAllergy.trim()]);
                      }
                      setNewAllergy('');
                    }
                  }}
                  placeholder="Type allergy & press Enter..."
                  className="text-xs bg-surface border border-error/20 rounded px-2 py-1 flex-grow focus:outline-none focus:border-error"
                />
                <button 
                  onClick={() => {
                    if (newAllergy.trim() !== '' && !allergies.includes(newAllergy.trim())) {
                      setAllergies([...allergies, newAllergy.trim()]);
                      setNewAllergy('');
                    }
                  }}
                  className="bg-error/10 text-error text-[10px] font-bold px-2 py-1 rounded hover:bg-error/20 transition-colors"
                >
                  <Plus size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Center Column: Live Transcript (45%) */}
      <section className="w-[45%] flex flex-col gap-6 overflow-hidden h-full">
        <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm border border-surface-container-low flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button 
              onClick={handleToggleRecording}
              className={cn(
                "rounded-full w-10 h-10 flex items-center justify-center shadow-md transition-all hover:scale-105",
                isRecording ? "bg-error text-on-error shadow-error/20" : "bg-primary text-on-primary shadow-primary/20"
              )}
            >
              {isRecording ? <StopCircle size={20} fill="currentColor" /> : <Circle size={20} fill="currentColor" />}
            </button>
            <div className="flex items-center gap-2 ml-2">
              <div className={cn("w-2 h-2 rounded-full bg-error", isRecording && "animate-pulse")} />
              <span className="text-xs text-on-surface-variant font-bold uppercase tracking-tight">
                {isRecording ? "Live" : "Standby"}
              </span>
            </div>
          </div>
          <div className="font-mono text-sm font-bold text-primary">{formatTime(timer)}</div>
        </div>

        <div className="bg-surface-container-lowest rounded-xl p-6 shadow-sm border border-surface-container-low flex-grow flex flex-col overflow-hidden relative">
          <div className="flex items-center justify-between mb-4 sticky top-0 bg-surface-container-lowest pb-2 z-10 border-b border-surface-container-low">
            <h3 className="text-[10px] font-bold text-primary uppercase tracking-widest">Live Transcript</h3>
          </div>
          
          <div className="space-y-6 flex-grow overflow-y-auto h-0 pr-2">
            {transcripts.map((segment) => (
              <div key={segment.id} className="flex gap-3 group">
                <div className={cn(
                  "w-6 flex-shrink-0 pt-1",
                  segment.speaker === 'Doctor' ? "text-primary" : "text-on-surface-variant"
                )}>
                  {segment.speaker === 'Doctor' ? <Stethoscope size={16} /> : <User size={16} />}
                </div>
                <p className="text-sm text-on-surface leading-relaxed">
                  {segment.entities && segment.entities.length > 0 ? (
                    (() => {
                      const sortedEntities = [...segment.entities].sort((a, b) => b.value.length - a.value.length);
                      const pattern = sortedEntities.map(e => e.value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
                      if (!pattern) return segment.text;
                      const regex = new RegExp(`(${pattern})`, 'gi');
                      return segment.text.split(regex).map((part, i) => {
                        const entity = segment.entities?.find(e => e.value.toLowerCase() === part.toLowerCase());
                        if (entity) {
                          const colorClass = entity.color === 'Orange' ? 'highlight-symptom' : 'highlight-vital';
                          return <span key={i} className={cn(colorClass, "rounded-sm px-1 font-bold")}>{part}</span>;
                        }
                        return <span key={i}>{part}</span>;
                      });
                    })()
                  ) : segment.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Right Column: Clinical Note Draft (35%) */}
      <section className="w-[35%] flex flex-col gap-6 overflow-hidden h-full">
        <div className="bg-surface-container-lowest rounded-xl p-6 shadow-sm border border-surface-container-low flex-grow flex flex-col overflow-hidden">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-[10px] font-bold text-primary uppercase tracking-widest">Clinical Note Draft</h3>
            <span className="text-[10px] bg-primary/10 text-primary px-2 py-1 rounded font-bold uppercase">Draft</span>
          </div>

          <div className="flex-grow overflow-y-auto space-y-6 pr-2">
            {!draft && !isGenerating ? (
              <div className="flex flex-col items-center justify-center h-full text-center p-8 border-2 border-dashed border-surface-container rounded-2xl">
                <FileText className="text-surface-container-highest mb-4" size={48} />
                <p className="text-sm text-on-surface-variant mb-6">Conduct the consultation. Your clinical note will be generated here.</p>
                <button 
                  onClick={handleGenerateDraft}
                  disabled={transcripts.length === 0}
                  className="bg-primary text-on-primary px-6 py-2 rounded-full text-sm font-bold shadow-lg shadow-primary/20 hover:scale-105 disabled:opacity-50 transition-all"
                >
                  Generate Draft
                </button>
              </div>
            ) : isGenerating ? (
              <div className="flex flex-col items-center justify-center h-full">
                <Sparkles className="text-primary animate-pulse mb-4" size={32} />
                <p className="text-xs font-bold text-primary uppercase tracking-widest">AI is synthesizing note...</p>
              </div>
            ) : (
              <div className="space-y-6 animate-in fade-in duration-500 flex-grow flex flex-col">
                <div className="flex flex-col">
                  <h4 className="text-[10px] font-bold text-on-surface-variant uppercase mb-2">Subjective</h4>
                  <textarea 
                    value={draft.subjective}
                    onChange={(e) => setDraft({...draft, subjective: e.target.value})}
                    className="text-sm text-on-surface bg-surface p-3 rounded-lg border border-surface-container-low focus:ring-1 focus:ring-primary focus:outline-none w-full min-h-[60px] resize-y shadow-sm"
                  />
                </div>

                <div className="flex flex-col">
                  <h4 className="text-[10px] font-bold text-on-surface-variant uppercase mb-2">Objective</h4>
                  <textarea 
                    value={draft.objective}
                    onChange={(e) => setDraft({...draft, objective: e.target.value})}
                    className="text-sm text-on-surface bg-surface p-3 rounded-lg border border-surface-container-low focus:ring-1 focus:ring-primary focus:outline-none w-full min-h-[60px] resize-y shadow-sm"
                  />
                </div>

                <div className="flex flex-col">
                  <h4 className="text-[10px] font-bold text-on-surface-variant uppercase mb-2">Diagnosis (Assessment)</h4>
                  <textarea 
                    value={draft.assessment}
                    onChange={(e) => setDraft({...draft, assessment: e.target.value})}
                    className="text-sm font-bold text-on-surface bg-surface p-3 rounded-lg border border-surface-container-low focus:ring-1 focus:ring-primary focus:outline-none w-full min-h-[60px] resize-y shadow-sm"
                  />
                </div>

                <div className="flex flex-col">
                  <h4 className="text-[10px] font-bold text-on-surface-variant uppercase mb-2">Treatment Plan</h4>
                  <div className="space-y-2 mb-4">
                    {draft.medications.map((m: any) => (
                      <div key={m.id} className="bg-surface p-3 rounded-lg border border-surface-container-low flex items-center justify-between shadow-sm">
                        <div className="flex gap-2 items-center flex-grow">
                          <input 
                            className="font-bold text-sm text-on-surface bg-transparent border-none focus:outline-none focus:border-b focus:border-primary px-1 w-1/3"
                            value={m.name}
                            onChange={(e) => {
                              const newMeds = draft.medications.map(med => med.id === m.id ? {...med, name: e.target.value} : med);
                              setDraft({...draft, medications: newMeds});
                            }}
                            placeholder="Drug name"
                          />
                          <input 
                            className="text-[10px] text-on-surface-variant bg-transparent border-none focus:outline-none focus:border-b focus:border-primary px-1 w-1/4"
                            value={m.strength}
                            onChange={(e) => {
                              const newMeds = draft.medications.map(med => med.id === m.id ? {...med, strength: e.target.value} : med);
                              setDraft({...draft, medications: newMeds});
                            }}
                            placeholder="Strength"
                          />
                          <input 
                            className="text-[10px] text-on-surface-variant bg-transparent border-none focus:outline-none focus:border-b focus:border-primary px-1 w-1/4"
                            value={m.freq}
                            onChange={(e) => {
                              const newMeds = draft.medications.map(med => med.id === m.id ? {...med, freq: e.target.value} : med);
                              setDraft({...draft, medications: newMeds});
                            }}
                            placeholder="Frequency"
                          />
                        </div>
                        <button 
                          onClick={() => {
                            const newMeds = draft.medications.filter(med => med.id !== m.id);
                            setDraft({...draft, medications: newMeds});
                          }}
                        >
                          <Trash2 className="text-on-surface-variant hover:text-error transition-colors" size={14} />
                        </button>
                      </div>
                    ))}
                  </div>
                  <button 
                    onClick={() => {
                      const newMeds = [...draft.medications, { id: Date.now(), name: '', strength: '', freq: '' }];
                      setDraft({...draft, medications: newMeds});
                    }}
                    className="mb-4 text-primary text-[10px] font-bold uppercase tracking-widest flex items-center gap-1 hover:text-primary-container transition-all"
                  >
                    <Plus size={12} /> Add Medication
                  </button>

                  <h4 className="text-[10px] font-bold text-on-surface-variant uppercase mb-2">Advice & Instructions</h4>
                  <textarea 
                    value={draft.plan}
                    onChange={(e) => setDraft({...draft, plan: e.target.value})}
                    className="text-sm text-on-surface-variant leading-relaxed bg-surface p-3 rounded-lg border border-surface-container-low focus:ring-1 focus:ring-primary focus:outline-none w-full min-h-[80px] resize-y shadow-sm"
                  />
                </div>
              </div>
            )}
          </div>

          {draft && (
            <div className="mt-6 pt-6 border-t border-surface-container-low">
              <button 
                onClick={handleFinalReview}
                className="w-full bg-primary text-on-primary py-4 rounded-2xl font-bold shadow-xl shadow-primary/20 hover:-translate-y-1 transition-all"
              >
                Generate Prescription & Sign →
              </button>
            </div>
          )}
        </div>
      </section>

    </div>
  );
}
