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
  Pill
} from 'lucide-react';
import { usePatient } from '../services/api';
import { cn } from '../lib/utils';

export function ReviewPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: patient } = usePatient(id);
  const [justification, setJustification] = useState('');
  const [isBypassed, setIsBypassed] = useState(false);
  const [note, setNote] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [medications, setMedications] = useState([
    { id: 1, name: 'Amlodipine', strength: '5mg', freq: 'PO Daily', duration: '30 Days' },
    { id: 2, name: 'Metformin', strength: '500mg', freq: 'PO BID', duration: '90 Days' }
  ]);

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

  useEffect(() => {
    const host = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    fetch(`${host}/v1/consultations/${id}/note`)
      .then(res => res.json())
      .then(data => {
        let additionalObjective = '';
        if (editedVitals) {
          additionalObjective += `Vitals recorded at consultation: BP ${editedVitals.bp}, HR ${editedVitals.pulse}, Temp ${editedVitals.temp}°F, O2 ${editedVitals.spo2}%.\n`;
        }
        if (editedAllergies) {
          additionalObjective += `Confirmed Allergies: ${editedAllergies.length > 0 ? editedAllergies.join(', ') : 'None'}.\n`;
        }
        
        if (additionalObjective) {
          data.objective = `${additionalObjective}\n${data.objective}`;
        }
        
        setNote(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to fetch note:", err);
        setLoading(false);
      });
  }, [id, editedVitals]);

  const handleApprove = () => {
    // If Penicillin allergy exists (like in mock), check justification
    if (currentAllergies.includes('Penicillin') && !isBypassed) {
      alert('Safety Interlock: Hard Block. Please justify or resolve the allergy conflict.');
      return;
    }
    alert('Documentation Approved and Signed. Syncing with HIS...');
    navigate('/queue');
  };

  if (loading) {
    return <div className="flex items-center justify-center h-full">Generating Clinical Draft...</div>;
  }

  return (
    <div className="p-8 w-full h-full overflow-y-auto flex gap-8 bg-surface">
      {/* Primary Sheet: Left Side (66%) */}
      <div className="w-2/3 flex flex-col gap-8 pb-20">
        {/* Patient Header */}
        <div className="primary-gradient-cta text-on-primary rounded-xl p-6 ambient-shadow">
          <div className="flex justify-between items-start">
            <div>
              <h2 className="text-3xl font-bold tracking-tight mb-1">{patient?.name}</h2>
              <p className="text-on-primary-container text-sm">DOB: {patient?.dob} ({patient?.age}y) • MRN: #{id}88492-A</p>
            </div>
            <div className="flex gap-2">
              <span className="bg-[#FFF3E0] text-[#E65100] px-3 py-1 rounded text-xs font-bold">Hypertension</span>
              <span className="bg-[#FFF3E0] text-[#E65100] px-3 py-1 rounded text-xs font-bold">T2DM</span>
            </div>
          </div>
        </div>

        {/* SOAP Note Review */}
        <div className="bg-surface-container-lowest rounded-xl p-8 ambient-shadow flex flex-col gap-8 transition-colors hover:bg-surface-bright">
          <h3 className="text-primary font-bold text-lg border-b border-surface-variant pb-2 flex items-center justify-between">
            SOAP Note Review
            <FileEdit className="text-outline hover:text-primary cursor-pointer" size={18} />
          </h3>

          <div className="space-y-8">
            <div className="group relative">
              <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-2">Subjective</h4>
              <textarea
                value={note?.subjective || ""}
                onChange={(e) => setNote({...note, subjective: e.target.value})}
                className="w-full bg-surface border-0 rounded-lg p-4 text-on-surface text-base focus:ring-2 focus:ring-primary shadow-sm min-h-[120px] resize-y ghost-border"
                placeholder="No subjective data captured."
              />
            </div>

            <div className="group relative">
              <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-2">Objective</h4>
              <textarea
                value={note?.objective || ""}
                onChange={(e) => setNote({...note, objective: e.target.value})}
                className="w-full bg-surface border-0 rounded-lg p-4 text-on-surface text-base focus:ring-2 focus:ring-primary shadow-sm min-h-[160px] resize-y ghost-border mb-4"
                placeholder="No objective data captured."
              />
              <div className="grid grid-cols-4 gap-4">
                {[
                  { label: 'BP (Sitting)', value: editedVitals?.bp || patient?.lastVitals?.bp || '120/80' },
                  { label: 'HR', value: editedVitals?.pulse || patient?.lastVitals?.pulse || '72' },
                  { label: 'Temp', value: editedVitals?.temp || patient?.lastVitals?.temp || '98.6' },
                  { label: 'SpO2', value: editedVitals?.spo2 || patient?.lastVitals?.spo2 || '98' }
                ].map(vital => (
                  <div key={vital.label} className="bg-surface p-4 rounded-lg ghost-border">
                    <span className="text-xs text-on-surface-variant block mb-1">{vital.label}</span>
                    <span className="text-xl font-bold text-primary">{vital.value}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="group relative">
              <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-2">Assessment</h4>
              <textarea
                value={note?.assessment || ""}
                onChange={(e) => setNote({...note, assessment: e.target.value})}
                className="w-full bg-surface border-0 rounded-lg p-4 text-on-surface text-base focus:ring-2 focus:ring-primary shadow-sm min-h-[100px] resize-y ghost-border"
                placeholder="Assessment pending."
              />
            </div>

            <div className="group relative">
              <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-2">Plan</h4>
              <textarea
                value={note?.plan || ""}
                onChange={(e) => setNote({...note, plan: e.target.value})}
                className="w-full bg-surface border-0 rounded-lg p-4 text-on-surface text-base focus:ring-2 focus:ring-primary shadow-sm min-h-[120px] resize-y ghost-border"
                placeholder="Plan as per transcript."
              />
            </div>
          </div>
        </div>

        {/* Prescription Adjustments */}
        <div className="bg-surface-container-lowest rounded-xl p-8 ambient-shadow transition-colors hover:bg-surface-bright">
          <h3 className="text-[#2E7D32] font-bold text-lg border-b border-surface-variant pb-2 mb-6 flex items-center gap-2">
            Prescription Adjustments
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-xs text-on-surface-variant uppercase tracking-wider border-b border-surface-variant">
                  <th className="pb-3 font-medium">Drug</th>
                  <th className="pb-3 font-medium">Strength</th>
                  <th className="pb-3 font-medium">Freq</th>
                  <th className="pb-3 font-medium">Duration</th>
                  <th className="pb-3 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-variant/50">
                {medications.map(med => (
                  <tr key={med.id}>
                    <td className="py-4">
                      <input 
                        type="text" 
                        value={med.name} 
                        onChange={e => updateMedication(med.id, 'name', e.target.value)}
                        className="font-bold text-[#2E7D32] bg-transparent border-0 focus:ring-1 focus:ring-primary rounded px-1 w-full"
                        placeholder="Drug name"
                      />
                    </td>
                    <td className="py-4">
                      <input 
                        type="text" 
                        value={med.strength} 
                        onChange={e => updateMedication(med.id, 'strength', e.target.value)}
                        className="bg-surface px-2 py-1 rounded text-sm shadow-sm ghost-border border-0 focus:ring-1 focus:ring-primary w-24"
                        placeholder="Strength"
                      />
                    </td>
                    <td className="py-4">
                      <input 
                        type="text" 
                        value={med.freq} 
                        onChange={e => updateMedication(med.id, 'freq', e.target.value)}
                        className="bg-surface px-2 py-1 rounded text-sm shadow-sm ghost-border border-0 focus:ring-1 focus:ring-primary w-24"
                        placeholder="Freq"
                      />
                    </td>
                    <td className="py-4">
                      <input 
                        type="text" 
                        value={med.duration} 
                        onChange={e => updateMedication(med.id, 'duration', e.target.value)}
                        className="bg-surface px-2 py-1 rounded text-sm shadow-sm ghost-border border-0 focus:ring-1 focus:ring-primary w-24"
                        placeholder="Duration"
                      />
                    </td>
                    <td className="py-4 text-right">
                      <button onClick={() => removeMedication(med.id)} title="Remove Medication">
                        <Trash2 className="text-outline hover:text-error cursor-pointer inline-block transition-colors" size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <button onClick={addMedication} className="mt-4 text-primary text-sm font-medium flex items-center gap-1 hover:text-primary-container transition-all">
            <Plus size={14} /> Add Medication
          </button>
        </div>

        {/* Patient Instructions */}
        <div className="bg-surface-container-lowest rounded-xl p-8 ambient-shadow transition-colors hover:bg-surface-bright">
          <h3 className="text-primary font-bold text-lg mb-4">Patient Instructions & Advice</h3>
          <textarea 
            className="w-full bg-surface border-0 rounded-lg p-4 text-on-surface text-sm focus:ring-2 focus:ring-primary shadow-sm min-h-[120px] resize-none ghost-border"
            placeholder="Add specific discharge instructions, dietary advice, or follow-up notes here..."
          />
        </div>
      </div>

      {/* Secondary Panel: Right Side (33%) */}
      <div className="w-1/3 flex flex-col gap-8 pb-20">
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
                <p className="text-xs text-on-surface-variant">Amlodipine + Simvastatin: Increased risk of myopathy. Max Simvastatin dose 20mg/day recommended.</p>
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

        {/* Digital Signature */}
        <div className="bg-surface-container-lowest rounded-xl p-6 ambient-shadow">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-primary font-bold text-sm uppercase tracking-wider">Clinician Signature</h3>
            <button className="text-xs text-outline hover:text-primary transition-colors font-medium">Clear</button>
          </div>
          
          <div className="h-32 bg-surface rounded-lg ghost-border flex items-center justify-center mb-4 cursor-crosshair">
            <span className="text-slate-300 text-sm italic">Sign within designated area</span>
          </div>

          <div className="flex gap-4">
            <button className="flex-1 bg-surface-variant text-on-surface py-3 rounded-lg font-bold hover:bg-surface-container-highest transition-all text-sm">
              Save Draft
            </button>
            <button 
              onClick={handleApprove}
              className="flex-1 bg-primary text-on-primary py-3 rounded-lg font-bold hover:bg-primary-container transition-all shadow-lg shadow-primary/30 text-sm flex justify-center items-center gap-2"
            >
              <CheckCircle2 size={16} /> Approve & Sign
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
