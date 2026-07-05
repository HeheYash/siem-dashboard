import React from 'react';

const ORDER = ['critical', 'high', 'medium', 'low', 'informational'];
const COLOR = {
  critical: 'var(--sev-critical)',
  high: 'var(--sev-high)',
  medium: 'var(--sev-medium)',
  low: 'var(--sev-low)',
  informational: 'var(--sev-info)',
};
const LABEL = {
  critical: 'Critical',
  high: 'High',
  medium: 'Medium',
  low: 'Low',
  informational: 'Informational',
};

export default function SeverityChart({ bySeverity }) {
  const counts = bySeverity || {};
  const total = Object.values(counts).reduce((a, b) => a + b, 0) || 1;

  return (
    <div style={styles.panel}>
      <div style={styles.title}>Events by severity</div>
      <div style={styles.rows}>
        {ORDER.map((key) => {
          const count = counts[key] || 0;
          const pct = Math.round((count / total) * 100);
          return (
            <div key={key} style={styles.row}>
              <span style={styles.rowLabel}>{LABEL[key]}</span>
              <div style={styles.barTrack}>
                <div
                  style={{
                    ...styles.barFill,
                    width: `${pct}%`,
                    background: COLOR[key],
                  }}
                />
              </div>
              <span style={styles.rowCount}>{count}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

const styles = {
  panel: {
    background: 'var(--bg-1)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius)',
    padding: '14px 16px',
  },
  title: { fontSize: 12.5, fontWeight: 600, color: 'var(--text-hi)', marginBottom: 12 },
  rows: { display: 'flex', flexDirection: 'column', gap: 9 },
  row: { display: 'grid', gridTemplateColumns: '84px 1fr 34px', alignItems: 'center', gap: 10 },
  rowLabel: { fontSize: 11.5, color: 'var(--text-mid)' },
  barTrack: {
    height: 6,
    borderRadius: 3,
    background: 'var(--bg-2)',
    overflow: 'hidden',
  },
  barFill: { height: '100%', borderRadius: 3 },
  rowCount: {
    fontFamily: 'var(--font-display)',
    fontSize: 11.5,
    color: 'var(--text-hi)',
    textAlign: 'right',
  },
};
