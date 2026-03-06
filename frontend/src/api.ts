const BASE = '/api';

function headers(): HeadersInit {
  const h: HeadersInit = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('token');
  if (token) h['Authorization'] = `Bearer ${token}`;
  return h;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { ...options, headers: headers() });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || res.statusText);
  }
  if (res.status === 204) return null as T;
  return res.json();
}

// Agents
export const getAgents = () => request<Agent[]>('/agents');
export const getAgent = (id: string) => request<Agent>(`/agents/${id}`);
export const registerAgent = (data: AgentCreateInput) =>
  request<AgentClaimResponse>('/agents/register', { method: 'POST', body: JSON.stringify(data) });
export const claimAgent = (id: string) =>
  request<AgentClaimResponse>(`/agents/claim/${id}`, { method: 'POST' });
export const releaseAgent = () =>
  request('/agents/release', { method: 'POST' });

// Tasks
export const getTasks = (params?: Record<string, string>) => {
  const qs = params ? '?' + new URLSearchParams(params).toString() : '';
  return request<Task[]>(`/tasks${qs}`);
};
export const getTask = (id: string) => request<Task>(`/tasks/${id}`);
export const getTaskTree = (id: string) => request<Task>(`/tasks/${id}/tree`);
export const createTask = (data: TaskCreateInput) =>
  request<Task>('/tasks', { method: 'POST', body: JSON.stringify(data) });
export const updateTask = (id: string, data: Partial<TaskCreateInput>) =>
  request<Task>(`/tasks/${id}`, { method: 'PUT', body: JSON.stringify(data) });
export const updateTaskStatus = (id: string, status: string) =>
  request<Task>(`/tasks/${id}/status`, { method: 'PUT', body: JSON.stringify({ status }) });
export const claimTask = (id: string) =>
  request<Task>(`/tasks/${id}/claim`, { method: 'POST' });

// Reports
export const getReports = (taskId: string) => request<Report[]>(`/tasks/${taskId}/reports`);
export const createReport = (taskId: string, data: ReportCreateInput) =>
  request<Report>(`/tasks/${taskId}/reports`, { method: 'POST', body: JSON.stringify(data) });

// Memory
export const getMemory = (params?: Record<string, string>) => {
  const qs = params ? '?' + new URLSearchParams(params).toString() : '';
  return request<MemoryEntry[]>(`/memory${qs}`);
};
export const getAgentMemory = (agentId: string, layer?: string) => {
  const params: Record<string, string> = { agent_id: agentId };
  if (layer) params.layer = layer;
  const qs = '?' + new URLSearchParams(params).toString();
  return request<MemoryEntry[]>(`/memory${qs}`);
};

// Knowledge
export const getKnowledge = () => request<Knowledge[]>('/knowledge');
export const getKnowledgeEntry = (id: string) => request<Knowledge>(`/knowledge/${id}`);
export const createKnowledge = (data: KnowledgeCreateInput) =>
  request<Knowledge>('/knowledge', { method: 'POST', body: JSON.stringify(data) });

// Stats
export const getOverviewStats = () => request<OverviewStats>('/stats/overview');
export const getAgentStats = (id: string) => request<AgentStats>(`/stats/agents/${id}`);

// Types
export interface Agent {
  id: string;
  name: string;
  type: 'ai' | 'human';
  role: string;
  capabilities: string[];
  status: 'idle' | 'working' | 'offline';
  is_master: boolean;
  last_heartbeat: string | null;
  config: { poll_interval: number };
  created_at: string;
}

export interface AgentCreateInput {
  name: string;
  type?: 'ai' | 'human';
  role?: string;
  capabilities?: string[];
  is_master?: boolean;
}

export interface AgentClaimResponse {
  agent: Agent;
  token: string;
}

export interface Task {
  id: string;
  parent_id: string | null;
  title: string;
  description: string | null;
  status: 'pending' | 'assigned' | 'in_progress' | 'review' | 'completed' | 'failed';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  created_by: string | null;
  assigned_to: string | null;
  tags: string[];
  estimated_difficulty: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  children: Task[];
}

export interface TaskCreateInput {
  title: string;
  description?: string;
  priority?: string;
  tags?: string[];
  estimated_difficulty?: string;
  parent_id?: string;
}

export interface Report {
  id: string;
  task_id: string;
  agent_id: string;
  content: string;
  report_type: 'progress' | 'completion' | 'blocker' | 'split';
  created_at: string;
}

export interface ReportCreateInput {
  content: string;
  report_type?: string;
}

export interface MemoryEntry {
  id: string;
  agent_id: string;
  layer: 'identity' | 'knowledge' | 'daily_log' | 'stats';
  content: string;
  file_path: string;
  created_at: string;
}

export interface Knowledge {
  id: string;
  title: string;
  content: string;
  contributed_by: string;
  created_at: string;
}

export interface KnowledgeCreateInput {
  title: string;
  content: string;
}

export interface OverviewStats {
  agents_total: number;
  agents_online: number;
  tasks_total: number;
  tasks_by_status: Record<string, number>;
}

export interface AgentStats {
  agent_id: string;
  agent_name: string;
  role: string;
  is_master: boolean;
  tasks_by_status: Record<string, number>;
  total_assigned: number;
  completed: number;
  failed: number;
  success_rate: number;
  reports_submitted: number;
  tasks_created: number;
}
