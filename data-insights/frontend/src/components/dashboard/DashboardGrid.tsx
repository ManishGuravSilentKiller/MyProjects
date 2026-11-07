import React, { useState } from 'react';
import { Bookmark, Clock, Code2, Sparkles, Trash2 } from 'lucide-react';
import { QueryResponse } from '../../types/analysis';
import { DashboardWidget } from '../../types/dashboard';
import { DynamicChart } from '../charts/DynamicChart';

interface DashboardGridProps {
  currentAnalysis: QueryResponse | null;
  widgets: DashboardWidget[];
  onPinWidget: () => void;
  onDeleteWidget: (widgetId: string) => void;
  isPinning: boolean;
}

export const DashboardGrid: React.FC<DashboardGridProps> = ({
  currentAnalysis,
  widgets,
  onPinWidget,
  onDeleteWidget,
  isPinning,
}) => {
  const [showSql, setShowSql] = useState(false);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', width: '100%' }}>
      {/* Current Analysis View */}
      {currentAnalysis && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {/* KPI Strip */}
          {currentAnalysis.kpi_metrics && currentAnalysis.kpi_metrics.length > 0 && (
            <div className="kpi-grid">
              {currentAnalysis.kpi_metrics.map((kpi, idx) => (
                <div key={idx} className="glass-panel kpi-card">
                  <span className="kpi-label">{kpi.label}</span>
                  <span className="kpi-value">{String(kpi.value)}</span>
                  {kpi.change_pct !== undefined && (
                    <span
                      style={{
                        fontSize: '0.75rem',
                        color: kpi.change_pct >= 0 ? 'var(--accent-emerald)' : 'var(--accent-rose)',
                      }}
                    >
                      {kpi.change_pct >= 0 ? '+' : ''}
                      {kpi.change_pct}% from baseline
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Main Visual & Insights Card */}
          <div className="glass-panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Sparkles size={18} color="var(--accent-primary)" />
                <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>
                  {currentAnalysis.chart_spec?.title || 'Analytical Insights'}
                </h3>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  <Clock size={14} />
                  <span>{currentAnalysis.execution_time_ms} ms</span>
                </div>

                <button
                  className="btn btn-ghost"
                  style={{ fontSize: '0.8rem', padding: '0.35rem 0.7rem' }}
                  onClick={() => setShowSql(!showSql)}
                >
                  <Code2 size={15} />
                  <span>{showSql ? 'Hide SQL' : 'View SQL'}</span>
                </button>

                <button
                  className="btn btn-secondary"
                  style={{ fontSize: '0.8rem', padding: '0.35rem 0.8rem' }}
                  onClick={onPinWidget}
                  disabled={isPinning}
                >
                  <Bookmark size={15} color="var(--accent-cyan)" />
                  <span>{isPinning ? 'Pinning...' : 'Pin Widget'}</span>
                </button>
              </div>
            </div>

            {/* SQL Audit Box */}
            {showSql && currentAnalysis.generated_sql && (
              <div className="code-box">
                <span style={{ color: 'var(--text-muted)' }}>-- DuckDB Execution Query:</span>
                <pre style={{ marginTop: '0.25rem', whiteSpace: 'pre-wrap' }}>{currentAnalysis.generated_sql}</pre>
              </div>
            )}

            {/* ECharts Visualization */}
            {currentAnalysis.chart_spec && (
              <DynamicChart spec={currentAnalysis.chart_spec} height="360px" />
            )}

            {/* Insights Summary Box */}
            <div
              style={{
                background: 'rgba(255, 255, 255, 0.02)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-md)',
                padding: '1rem',
              }}
            >
              <h4 style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.6rem' }}>
                Key Findings:
              </h4>
              <div style={{ fontSize: '0.875rem', color: 'var(--text-primary)', lineHeight: '1.6' }}>
                {(currentAnalysis.insights_summary || '').split('\n').map((line, idx) => {
                  const trimmed = line.trim();
                  if (!trimmed) return null;
                  const isBullet = trimmed.startsWith('* ') || trimmed.startsWith('- ') || trimmed.startsWith('• ');
                  const content = isBullet ? trimmed.replace(/^[\*\-•]\s*/, '') : trimmed;
                  return (
                    <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '0.5rem', marginBottom: '0.35rem' }}>
                      {isBullet && <span style={{ color: 'var(--accent-primary)', fontWeight: 'bold', lineHeight: '1.4' }}>•</span>}
                      <span>
                        {content.split(/(\*\*.*?\*\*)/).map((part, pIdx) => {
                          if (part.startsWith('**') && part.endsWith('**')) {
                            return <strong key={pIdx} style={{ color: '#f8fafc' }}>{part.slice(2, -2)}</strong>;
                          }
                          return part;
                        })}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Pinned Dashboard Widgets Section */}
      {widgets.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>Pinned Dashboard Widgets</h3>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{widgets.length} Widgets Saved</span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '1.25rem' }}>
            {widgets.map((widget) => (
              <div key={widget.id} className="glass-panel" style={{ padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <h4 style={{ fontSize: '0.95rem', fontWeight: 600 }}>{widget.title}</h4>
                  <button
                    onClick={() => onDeleteWidget(widget.id)}
                    style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}
                    title="Remove Widget"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>

                {widget.chart_spec && <DynamicChart spec={widget.chart_spec} height="280px" />}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
