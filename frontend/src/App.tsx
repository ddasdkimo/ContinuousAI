import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Dashboard from './pages/Dashboard';
import TaskBoard from './pages/TaskBoard';
import TaskDetail from './pages/TaskDetail';
import AgentList from './pages/AgentList';
import AgentDetail from './pages/AgentDetail';
import KnowledgeBase from './pages/KnowledgeBase';

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchInterval: 10000 } },
});

const navLinks = [
  { to: '/', label: 'Dashboard' },
  { to: '/tasks', label: 'Tasks' },
  { to: '/agents', label: 'Agents' },
  { to: '/knowledge', label: 'Knowledge' },
];

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen bg-gray-950 text-gray-100">
          <nav className="border-b border-gray-800 bg-gray-900 px-6 py-3 flex items-center gap-8">
            <span className="text-lg font-bold text-white tracking-tight">ContinuousAI</span>
            <div className="flex gap-4">
              {navLinks.map((l) => (
                <NavLink
                  key={l.to}
                  to={l.to}
                  end={l.to === '/'}
                  className={({ isActive }) =>
                    `px-3 py-1 rounded text-sm ${isActive ? 'bg-blue-600 text-white' : 'text-gray-400 hover:text-white'}`
                  }
                >
                  {l.label}
                </NavLink>
              ))}
            </div>
          </nav>
          <main className="p-6 max-w-7xl mx-auto">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/tasks" element={<TaskBoard />} />
              <Route path="/tasks/:id" element={<TaskDetail />} />
              <Route path="/agents" element={<AgentList />} />
              <Route path="/agents/:id" element={<AgentDetail />} />
              <Route path="/knowledge" element={<KnowledgeBase />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
