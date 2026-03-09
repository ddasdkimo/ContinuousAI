import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { getAgents, type Agent } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';

const statusColors: Record<string, string> = {
  idle: 'bg-green-500',
  working: 'bg-yellow-500',
  offline: 'bg-red-500',
};

const statusLabels: Record<string, string> = {
  idle: '閒置中',
  working: '工作中',
  offline: '離線',
};

const roleDescriptions: Record<string, string> = {
  master: '主控 AI · 任務編排與審核',
  backend: '後端工作者 · API 與資料庫',
  frontend: '前端工作者 · UI 與互動',
  fullstack: '全端工作者 · 跨層開發',
};

const rolePresets = [
  {
    label: 'Master AI',
    role: 'master',
    icon: '👑',
    color: 'border-yellow-600 bg-yellow-950/30',
    description: '主控 AI，負責任務編排、拆分、指派給 Worker，並審核完成結果。是整個團隊的指揮官。',
    register: 'register_agent("Master-AI", "master", "orchestration,planning")',
    prompt: '用 continuous-ai 的 register_agent 工具註冊為 Master-AI，role 是 master，capabilities 是 orchestration,planning',
    loop: '/ralph-loop:ralph-loop "你是 Master AI，已註冊。每次迴圈：1) heartbeat 2) 檢查任務和 agent 狀態 3) 審核/指派任務 4) 等待 30 秒" --max-iterations 100',
  },
  {
    label: 'Backend Worker',
    role: 'backend',
    icon: '⚙️',
    color: 'border-blue-600 bg-blue-950/30',
    description: '後端工作者，擅長 Python、FastAPI、PostgreSQL。負責 API 開發、資料庫設計、後端邏輯處理。',
    register: 'register_agent("Worker-Backend", "backend", "python,fastapi,postgresql")',
    prompt: '用 continuous-ai 的 register_agent 工具註冊為 Worker-Backend，role 是 backend，capabilities 是 python,fastapi,postgresql',
    loop: '/ralph-loop:ralph-loop "你是 Backend Worker，已註冊。每次迴圈：1) heartbeat 2) 用 get_next_task 或 list_tasks 查看可認領的任務 3) claim 並執行任務 4) 提交報告" --max-iterations 100',
  },
  {
    label: 'Frontend Worker',
    role: 'frontend',
    icon: '🎨',
    color: 'border-purple-600 bg-purple-950/30',
    description: '前端工作者，擅長 React、TypeScript、Tailwind CSS。負責 UI 元件開發、頁面設計、前端互動邏輯。',
    register: 'register_agent("Worker-Frontend", "frontend", "react,typescript,tailwind")',
    prompt: '用 continuous-ai 的 register_agent 工具註冊為 Worker-Frontend，role 是 frontend，capabilities 是 react,typescript,tailwind',
    loop: '/ralph-loop:ralph-loop "你是 Frontend Worker，已註冊。每次迴圈：1) heartbeat 2) 用 get_next_task 或 list_tasks 查看可認領的任務 3) claim 並執行任務 4) 提交報告" --max-iterations 100',
  },
  {
    label: 'Fullstack Worker',
    role: 'fullstack',
    icon: '🔧',
    color: 'border-green-600 bg-green-950/30',
    description: '全端工作者，同時具備前後端能力。適合處理跨層的功能開發或緊急修復。',
    register: 'register_agent("Worker-Fullstack", "fullstack", "python,fastapi,react,typescript")',
    prompt: '用 continuous-ai 的 register_agent 工具註冊為 Worker-Fullstack，role 是 fullstack，capabilities 是 python,fastapi,react,typescript',
    loop: '/ralph-loop:ralph-loop "你是 Fullstack Worker，已註冊。每次迴圈：1) heartbeat 2) 用 get_next_task 或 list_tasks 查看可認領的任務 3) claim 並執行任務 4) 提交報告" --max-iterations 100',
  },
];

function CopyButton({ text, label }: { text: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      onClick={() => { navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); }}
      className="flex items-center gap-2 w-full text-left bg-gray-800 hover:bg-gray-750 border border-gray-700 rounded px-3 py-2 text-sm font-mono group transition"
    >
      <span className="text-xs text-gray-500 shrink-0">{label}</span>
      <span className="truncate text-gray-300 flex-1">{text}</span>
      <span className="shrink-0 text-xs text-gray-500 group-hover:text-blue-400">
        {copied ? '✅ 已複製' : '複製'}
      </span>
    </button>
  );
}

export default function AgentList() {
  const { data: agents = [], refetch } = useQuery({ queryKey: ['agents'], queryFn: getAgents });
  const [showQuickStart, setShowQuickStart] = useState(true);

  useWebSocket((msg: unknown) => {
    const { event } = msg as { event: string };
    if (event?.startsWith('agent:')) refetch();
  });

  return (
    <div className="space-y-8">
      {/* Quick Start */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold">Quick Start</h2>
          <button
            onClick={() => setShowQuickStart(!showQuickStart)}
            className="text-sm text-gray-400 hover:text-white"
          >
            {showQuickStart ? 'Hide' : 'Show'}
          </button>
        </div>
        {showQuickStart && (
          <>
            <p className="text-sm text-gray-400 mb-4">
              {'為每個角色開一個新的 Terminal，在專案資料夾執行 '}<code className="bg-gray-800 px-1.5 py-0.5 rounded text-gray-300">claude</code>{' 後，複製下方指令貼上即可。'}
            </p>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {rolePresets.map((r) => (
                <div key={r.role} className={`border rounded-lg p-4 space-y-2 ${r.color}`}>
                  <div className="text-base font-semibold">
                    {r.icon} {r.label}
                  </div>
                  <div className="text-sm text-gray-400 mb-2">{r.description}</div>
                  <CopyButton label="步驟一 - 註冊" text={r.prompt} />
                  <CopyButton label="步驟二 - 持續運行" text={r.loop} />
                  <details className="text-xs text-gray-500 mt-1">
                    <summary className="cursor-pointer hover:text-gray-300">MCP 工具呼叫</summary>
                    <code className="block mt-1 bg-gray-900 rounded p-2 text-gray-400 break-all">{r.register}</code>
                  </details>
                </div>
              ))}
            </div>
          </>
        )}
      </section>

      {/* Agent List */}
      <section>
        <h2 className="text-xl font-bold mb-4">Agents ({agents.length})</h2>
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
              <div className="text-xs text-gray-500 mb-2">
                {roleDescriptions[a.role] || a.role}
              </div>
              <div className="space-y-1 text-sm text-gray-400">
                <div>{'狀態：'}{statusLabels[a.status] || a.status}</div>
                <div>{'角色：'}{a.role}</div>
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
      </section>
    </div>
  );
}
