import React from 'react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';

export default function TimelineChart({ data }) {
  const formatted = (data || []).map((d) => ({
    ...d,
    label: new Date(d.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  }));

  return (
    <div style={styles.panel}>
      <div style={styles.header}>
        <span style={styles.title}>Event volume</span>
        <span style={styles.subtitle}>last 48h, bucketed hourly</span>
      </div>
      <ResponsiveContainer width="100%" height={180}>
        <AreaChart data={formatted} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
          <defs>
            <linearGradient id="volumeFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--signal)" stopOpacity={0.35} />
              <stop offset="100%" stopColor="var(--signal)" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--border-soft)" vertical={false} />
          <XAxis
            dataKey="label"
            stroke="var(--text-low)"
            tick={{ fontSize: 10.5, fontFamily: 'var(--font-display)' }}
            tickLine={false}
            axisLine={{ stroke: 'var(--border)' }}
            minTickGap={40}
          />
          <YAxis
            stroke="var(--text-low)"
            tick={{ fontSize: 10.5, fontFamily: 'var(--font-display)' }}
            tickLine={false}
            axisLine={false}
            width={30}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--bg-2)',
              border: '1px solid var(--border)',
              borderRadius: 6,
              fontSize: 12,
            }}
            labelStyle={{ color: 'var(--text-mid)' }}
          />
          <Area
            type="monotone"
            dataKey="count"
            stroke="var(--signal)"
            strokeWidth={1.75}
            fill="url(#volumeFill)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

const styles = {
  panel: {
    background: 'var(--bg-1)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius)',
    padding: '14px 16px 6px',
  },
  header: { display: 'flex', alignItems: 'baseline', gap: 8, marginBottom: 4 },
  title: { fontSize: 12.5, fontWeight: 600, color: 'var(--text-hi)' },
  subtitle: { fontSize: 11, color: 'var(--text-low)' },
};
