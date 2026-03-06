import { useQuery } from '@tanstack/react-query';
import { getKnowledge, getAgents, type Knowledge, type Agent } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

export default function KnowledgeBase() {
  const { data: entries = [], refetch } = useQuery({ queryKey: ['knowledge'], queryFn: getKnowledge });
  const { data: agents = [] } = useQuery({ queryKey: ['agents'], queryFn: getAgents });

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event === 'knowledge:new') refetch();
  });

  const agentMap = agents.reduce((acc, a: Agent) => ({ ...acc, [a.id]: a }), {} as Record<string, Agent>);

  return (
    <div>
      <h1 className="text-xl font-bold mb-6">Shared Knowledge</h1>
      {entries.length === 0 ? (
        <div className="text-gray-500 text-sm">No knowledge entries yet.</div>
      ) : (
        <div className="space-y-4">
          {entries.map((k: Knowledge) => (
            <div key={k.id} className="bg-gray-900 border border-gray-800 rounded-lg p-5">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-lg font-semibold">{k.title}</h2>
                <span className="text-xs text-gray-500">
                  {new Date(k.created_at).toLocaleString()}
                </span>
              </div>
              <div className="text-sm whitespace-pre-wrap text-gray-300 mb-3">{k.content}</div>
              <div className="text-xs text-gray-500">
                Contributed by: {agentMap[k.contributed_by]?.name || k.contributed_by.slice(0, 8)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
