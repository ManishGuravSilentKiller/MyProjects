import React, { useState } from 'react';
import { Sparkles, ArrowRight, Loader2 } from 'lucide-react';

interface QueryBarProps {
  onExecuteQuery: (prompt: string) => void;
  isLoading: boolean;
  disabled?: boolean;
  suggestedFollowUps?: string[];
}

const DEFAULT_PROCUREMENT_QUESTIONS = [
  'Why did our spend increase last quarter?',
  'Where are we paying different prices for the same item?',
  'Show top suppliers and tail spend breakdown',
  'Are there any duplicate invoices or payments?',
  'How can we optimize payment terms to free up cash?',
];

export const QueryBar: React.FC<QueryBarProps> = ({
  onExecuteQuery,
  isLoading,
  disabled = false,
  suggestedFollowUps = [],
}) => {
  const [prompt, setPrompt] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || isLoading || disabled) return;
    onExecuteQuery(prompt.trim());
  };

  const handleChipClick = (question: string) => {
    setPrompt(question);
    onExecuteQuery(question);
  };

  const activeSuggestions = suggestedFollowUps.length > 0 ? suggestedFollowUps : DEFAULT_PROCUREMENT_QUESTIONS;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', width: '100%' }}>
      <form onSubmit={handleSubmit} className="query-container">
        <Sparkles size={20} color="var(--accent-primary)" style={{ flexShrink: 0 }} />
        <input
          type="text"
          className="query-input"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder={
            disabled
              ? 'Upload or select a dataset to start querying...'
              : 'Ask any procurement question (e.g., "Why did spend increase last quarter and what can we do?")...'
          }
          disabled={disabled || isLoading}
        />
        <button
          type="submit"
          className="btn btn-primary"
          style={{ padding: '0.45rem 0.9rem', borderRadius: 'var(--radius-lg)' }}
          disabled={!prompt.trim() || isLoading || disabled}
        >
          {isLoading ? (
            <Loader2 size={16} className="spin-animation" />
          ) : (
            <ArrowRight size={16} />
          )}
          <span>{isLoading ? 'Analyzing...' : 'Execute'}</span>
        </button>
      </form>

      {/* Suggestion Chips */}
      {!disabled && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {suggestedFollowUps.length > 0 ? 'Follow-Up Questions:' : 'Suggested Inquiries:'}
          </span>
          {activeSuggestions.slice(0, 4).map((q) => (
            <button
              key={q}
              onClick={() => handleChipClick(q)}
              disabled={isLoading}
              style={{
                background: suggestedFollowUps.length > 0 ? 'rgba(99, 102, 241, 0.1)' : 'rgba(255, 255, 255, 0.03)',
                border: suggestedFollowUps.length > 0 ? '1px solid rgba(99, 102, 241, 0.4)' : '1px solid var(--border-subtle)',
                borderRadius: '999px',
                padding: '0.2rem 0.65rem',
                fontSize: '0.75rem',
                color: suggestedFollowUps.length > 0 ? '#a5b4fc' : 'var(--text-secondary)',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={(e) => (e.currentTarget.style.borderColor = 'var(--accent-primary)')}
              onMouseLeave={(e) =>
                (e.currentTarget.style.borderColor = suggestedFollowUps.length > 0 ? 'rgba(99, 102, 241, 0.4)' : 'var(--border-subtle)')
              }
            >
              {q}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
