import React from 'react';
import { DescriptivePayload } from '../../types/analysis';
import { DynamicChart } from '../charts/DynamicChart';
import { BarChart3, TrendingUp, TrendingDown } from 'lucide-react';

interface DescriptiveSectionProps {
  data: DescriptivePayload;
}

export const DescriptiveSection: React.FC<DescriptiveSectionProps> = ({ data }) => {
  return (
    <section className="layer-section">
      <div className="layer-header">
        <div className="layer-title-group">
          <div className="layer-icon-badge indigo">
            <BarChart3 size={20} />
          </div>
          <div>
            <h2 className="layer-heading">Layer 1: Descriptive Analytics</h2>
            <p className="layer-subheading">What happened — Historical spend volumes, vendor baseline & category distribution</p>
          </div>
        </div>
      </div>

      {/* Executive Summary */}
      {data.summary && (
        <div className="summary-box">
          {data.summary}
        </div>
      )}

      {/* KPI Metric Strip */}
      {data.kpi_metrics && data.kpi_metrics.length > 0 && (
        <div className="kpi-grid">
          {data.kpi_metrics.map((kpi, idx) => (
            <div key={idx} className="kpi-card">
              <span className="kpi-label">{kpi.label}</span>
              <div className="kpi-value-row">
                <span className="kpi-value">{kpi.value}</span>
                {kpi.change_pct !== undefined && kpi.change_pct !== null && (
                  <span className={`kpi-trend ${kpi.change_pct >= 0 ? 'negative' : 'positive'}`}>
                    {kpi.change_pct >= 0 ? (
                      <TrendingUp size={14} />
                    ) : (
                      <TrendingDown size={14} />
                    )}
                    {kpi.change_pct > 0 ? `+${kpi.change_pct}%` : `${kpi.change_pct}%`}
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Dynamic Chart Container */}
      {data.chart && (
        <div className="chart-container-card">
          <div style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc' }}>
                {data.chart.title}
              </h3>
              {data.chart.description && (
                <p style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.15rem' }}>
                  {data.chart.description}
                </p>
              )}
            </div>
            <span style={{ fontSize: '0.7rem', padding: '0.2rem 0.5rem', borderRadius: '4px', background: 'rgba(99, 102, 241, 0.1)', color: '#818cf8', border: '1px solid rgba(99, 102, 241, 0.2)' }}>
              Interactive ECharts
            </span>
          </div>
          <DynamicChart spec={data.chart} height="340px" />
        </div>
      )}
    </section>
  );
};
