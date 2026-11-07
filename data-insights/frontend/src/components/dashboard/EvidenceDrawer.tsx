import React, { useState } from 'react';
import { EvidenceQuery } from '../../types/analysis';
import { Code2, ChevronDown, ChevronUp, Copy, Check } from 'lucide-react';

interface EvidenceDrawerProps {
  evidenceQueries: EvidenceQuery[];
}

export const EvidenceDrawer: React.FC<EvidenceDrawerProps> = ({ evidenceQueries }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  if (!evidenceQueries || evidenceQueries.length === 0) return null;

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  return (
    <div className="evidence-drawer-card">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="evidence-header-btn"
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <Code2 size={16} color="#818cf8" />
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#e2e8f0' }}>
            Audit Trail & Evidence Queries ({evidenceQueries.length} DuckDB Execution{evidenceQueries.length > 1 ? 's' : ''})
          </span>
        </div>
        {isOpen ? (
          <ChevronUp size={16} color="#94a3b8" />
        ) : (
          <ChevronDown size={16} color="#94a3b8" />
        )}
      </button>

      {isOpen && (
        <div style={{ padding: '1rem', borderTop: '1px solid var(--border-subtle)', background: 'rgba(6, 9, 17, 0.6)', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {evidenceQueries.map((eq) => (
            <div key={eq.evidence_id} style={{ padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)', background: 'rgba(15, 23, 42, 0.7)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.65rem', paddingBottom: '0.4rem', borderBottom: '1px solid rgba(255, 255, 255, 0.05)', fontSize: '0.75rem' }}>
                <span style={{ fontWeight: 700, color: '#818cf8', fontFamily: 'var(--font-mono)' }}>
                  {eq.tool_called}
                </span>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  <span style={{ fontFamily: 'var(--font-mono)', color: '#34d399', background: 'rgba(16, 185, 129, 0.1)', padding: '0.15rem 0.5rem', borderRadius: '4px', border: '1px solid rgba(16, 185, 129, 0.25)', fontSize: '0.7rem' }}>
                    {eq.duration_ms}ms
                  </span>
                  <button
                    onClick={() => handleCopy(eq.evidence_id, eq.sql_executed)}
                    style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.25rem', fontSize: '0.75rem' }}
                  >
                    {copiedId === eq.evidence_id ? (
                      <Check size={13} color="#34d399" />
                    ) : (
                      <Copy size={13} />
                    )}
                    <span>{copiedId === eq.evidence_id ? 'Copied' : 'Copy SQL'}</span>
                  </button>
                </div>
              </div>
              <div className="code-box">
                <pre style={{ margin: 0, whiteSpace: 'pre-wrap', lineHeight: 1.5 }}>{eq.sql_executed}</pre>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
