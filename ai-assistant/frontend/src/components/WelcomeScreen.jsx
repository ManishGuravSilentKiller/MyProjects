import React from 'react';
import { UserCheck, Mail, Calendar, Phone, LogOut, ShieldCheck, ShieldAlert } from 'lucide-react';

export default function WelcomeScreen({ user, onLogout, onOpenAdminConsole }) {
  if (!user) return null;

  const isAdmin = user.role === 'admin';

  return (
    <div className="card" style={{ maxWidth: '600px', margin: '0 auto', textAlign: 'center', padding: '2.5rem 2rem' }}>
      <div style={{
        width: '64px',
        height: '64px',
        margin: '0 auto 1.5rem',
        borderRadius: '50%',
        background: isAdmin
          ? 'linear-gradient(135deg, var(--accent-blue), var(--accent-cyan))'
          : 'linear-gradient(135deg, var(--accent-green), var(--accent-cyan))',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: 'white',
        boxShadow: isAdmin
          ? '0 8px 24px rgba(59, 130, 246, 0.3)'
          : '0 8px 24px rgba(16, 185, 129, 0.2)'
      }}>
        {isAdmin ? <ShieldAlert size={32} /> : <UserCheck size={32} />}
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
        <h2 style={{ fontSize: '2rem', fontWeight: '700', color: 'var(--text-primary)' }}>
          Hi, {user.first_name} {user.last_name}! 👋
        </h2>
      </div>

      <div style={{ marginBottom: '1.5rem' }}>
        <span className={`badge ${isAdmin ? 'badge-healthy' : 'badge-loading'}`} style={{ fontSize: '0.8rem', padding: '0.35rem 0.8rem' }}>
          {isAdmin ? 'ADMINISTRATOR ACCOUNT' : 'REGISTERED USER'}
        </span>
      </div>

      <p style={{ fontSize: '0.95rem', color: 'var(--text-secondary)', marginBottom: '2rem' }}>
        {isAdmin
          ? 'Welcome System Admin. You have full access to infrastructure health monitoring and API documentation.'
          : 'Welcome to your AI Assistant Workspace. Your session is active and verified.'
        }
      </p>

      {/* User profile detail card */}
      <div style={{
        backgroundColor: 'var(--bg-primary)',
        border: '1px solid var(--border-color)',
        borderRadius: 'var(--radius-md)',
        padding: '1.25rem',
        textAlign: 'left',
        marginBottom: '2rem'
      }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', fontSize: '0.875rem' }}>
          <div>
            <span style={{ color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.35rem', marginBottom: '0.2rem' }}>
              <Mail size={14} /> Unique Email
            </span>
            <strong style={{ color: 'var(--text-primary)' }}>{user.email}</strong>
          </div>

          <div>
            <span style={{ color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.35rem', marginBottom: '0.2rem' }}>
              <ShieldCheck size={14} /> Role
            </span>
            <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', color: isAdmin ? 'var(--accent-blue)' : 'var(--accent-green)', textTransform: 'uppercase', fontWeight: 'bold' }}>
              {user.role}
            </span>
          </div>

          {user.date_of_birth && (
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.35rem', marginBottom: '0.2rem' }}>
                <Calendar size={14} /> Date of Birth
              </span>
              <strong style={{ color: 'var(--text-primary)' }}>{user.date_of_birth}</strong>
            </div>
          )}

          {user.phone && (
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.35rem', marginBottom: '0.2rem' }}>
                <Phone size={14} /> Phone Number
              </span>
              <strong style={{ color: 'var(--text-primary)' }}>{user.phone}</strong>
            </div>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem' }}>
        {isAdmin && (
          <button onClick={onOpenAdminConsole} className="btn btn-primary">
            <ShieldAlert size={16} /> Open Admin System Console
          </button>
        )}
        <button onClick={onLogout} className="btn btn-secondary">
          <LogOut size={16} /> Sign Out
        </button>
      </div>
    </div>
  );
}
