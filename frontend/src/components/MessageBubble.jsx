import React, { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, CheckCircle2, Workflow, Database } from 'lucide-react';
import './MessageBubble.css';

// ─── Typing Indicator ──────────────────────────────────────────────────────────
function TypingIndicator() {
  return (
    <div className="typing-indicator" aria-label="Agent is typing">
      <span /><span /><span />
    </div>
  );
}

// ─── Action Card — shown when agent confirms a saved task ──────────────────────
function ActionCard({ content }) {
  // Extract task details from the confirmed message
  const taskNameMatch = content.match(/\*\*Tên việc:\*\* (.+)/);
  const deadlineMatch = content.match(/\*\*Deadline:\*\* (.+)/);
  const channelMatch = content.match(/\*\*Kênh nhận thông báo:\*\* (.+)/);

  const taskName = taskNameMatch?.[1] || 'Task saved';
  const deadline = deadlineMatch?.[1] || '—';
  const channel = channelMatch?.[1] || 'Notification channel';

  return (
    <div className="action-card">
      <div className="action-card-header">
        <div className="action-card-icon">
          <Workflow size={14} />
        </div>
        <span className="action-card-title">n8n Workflow Triggered</span>
        <span className="action-card-status">
          <CheckCircle2 size={12} />
          Success
        </span>
      </div>
      <div className="action-card-body">
        <div className="action-card-row">
          <span className="action-card-label">Task</span>
          <span className="action-card-value">{taskName}</span>
        </div>
        <div className="action-card-row">
          <span className="action-card-label">Deadline</span>
          <span className="action-card-value">{deadline}</span>
        </div>
        <div className="action-card-row">
          <span className="action-card-label">Notify via</span>
          <span className="action-card-value">{channel}</span>
        </div>
      </div>
      <div className="action-card-footer">
        <Database size={11} />
        <span>Saved to Google Sheets · MongoDB</span>
      </div>
    </div>
  );
}

// ─── MessageBubble ─────────────────────────────────────────────────────────────
export default function MessageBubble({ message }) {
  const { role, content, isStreaming } = message;
  const isAgent = role === 'agent';

  // Detect if this is a task-saved confirmation to show ActionCard
  const isTaskSaved = useMemo(
    () => isAgent && content.includes('✅ Đã ghi nhận công việc thành công'),
    [isAgent, content]
  );

  const formattedTime = useMemo(() => {
    try {
      return new Date(message.timestamp).toLocaleTimeString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return '';
    }
  }, [message.timestamp]);

  return (
    <div className={`message-row ${isAgent ? 'message-row--agent' : 'message-row--user'}`}>
      {isAgent && (
        <div className="agent-avatar" aria-hidden="true">
          <Bot size={15} />
        </div>
      )}

      <div className="message-body">
        {isAgent && (
          <div className="message-meta">
            <span className="message-sender">Aetherius</span>
            {formattedTime && <span className="message-time">{formattedTime}</span>}
          </div>
        )}

        <div className={`message-bubble ${isAgent ? 'message-bubble--agent' : 'message-bubble--user'}`}>
          {isAgent ? (
            <>
              {isStreaming && content === '' ? (
                <TypingIndicator />
              ) : (
                <div className="msg-markdown">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {content}
                  </ReactMarkdown>
                  {isStreaming && <span className="stream-cursor" aria-hidden="true" />}
                </div>
              )}
            </>
          ) : (
            <p className="message-text-user">{content}</p>
          )}
        </div>

        {isTaskSaved && !isStreaming && <ActionCard content={content} />}

        {!isAgent && formattedTime && (
          <div className="message-meta message-meta--user">
            <span className="message-time">{formattedTime}</span>
          </div>
        )}
      </div>
    </div>
  );
}
