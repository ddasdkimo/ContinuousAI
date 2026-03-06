import { useQuery } from '@tanstack/react-query';
import { useParams, Link } from 'react-router-dom';
import { getAgent, getTasks, getAgentStats, getAgentMemory, type Agent, type Task, type AgentStats, type MemoryEntry } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

const statusColors: Record<string, string> = {
  idle: 'bg-green-500',
  working: 'bg-yellow-500',
  offline: 'bg-red-500',
};

const layerLabels: Record<string, string> = {
  identity: 'Identity',
  knowledge: 'Knowledge',
  daily_log: 'Daily Log',
  stats: 'Stats',
};

const layerColors: Record<string, string> = {
  identity: 'bg-purple-900 text-purple-300',
  knowledge: 'bg-blue-900 text-blue-300',
  daily_log: 'bg-yellow-900 text-yellow-300',
  stats: 'bg-green-900 text-green-300',
};

export default function AgentDetail() {
  const { id } = useParams<{ id: string }>();
  const { data: agent, refetch: refetchAgent } = useQuery({
    queryKey: ['agent', id],
    queryFn: () => getAgent(id!),
    enabled: !!id,
  });
  const { data: tasks = [] } = useQuery({
    queryKey: ['agent-tasks', id],
    queryFn: () => getTasks({ assigned_to: id! }),
    enabled: !!id,
  });
  const { data: stats } = useQuery({
    queryKey: ['agent-stats', id],
    queryFn: () => getAgentStats(id!),
    enabled: !!id,
  });
  const { data: memories = [] } = useQuery({
    queryKey: ['agent-memory', id],
    queryFn: () => getAgentMemory(id!),
    enabled: !!id,
  });

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event?.startsWith('agent:')) refetchAgent();
  });

  if (!agent) return <div className="text-gray-500">Loading...</div>;

  const activeTasks = tasks.filter((t: Task) => ['in_progress', 'assigned'].includes(t.status));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <span className={`w-4 h-4 rounded-full ${statusColors[agent.status]}`} />
        <h1 className="text-2xl font-bold">
          {agent.is_master ? '👑 ' : ''}{agent.name}
        </h1>
      </div>

      {/* Info Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Profile */}
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-gray-400 mb-3">Profile</h2>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-400">Type</span>
              <span>{agent.type}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Role</span>
              <span>{agent.role}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Status</span>
              <span>{agent.status}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Poll Interval</span>
              <span>{agent.config.poll_interval}s</span>
            </div>
          </div>
          {agent.capabilities.length > 0 && (
            <div className="mt-3">
              <div className="text-xs text-gray-400 mb-1">Capabilities</div>
              <div className="flex gap-1 flex-wrap">
                {agent.capabilities.map((c: string) => (
                  <span key={c} className="text-xs bg-gray-800 text-gray-300 rounded px-2 py-0.5">{c}</span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Stats */}
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-gray-400 mb-3">Stats</h2>
          {stats ? (
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Total Assigned</span>
                <span>{stats.total_assigned}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Completed</span>
                <span>{stats.completed}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Failed</span>
                <span>{stats.failed}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Success Rate</span>
                <span>{stats.success_rate}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Reports Submitted</span>
                <span>{stats.reports_submitted}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Tasks Created</span>
                <span>{stats.tasks_created}</span>
              </div>
            </div>
          ) : (
            <div className="text-sm text-gray-500">Loading stats...</div>
          )}
        </div>
      </div>

      {/* Active Tasks */}
      {activeTasks.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-gray-400 mb-3">Active Tasks</h2>
          <div className="space-y-2">
            {activeTasks.map((t: Task) => (
              <Link
                key={t.id}
                to={`/tasks/${t.id}`}
                className="block bg-gray-800 rounded p-3 hover:bg-gray-750 text-sm"
              >
                <span className="font-medium">{t.title}</span>
                <span className="text-xs text-gray-500 ml-2">{t.status}</span>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Memory */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
        <h2 className="text-sm font-semibold text-gray-400 mb-3">
          Memory ({memories.length})
        </h2>
        {memories.length === 0 ? (
          <div className="text-sm text-gray-500">No memory entries yet.</div>
        ) : (
          <div className="space-y-3">
            {memories.map((m: MemoryEntry) => (
              <div key={m.id} className="border-l-2 border-gray-700 pl-3">
                <div className="flex items-center gap-2 text-xs text-gray-500 mb-1">
                  <span className={`px-1.5 py-0.5 rounded ${layerColors[m.layer]}`}>
                    {layerLabels[m.layer]}
                  </span>
                  <span>{m.file_path}</span>
                  <span>{new Date(m.created_at).toLocaleString()}</span>
                </div>
                <div className="text-sm whitespace-pre-wrap">{m.content}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Task History */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
        <h2 className="text-sm font-semibold text-gray-400 mb-3">Task History</h2>
        {tasks.length === 0 ? (
          <div className="text-sm text-gray-500">No tasks yet.</div>
        ) : (
          <div className="space-y-2">
            {tasks.map((t: Task) => (
              <Link
                key={t.id}
                to={`/tasks/${t.id}`}
                className="flex items-center justify-between bg-gray-800 rounded p-3 hover:bg-gray-750 text-sm"
              >
                <span>{t.title}</span>
                <span className="text-xs text-gray-500">{t.status}</span>
              </Link>
            ))}
          </div>
        )}
      </div>

      <div className="text-xs text-gray-600">
        Registered: {new Date(agent.created_at).toLocaleString()}
        {agent.last_heartbeat && ` · Last heartbeat: ${new Date(agent.last_heartbeat).toLocaleString()}`}
      </div>
    </div>
  );
}
