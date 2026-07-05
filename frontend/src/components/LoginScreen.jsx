import React, { useState } from 'react';
import { ShieldHalf } from 'lucide-react';
import { login } from '../api.js';

export default function LoginScreen({ onLoggedIn }) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(username, password);
      onLoggedIn();
    } catch (err) {
      setError(err.message || 'Login failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={styles.wrap}>
      <div style={styles.card}>
        <div style={styles.brandRow}>
          <ShieldHalf size={22} color="var(--signal)" strokeWidth={1.75} />
          <span style={styles.brand}>SENTRYLINE</span>
        </div>
        <p style={styles.tagline}>Sign in to view live event correlation.</p>

        <form onSubmit={handleSubmit} style={styles.form}>
          <label style={styles.label}>Username</label>
          <input
            style={styles.input}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoFocus
          />
          <label style={styles.label}>Password</label>
          <input
            style={styles.input}
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {error && <div style={styles.error}>{error}</div>}
          <button style={styles.button} disabled={busy}>
            {busy ? 'Signing in…' : 'Sign in'}
          </button>
        </form>

        <p style={styles.hint}>
          Default: <code style={styles.code}>admin</code> /{' '}
          <code style={styles.code}>change-me-now</code> (see backend console on first run)
        </p>
      </div>
    </div>
  );
}

const styles = {
  wrap: {
    height: '100%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    background:
      'radial-gradient(1200px 600px at 50% -10%, rgba(73,211,200,0.06), transparent), var(--bg-0)',
  },
  card: {
    width: 360,
    background: 'var(--bg-1)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius)',
    padding: '28px 28px 22px',
  },
  brandRow: { display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 },
  brand: {
    fontFamily: 'var(--font-display)',
    fontSize: 15,
    letterSpacing: '0.14em',
    fontWeight: 600,
  },
  tagline: { color: 'var(--text-mid)', fontSize: 13, margin: '0 0 20px' },
  form: { display: 'flex', flexDirection: 'column', gap: 6 },
  label: { fontSize: 11, color: 'var(--text-low)', letterSpacing: '0.06em', marginTop: 8 },
  input: {
    background: 'var(--bg-2)',
    border: '1px solid var(--border)',
    borderRadius: 4,
    padding: '9px 10px',
    color: 'var(--text-hi)',
    fontSize: 13.5,
  },
  error: { color: 'var(--sev-critical)', fontSize: 12.5, marginTop: 4 },
  button: {
    marginTop: 16,
    background: 'var(--signal)',
    color: '#0B0E14',
    border: 'none',
    borderRadius: 4,
    padding: '10px 0',
    fontWeight: 600,
    fontSize: 13.5,
    cursor: 'pointer',
  },
  hint: { color: 'var(--text-low)', fontSize: 11.5, marginTop: 18, lineHeight: 1.5 },
  code: {
    background: 'var(--bg-2)',
    padding: '1px 5px',
    borderRadius: 3,
    fontFamily: 'var(--font-display)',
  },
};
