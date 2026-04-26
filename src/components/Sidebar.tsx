import { NavLink } from 'react-router-dom';
import { 
  BarChart2, 
  Settings, 
  LayoutDashboard, 
  FileText,
  Hospital
} from 'lucide-react';
import { cn } from '../lib/utils';

export function Sidebar() {
  const navItems = [
    { icon: LayoutDashboard, label: 'Dashboard', to: '/admin' },
    { icon: FileText, label: 'Queue', to: '/queue' },
    { icon: BarChart2, label: 'Analytics', to: '/analytics' },
  ];

  return (
    <nav className="h-screen w-20 flex flex-col fixed left-0 top-0 bg-slate-900 shadow-xl z-50">
      <div className="flex flex-col items-center py-8 gap-6 h-full">
        <div className="w-12 h-12 rounded-full bg-slate-800 flex items-center justify-center mb-4">
          <Hospital className="text-white" size={24} />
        </div>
        
        <div className="flex-1 w-full flex flex-col gap-4">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => cn(
                "flex flex-col items-center justify-center w-full py-3 group relative transition-all",
                isActive ? "text-white" : "text-slate-400 hover:text-white"
              )}
            >
              {({ isActive }) => (
                <div className={cn(
                  "p-3 rounded-xl transition-all",
                  isActive ? "bg-white/10 shadow-lg" : "group-hover:bg-white/5"
                )}>
                  <item.icon size={24} />
                </div>
              )}
            </NavLink>
          ))}
          
          <NavLink
            to="/settings"
            className={({ isActive }) => cn(
              "mt-auto flex flex-col items-center justify-center w-full py-3 group relative transition-all",
              isActive ? "text-white" : "text-slate-400 hover:text-white"
            )}
          >
             {({ isActive }) => (
                <div className={cn(
                  "p-3 rounded-xl transition-all",
                  isActive ? "bg-white/10 shadow-lg" : "group-hover:bg-white/5"
                )}>
                  <Settings size={24} />
                </div>
              )}
          </NavLink>
        </div>

        <div className="mt-4">
          <img 
            src="https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?q=80&w=2070&auto=format&fit=crop" 
            alt="Doctor" 
            className="w-10 h-10 rounded-full border-2 border-slate-700 object-cover"
          />
        </div>
      </div>
    </nav>
  );
}
