import React, { useState } from 'react';
import { Check, ChevronRight } from 'lucide-react';
import { acknowledgeAlert } from '../api.js';

const SEV_COLOR = {
  critical: 'var(--sev-critical)',
  high: 'var(--sev-high)',
  medium: 'var(--sev-medium)',
  low: 'var(--sev-low)',
  informational: 'var(--sev-info)',
};

function relativeTime(iso) {
  const diffMs = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

export default function AlertFeed({ alerts, onAcknowledged, compact = false }) {
  const [busyId, setBusyId] = useState(null);

  async function handleAck(id) {
    setBusyId(id);
    try {
      await acknowledgeAlert(id);
      onAcknowledged?.(id);
    } finally {
      setBusyId(null);
    }
  }

  const list = compact ? alerts.slice(0, 5) : alerts;

  if (list.length === 0) {
    return (
      <div style={styles.panel}>
        <div style={styles.title}>Alerts</div>
        <div style={styles.empty}>No alerts. The correlation engine hasn't matched a pattern yet.</div>
      </div>
    );
  }

  return (
    <div style={styles.panel}>
      <div style={styles.title}>{compact ? 'Recent alerts' : 'All alerts'}</div>
      <div style={styles.list}>
        {list.map((alert) => (
          <div key={alert.id} style={{ ...styles.card, opacity: alert.acknowledged ? 0.5 : 1 }}>
            <div style={{ ...styles.rail, background: SEV_COLOR[alert.severity] }} />
            <div style={styles.body}>
              <div style={styles.rowTop}>
                <span style={{ ...styles.sevTag, color: SEV_COLOR[alert.severity] }}>
                  {alert.severity.toUpperCase()}
                </span>
                <span style={styles.time}>{relativeTime(alert.created_at)}</span>
              </div>
              <div style={styles.name}>{alert.title}</div>
              <div style={styles.desc}>{alert.description}</div>
              <div style={styles.meta}>
                {alert.source_ip && <span style={styles.metaItem}>src {alert.source_ip}</span>}
                {alert.user && <span style={styles.metaItem}>user {alert.user}</span>}
                <span style={styles.metaItem}>risk {Math.round(alert.risk_score)}</span>
                <span style={styles.metaItem}>{alert.matched_event_ids.length} events</span>
              </div>
            </div>
            {!alert.acknowledged && (
              <button
                style={styles.ackBtn}
                onClick={() => handleAck(alert.id)}
                disabled={busyId === alert.id}
                title="Acknowledge"
              >
                <Check size={14} strokeWidth={2} />
              </button>
            )}
          </div>
        ))}
      </div>
      {compact && alerts.length > 5 && (
        <div style={styles.more}>
          {alerts.length - 5} more <ChevronRight size={12} />
        </div>
      )}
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
  title: { fontSize: 12.5, fontWeight: 600, color: 'var(--text-hi)', marginBottom: 10 },
  empty: { fontSize: 12.5, color: 'var(--text-low)', padding: '10px 0' },
  list: { display: 'flex', flexDirection: 'column', gap: 8 },
  card: {
    display: 'flex',
    background: 'var(--bg-2)',
    border: '1px solid var(--border-soft)',
    borderRadius: 5,
    overflow: 'hidden',
  },
  rail: { width: 4, flexShrink: 0 },
  body: { flex: 1, padding: '10px 12px' },
  rowTop: { display: 'flex', justifyContent: 'space-between', marginBottom: 4 },
  sevTag: {
    fontFamily: 'var(--font-display)',
    fontSize: 10,
    fontWeight: 600,
    letterSpacing: '0.06em',
  },
  time: { fontFamily: 'var(--font-display)', fontSize: 10.5, color: 'var(--text-low)' },
  name: { fontSize: 13, fontWeight: 600, color: 'var(--text-hi)', marginBottom: 2 },
  desc: { fontSize: 12, color: 'var(--text-mid)', lineHeight: 1.4, marginBottom: 6 },
  meta: { display: 'flex', gap: 12, flexWrap: 'wrap' },
  metaItem: {
    fontFamily: 'var(--font-display)',
    fontSize: 10.5,
    color: 'var(--text-low)',
  },
  ackBtn: {
    background: 'transparent',
    border: 'none',
    borderLeft: '1px solid var(--border-soft)',
    color: 'var(--text-mid)',
    padding: '0 14px',
    cursor: 'pointer',
  },
  more: {
    marginTop: 10,
    fontSize: 11.5,
    color: 'var(--text-low)',
    display: 'flex',
    alignItems: 'center',
    gap: 2,
  },
};
