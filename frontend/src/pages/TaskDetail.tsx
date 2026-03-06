import { useQuery } from '@tanstack/react-query';
import { useParams, Link } from 'react-router-dom';
import { getTaskTree, getReports, type Task, type Report } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

const statusBadge: Record<string, string> = {
  pending: 'bg-gray-700 text-gray-300',
  assigned: 'bg-blue-900 text-blue-300',
  in_progress: 'bg-yellow-900 text-yellow-300',
  review: 'bg-purple-900 text-purple-300',
  completed: 'bg-green-900 text-green-300',
  failed: 'bg-red-900 text-red-300',
};

function TaskTree({ task, depth = 0 }: { task: Task; depth?: number }) {
  return (
    <div style={{ marginLeft: depth * 20 }}>
      <Link
        to={`/tasks/${task.id}`}
        className="flex items-center gap-2 py-1 text-sm hover:text-blue-400"
      >
        <span className={`px-1.5 py-0.5 rounded text-xs ${statusBadge[task.status]}`}>
          {task.status}
        </span>
        <span>{task.title}</span>
      </Link>
      {task.children?.map((child) => (
        <TaskTree key={child.id} task={child} depth={depth + 1} />
      ))}
    </div>
  );
}

export default function TaskDetail() {
  const { id } = useParams<{ id: string }>();
  const { data: task, refetch: refetchTask } = useQuery({
    queryKey: ['task', id],
    queryFn: () => getTaskTree(id!),
    enabled: !!id,
  });
  const { data: reports = [], refetch: refetchReports } = useQuery({
    queryKey: ['reports', id],
    queryFn: () => getReports(id!),
    enabled: !!id,
  });

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event?.startsWith('task:')) refetchTask();
    if (event === 'report:new') refetchReports();
  });

  if (!task) return <div className="text-gray-500">Loading...</div>;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-3 mb-2">
          <span className={`px-2 py-1 rounded text-xs ${statusBadge[task.status]}`}>
            {task.status}
          </span>
          <span className="text-xs text-gray-500">{task.priority}</span>
        </div>
        <h1 className="text-2xl font-bold">{task.title}</h1>
        {task.parent_id && (
          <Link to={`/tasks/${task.parent_id}`} className="text-sm text-blue-400 hover:text-blue-300">
            ← Parent task
          </Link>
        )}
      </div>

      {/* Description */}
      {task.description && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-gray-400 mb-2">Description</h2>
          <div className="text-sm whitespace-pre-wrap">{task.description}</div>
        </div>
      )}

      {/* Subtask Tree */}
      {task.children.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-gray-400 mb-2">
            Subtasks ({task.children.length})
          </h2>
          {task.children.map((child) => (
            <TaskTree key={child.id} task={child} />
          ))}
        </div>
      )}

      {/* Reports Timeline */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
        <h2 className="text-sm font-semibold text-gray-400 mb-3">
          Progress Reports ({reports.length})
        </h2>
        {reports.length === 0 ? (
          <div className="text-sm text-gray-500">No reports yet.</div>
        ) : (
          <div className="space-y-3">
            {reports.map((r: Report) => (
              <div key={r.id} className="border-l-2 border-gray-700 pl-3">
                <div className="flex items-center gap-2 text-xs text-gray-500">
                  <span>{new Date(r.created_at).toLocaleString()}</span>
                  <span className="bg-gray-800 rounded px-1.5 py-0.5">{r.report_type}</span>
                </div>
                <div className="text-sm mt-1 whitespace-pre-wrap">{r.content}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Meta */}
      <div className="text-xs text-gray-500 space-y-1">
        <div>Created: {new Date(task.created_at).toLocaleString()}</div>
        <div>Updated: {new Date(task.updated_at).toLocaleString()}</div>
        {task.completed_at && <div>Completed: {new Date(task.completed_at).toLocaleString()}</div>}
        {task.tags.length > 0 && (
          <div className="flex gap-1 mt-1">
            {task.tags.map((tag: string) => (
              <span key={tag} className="bg-gray-800 rounded px-1.5 py-0.5">{tag}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
