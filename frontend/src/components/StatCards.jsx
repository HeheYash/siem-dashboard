import React from 'react';
import { Activity, AlertTriangle, Clock, Database } from 'lucide-react';

export default function StatCards({ stats }) {
  if (!stats) return null;

  const cards = [
    {
      label: 'Total events',
      value: stats.total_events.toLocaleString(),
      icon: Database,
      accent: 'var(--text-mid)',
    },
    {
      label: 'Last 24 hours',
      value: stats.events_last_24h.toLocaleString(),
      icon: Clock,
      accent: 'var(--signal)',
    },
    {
      label: 'Open alerts',
      value: stats.open_alerts.toLocaleString(),
      icon: AlertTriangle,
      accent: stats.open_alerts > 0 ? 'var(--sev-critical)' : 'var(--text-mid)',
    },
    {
      label: 'Critical events',
      value: (stats.events_by_severity.critical || 0).toLocaleString(),
      icon: Activity,
      accent: 'var(--sev-critical)',
    },
  ];

  return (
    <div style={styles.grid}>
      {cards.map(({ label, value, icon: Icon, accent }) => (
        <div key={label} style={styles.card}>
          <div style={styles.top}>
            <span style={styles.label}>{label}</span>
            <Icon size={14} color={accent} strokeWidth={1.75} />
          </div>
          <div style={{ ...styles.value, color: accent }}>{value}</div>
        </div>
      ))}
    </div>
  );
}

const styles = {
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(4, 1fr)',
    gap: 12,
  },
  card: {
    background: 'var(--bg-1)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius)',
    padding: '14px 16px',
  },
  top: { display: 'flex', justifyContent: 'space-between', alignItems: 'center' },
  label: { fontSize: 11.5, color: 'var(--text-low)', letterSpacing: '0.03em' },
  value: {
    fontFamily: 'var(--font-display)',
    fontSize: 26,
    fontWeight: 500,
    marginTop: 10,
  },
};
