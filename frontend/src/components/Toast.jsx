import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';
import { useApp, ACTIONS } from '../context/AppContext';
import './Toast.css';

const ICONS = {
  error: AlertCircle,
  success: CheckCircle2,
  info: Info,
};

function ToastItem({ toast }) {
  const { dispatch } = useApp();
  const [removing, setRemoving] = useState(false);
  const Icon = ICONS[toast.type] || AlertCircle;

  const dismiss = () => {
    setRemoving(true);
    setTimeout(() => dispatch({ type: ACTIONS.REMOVE_TOAST, payload: toast.id }), 300);
  };

  // Auto-dismiss after 4.5s (leaves 0.5s for animation)
  useEffect(() => {
    const timer = setTimeout(() => setRemoving(true), 4500);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className={`toast toast--${toast.type} ${removing ? 'toast--removing' : ''}`} role="alert">
      <Icon size={15} className="toast-icon" />
      <span className="toast-message">{toast.message}</span>
      <button className="toast-close" onClick={dismiss} aria-label="Dismiss">
        <X size={13} />
      </button>
    </div>
  );
}

export default function Toast({ toasts }) {
  if (!toasts || toasts.length === 0) return null;

  return (
    <div className="toast-container" aria-live="polite">
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} />
      ))}
    </div>
  );
}
