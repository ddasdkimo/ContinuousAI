import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { getTasks, createTask, type Task, type TaskCreateInput } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

const columns = [
  { key: 'pending', label: 'Pending', color: 'border-gray-600' },
  { key: 'in_progress', label: 'In Progress', color: 'border-yellow-600' },
  { key: 'review', label: 'Review', color: 'border-blue-600' },
  { key: 'completed', label: 'Completed', color: 'border-green-600' },
];

const priorityColor: Record<string, string> = {
  low: 'text-gray-400',
  medium: 'text-blue-400',
  high: 'text-orange-400',
  urgent: 'text-red-400',
};

export default function TaskBoard() {
  const queryClient = useQueryClient();
  const { data: tasks = [], refetch } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => getTasks({ top_level_only: 'true' }),
  });

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event?.startsWith('task:')) refetch();
  });

  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState<TaskCreateInput>({ title: '', description: '', priority: 'medium', tags: [] });

  const mutation = useMutation({
    mutationFn: createTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      setShowCreate(false);
      setForm({ title: '', description: '', priority: 'medium', tags: [] });
    },
  });

  const grouped = columns.map((col) => ({
    ...col,
    tasks: tasks.filter((t: Task) => t.status === col.key),
  }));

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold">Task Board</h1>
        <button
          onClick={() => setShowCreate(true)}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-500"
        >
          + New Task
        </button>
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-gray-900 border border-gray-700 rounded-lg p-6 w-full max-w-md">
            <h2 className="text-lg font-semibold mb-4">Create Task</h2>
            <div className="space-y-3">
              <input
                placeholder="Title"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm"
              />
              <textarea
                placeholder="Description (markdown)"
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm h-24"
              />
              <select
                value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value })}
                className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
              <input
                placeholder="Tags (comma separated)"
                onChange={(e) => setForm({ ...form, tags: e.target.value.split(',').map((s) => s.trim()).filter(Boolean) })}
                className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm"
              />
            </div>
            <div className="flex gap-3 mt-4 justify-end">
              <button onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white">
                Cancel
              </button>
              <button
                onClick={() => mutation.mutate(form)}
                disabled={!form.title}
                className="px-4 py-2 bg-blue-600 text-white rounded text-sm hover:bg-blue-500 disabled:opacity-50"
              >
                Create
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Kanban */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {grouped.map((col) => (
          <div key={col.key} className={`border-t-2 ${col.color} bg-gray-900 rounded-lg p-3`}>
            <div className="text-sm font-medium text-gray-300 mb-3">
              {col.label} ({col.tasks.length})
            </div>
            <div className="space-y-2">
              {col.tasks.map((t: Task) => (
                <Link
                  key={t.id}
                  to={`/tasks/${t.id}`}
                  className="block bg-gray-800 rounded p-3 hover:bg-gray-750 transition border border-gray-700 hover:border-gray-600"
                >
                  <div className="text-sm font-medium mb-1">{t.title}</div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className={priorityColor[t.priority]}>{t.priority}</span>
                    {t.children.length > 0 && (
                      <span className="text-gray-500">({t.children.length} subtasks)</span>
                    )}
                  </div>
                  {t.tags.length > 0 && (
                    <div className="flex gap-1 mt-2 flex-wrap">
                      {t.tags.map((tag: string) => (
                        <span key={tag} className="text-xs bg-gray-700 rounded px-1.5 py-0.5">{tag}</span>
                      ))}
                    </div>
                  )}
                </Link>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
