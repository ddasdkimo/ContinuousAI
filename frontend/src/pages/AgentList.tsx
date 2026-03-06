import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { getAgents, type Agent } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

const statusColors: Record<string, string> = {
  idle: 'bg-green-500',
  working: 'bg-yellow-500',
  offline: 'bg-red-500',
};

export default function AgentList() {
  const { data: agents = [], refetch } = useQuery({ queryKey: ['agents'], queryFn: getAgents });

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event?.startsWith('agent:')) refetch();
  });

  return (
    <div>
      <h1 className="text-xl font-bold mb-6">Agents</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {agents.map((a: Agent) => (
          <Link
            key={a.id}
            to={`/agents/${a.id}`}
            className="bg-gray-900 border border-gray-800 rounded-lg p-5 hover:border-gray-600 transition"
          >
            <div className="flex items-center gap-3 mb-3">
              <span className={`w-3 h-3 rounded-full ${statusColors[a.status]}`} />
              <span className="text-lg font-medium">
                {a.is_master ? '👑 ' : ''}{a.name}
              </span>
            </div>
            <div className="space-y-1 text-sm text-gray-400">
              <div>Type: {a.type}</div>
              <div>Role: {a.role}</div>
              <div>Status: {a.status}</div>
              <div>Poll interval: {a.config.poll_interval}s</div>
            </div>
            {a.capabilities.length > 0 && (
              <div className="flex gap-1 mt-3 flex-wrap">
                {a.capabilities.map((c: string) => (
                  <span key={c} className="text-xs bg-gray-800 text-gray-300 rounded px-2 py-0.5">{c}</span>
                ))}
              </div>
            )}
            {a.last_heartbeat && (
              <div className="text-xs text-gray-600 mt-2">
                Last heartbeat: {new Date(a.last_heartbeat).toLocaleString()}
              </div>
            )}
          </Link>
        ))}
        {agents.length === 0 && (
          <div className="text-gray-500 text-sm">No agents registered yet.</div>
        )}
      </div>
    </div>
  );
}
