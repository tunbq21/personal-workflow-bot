import React, { createContext, useContext, useReducer, useCallback } from 'react';

/**
 * AppContext — centralized state management for the chat application.
 *
 * State shape:
 * {
 *   threads: [{ thread_id, preview, last_updated }],
 *   activeThreadId: string | null,
 *   messages: [{ id, role, content, timestamp }],
 *   isStreaming: boolean,
 *   toasts: [{ id, type, message }],
 * }
 */

const initialState = {
  threads: [],
  activeThreadId: null,
  messages: [],
  isStreaming: false,
  toasts: [],
  currentView: 'chat', // 'chat' or 'settings'
};

// ─── Action Types ────────────────────────────────────────────────────────────
export const ACTIONS = {
  SET_THREADS: 'SET_THREADS',
  ADD_THREAD: 'ADD_THREAD',
  REMOVE_THREAD: 'REMOVE_THREAD',
  SELECT_THREAD: 'SELECT_THREAD',
  SET_MESSAGES: 'SET_MESSAGES',
  ADD_USER_MESSAGE: 'ADD_USER_MESSAGE',
  ADD_AGENT_PLACEHOLDER: 'ADD_AGENT_PLACEHOLDER',
  APPEND_TOKEN: 'APPEND_TOKEN',
  FINALIZE_AGENT_MESSAGE: 'FINALIZE_AGENT_MESSAGE',
  SET_STREAMING: 'SET_STREAMING',
  ADD_TOAST: 'ADD_TOAST',
  REMOVE_TOAST: 'REMOVE_TOAST',
  SET_VIEW: 'SET_VIEW',
};

// ─── Reducer ─────────────────────────────────────────────────────────────────
function appReducer(state, action) {
  switch (action.type) {
    case ACTIONS.SET_VIEW:
      return { ...state, currentView: action.payload };
    case ACTIONS.SET_THREADS:
      return { ...state, threads: action.payload };

    case ACTIONS.ADD_THREAD:
      // Prepend new thread to list, avoid duplicates
      return {
        ...state,
        threads: [action.payload, ...state.threads.filter(
          (t) => t.thread_id !== action.payload.thread_id
        )],
      };

    case ACTIONS.REMOVE_THREAD:
      return {
        ...state,
        threads: state.threads.filter((t) => t.thread_id !== action.payload),
        // If deleted thread was active, clear messages too
        messages: state.activeThreadId === action.payload ? [] : state.messages,
        activeThreadId: state.activeThreadId === action.payload ? null : state.activeThreadId,
      };

    case ACTIONS.SELECT_THREAD:
      return { ...state, activeThreadId: action.payload, messages: [] };

    case ACTIONS.SET_MESSAGES:
      return { ...state, messages: action.payload };

    case ACTIONS.ADD_USER_MESSAGE:
      return {
        ...state,
        messages: [...state.messages, {
          id: action.payload.id,
          role: 'user',
          content: action.payload.content,
          timestamp: new Date().toISOString(),
        }],
      };

    case ACTIONS.ADD_AGENT_PLACEHOLDER:
      // Placeholder with empty content — will be filled by streaming tokens
      return {
        ...state,
        messages: [...state.messages, {
          id: action.payload.id,
          role: 'agent',
          content: '',
          isStreaming: true,
          timestamp: new Date().toISOString(),
        }],
      };

    case ACTIONS.APPEND_TOKEN: {
      const msgs = [...state.messages];
      const lastIdx = msgs.length - 1;
      if (lastIdx >= 0 && msgs[lastIdx].role === 'agent') {
        msgs[lastIdx] = {
          ...msgs[lastIdx],
          content: msgs[lastIdx].content + action.payload,
        };
      }
      return { ...state, messages: msgs };
    }

    case ACTIONS.FINALIZE_AGENT_MESSAGE: {
      const msgs = [...state.messages];
      const lastIdx = msgs.length - 1;
      if (lastIdx >= 0 && msgs[lastIdx].role === 'agent') {
        msgs[lastIdx] = { ...msgs[lastIdx], isStreaming: false };
      }
      return { ...state, messages: msgs };
    }

    case ACTIONS.SET_STREAMING:
      return { ...state, isStreaming: action.payload };

    case ACTIONS.ADD_TOAST:
      return { ...state, toasts: [...state.toasts, action.payload] };

    case ACTIONS.REMOVE_TOAST:
      return { ...state, toasts: state.toasts.filter((t) => t.id !== action.payload) };

    default:
      return state;
  }
}

// ─── Context & Provider ───────────────────────────────────────────────────────
const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [state, dispatch] = useReducer(appReducer, initialState);

  /** Helper: show a toast notification */
  const showToast = useCallback((message, type = 'error') => {
    const id = crypto.randomUUID();
    dispatch({ type: ACTIONS.ADD_TOAST, payload: { id, type, message } });
    setTimeout(() => dispatch({ type: ACTIONS.REMOVE_TOAST, payload: id }), 5000);
  }, []);

  return (
    <AppContext.Provider value={{ state, dispatch, showToast }}>
      {children}
    </AppContext.Provider>
  );
}

// ─── Hook ─────────────────────────────────────────────────────────────────────
export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside <AppProvider>');
  return ctx;
}
