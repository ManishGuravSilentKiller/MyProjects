import { DatasetSummary, DatasetDetail, DatasetPreview } from '../types/dataset';
import { QueryRequest, QueryResponse, PipelineStreamEvent } from '../types/analysis';
import { DashboardWidget } from '../types/dashboard';

const API_BASE = '/api';

export async function checkHealth(): Promise<{ status: string; service: string }> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}

export async function fetchDatasets(): Promise<DatasetSummary[]> {
  const res = await fetch(`${API_BASE}/datasets`);
  if (!res.ok) throw new Error('Failed to fetch datasets');
  return res.json();
}

export async function fetchDatasetDetail(id: string): Promise<DatasetDetail> {
  const res = await fetch(`${API_BASE}/datasets/${id}`);
  if (!res.ok) throw new Error('Failed to fetch dataset details');
  return res.json();
}

export async function updateDatasetMapping(
  id: string,
  mapping: Record<string, string | null>,
  baseCurrency: string = 'INR'
): Promise<DatasetDetail> {
  const res = await fetch(`${API_BASE}/datasets/${id}/mapping`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ canonical_mapping: mapping, base_currency: baseCurrency }),
  });
  if (!res.ok) throw new Error('Failed to update column mappings');
  return res.json();
}

export async function fetchDatasetPreview(
  id: string,
  limit: number = 25,
  offset: number = 0
): Promise<DatasetPreview> {
  const res = await fetch(`${API_BASE}/datasets/${id}/preview?limit=${limit}&offset=${offset}`);
  if (!res.ok) throw new Error('Failed to fetch preview data');
  return res.json();
}

export async function uploadDataset(file: File, name?: string, currency: string = 'INR'): Promise<DatasetDetail> {
  const formData = new FormData();
  formData.append('file', file);
  if (name) formData.append('name', name);
  formData.append('currency', currency);

  const res = await fetch(`${API_BASE}/datasets/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Upload failed');
  }
  return res.json();
}

export async function executeQuery(req: QueryRequest): Promise<QueryResponse> {
  const res = await fetch(`${API_BASE}/analysis/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Query execution failed');
  }
  return res.json();
}

export async function executeQueryStream(
  req: QueryRequest,
  onEvent: (event: PipelineStreamEvent) => void,
  onComplete: (res: QueryResponse) => void,
  onError: (err: string) => void
): Promise<void> {
  try {
    const res = await fetch(`${API_BASE}/analysis/query/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req),
    });

    if (!res.ok) {
      throw new Error(`Streaming failed with HTTP ${res.status}`);
    }

    const reader = res.body?.getReader();
    if (!reader) throw new Error('Response body reader unavailable');

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      let currentEvent = 'message';
      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith('event:')) {
          currentEvent = trimmed.replace('event:', '').trim();
        } else if (trimmed.startsWith('data:')) {
          const rawData = trimmed.replace('data:', '').trim();
          try {
            const parsed = JSON.parse(rawData);
            if (currentEvent === 'final_result') {
              onComplete(parsed as QueryResponse);
            } else if (currentEvent === 'error') {
              onError(parsed.message || 'Stream error occurred');
            } else {
              onEvent({
                stage: parsed.stage || 'EXECUTING_TOOLS',
                message: parsed.message || (parsed.tool ? `Running tool ${parsed.tool}` : 'Processing...'),
                tool: parsed.tool,
                duration_ms: parsed.duration_ms,
                is_balanced: parsed.is_balanced,
              });
            }
          } catch {
            // Ignore partial chunks
          }
        }
      }
    }
  } catch (err: unknown) {
    onError(err instanceof Error ? err.message : 'Streaming connection failed');
  }
}

export async function createConversation(datasetId: string, title?: string): Promise<{ id: string; title: string }> {
  const res = await fetch(`${API_BASE}/conversations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ dataset_id: datasetId, title }),
  });
  if (!res.ok) throw new Error('Failed to create conversation session');
  return res.json();
}

export async function fetchConversations(datasetId: string): Promise<{ id: string; title: string; created_at: string }[]> {
  const res = await fetch(`${API_BASE}/conversations/dataset/${datasetId}`);
  if (!res.ok) return [];
  return res.json();
}

export async function fetchConversation(conversationId: string): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}`);
  if (!res.ok) throw new Error('Failed to load conversation');
  return res.json();
}

export async function fetchDatasetActions(datasetId: string): Promise<{
  funnel: {
    addressable_spend: number;
    expected_savings: number;
    accepted_savings: number;
    realized_savings: number;
    total_actions: number;
  };
  actions: Record<string, unknown>[];
}> {
  const res = await fetch(`${API_BASE}/actions/${datasetId}`);
  if (!res.ok) throw new Error('Failed to fetch dataset actions');
  return res.json();
}

export async function updateActionStatus(
  actionId: string,
  status: 'ACCEPTED' | 'DISMISSED' | 'REALIZED',
  dismissalReason?: string
): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE}/actions/${actionId}/status`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status, dismissal_reason: dismissalReason }),
  });
  if (!res.ok) throw new Error('Failed to update action status');
  return res.json();
}

export async function fetchWidgets(datasetId: string): Promise<DashboardWidget[]> {
  const res = await fetch(`${API_BASE}/dashboards/widgets/${datasetId}`);
  if (!res.ok) return [];
  return res.json();
}

export async function pinWidget(widget: {
  dataset_id: string;
  query_id?: string;
  title: string;
  widget_type: string;
  chart_spec?: Record<string, unknown>;
  kpi_data?: Record<string, unknown>;
}): Promise<DashboardWidget> {
  const res = await fetch(`${API_BASE}/dashboards/widgets`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(widget),
  });

  if (!res.ok) throw new Error('Failed to pin widget');
  return res.json();
}

export async function deleteWidget(widgetId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/dashboards/widgets/${widgetId}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to delete widget (${res.status})`);
  }
}
