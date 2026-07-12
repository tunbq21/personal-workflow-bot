import React, { useState, useCallback } from 'react';
import { Plus, MessageSquare, Trash2, Settings, Bot, ChevronRight, Wrench, Network } from 'lucide-react';
import { v4 as uuidv4 } from 'uuid';
import { useApp, ACTIONS } from '../context/AppContext';
import { deleteThread, fetchHistory } from '../api/chatApi';
import './Sidebar.css';

function ThreadItem({ thread, isActive, onSelect, onDelete }) {
  const [hovering, setHovering] = useState(false);

  const handleDelete = async (e) => {
    e.stopPropagation();
    await onDelete(thread.thread_id);
  };

  return (
    <div
      className={`thread-item ${isActive ? 'thread-item--active' : ''}`}
      onClick={() => onSelect(thread.thread_id)}
      onMouseEnter={() => setHovering(true)}
      onMouseLeave={() => setHovering(false)}
      title={thread.preview}
    >
      <MessageSquare size={14} className="thread-icon" />
      <span className="thread-preview">{thread.preview || 'New conversation'}</span>
      {(hovering || isActive) && (
        <button className="thread-delete-btn" onClick={handleDelete} title="Delete thread">
          <Trash2 size={12} />
        </button>
      )}
    </div>
  );
}

export default function Sidebar({ onThreadsReload }) {
  const { state, dispatch, showToast } = useApp();
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const handleNewChat = () => {
    const newThreadId = uuidv4();
    const newThread = {
      thread_id: newThreadId,
      preview: 'New conversation',
      last_updated: new Date().toISOString(),
    };
    dispatch({ type: ACTIONS.ADD_THREAD, payload: newThread });
    dispatch({ type: ACTIONS.SELECT_THREAD, payload: newThreadId });
    dispatch({ type: ACTIONS.SET_MESSAGES, payload: [] });
  };

  const handleSelectThread = useCallback(async (threadId) => {
    if (threadId === state.activeThreadId) return;
    dispatch({ type: ACTIONS.SELECT_THREAD, payload: threadId });
    setLoadingHistory(true);
    try {
      const history = await fetchHistory(threadId);
      dispatch({
        type: ACTIONS.SET_MESSAGES,
        payload: history.map((m) => ({
          id: m.id || crypto.randomUUID(),
          role: m.role,
          content: m.content,
          timestamp: m.timestamp,
        })),
      });
    } catch (err) {
      showToast(`Failed to load chat history: ${err.message}`);
    } finally {
      setLoadingHistory(false);
    }
  }, [state.activeThreadId, dispatch, showToast]);

  const handleDeleteThread = useCallback(async (threadId) => {
    try {
      await deleteThread(threadId);
      dispatch({ type: ACTIONS.REMOVE_THREAD, payload: threadId });
    } catch (err) {
      showToast(`Failed to delete thread: ${err.message}`);
    }
  }, [dispatch, showToast]);

  return (
    <aside className="sidebar">
      {/* Header */}
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon">
            <Bot size={18} />
          </div>
          <div className="sidebar-logo-text">
            <span className="sidebar-logo-name">Aetherius</span>
            <span className="sidebar-logo-badge">AGENT</span>
          </div>
        </div>

        <button className="new-chat-btn" onClick={handleNewChat} id="new-chat-button">
          <Plus size={16} />
          <span>New Chat</span>
        </button>
      </div>

      {/* Main Navigation */}
      <nav className="sidebar-main-nav">
        <button 
          className={`sidebar-nav-item ${state.currentView === 'chat' ? 'active' : ''}`}
          onClick={() => dispatch({ type: ACTIONS.SET_VIEW, payload: 'chat' })}
        >
          <MessageSquare size={16} />
          <span>Chat</span>
        </button>
        <button 
          className={`sidebar-nav-item ${state.currentView === 'tools' ? 'active' : ''}`}
          onClick={() => dispatch({ type: ACTIONS.SET_VIEW, payload: 'settings' })}
        >
          <Wrench size={16} />
          <span>Tools</span>
        </button>
        <button 
          className={`sidebar-nav-item ${state.currentView === 'integrations' ? 'active' : ''}`}
          onClick={() => dispatch({ type: ACTIONS.SET_VIEW, payload: 'settings' })}
        >
          <Network size={16} />
          <span>Integrations</span>
        </button>
        <button 
          className={`sidebar-nav-item ${state.currentView === 'settings' ? 'active' : ''}`}
          onClick={() => dispatch({ type: ACTIONS.SET_VIEW, payload: 'settings' })}
        >
          <Settings size={16} />
          <span>Settings</span>
        </button>
      </nav>

      {/* Threads */}
      <div className="sidebar-threads-section">
        <div className="sidebar-section-label">Recent Conversations</div>
        <div className="sidebar-threads-list">
          {loadingHistory && (
            <div className="threads-loading">
              <div className="skeleton" style={{ height: 32, marginBottom: 6 }} />
              <div className="skeleton" style={{ height: 32, marginBottom: 6 }} />
              <div className="skeleton" style={{ height: 32 }} />
            </div>
          )}
          {!loadingHistory && state.threads.length === 0 && (
            <div className="threads-empty">
              <span>No conversations yet</span>
              <span>Start chatting above ↑</span>
            </div>
          )}
          {!loadingHistory && state.threads.map((thread) => (
            <ThreadItem
              key={thread.thread_id}
              thread={thread}
              isActive={thread.thread_id === state.activeThreadId && state.currentView === 'chat'}
              onSelect={(id) => {
                dispatch({ type: ACTIONS.SET_VIEW, payload: 'chat' });
                handleSelectThread(id);
              }}
              onDelete={handleDeleteThread}
            />
          ))}
        </div>
      </div>
    </aside>
  );
}
