import React, { useEffect, useRef, useCallback } from 'react';
import { useApp, ACTIONS } from '../context/AppContext';
import { sendMessage, streamTask } from '../api/chatApi';
import MessageBubble from './MessageBubble';
import ChatInput from './ChatInput';
import './ChatArea.css';
import { Bot, Sparkles } from 'lucide-react';
import { v4 as uuidv4 } from 'uuid';

function WelcomeScreen() {
  return (
    <div className="welcome-screen">
      <div className="welcome-icon">
        <Bot size={32} />
      </div>
      <h1 className="welcome-title">Aetherius Agent</h1>
      <p className="welcome-subtitle">
        Your intelligent workflow assistant. I can save tasks, set reminders,<br />
        and trigger automations — all through a simple conversation.
      </p>
      <div className="welcome-chips">
        <div className="welcome-chip">
          <Sparkles size={13} />
          Save tasks to Google Sheets
        </div>
        <div className="welcome-chip">
          <Sparkles size={13} />
          Set deadline reminders
        </div>
        <div className="welcome-chip">
          <Sparkles size={13} />
          Notify via Facebook / Instagram
        </div>
      </div>
    </div>
  );
}

export default function ChatArea() {
  const { state, dispatch, showToast } = useApp();
  const messagesEndRef = useRef(null);
  const cleanupStreamRef = useRef(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [state.messages]);

  // Cleanup stream on unmount
  useEffect(() => {
    return () => {
      if (cleanupStreamRef.current) cleanupStreamRef.current();
    };
  }, []);

  const handleSend = useCallback(async (inputText) => {
    if (!inputText.trim() || state.isStreaming) return;

    // If no active thread, create one first
    let threadId = state.activeThreadId;
    if (!threadId) {
      threadId = uuidv4();
      const newThread = {
        thread_id: threadId,
        preview: inputText.slice(0, 80),
        last_updated: new Date().toISOString(),
      };
      dispatch({ type: ACTIONS.ADD_THREAD, payload: newThread });
      dispatch({ type: ACTIONS.SELECT_THREAD, payload: threadId });
    }

    // Add user message to UI immediately
    const userMsgId = uuidv4();
    dispatch({ type: ACTIONS.ADD_USER_MESSAGE, payload: { id: userMsgId, content: inputText } });

    // Add agent placeholder
    const agentMsgId = uuidv4();
    dispatch({ type: ACTIONS.ADD_AGENT_PLACEHOLDER, payload: { id: agentMsgId } });
    dispatch({ type: ACTIONS.SET_STREAMING, payload: true });

    try {
      // 1. POST to backend → get task_id
      const { task_id } = await sendMessage(threadId, inputText);

      // 2. Open SSE stream for this task_id
      const cleanup = streamTask(
        task_id,
        // onToken
        (token) => dispatch({ type: ACTIONS.APPEND_TOKEN, payload: token }),
        // onDone
        () => {
          dispatch({ type: ACTIONS.FINALIZE_AGENT_MESSAGE });
          dispatch({ type: ACTIONS.SET_STREAMING, payload: false });
          cleanupStreamRef.current = null;
        },
        // onError
        (errMsg) => {
          dispatch({ type: ACTIONS.FINALIZE_AGENT_MESSAGE });
          dispatch({ type: ACTIONS.SET_STREAMING, payload: false });
          showToast(errMsg);
          cleanupStreamRef.current = null;
        }
      );
      cleanupStreamRef.current = cleanup;

    } catch (err) {
      dispatch({ type: ACTIONS.FINALIZE_AGENT_MESSAGE });
      dispatch({ type: ACTIONS.SET_STREAMING, payload: false });
      // Map known HTTP errors to user-friendly messages
      const msg = err.message.includes('403')
        ? 'Access denied — check your API key in settings.'
        : err.message.includes('429')
        ? 'Rate limit exceeded — please wait a moment before retrying.'
        : `Failed to send message: ${err.message}`;
      showToast(msg);
    }
  }, [state.activeThreadId, state.isStreaming, dispatch, showToast]);

  const hasMessages = state.messages.length > 0;

  return (
    <main className="chat-area">
      <div className="chat-area-header">
        <div className="chat-area-header-info">
          <span className="chat-area-title">
            {state.activeThreadId
              ? state.threads.find(t => t.thread_id === state.activeThreadId)?.preview?.slice(0, 50) || 'Conversation'
              : 'New Conversation'}
          </span>
        </div>
        <div className="agent-status">
          <span className="agent-status-dot" />
          <span>Agent Online</span>
        </div>
      </div>

      <div className="messages-container">
        {!hasMessages ? (
          <WelcomeScreen />
        ) : (
          <div className="messages-list">
            {state.messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <ChatInput onSend={handleSend} isStreaming={state.isStreaming} />
    </main>
  );
}
