import React, { useState, useRef, useCallback } from 'react';
import { Send, StopCircle } from 'lucide-react';
import './ChatInput.css';

/**
 * ChatInput component — handles user text input with streaming state awareness.
 * @param {{ onSend: (text: string) => void, isStreaming: boolean }} props
 */
export default function ChatInput({ onSend, isStreaming }) {
  const [value, setValue] = useState('');
  const textareaRef = useRef(null);

  const handleSubmit = useCallback(() => {
    const text = value.trim();
    if (!text || isStreaming) return;
    onSend(text);
    setValue('');
    // Reset textarea height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  }, [value, isStreaming, onSend]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  // Auto-grow textarea
  const handleInput = (e) => {
    setValue(e.target.value);
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
    }
  };

  const canSend = value.trim().length > 0 && !isStreaming;

  return (
    <div className="chat-input-container">
      <div className="chat-input-wrapper">
        <textarea
          ref={textareaRef}
          id="chat-input-field"
          className="chat-input-field"
          placeholder="Message Aetherius… (Shift+Enter for new line)"
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          rows={1}
          disabled={false}
        />

        <div className="chat-input-actions">
          <button
            id="chat-send-button"
            className={`send-btn ${canSend ? 'send-btn--active' : ''} ${isStreaming ? 'send-btn--streaming' : ''}`}
            onClick={handleSubmit}
            disabled={!canSend}
            title={isStreaming ? 'Streaming…' : 'Send message'}
          >
            {isStreaming ? <StopCircle size={18} /> : <Send size={18} />}
          </button>
        </div>
      </div>

      <p className="chat-input-hint">
        Aetherius can save tasks, set reminders and trigger n8n workflows.
      </p>
    </div>
  );
}
