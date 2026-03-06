import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { getAgents, getTasks, getOverviewStats, type Agent, type Task, type OverviewStats } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

const statusColors: Record<string, string> = {
  idle: 'bg-green-500',
  working: 'bg-yellow-500',
  offline: 'bg-red-500',
};

const taskStatusLabels: Record<string, string> = {
  pending: 'Pending',
  assigned: 'Assigned',
  in_progress: 'In Progress',
  review: 'Review',
  completed: 'Completed',
  failed: 'Failed',
};

export default function Dashboard() {
  const { data: agents = [], refetch: refetchAgents } = useQuery({ queryKey: ['agents'], queryFn: getAgents });
  const { data: tasks = [], refetch: refetchTasks } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => getTasks({ top_level_only: 'true' }),
  });
  const { data: stats, refetch: refetchStats } = useQuery({
    queryKey: ['overview-stats'],
    queryFn: getOverviewStats,
  });

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event?.startsWith('agent:')) { refetchAgents(); refetchStats(); }
    if (event?.startsWith('task:')) { refetchTasks(); refetchStats(); }
  });

  const counts = stats?.tasks_by_status || {};
  const onlineAgents = agents.filter((a: Agent) => a.status !== 'offline').length;

  return (
    <div className="space-y-8">
      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <div className="text-2xl font-bold">{stats?.agents_total || 0}</div>
          <div className="text-sm text-gray-400">Agents ({onlineAgents} online)</div>
        </div>
        {['pending', 'in_progress', 'review', 'completed'].map((s) => (
          <div key={s} className="bg-gray-900 border border-gray-800 rounded-lg p-4">
            <div className="text-2xl font-bold">{counts[s] || 0}</div>
            <div className="text-sm text-gray-400">{taskStatusLabels[s]}</div>
          </div>
        ))}
      </div>

      {/* Agents */}
      <section>
        <h2 className="text-lg font-semibold mb-3">Agents</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {agents.map((a: Agent) => (
            <Link
              key={a.id}
              to={`/agents/${a.id}`}
              className="bg-gray-900 border border-gray-800 rounded-lg p-4 hover:border-gray-600 transition"
            >
              <div className="flex items-center gap-2 mb-2">
                <span className={`w-2 h-2 rounded-full ${statusColors[a.status]}`} />
                <span className="font-medium">
                  {a.is_master ? '👑 ' : ''}{a.name}
                </span>
              </div>
              <div className="text-sm text-gray-400">
                {a.role} · {a.status}
              </div>
              <div className="text-xs text-gray-500 mt-1">
                {a.capabilities.join(', ')}
              </div>
            </Link>
          ))}
          {agents.length === 0 && (
            <div className="text-gray-500 text-sm">No agents registered yet.</div>
          )}
        </div>
      </section>

      {/* Recent Tasks */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-semibold">Recent Tasks</h2>
          <Link to="/tasks" className="text-sm text-blue-400 hover:text-blue-300">View all</Link>
        </div>
        <div className="space-y-2">
          {tasks.slice(0, 10).map((t: Task) => (
            <Link
              key={t.id}
              to={`/tasks/${t.id}`}
              className="block bg-gray-900 border border-gray-800 rounded-lg px-4 py-3 hover:border-gray-600 transition"
            >
              <div className="flex items-center justify-between">
                <span className="font-medium">{t.title}</span>
                <span className="text-xs px-2 py-0.5 rounded bg-gray-800 text-gray-300">
                  {taskStatusLabels[t.status]}
                </span>
              </div>
              <div className="text-xs text-gray-500 mt-1">
                {t.priority} · {new Date(t.created_at).toLocaleString()}
              </div>
            </Link>
          ))}
          {tasks.length === 0 && (
            <div className="text-gray-500 text-sm">No tasks yet.</div>
          )}
        </div>
      </section>
    </div>
  );
}
