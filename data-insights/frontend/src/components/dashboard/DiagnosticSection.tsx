import React from 'react';
import { DiagnosticPayload } from '../../types/analysis';
import { DynamicChart } from '../charts/DynamicChart';
import { GitCompare, CheckCircle2, AlertCircle } from 'lucide-react';

interface DiagnosticSectionProps {
  data: DiagnosticPayload;
}

export const DiagnosticSection: React.FC<DiagnosticSectionProps> = ({ data }) => {
  return (
    <section className="layer-section" style={{ borderColor: 'rgba(245, 158, 11, 0.25)' }}>
      <div className="layer-header">
        <div className="layer-title-group">
          <div className="layer-icon-badge amber">
            <GitCompare size={20} />
          </div>
          <div>
            <h2 className="layer-heading">Layer 2: Diagnostic Analytics</h2>
            <p className="layer-subheading">Why it happened — Price-Volume-Mix decomposition & root-cause variance drivers</p>
          </div>
        </div>

        {/* Mathematical Invariant Balance Indicator */}
        {data.reconciliation && (
          <div
            className={`balance-badge ${
              data.reconciliation.is_balanced ? 'balanced' : 'unbalanced'
            }`}
          >
            {data.reconciliation.is_balanced ? (
              <CheckCircle2 size={15} />
            ) : (
              <AlertCircle size={15} />
            )}
            <span>
              {data.reconciliation.is_balanced
                ? 'PVM Balanced (ΔSpend ≡ ΔP + ΔV + ΔM)'
                : `Variance Residual: ${data.reconciliation.unexplained_residual}`}
            </span>
          </div>
        )}
      </div>

      {/* Diagnostic Headline & Root-Cause Points */}
      <div className="root-cause-card">
        <h3 className="root-cause-headline">{data.headline}</h3>
        {data.root_cause_breakdown && data.root_cause_breakdown.length > 0 && (
          <ul className="root-cause-list">
            {data.root_cause_breakdown.map((pt, i) => (
              <li key={i} className="root-cause-item">
                <span className="root-cause-bullet">•</span>
                <span>{pt}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* PVM Waterfall Chart */}
      {data.waterfall_chart && (
        <div className="chart-container-card">
          <div style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc' }}>
                {data.waterfall_chart.title}
              </h3>
              {data.waterfall_chart.description && (
                <p style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.15rem' }}>
                  {data.waterfall_chart.description}
                </p>
              )}
            </div>
            <span style={{ fontSize: '0.7rem', padding: '0.2rem 0.5rem', borderRadius: '4px', background: 'rgba(245, 158, 11, 0.1)', color: '#fbbf24', border: '1px solid rgba(245, 158, 11, 0.2)' }}>
              Waterfall Variance
            </span>
          </div>
          <DynamicChart spec={data.waterfall_chart} height="360px" />
        </div>
      )}
    </section>
  );
};
