import { Search, Database, Shield, MessageSquare, UserCircle, QrCode } from 'lucide-react';

export function TopBar() {
  return (
    <header className="fixed top-0 right-0 left-20 h-16 z-40 bg-slate-50/80 backdrop-blur-md border-b border-slate-200/50 flex items-center justify-between px-8 w-[calc(100%-5rem)]">
      <div className="flex items-center gap-4 w-full">
        <h1 className="text-xl font-bold tracking-tight text-slate-900 mr-8 whitespace-nowrap">
          The Clinical Ledger
        </h1>
        
        <div className="relative max-w-md w-full ml-4">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <Search className="text-slate-400" size={18} />
          </div>
          <input
            type="text"
            className="block w-full pl-10 pr-12 py-2 border-0 rounded-lg bg-surface-container-low text-sm focus:ring-2 focus:ring-primary placeholder-slate-400 text-on-surface transition-all duration-200 shadow-sm"
            placeholder="Search UHID or ABHA ID..."
          />
          <button className="absolute inset-y-0 right-0 pr-3 flex items-center text-primary hover:text-primary-container transition-colors">
            <QrCode size={18} />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-4">
        {[Database, Shield, MessageSquare, UserCircle].map((Icon, idx) => (
          <button key={idx} className="p-2 text-slate-500 hover:bg-slate-100 rounded-full transition-all duration-200">
            <Icon size={20} />
          </button>
        ))}
      </div>
    </header>
  );
}
