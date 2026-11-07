import React from 'react';
import { PipelineStreamEvent } from '../../types/analysis';
import { Activity, CheckCircle, Clock } from 'lucide-react';

interface LivePipelineStepperProps {
  currentStage: string;
  events: PipelineStreamEvent[];
  elapsedMs: number;
}

export const LivePipelineStepper: React.FC<LivePipelineStepperProps> = ({
  currentStage,
  events,
  elapsedMs,
}) => {
  const stages = [
    { key: 'RESOLVING_CONTEXT', label: '1. Context & Session' },
    { key: 'PLANNING', label: '2. Capability & Intent' },
    { key: 'EXECUTING_TOOLS', label: '3. DuckDB Analytics' },
    { key: 'VALIDATING', label: '4. Mathematical Balance' },
    { key: 'COMPOSING', label: '5. Dynamic Synthesis' },
  ];

  const currentIdx = stages.findIndex((s) => s.key === currentStage);
  const latestMessage = events.length > 0 ? events[events.length - 1].message : 'Initializing analysis...';

  return (
    <div
      style={{
        background: 'rgba(15, 23, 42, 0.95)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(99, 102, 241, 0.35)',
        borderRadius: 'var(--radius-lg)',
        padding: '1.25rem',
        marginBottom: '1.5rem',
        boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: '1rem',
          paddingBottom: '0.75rem',
          borderBottom: '1px solid var(--border-subtle)',
          flexWrap: 'wrap',
          gap: '0.5rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <div
            style={{
              width: '10px',
              height: '10px',
              borderRadius: '50%',
              background: '#818cf8',
              boxShadow: '0 0 10px #818cf8',
            }}
          />
          <span style={{ fontSize: '0.875rem', fontWeight: 600, color: '#e0e7ff', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <Activity size={16} color="#818cf8" />
            AI DeepAgent Analytical Engine Active
          </span>
        </div>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.4rem',
            fontFamily: 'var(--font-mono)',
            fontSize: '0.75rem',
            color: '#94a3b8',
            background: 'rgba(30, 41, 59, 0.8)',
            padding: '0.25rem 0.65rem',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          <Clock size={13} />
          <span>{(elapsedMs / 1000).toFixed(2)}s elapsed</span>
        </div>
      </div>

      {/* Stepper Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: '0.65rem',
          marginBottom: '0.85rem',
        }}
      >
        {stages.map((st, idx) => {
          const isDone = currentIdx > idx || currentStage === 'COMPLETED';
          const isCurrent = currentStage === st.key;

          return (
            <div
              key={st.key}
              style={{
                padding: '0.65rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                fontSize: '0.75rem',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem',
                transition: 'all 0.2s ease',
                background: isDone
                  ? 'rgba(16, 185, 129, 0.1)'
                  : isCurrent
                  ? 'rgba(99, 102, 241, 0.2)'
                  : 'rgba(11, 17, 33, 0.5)',
                border: isDone
                  ? '1px solid rgba(16, 185, 129, 0.4)'
                  : isCurrent
                  ? '1px solid #818cf8'
                  : '1px solid var(--border-subtle)',
                color: isDone
                  ? '#34d399'
                  : isCurrent
                  ? '#e0e7ff'
                  : '#64748b',
                fontWeight: isCurrent ? 700 : 500,
              }}
            >
              {isDone ? (
                <CheckCircle size={14} color="#34d399" />
              ) : isCurrent ? (
                <div
                  style={{
                    width: '8px',
                    height: '8px',
                    borderRadius: '50%',
                    background: '#818cf8',
                    boxShadow: '0 0 6px #818cf8',
                  }}
                />
              ) : (
                <div
                  style={{
                    width: '6px',
                    height: '6px',
                    borderRadius: '50%',
                    background: '#475569',
                  }}
                />
              )}
              <span>{st.label}</span>
            </div>
          );
        })}
      </div>

      {/* Current Stage Message */}
      <div
        style={{
          fontSize: '0.8rem',
          color: '#cbd5e1',
          padding: '0.5rem 0.75rem',
          background: 'rgba(6, 9, 17, 0.5)',
          borderRadius: 'var(--radius-sm)',
          border: '1px solid rgba(255, 255, 255, 0.05)',
        }}
      >
        <strong>Activity:</strong> {latestMessage || 'Processing analytical pipeline...'}
      </div>
    </div>
  );
};
