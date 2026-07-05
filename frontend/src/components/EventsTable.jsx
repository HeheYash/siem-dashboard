import React, { useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import { getEvents } from '../api.js';

const SEV_COLOR = {
  critical: 'var(--sev-critical)',
  high: 'var(--sev-high)',
  medium: 'var(--sev-medium)',
  low: 'var(--sev-low)',
  informational: 'var(--sev-info)',
};

export default function EventsTable() {
  const [events, setEvents] = useState([]);
  const [query, setQuery] = useState('');
  const [severity, setSeverity] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = { limit: '150' };
    if (query) params.q = query;
    if (severity) params.severity = severity;

    const handle = setTimeout(() => {
      setLoading(true);
      getEvents(params)
        .then(setEvents)
        .finally(() => setLoading(false));
    }, 250);

    return () => clearTimeout(handle);
  }, [query, severity]);

  return (
    <div style={styles.panel}>
      <div style={styles.controls}>
        <div style={styles.searchBox}>
          <Search size={13} color="var(--text-low)" />
          <input
            style={styles.searchInput}
            placeholder="Search event messages…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <select
          style={styles.select}
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
        >
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
          <option value="informational">Informational</option>
        </select>
      </div>

      <div style={styles.tableWrap}>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Time</th>
              <th style={styles.th}>Severity</th>
              <th style={styles.th}>Source</th>
              <th style={styles.th}>Type</th>
              <th style={styles.th}>Source IP</th>
              <th style={{ ...styles.th, width: '40%' }}>Message</th>
            </tr>
          </thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id} style={styles.tr}>
                <td style={styles.tdMono}>
                  {new Date(e.timestamp).toLocaleString([], {
                    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
                  })}
                </td>
                <td style={styles.td}>
                  <span style={{ color: SEV_COLOR[e.severity], fontSize: 11, fontWeight: 600 }}>
                    {e.severity}
                  </span>
                </td>
                <td style={styles.td}>{e.source}</td>
                <td style={styles.tdMono}>{e.event_type}</td>
                <td style={styles.tdMono}>{e.source_ip || '—'}</td>
                <td style={styles.tdMessage}>{e.message}</td>
              </tr>
            ))}
            {!loading && events.length === 0 && (
              <tr>
                <td colSpan={6} style={styles.emptyCell}>
                  No events match this filter.
                </td>
              </tr>
            )}
          </tbody>
        </table>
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
  controls: { display: 'flex', gap: 10, marginBottom: 12 },
  searchBox: {
    display: 'flex',
    alignItems: 'center',
    gap: 8,
    background: 'var(--bg-2)',
    border: '1px solid var(--border)',
    borderRadius: 5,
    padding: '7px 10px',
    flex: 1,
  },
  searchInput: {
    background: 'transparent',
    border: 'none',
    outline: 'none',
    color: 'var(--text-hi)',
    fontSize: 12.5,
    width: '100%',
  },
  select: {
    background: 'var(--bg-2)',
    border: '1px solid var(--border)',
    borderRadius: 5,
    padding: '7px 10px',
    color: 'var(--text-mid)',
    fontSize: 12.5,
  },
  tableWrap: { maxHeight: 520, overflowY: 'auto' },
  table: { width: '100%', borderCollapse: 'collapse' },
  th: {
    textAlign: 'left',
    fontSize: 10.5,
    color: 'var(--text-low)',
    letterSpacing: '0.05em',
    textTransform: 'uppercase',
    padding: '6px 10px',
    borderBottom: '1px solid var(--border-soft)',
    position: 'sticky',
    top: 0,
    background: 'var(--bg-1)',
  },
  tr: { borderBottom: '1px solid var(--border-soft)' },
  td: { padding: '8px 10px', fontSize: 12.5, color: 'var(--text-mid)' },
  tdMono: {
    padding: '8px 10px',
    fontSize: 11.5,
    color: 'var(--text-mid)',
    fontFamily: 'var(--font-display)',
    whiteSpace: 'nowrap',
  },
  tdMessage: {
    padding: '8px 10px',
    fontSize: 12.5,
    color: 'var(--text-hi)',
    maxWidth: 420,
    overflow: 'hidden',
    textOverflow: 'ellipsis',
    whiteSpace: 'nowrap',
  },
  emptyCell: {
    padding: '24px 10px',
    textAlign: 'center',
    color: 'var(--text-low)',
    fontSize: 12.5,
  },
};
