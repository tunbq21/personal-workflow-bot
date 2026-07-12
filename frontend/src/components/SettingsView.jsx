import React, { useState, useEffect } from 'react';
import { Bot, Bell, User, Wrench, Settings, LayoutGrid, ToggleLeft, ToggleRight, RefreshCw, Save } from 'lucide-react';
import { fetchTools, updateTool, createTool, deleteTool } from '../api/chatApi';
import { useApp } from '../context/AppContext';
import './SettingsView.css';

export default function SettingsView() {
  const { showToast } = useApp();
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showSecret, setShowSecret] = useState(false);
  
  const [editingTool, setEditingTool] = useState(null);
  const [toolForm, setToolForm] = useState({ name: '', prompt: '', webhook_url: '', is_active: true });

  useEffect(() => {
    loadTools();
  }, []);

  const loadTools = async () => {
    setLoading(true);
    try {
      const data = await fetchTools();
      setTools(data || []);
    } catch (err) {
      console.error(err);
      showToast('Failed to load tools');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveTool = async () => {
    if (!toolForm.name || !toolForm.prompt || !toolForm.webhook_url) {
      showToast('Please fill all fields');
      return;
    }
    
    // Check duplicate name
    const isDuplicate = tools.some(t => 
      t.name.toLowerCase() === toolForm.name.toLowerCase() && 
      t.id !== editingTool?.id
    );
    
    if (isDuplicate) {
      showToast('Tên công cụ đã tồn tại! Vui lòng chọn tên khác.');
      return;
    }

    setLoading(true);
    try {
      if (editingTool?.id) {
        await updateTool(editingTool.id, toolForm);
        showToast('Tool updated', 'success');
      } else {
        await createTool(toolForm);
        showToast('Tool created', 'success');
      }
      setEditingTool(null);
      await loadTools();
    } catch (err) {
      showToast('Failed to save tool');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteTool = async (id) => {
    if (!window.confirm('Delete this tool?')) return;
    try {
      await deleteTool(id);
      showToast('Tool deleted', 'success');
      await loadTools();
    } catch (err) {
      showToast('Failed to delete tool');
    }
  };

  const handleToggleTool = async (tool) => {
    try {
      await updateTool(tool.id, { ...tool, is_active: !tool.is_active });
      await loadTools();
    } catch (err) {
      showToast('Failed to update tool');
    }
  };

  return (
    <div className="settings-view">
      <header className="settings-header">
        <h1>Management & Settings</h1>
        <div className="settings-header-actions">
          <div className="status-badge">
            <div className="status-dot"></div>
            AGENT ONLINE
          </div>
          <button className="icon-btn-header"><Bell size={18} /></button>
          <button className="icon-btn-header"><User size={18} /></button>
        </div>
      </header>

      <div className="settings-content custom-scrollbar">
        
        {/* Tool Management Section */}
        <section className="settings-section">
          <div className="section-header">
            <Wrench size={18} className="section-icon" />
            <h2>Tool Management</h2>
          </div>
          <p className="section-desc">Configure and manage active tool integrations available to the agent.</p>
          
          <div className="tools-grid">
            {editingTool ? (
              <div className="tool-form-card" style={{ gridColumn: '1 / -1', backgroundColor: '#1a1e2e', padding: '24px', borderRadius: '12px', border: '1px solid rgba(255, 255, 255, 0.05)' }}>
                <h3 style={{ marginTop: 0 }}>{editingTool.id ? 'Edit Tool' : 'Add New Tool'}</h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  <div className="form-group">
                    <label>TOOL NAME</label>
                    <input type="text" value={toolForm.name} onChange={e => setToolForm({...toolForm, name: e.target.value.replace(/ /g, '_')})} />
                  </div>
                  <div className="form-group">
                    <label>PROMPT INSTRUCTIONS</label>
                    <input type="text" value={toolForm.prompt} onChange={e => setToolForm({...toolForm, prompt: e.target.value})} />
                  </div>
                  <div className="form-group">
                    <label>WEBHOOK URL</label>
                    <input type="text" value={toolForm.webhook_url} onChange={e => setToolForm({...toolForm, webhook_url: e.target.value})} />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '8px' }}>
                    <button className="btn-cancel" onClick={() => setEditingTool(null)}>Cancel</button>
                    <button className="btn-test" onClick={handleSaveTool} disabled={loading}>{loading ? 'Saving...' : 'Save Tool'}</button>
                  </div>
                </div>
              </div>
            ) : (
              <>
                {tools.map(tool => (
                  <div className="tool-card" key={tool.id}>
                    <div className="tool-card-header">
                      <div className="tool-icon-wrapper">
                        <LayoutGrid size={18} />
                      </div>
                      <div 
                        className={`tool-toggle ${tool.is_active ? 'active' : ''}`}
                        onClick={() => handleToggleTool(tool)}
                      >
                        <div className="toggle-knob"></div>
                      </div>
                    </div>
                    <div className="tool-card-body">
                      <h3>{tool.name}</h3>
                      <p>{tool.prompt}</p>
                    </div>
                    <div className="tool-card-footer" style={{ display: 'flex', gap: '8px' }}>
                      <button className="btn-configure" onClick={() => { setEditingTool(tool); setToolForm(tool); }}>CONFIGURE</button>
                      <button className="btn-configure" style={{ flex: 0.3, background: 'rgba(239, 68, 68, 0.1)', color: '#ef4444' }} onClick={() => handleDeleteTool(tool.id)}>DEL</button>
                    </div>
                  </div>
                ))}
                
                <div className="tool-card add-new-tool" onClick={() => { setEditingTool({}); setToolForm({ name: '', prompt: '', webhook_url: '', is_active: true }); }}>
                  <div className="add-new-content">
                    <div className="plus-icon">+</div>
                    <h3>Add Integration</h3>
                  </div>
                </div>
              </>
            )}
          </div>
        </section>

        {/* n8n Workflow Hub Section */}
        <section className="settings-section">
          <div className="n8n-hub-container">
            <div className="n8n-info">
              <div className="n8n-logo">
                <Settings size={20} className="n8n-icon" />
                <h3>n8n Workflow Hub</h3>
              </div>
              <p>Connect Aetherius to your self-hosted or cloud n8n instance to trigger complex automated workflows directly from the chat interface.</p>
              <div className="connection-status connected">
                <span className="status-icon">✓</span> Status: Connected
              </div>
            </div>
            <div className="n8n-form">
              <div className="form-group">
                <label>WEBHOOK BASE URL</label>
                <div className="input-with-icon">
                  <LinkIcon className="input-icon" />
                  <input type="text" defaultValue="https://n8n.yourdomain.com/webhook/" />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>API HEADER KEY</label>
                  <input type="text" defaultValue="X-Aetherius-Auth" />
                </div>
                <div className="form-group">
                  <label>API SECRET</label>
                  <div className="input-with-action">
                    <input type={showSecret ? "text" : "password"} defaultValue="super-secret-token-123" />
                    <button className="input-action-btn" onClick={() => setShowSecret(!showSecret)}>
                      {showSecret ? 'Hide' : 'Show'}
                    </button>
                  </div>
                </div>
              </div>
              <div className="n8n-actions">
                <button className="btn-cancel">Cancel</button>
                <button className="btn-test">
                  <RefreshCw size={14} /> Test Connection
                </button>
              </div>
            </div>
          </div>
        </section>

        {/* System Prompt Customization */}
        <section className="settings-section">
          <div className="section-header">
            <Bot size={18} className="section-icon" />
            <h2>System Prompt Customization</h2>
          </div>
          
          <div className="prompt-editor-container">
            <div className="editor-header">
              <span className="file-path">/config/agent_identity.md</span>
              <button className="history-btn"><RefreshCw size={14} /></button>
            </div>
            <textarea 
              className="prompt-textarea custom-scrollbar" 
              defaultValue={`You are Aetherius, a highly capable workflow automation agent.
Your primary role is to assist the user in managing tasks, triggering n8n workflows, and orchestrating connected tools.

Rules:
1. Be concise and technical in your responses.
2. Always ask for confirmation before executing a destructive action.
3. When returning structured data, default to markdown tables.
4. If a tool fails, provide the raw error message to the user for debugging.

Personality: Professional, calm, and hyper-efficient.
Current Date/Time Context: {{CURRENT_TIMESTAMP}}`}
            />
          </div>
        </section>

      </div>
    </div>
  );
}

function LinkIcon(props) {
  return (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path>
      <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>
    </svg>
  );
}
