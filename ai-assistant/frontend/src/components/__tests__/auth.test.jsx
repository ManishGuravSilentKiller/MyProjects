import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import LoginForm from '../LoginForm';
import RegisterForm from '../RegisterForm';
import WelcomeScreen from '../WelcomeScreen';

describe('Frontend Auth UI Component Tests', () => {
  it('renders LoginForm with Email and Password inputs', () => {
    render(<LoginForm switchToRegister={() => {}} />);
    expect(screen.getByText('User Login')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('jane.doe@example.com')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('••••••••••••')).toBeInTheDocument();
  });

  it('renders RegisterForm with mandatory fields', () => {
    render(<RegisterForm switchToLogin={() => {}} />);
    expect(screen.getByText('Create User Account')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Jane')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Doe')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('jane.doe@example.com')).toBeInTheDocument();
  });

  it('renders WelcomeScreen personalized greeting for regular user', () => {
    const mockUser = {
      first_name: 'Jane',
      last_name: 'Doe',
      email: 'jane.doe@example.com',
      role: 'user'
    };
    render(<WelcomeScreen user={mockUser} onLogout={() => {}} />);
    expect(screen.getByText('Hi, Jane Doe! 👋')).toBeInTheDocument();
    expect(screen.getByText('REGISTERED USER')).toBeInTheDocument();
    expect(screen.queryByText('Open Admin System Console')).not.toBeInTheDocument();
  });

  it('renders WelcomeScreen with Admin button for administrator role', () => {
    const mockAdmin = {
      first_name: 'System',
      last_name: 'Admin',
      email: 'admin@example.com',
      role: 'admin'
    };
    render(<WelcomeScreen user={mockAdmin} onLogout={() => {}} onOpenAdminConsole={() => {}} />);
    expect(screen.getByText('Hi, System Admin! 👋')).toBeInTheDocument();
    expect(screen.getByText('ADMINISTRATOR ACCOUNT')).toBeInTheDocument();
    expect(screen.getByText('Open Admin System Console')).toBeInTheDocument();
  });
});
