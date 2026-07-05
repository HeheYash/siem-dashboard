import React, { useRef, useState } from 'react';
import { UploadCloud, RefreshCw } from 'lucide-react';
import { ingestLogFile, runCorrelationNow } from '../api.js';

const TITLES = {
  overview: 'Overview',
  events: 'Event log',
  alerts: 'Alerts',
};

export default function TopBar({ view, onDataChanged }) {
  const fileRef = useRef(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState(null);

  async function handleFile(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setNote(null);
    try {
      const res = await ingestLogFile(file, file.name);
      setNote(`Ingested ${res.ingested_events} events from ${file.name}`);
      onDataChanged?.();
    } catch (err) {
      setNote(err.message);
    } finally {
      setBusy(false);
      e.target.value = '';
    }
  }

  async function handleCorrelate() {
    setBusy(true);
    setNote(null);
    try {
      const res = await runCorrelationNow();
      setNote(`Correlation pass complete — ${res.new_alerts} new alert(s)`);
      onDataChanged?.();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={styles.wrap}>
      <div>
        <div style={styles.title}>{TITLES[view]}</div>
        {note && <div style={styles.note}>{note}</div>}
      </div>
      <div style={styles.actions}>
        <button style={styles.btn} onClick={handleCorrelate} disabled={busy}>
          <RefreshCw size={13} strokeWidth={2} />
          Run correlation
        </button>
        <button style={styles.btnPrimary} onClick={() => fileRef.current?.click()} disabled={busy}>
          <UploadCloud size={13} strokeWidth={2} />
          Ingest log file
        </button>
        <input ref={fileRef} type="file" style={{ display: 'none' }} onChange={handleFile} />
      </div>
    </div>
  );
}

const styles = {
  wrap: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 18,
  },
  title: { fontSize: 18, fontWeight: 600, color: 'var(--text-hi)' },
  note: { fontSize: 11.5, color: 'var(--signal)', marginTop: 4 },
  actions: { display: 'flex', gap: 8 },
  btn: {
    display: 'flex',
    alignItems: 'center',
    gap: 7,
    background: 'var(--bg-2)',
    border: '1px solid var(--border)',
    borderRadius: 5,
    padding: '7px 12px',
    color: 'var(--text-mid)',
    fontSize: 12,
    cursor: 'pointer',
  },
  btnPrimary: {
    display: 'flex',
    alignItems: 'center',
    gap: 7,
    background: 'var(--signal)',
    border: 'none',
    borderRadius: 5,
    padding: '7px 12px',
    color: '#0B0E14',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  },
};
