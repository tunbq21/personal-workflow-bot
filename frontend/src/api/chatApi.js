/**
 * chatApi.js — Centralized API client for all backend interactions.
 * All requests automatically attach X-API-Key from environment variables.
 */

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const API_KEY = import.meta.env.VITE_API_KEY || '';

const defaultHeaders = {
  'Content-Type': 'application/json',
  'X-API-Key': API_KEY,
};

/**
 * Sends a chat message to the backend.
 * @param {string} threadId - The active session thread ID.
 * @param {string} message - The user's message content.
 * @returns {Promise<{ task_id: string }>}
 */
export async function sendMessage(threadId, message) {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: 'POST',
    headers: defaultHeaders,
    body: JSON.stringify({ thread_id: threadId, message }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

/**
 * Opens an EventSource stream for a given task_id and yields tokens.
 * @param {string} taskId - The task ID returned from sendMessage.
 * @param {(token: string) => void} onToken - Called for each streamed token.
 * @param {(fullText: string) => void} onDone - Called when streaming is complete.
 * @param {(error: string) => void} onError - Called on error events.
 * @returns {() => void} cleanup function to close the EventSource.
 */
export function streamTask(taskId, onToken, onDone, onError) {
  const url = `${API_URL}/api/chat/stream?task_id=${taskId}&api_key=${API_KEY}`;
  const eventSource = new EventSource(url);

  // SSE does not support custom headers natively.
  // The backend should accept the API key via a query param for SSE,
  // or this connection is treated as public read (stream key is a UUID).
  // For production, consider using a signed/short-lived stream token.

  eventSource.addEventListener('token', (e) => {
    try {
      const parsed = JSON.parse(e.data);
      onToken(parsed.data || '');
    } catch {
      onToken(e.data);
    }
  });

  eventSource.addEventListener('done', (e) => {
    eventSource.close();
    try {
      const parsed = JSON.parse(e.data);
      onDone(parsed.data || '');
    } catch {
      onDone('');
    }
  });

  eventSource.addEventListener('error', (e) => {
    eventSource.close();
    try {
      const parsed = JSON.parse(e.data);
      onError(parsed.data || 'Stream error occurred.');
    } catch {
      onError('Connection to AI worker lost.');
    }
  });

  // Native onerror fires on connection failure
  eventSource.onerror = () => {
    eventSource.close();
    onError('Failed to connect to the streaming endpoint.');
  };

  return () => eventSource.close();
}

/**
 * Fetches the list of conversation threads for the Sidebar.
 * @returns {Promise<Array<{ thread_id, preview, last_updated }>>}
 */
export async function fetchThreads() {
  const res = await fetch(`${API_URL}/api/chat/threads`, {
    headers: defaultHeaders,
  });
  if (!res.ok) throw new Error(`Failed to fetch threads: HTTP ${res.status}`);
  return res.json();
}

/**
 * Fetches all messages in a given thread.
 * @param {string} threadId
 * @returns {Promise<Array<{ role, content, timestamp }>>}
 */
export async function fetchHistory(threadId) {
  const res = await fetch(`${API_URL}/api/chat/history/${threadId}`, {
    headers: defaultHeaders,
  });
  if (!res.ok) throw new Error(`Failed to fetch history: HTTP ${res.status}`);
  return res.json();
}

/**
 * Deletes all messages in a thread.
 * @param {string} threadId
 */
export async function deleteThread(threadId) {
  const res = await fetch(`${API_URL}/api/chat/threads/${threadId}`, {
    method: 'DELETE',
    headers: defaultHeaders,
  });
  if (!res.ok) throw new Error(`Failed to delete thread: HTTP ${res.status}`);
  return res.json();
}

/**
 * Saves user settings (notification channels).
 * @param {{ default_channels: string[] }} settings
 */
export async function saveSettings(settings) {
  const res = await fetch(`${API_URL}/api/settings`, {
    method: 'POST',
    headers: defaultHeaders,
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error(`Failed to save settings: HTTP ${res.status}`);
  return res.json();
}

/**
 * Fetches user settings.
 * @returns {Promise<{ default_channels: string[] }>}
 */
export async function fetchSettings() {
  const res = await fetch(`${API_URL}/api/settings`, {
    headers: defaultHeaders,
  });
  if (!res.ok) throw new Error(`Failed to fetch settings: HTTP ${res.status}`);
  return res.json();
}

/**
 * Fetches all webhook tools.
 * @returns {Promise<Array<{ id, name, prompt, webhook_url, is_active }>>}
 */
export async function fetchTools() {
  const res = await fetch(`${API_URL}/api/tools`, {
    headers: defaultHeaders,
  });
  if (!res.ok) throw new Error(`Failed to fetch tools: HTTP ${res.status}`);
  return res.json();
}

/**
 * Creates a new webhook tool.
 * @param {{ name, prompt, webhook_url, is_active }} toolData
 */
export async function createTool(toolData) {
  const res = await fetch(`${API_URL}/api/tools`, {
    method: 'POST',
    headers: defaultHeaders,
    body: JSON.stringify(toolData),
  });
  if (!res.ok) throw new Error(`Failed to create tool: HTTP ${res.status}`);
  return res.json();
}

/**
 * Updates an existing webhook tool.
 * @param {string} id
 * @param {{ name, prompt, webhook_url, is_active }} toolData
 */
export async function updateTool(id, toolData) {
  const res = await fetch(`${API_URL}/api/tools/${id}`, {
    method: 'PUT',
    headers: defaultHeaders,
    body: JSON.stringify(toolData),
  });
  if (!res.ok) throw new Error(`Failed to update tool: HTTP ${res.status}`);
  return res.json();
}

/**
 * Deletes a webhook tool.
 * @param {string} id
 */
export async function deleteTool(id) {
  const res = await fetch(`${API_URL}/api/tools/${id}`, {
    method: 'DELETE',
    headers: defaultHeaders,
  });
  if (!res.ok) throw new Error(`Failed to delete tool: HTTP ${res.status}`);
  return res.json();
}
