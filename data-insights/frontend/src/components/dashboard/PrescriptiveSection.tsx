import React, { useState } from 'react';
import { PrescriptivePayload } from '../../types/analysis';
import { updateActionStatus } from '../../services/api';
import { Lightbulb, Check, X, ShieldAlert, Target, User } from 'lucide-react';

interface PrescriptiveSectionProps {
  data: PrescriptivePayload;
  currency?: string;
}

export const PrescriptiveSection: React.FC<PrescriptiveSectionProps> = ({ data, currency = 'USD' }) => {
  const [actionStatuses, setActionStatuses] = useState<Record<string, 'ACCEPTED' | 'DISMISSED' | 'IDENTIFIED'>>({});

  const handleAction = async (actionId: string, status: 'ACCEPTED' | 'DISMISSED') => {
    try {
      setActionStatuses((prev) => ({ ...prev, [actionId]: status }));
      await updateActionStatus(actionId, status);
    } catch (e) {
      console.error('Failed to update action status:', e);
    }
  };

  const formatMoney = (val: number) => {
    if (currency === 'INR') {
      if (val >= 10000000) return `₹${(val / 10000000).toFixed(2)} Cr`;
      if (val >= 100000) return `₹${(val / 100000).toFixed(2)} L`;
      return `₹${val.toLocaleString()}`;
    }
    if (val >= 1000000) return `$${(val / 1000000).toFixed(2)}M`;
    if (val >= 1000) return `$${(val / 1000).toFixed(2)}K`;
    return `$${val.toLocaleString()}`;
  };

  return (
    <section className="layer-section" style={{ borderColor: 'rgba(16, 185, 129, 0.25)' }}>
      <div className="layer-header">
        <div className="layer-title-group">
          <div className="layer-icon-badge emerald">
            <Lightbulb size={20} />
          </div>
          <div>
            <h2 className="layer-heading">Layer 3: Prescriptive Analytics</h2>
            <p className="layer-subheading">What to do — Prioritized, auditable procurement levers with realization bands</p>
          </div>
        </div>
      </div>

      {/* Opportunity Funnel Metric Bar */}
      <div className="funnel-grid">
        <div className="funnel-card">
          <span className="funnel-label">Addressable Spend</span>
          <div className="funnel-value">
            {formatMoney(data.total_addressable_spend)}
          </div>
          <span className="funnel-sub">Gross category volume impacted</span>
        </div>

        <div className="funnel-card highlight">
          <span className="funnel-label">Total Expected Savings</span>
          <div className="funnel-value">
            {formatMoney(data.total_expected_savings)}
          </div>
          <span className="funnel-sub">Realized baseline after discount factors</span>
        </div>

        <div className="funnel-card">
          <span className="funnel-label">Identified Levers</span>
          <div className="funnel-value" style={{ color: '#818cf8' }}>
            {data.actions?.length || 0} Actions
          </div>
          <span className="funnel-sub">Ranked by bottom-line financial impact</span>
        </div>
      </div>

      {/* Action Cards Grid */}
      <h3 style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f8fafc', marginBottom: '0.85rem' }}>
        Prioritized Cost-Reduction Levers
      </h3>
      <div className="action-grid">
        {data.actions && data.actions.length > 0 ? (
          data.actions.map((act) => {
            const currentStatus = actionStatuses[act.action_id] || 'IDENTIFIED';
            return (
              <div
                key={act.action_id}
                className={`action-card ${
                  currentStatus === 'ACCEPTED'
                    ? 'accepted'
                    : currentStatus === 'DISMISSED'
                    ? 'dismissed'
                    : ''
                }`}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.5rem', marginBottom: '0.65rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span className="lever-tag">
                        #{act.impact_rank} {act.lever_id}
                      </span>
                      <span
                        className={`tier-badge ${
                          act.effort_tier === 'LOW'
                            ? 'low'
                            : act.effort_tier === 'MEDIUM'
                            ? 'medium'
                            : 'high'
                        }`}
                      >
                        {act.effort_tier} Effort
                      </span>
                    </div>
                    <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#94a3b8' }}>
                      {Math.round(act.confidence_score * 100)}% Conf.
                    </span>
                  </div>

                  <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#ffffff', marginBottom: '0.5rem' }}>
                    {act.title}
                  </h4>

                  {/* Savings Realization Range */}
                  <div style={{ background: 'rgba(15, 23, 42, 0.6)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-sm)', padding: '0.65rem 0.85rem', marginBottom: '0.75rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.725rem', color: '#94a3b8', marginBottom: '0.25rem' }}>
                      <span>Conservative</span>
                      <span style={{ fontWeight: 700, color: '#34d399' }}>Expected</span>
                      <span>Aggressive</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.825rem', fontWeight: 600, color: '#f1f5f9' }}>
                      <span>{formatMoney(act.savings_range?.conservative || 0)}</span>
                      <span style={{ color: '#6ee7b7', fontWeight: 700 }}>{formatMoney(act.expected_savings || 0)}</span>
                      <span>{formatMoney(act.savings_range?.aggressive || 0)}</span>
                    </div>
                  </div>

                  {/* Context Metadata */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', fontSize: '0.75rem', color: '#94a3b8' }}>
                    {act.suggested_owner && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                        <User size={13} color="#818cf8" />
                        <span>Owner: <strong>{act.suggested_owner}</strong></span>
                      </div>
                    )}
                    {act.kpi_to_monitor && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                        <Target size={13} color="#34d399" />
                        <span>KPI: <strong>{act.kpi_to_monitor}</strong></span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Card Action Controls */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: '0.75rem', borderTop: '1px solid var(--border-subtle)' }}>
                  <span style={{ fontSize: '0.725rem', color: '#64748b' }}>
                    Status: <strong style={{ color: currentStatus === 'ACCEPTED' ? '#34d399' : currentStatus === 'DISMISSED' ? '#fda4af' : '#94a3b8' }}>{currentStatus}</strong>
                  </span>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <button
                      onClick={() => handleAction(act.action_id, 'ACCEPTED')}
                      className="btn btn-secondary"
                      style={{ padding: '0.3rem 0.65rem', fontSize: '0.75rem' }}
                      title="Accept lever into sourcing roadmap"
                    >
                      <Check size={13} color="#34d399" />
                      <span>Accept</span>
                    </button>
                    <button
                      onClick={() => handleAction(act.action_id, 'DISMISSED')}
                      className="btn btn-ghost"
                      style={{ padding: '0.3rem 0.65rem', fontSize: '0.75rem' }}
                      title="Dismiss lever"
                    >
                      <X size={13} color="#fda4af" />
                      <span>Dismiss</span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        ) : (
          <div style={{ gridColumn: '1 / -1', padding: '2rem', textAlign: 'center', color: '#64748b' }}>
            No savings levers required for this query.
          </div>
        )}
      </div>

      {/* Compliance & Risk Flags */}
      {data.risk_compliance_findings && data.risk_compliance_findings.length > 0 && (
        <div style={{ background: 'rgba(244, 63, 94, 0.08)', border: '1px solid rgba(244, 63, 94, 0.25)', borderRadius: 'var(--radius-md)', padding: '1rem 1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem', color: '#fda4af', fontWeight: 600, fontSize: '0.85rem' }}>
            <ShieldAlert size={16} />
            <span>Audit & Compliance Flags</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {data.risk_compliance_findings.map((finding, idx) => (
              <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#f1f5f9' }}>
                <span>{finding.description}</span>
                <span style={{ fontWeight: 700, color: '#f43f5e' }}>{formatMoney(finding.recovery_potential || 0)} risk</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
};
