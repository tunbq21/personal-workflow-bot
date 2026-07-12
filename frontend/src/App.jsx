import React, { useEffect, useCallback } from 'react';
import { AppProvider, useApp, ACTIONS } from './context/AppContext';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import SettingsView from './components/SettingsView';
import Toast from './components/Toast';
import { fetchThreads } from './api/chatApi';
import './index.css';

function AppShell() {
  const { state, dispatch, showToast } = useApp();

  // Load thread list on mount
  const loadThreads = useCallback(async () => {
    try {
      const threads = await fetchThreads();
      dispatch({ type: ACTIONS.SET_THREADS, payload: threads });
    } catch {
      // Silently fail on initial load — backend might not be up yet
    }
  }, [dispatch]);

  useEffect(() => {
    loadThreads();
  }, [loadThreads]);

  return (
    <div className="app-layout">
      <Sidebar onThreadsReload={loadThreads} />
      {state.currentView === 'settings' ? <SettingsView /> : <ChatArea />}
      <Toast toasts={state.toasts} />
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <AppShell />
    </AppProvider>
  );
}
