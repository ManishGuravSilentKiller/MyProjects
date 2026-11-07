import React from 'react';
import { BarChart3, Database, Upload, RefreshCw } from 'lucide-react';
import { DatasetSummary } from '../../types/dataset';

interface NavbarProps {
  datasets: DatasetSummary[];
  selectedDatasetId: string | null;
  onSelectDataset: (id: string) => void;
  onOpenUpload: () => void;
  backendHealthy: boolean;
  onRefresh: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  datasets,
  selectedDatasetId,
  onSelectDataset,
  onOpenUpload,
  backendHealthy,
  onRefresh,
}) => {
  return (
    <header className="navbar">
      <div style={{ display: 'flex', alignItems: 'center', gap: '2rem' }}>
        <a href="#" className="brand-badge">
          <div className="brand-icon">
            <BarChart3 size={22} />
          </div>
          <span>Data Insights</span>
        </a>

        {/* Dataset Selector */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Database size={16} color="var(--accent-cyan)" />
          <select
            value={selectedDatasetId || ''}
            onChange={(e) => onSelectDataset(e.target.value)}
            style={{
              background: 'var(--bg-surface)',
              color: 'var(--text-primary)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-sm)',
              padding: '0.4rem 0.8rem',
              fontSize: '0.85rem',
              outline: 'none',
              cursor: 'pointer',
            }}
          >
            {datasets.length === 0 ? (
              <option value="">No datasets uploaded</option>
            ) : (
              datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.row_count.toLocaleString()} rows)
                </option>
              ))
            )}
          </select>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
        {/* Backend health status badge */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.4rem',
            fontSize: '0.75rem',
            color: backendHealthy ? 'var(--accent-emerald)' : 'var(--accent-rose)',
            background: 'rgba(255, 255, 255, 0.04)',
            padding: '0.3rem 0.7rem',
            borderRadius: '999px',
            border: '1px solid var(--border-subtle)',
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              backgroundColor: backendHealthy ? 'var(--accent-emerald)' : 'var(--accent-rose)',
              boxShadow: backendHealthy ? '0 0 8px var(--accent-emerald)' : 'none',
            }}
          />
          {backendHealthy ? 'API Active' : 'API Connecting'}
        </div>

        <button className="btn btn-ghost" onClick={onRefresh} title="Refresh Datasets">
          <RefreshCw size={16} />
        </button>

        <button className="btn btn-primary" onClick={onOpenUpload}>
          <Upload size={16} />
          <span>Upload Dataset</span>
        </button>
      </div>
    </header>
  );
};
