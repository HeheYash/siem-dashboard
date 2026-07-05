import React from 'react';
import { ShieldHalf, LayoutGrid, ListTree, Siren, LogOut } from 'lucide-react';

const NAV = [
  { key: 'overview', label: 'Overview', icon: LayoutGrid },
  { key: 'events', label: 'Event log', icon: ListTree },
  { key: 'alerts', label: 'Alerts', icon: Siren },
];

export default function Sidebar({ view, setView, onLogout }) {
  return (
    <aside style={styles.wrap}>
      <div style={styles.brandRow}>
        <ShieldHalf size={20} color="var(--signal)" strokeWidth={1.75} />
        <span style={styles.brand}>SENTRYLINE</span>
      </div>

      <div style={styles.watchRow}>
        <span style={styles.pulseDot} />
        <span style={styles.watchText}>watching</span>
      </div>

      <nav style={styles.nav}>
        {NAV.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setView(key)}
            style={{
              ...styles.navItem,
              ...(view === key ? styles.navItemActive : {}),
            }}
          >
            <Icon size={16} strokeWidth={1.75} />
            {label}
          </button>
        ))}
      </nav>

      <button style={styles.logout} onClick={onLogout}>
        <LogOut size={15} strokeWidth={1.75} />
        Sign out
      </button>

      <style>{`
        @keyframes sentryline-pulse {
          0%   { box-shadow: 0 0 0 0 rgba(73,211,200,0.55); }
          70%  { box-shadow: 0 0 0 6px rgba(73,211,200,0); }
          100% { box-shadow: 0 0 0 0 rgba(73,211,200,0); }
        }
      `}</style>
    </aside>
  );
}

const styles = {
  wrap: {
    width: 208,
    flexShrink: 0,
    borderRight: '1px solid var(--border-soft)',
    background: 'var(--bg-1)',
    display: 'flex',
    flexDirection: 'column',
    padding: '20px 14px',
  },
  brandRow: { display: 'flex', alignItems: 'center', gap: 9, padding: '0 6px' },
  brand: {
    fontFamily: 'var(--font-display)',
    fontSize: 13.5,
    letterSpacing: '0.13em',
    fontWeight: 600,
  },
  watchRow: {
    display: 'flex',
    alignItems: 'center',
    gap: 8,
    padding: '10px 6px 22px',
    marginTop: 2,
  },
  pulseDot: {
    width: 7,
    height: 7,
    borderRadius: '50%',
    background: 'var(--signal)',
    animation: 'sentryline-pulse 2.2s infinite',
  },
  watchText: {
    fontFamily: 'var(--font-display)',
    fontSize: 10.5,
    color: 'var(--text-low)',
    letterSpacing: '0.08em',
    textTransform: 'uppercase',
  },
  nav: { display: 'flex', flexDirection: 'column', gap: 2, flex: 1 },
  navItem: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '9px 10px',
    borderRadius: 5,
    background: 'transparent',
    border: 'none',
    color: 'var(--text-mid)',
    fontSize: 13,
    textAlign: 'left',
    cursor: 'pointer',
  },
  navItemActive: {
    background: 'var(--bg-2)',
    color: 'var(--text-hi)',
  },
  logout: {
    display: 'flex',
    alignItems: 'center',
    gap: 9,
    padding: '9px 10px',
    borderRadius: 5,
    background: 'transparent',
    border: '1px solid var(--border)',
    color: 'var(--text-low)',
    fontSize: 12.5,
    cursor: 'pointer',
  },
};
