import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell
} from 'recharts';
import { 
  Activity, 
  Users, 
  Clock, 
  Brain, 
  CheckCircle2, 
  XCircle, 
  Wifi, 
  Heart 
} from 'lucide-react';
import { cn } from '../lib/utils';

const consultStats = [
  { time: '08:00', duration: 12 },
  { time: '09:00', duration: 15 },
  { time: '10:00', duration: 18 },
  { time: '11:00', duration: 14 },
  { time: '12:00', duration: 10 },
  { time: '13:00', duration: 16 },
  { time: '14:00', duration: 13 },
];

const acceptanceData = [
  { name: 'Symptom Extraction', rate: 94 },
  { name: 'ICD-10 Mapping', rate: 88 },
  { name: 'RX Suggestion', rate: 76 },
  { name: 'Safety Interlocks', rate: 99 },
];

const COLORS = ['#003d9b', '#0052cc', '#4c5d8d', '#7b2600'];

const systems = [
  { name: 'HIS Integration', status: 'Online', latency: '42ms' },
  { name: 'ABDM PHR Push', status: 'Online', latency: '124ms' },
  { name: 'WhatsApp API', status: 'Offline', latency: '---' },
  { name: 'Real-time SSE', status: 'Online', latency: '12ms' },
  { name: 'AI Inference Hub', status: 'Online', latency: '850ms' },
  { name: 'Audio Streamer', status: 'Online', latency: '150ms' },
];

export function AdminPage() {
  return (
    <div className="p-8 w-full h-full overflow-y-auto bg-surface space-y-8">
      <div className="flex justify-between items-end">
        <div>
          <h2 className="text-primary text-sm font-bold tracking-wider uppercase mb-1">Administrative Insights</h2>
          <h3 className="text-3xl font-bold text-on-surface tracking-tight">Analytics Dashboard</h3>
        </div>
        <div className="flex gap-4">
          <div className="bg-surface-container-lowest border border-surface-container-low px-4 py-2 rounded-lg shadow-sm flex items-center gap-3">
            <Users className="text-primary" size={20} />
            <div>
              <p className="text-[10px] text-on-surface-variant uppercase font-bold">Total Consults</p>
              <p className="text-sm font-bold">142 Today</p>
            </div>
          </div>
          <div className="bg-surface-container-lowest border border-surface-container-low px-4 py-2 rounded-lg shadow-sm flex items-center gap-3">
            <Clock className="text-primary" size={20} />
            <div>
              <p className="text-[10px] text-on-surface-variant uppercase font-bold">Avg Duration</p>
              <p className="text-sm font-bold">14.2 Mins</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-8">
        {/* KPI: Consult Duration */}
        <div className="bg-surface-container-lowest rounded-2xl p-6 shadow-sm border border-surface-container-low ambient-shadow">
          <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-6 flex items-center gap-2">
            <Activity className="text-primary" size={16} /> Consult Duration Trend (Mins)
          </h4>
          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={consultStats}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                <XAxis dataKey="time" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#666' }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#666' }} />
                <Tooltip 
                  contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 8px 16px rgba(0,0,0,0.1)' }}
                  itemStyle={{ fontWeight: 'bold' }}
                />
                <Line 
                   type="monotone" 
                   dataKey="duration" 
                   stroke="#003d9b" 
                   strokeWidth={3} 
                   dot={{ r: 4, strokeWidth: 2, fill: '#fff' }}
                   activeDot={{ r: 6, strokeWidth: 0 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* KPI: AI Acceptance Rate */}
        <div className="bg-surface-container-lowest rounded-2xl p-6 shadow-sm border border-surface-container-low ambient-shadow">
          <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-6 flex items-center gap-2">
            <Brain className="text-primary" size={16} /> AI Acceptance Rate (%)
          </h4>
          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={acceptanceData} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#f0f0f0" />
                <XAxis type="number" hide />
                <YAxis 
                  dataKey="name" 
                  type="category" 
                  axisLine={false} 
                  tickLine={false} 
                  width={120}
                  tick={{ fontSize: 11, fill: '#434654', fontWeight: 500 }} 
                />
                <Tooltip 
                   cursor={{ fill: 'rgba(0, 61, 155, 0.05)' }}
                   contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 8px 16px rgba(0,0,0,0.1)' }}
                />
                <Bar dataKey="rate" radius={[0, 4, 4, 0]} barSize={24}>
                  {acceptanceData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Integration Status: Health Grid */}
      <div className="bg-surface-container-lowest rounded-2xl p-8 shadow-sm border border-surface-container-low ambient-shadow">
        <h4 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider mb-6 flex items-center gap-2">
          <Wifi className="text-primary" size={16} /> Integration Health Grid
        </h4>
        <div className="grid grid-cols-3 gap-6">
          {systems.map((system) => (
            <div key={system.name} className="flex items-center justify-between p-4 rounded-xl bg-surface border border-surface-container transition-all hover:shadow-md group">
              <div className="flex items-center gap-4">
                <div className={cn(
                  "w-10 h-10 rounded-full flex items-center justify-center",
                  system.status === 'Online' ? "bg-emerald-50" : "bg-red-50"
                )}>
                  <Heart className={cn(
                    "transition-all",
                    system.status === 'Online' ? "text-emerald-500 fill-emerald-500/20" : "text-red-500"
                  )} size={20} />
                </div>
                <div>
                  <p className="text-sm font-bold text-on-surface">{system.name}</p>
                  <p className="text-xs text-on-surface-variant">{system.latency}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className={cn(
                  "w-2 h-2 rounded-full",
                  system.status === 'Online' ? "bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" : "bg-red-500"
                )} />
                <span className={cn(
                  "text-[10px] uppercase font-black tracking-widest",
                  system.status === 'Online' ? "text-emerald-600" : "text-red-600"
                )}>
                  {system.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
