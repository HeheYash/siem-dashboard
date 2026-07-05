import React, { useCallback, useEffect, useState } from 'react';
import LoginScreen from './components/LoginScreen.jsx';
import Sidebar from './components/Sidebar.jsx';
import TopBar from './components/TopBar.jsx';
import StatCards from './components/StatCards.jsx';
import TimelineChart from './components/TimelineChart.jsx';
import SeverityChart from './components/SeverityChart.jsx';
import AlertFeed from './components/AlertFeed.jsx';
import EventsTable from './components/EventsTable.jsx';
import { isAuthenticated, logout, getStats, getTimeline, getAlerts } from './api.js';

const POLL_MS = 15000;

export default function App() {
  const [authed, setAuthed] = useState(isAuthenticated());
  const [view, setView] = useState('overview');
  const [stats, setStats] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [alerts, setAlerts] = useState([]);

  const refresh = useCallback(() => {
    if (!isAuthenticated()) return;
    getStats().then(setStats).catch(() => {});
    getTimeline(48, 60).then(setTimeline).catch(() => {});
    getAlerts({ limit: '100' }).then(setAlerts).catch(() => {});
  }, []);

  useEffect(() => {
    if (!authed) return;
    refresh();
    const id = setInterval(refresh, POLL_MS);
    return () => clearInterval(id);
  }, [authed, refresh]);

  function handleAcknowledged(id) {
    setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, acknowledged: true } : a)));
  }

  function handleLogout() {
    logout();
    setAuthed(false);
  }

  if (!authed) {
    return <LoginScreen onLoggedIn={() => setAuthed(true)} />;
  }

  return (
    <div style={styles.app}>
      <div className="scanlines" />
      <Sidebar view={view} setView={setView} onLogout={handleLogout} />
      <main style={styles.main}>
        <TopBar view={view} onDataChanged={refresh} />

        {view === 'overview' && (
          <div style={styles.overviewGrid}>
            <StatCards stats={stats} />
            <div style={styles.row}>
              <div style={{ flex: 2 }}>
                <TimelineChart data={timeline} />
              </div>
              <div style={{ flex: 1 }}>
                <SeverityChart bySeverity={stats?.events_by_severity} />
              </div>
            </div>
            <AlertFeed alerts={alerts} onAcknowledged={handleAcknowledged} compact />
          </div>
        )}

        {view === 'events' && <EventsTable />}

        {view === 'alerts' && (
          <AlertFeed alerts={alerts} onAcknowledged={handleAcknowledged} />
        )}
      </main>
    </div>
  );
}

const styles = {
  app: { display: 'flex', height: '100vh' },
  main: { flex: 1, overflowY: 'auto', padding: '22px 26px' },
  overviewGrid: { display: 'flex', flexDirection: 'column', gap: 14 },
  row: { display: 'flex', gap: 14 },
};
