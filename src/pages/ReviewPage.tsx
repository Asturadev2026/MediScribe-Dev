import { useState, useEffect } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import { 
  FileEdit, 
  Trash2, 
  Plus, 
  AlertTriangle, 
  AlertCircle, 
  Info, 
  ShieldCheck, 
  CheckCircle2,
  Pill,
  Sparkles,
  Radio
} from 'lucide-react';
import { usePatient } from '../services/api';
import { cn } from '../lib/utils';

import { useAudioStore } from '../store/audioStore';

export function ReviewPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: patient } = usePatient(id);
  const { suggestions } = useAudioStore();
  const [justification, setJustification] = useState('');
  const [isBypassed, setIsBypassed] = useState(false);
  const [note, setNote] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [medications, setMedications] = useState<any[]>([]);

  // Pre-populate medications from AI suggestions once
  useEffect(() => {
    if (suggestions.plan.length > 0 && medications.length === 0) {
      const suggestedMeds = suggestions.plan
        .filter(item => item.type === 'Medication')
        .map((item, idx) => ({
          id: Date.now() + idx,
          name: item.name,
          strength: (item.dosage || '').split(' ')[0] || '500mg',
          freq: (item.dosage || '').split(' ').slice(1).join(' ') || 'PO OD',
          duration: '5 Days'
        }));
      setMedications(suggestedMeds);
    }
  }, [suggestions]);

  const updateMedication = (id: number, field: string, value: string) => {
    setMedications(meds => meds.map(m => m.id === id ? { ...m, [field]: value } : m));
  };

  const addMedication = () => {
    setMedications([...medications, { id: Date.now(), name: '', strength: '', freq: '', duration: '' }]);
  };

  const removeMedication = (id: number) => {
    setMedications(meds => meds.filter(m => m.id !== id));
  };

  const location = useLocation();
  const editedVitals = location.state?.vitals;
  const editedAllergies = location.state?.allergies;
  const currentAllergies = editedAllergies || patient?.allergies || [];

  const draftState = location.state?.draft;

  useEffect(() => {
    if (draftState) {
      setNote({ ...draftState });
      setLoading(false);
      
      // Auto-populate medications from the edited draft
      if (draftState.medications && draftState.medications.length > 0) {
          setMedications(draftState.medications);
      }
    } else {
      const host = import.meta.env.VITE_API_URL || 'http://localhost:8000';
      fetch(`${host}/v1/consultations/${id}/note`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ current_vitals: editedVitals, allergies: editedAllergies })
      })
        .then(res => res.json())
        .then(data => {
          setNote(data);
          setLoading(false);
        })
        .catch(err => {
          console.error("Failed to fetch note:", err);
          setLoading(false);
        });
    }
  }, [id, editedVitals, editedAllergies, draftState]);

  const [endpoints, setEndpoints] = useState({
    his: true,
    whatsapp: true,
    pharmacy: true,
    print: true
  });

  const handleApprove = () => {
    if (currentAllergies.includes('Penicillin') && !isBypassed) {
      alert('Safety Interlock: Hard Block. Please justify or resolve the allergy conflict.');
      return;
    }
    
    // Simulate multi-endpoint distribution
    const activeEndpoints = Object.entries(endpoints)
      .filter(([_, active]) => active)
      .map(([key, _]) => key.toUpperCase());

    console.log(`Distributing prescription to: ${activeEndpoints.join(', ')}`);

    if (endpoints.print) {
      window.print();
    }
    
    const message = activeEndpoints.length > 0 
      ? `Prescription securely signed and distributed to: ${activeEndpoints.join(', ')}`
      : 'Prescription signed (No distribution endpoints selected).';

    alert(message);
    navigate('/queue');
  };

  if (loading) {
    return <div className="flex items-center justify-center h-full">Generating Clinical Draft...</div>;
  }

  return (
    <div className="p-8 w-full h-full overflow-y-auto flex gap-8 bg-surface">
      {/* Primary Sheet: Prescription Pad (66%) */}
      <div className="w-2/3 flex flex-col gap-8 pb-20">
        
        {/* The Digital Prescription Pad */}
        <div className="bg-surface-container-lowest rounded-xl p-10 ambient-shadow border border-surface-container-low" id="prescription-pad">
          
          {/* Clinic Header */}
          <div className="border-b-2 border-primary/20 pb-6 mb-6 flex justify-between items-start">
            <div>
              <h2 className="text-2xl font-black text-primary tracking-tight">ASTURA CLINIC</h2>
              <p className="text-xs text-on-surface-variant font-medium">123 Health Ave, Medical District</p>
              <p className="text-xs text-on-surface-variant font-medium">Phone: (555) 019-8372</p>
            </div>
            <div className="text-right">
              <h3 className="text-lg font-bold text-on-surface">Dr. Sarah Jenkins, MD</h3>
              <p className="text-xs text-on-surface-variant">General Internal Medicine</p>
              <p className="text-xs text-on-surface-variant">License: #MD-98234</p>
            </div>
          </div>

          {/* Patient Details */}
          <div className="bg-surface p-4 rounded-lg flex justify-between items-center mb-6">
            <div>
              <p className="text-sm font-bold text-on-surface">{patient?.name}</p>
              <p className="text-xs text-on-surface-variant">Age: {patient?.age}y | Sex: {patient?.gender || 'M'} | MRN: #{id}88492</p>
            </div>
            <div className="text-right">
              <p className="text-sm font-bold text-on-surface">Date: {new Date().toLocaleDateString()}</p>
              <p className="text-xs font-bold text-error">Allergies: {currentAllergies.length > 0 ? currentAllergies.join(', ') : 'None'}</p>
            </div>
          </div>

          {/* Vitals Summary */}
          <div className="mb-6">
            <h4 className="text-[10px] font-bold text-on-surface-variant uppercase tracking-wider mb-2">Vitals Recorded</h4>
            <div className="flex gap-4">
              <span className="text-xs bg-surface-container px-2 py-1 rounded"><b>BP:</b> {editedVitals?.bp || patient?.lastVitals?.bp || '--'}</span>
              <span className="text-xs bg-surface-container px-2 py-1 rounded"><b>HR:</b> {editedVitals?.pulse || patient?.lastVitals?.pulse || '--'}</span>
              <span className="text-xs bg-surface-container px-2 py-1 rounded"><b>Temp:</b> {editedVitals?.temp || patient?.lastVitals?.temp || '--'}</span>
              <span className="text-xs bg-surface-container px-2 py-1 rounded"><b>SpO2:</b> {editedVitals?.spo2 || patient?.lastVitals?.spo2 || '--'}</span>
            </div>
          </div>

          {/* Diagnosis */}
          <div className="mb-8">
            <h4 className="text-[10px] font-bold text-on-surface-variant uppercase tracking-wider mb-1">Diagnosis</h4>
            <p className="text-sm font-medium text-on-surface">{note?.assessment || "Pending Assessment"}</p>
          </div>

          {/* Rx Section */}
          <div className="mb-8">
            <div className="flex items-center gap-2 mb-4 border-b border-surface-variant/30 pb-2">
              <span className="text-3xl font-serif font-black text-primary italic pr-2">Rx</span>
              <h4 className="text-sm font-bold text-on-surface uppercase tracking-wider mt-2">Medications</h4>
            </div>
            
            {medications.length === 0 ? (
              <p className="text-sm italic text-on-surface-variant">No medications prescribed.</p>
            ) : (
              <div className="space-y-4">
                {medications.map((med, index) => (
                  <div key={med.id} className="flex flex-col gap-1">
                    <div className="flex justify-between items-baseline">
                      <p className="text-sm font-bold text-on-surface">
                        {index + 1}. {med.name} <span className="text-xs font-medium text-on-surface-variant ml-1">{med.strength}</span>
                      </p>
                      <button onClick={() => removeMedication(med.id)} className="text-outline hover:text-error text-[10px] print:hidden">Remove</button>
                    </div>
                    <p className="text-xs text-on-surface-variant ml-4 flex gap-4">
                      <span><b className="text-on-surface">Sig:</b> {med.freq}</span>
                      <span><b className="text-on-surface">Dispense:</b> {med.duration || 'As directed'}</span>
                    </p>
                  </div>
                ))}
              </div>
            )}
            <button onClick={addMedication} className="mt-4 text-primary text-[10px] font-bold flex items-center gap-1 hover:underline print:hidden">
              <Plus size={12} /> Add Manual Medication
            </button>
          </div>

          {/* Advice */}
          <div className="mb-12">
            <h4 className="text-[10px] font-bold text-on-surface-variant uppercase tracking-wider mb-2">Advice & Instructions</h4>
            <textarea
              className="w-full bg-transparent border-0 text-sm text-on-surface resize-none focus:ring-0 p-0"
              value={note?.plan || ""}
              onChange={(e) => setNote({...note, plan: e.target.value})}
              rows={4}
              placeholder="Add patient instructions..."
            />
          </div>

          {/* Signature Block */}
          <div className="flex justify-end pt-8 mt-4 border-t border-surface-variant/30">
            <div className="text-center w-48">
              <div className="h-12 border-b border-on-surface-variant border-dashed mb-2 flex items-end justify-center pb-1">
                <span className="font-signature text-2xl text-primary/80">Dr. S. Jenkins</span>
              </div>
              <p className="text-xs font-bold text-on-surface">Dr. Sarah Jenkins</p>
              <p className="text-[10px] text-on-surface-variant">Signature</p>
            </div>
          </div>
        </div>
      </div>

      {/* Secondary Panel: Right Side (33%) */}
      <div className="w-1/3 flex flex-col gap-8 pb-20 print:hidden">
        
        {/* Safety Interlock */}
        <div className={cn(
          "bg-surface-container rounded-xl p-6 border-l-4",
          isBypassed ? "border-primary bg-primary/5" : "border-error bg-error/5"
        )}>
          <h3 className={cn("font-bold text-lg mb-4 flex items-center gap-2", isBypassed ? "text-primary" : "text-error")}>
            <AlertTriangle className={cn(!isBypassed && "animate-pulse")} size={20} fill="currentColor" />
            Safety Interlocks
          </h3>
          
          <div className="flex flex-col gap-3">
            {currentAllergies.includes('Penicillin') && (
              <div className="bg-error text-on-error p-3 rounded-lg flex items-start gap-3 shadow-sm">
                <AlertCircle size={20} />
                <div>
                  <p className="font-bold text-sm">Hard Block: Allergy Alert</p>
                  <p className="text-xs opacity-90">Patient has documented anaphylaxis to Penicillins. Review alternative antibiotics if prescribed.</p>
                </div>
              </div>
            )}
            
            <div className="bg-[#FFF8E1] text-[#F57F17] p-3 rounded-lg flex items-start gap-3 ghost-border">
              <Info size={20} />
              <div>
                <p className="font-bold text-sm">Interaction Warning</p>
                <p className="text-xs text-on-surface-variant">Amlodipine + Simvastatin: Increased risk of myopathy.</p>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-error/20">
            <label className="block text-xs font-bold text-on-surface-variant mb-2">Bypass Justification (Required)</label>
            <input 
              type="text"
              value={justification}
              onChange={(e) => setJustification(e.target.value)}
              className="w-full bg-surface-container-lowest border-0 rounded p-2 text-sm focus:ring-2 focus:ring-error shadow-sm ghost-border mb-3"
              placeholder="Enter clinical rationale for bypass..."
            />
            <button 
              onClick={() => setIsBypassed(true)}
              disabled={!justification}
              className={cn(
                "w-full py-2 rounded-lg text-sm font-bold transition-all flex justify-center items-center gap-2",
                justification ? "bg-primary text-white" : "bg-surface-variant text-on-surface-variant cursor-not-allowed"
              )}
            >
              <ShieldCheck size={16} /> Bypass Warnings
            </button>
          </div>
        </div>

        {/* Distribution Endpoints */}
        <div className="bg-surface-container-lowest rounded-xl p-6 ambient-shadow">
          <h3 className="text-primary font-bold text-sm uppercase tracking-wider mb-4 flex items-center gap-2">
            <Sparkles size={16} /> Distribution Endpoints
          </h3>
          
          <div className="space-y-3 mb-6">
            <label className="flex items-center gap-3 p-3 bg-surface rounded-lg cursor-pointer border border-surface-container-low hover:border-primary/50 transition-colors">
              <input type="checkbox" checked={endpoints.his} onChange={e => setEndpoints({...endpoints, his: e.target.checked})} className="rounded text-primary focus:ring-primary h-4 w-4" />
              <div className="flex flex-col">
                <span className="text-sm font-bold text-on-surface">Sync to HIS (Epic)</span>
                <span className="text-[10px] text-on-surface-variant">Sends full SOAP note + Rx data</span>
              </div>
            </label>

            <label className="flex items-center gap-3 p-3 bg-surface rounded-lg cursor-pointer border border-surface-container-low hover:border-primary/50 transition-colors">
              <input type="checkbox" checked={endpoints.whatsapp} onChange={e => setEndpoints({...endpoints, whatsapp: e.target.checked})} className="rounded text-primary focus:ring-primary h-4 w-4" />
              <div className="flex flex-col">
                <span className="text-sm font-bold text-on-surface">Patient WhatsApp</span>
                <span className="text-[10px] text-on-surface-variant">Sends secure PDF link to +1 555-0192</span>
              </div>
            </label>

            <label className="flex items-center gap-3 p-3 bg-surface rounded-lg cursor-pointer border border-surface-container-low hover:border-primary/50 transition-colors">
              <input type="checkbox" checked={endpoints.pharmacy} onChange={e => setEndpoints({...endpoints, pharmacy: e.target.checked})} className="rounded text-primary focus:ring-primary h-4 w-4" />
              <div className="flex flex-col">
                <span className="text-sm font-bold text-on-surface">Internal Pharmacy</span>
                <span className="text-[10px] text-on-surface-variant">Direct e-Prescription routing</span>
              </div>
            </label>

            <label className="flex items-center gap-3 p-3 bg-surface rounded-lg cursor-pointer border border-surface-container-low hover:border-primary/50 transition-colors">
              <input type="checkbox" checked={endpoints.print} onChange={e => setEndpoints({...endpoints, print: e.target.checked})} className="rounded text-primary focus:ring-primary h-4 w-4" />
              <div className="flex flex-col">
                <span className="text-sm font-bold text-on-surface">Print Physical Copy</span>
                <span className="text-[10px] text-on-surface-variant">Prints the visual Rx pad for patient</span>
              </div>
            </label>
          </div>

          <button 
            onClick={handleApprove}
            className="w-full bg-primary text-on-primary py-4 rounded-xl font-bold hover:bg-primary-container transition-all shadow-lg shadow-primary/30 text-sm flex justify-center items-center gap-2"
          >
            <CheckCircle2 size={18} /> Sign & Distribute
          </button>
        </div>
      </div>
    </div>
  );
}
