import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import AIAssistantApp from '../AIAssistantApp';

describe('AIAssistantApp - Light Theme & State Machine Tests', () => {
  it('renders Theme Selector with Professional Clean Light as default', () => {
    render(<AIAssistantApp />);
    const themeSelect = screen.getByRole('combobox');
    expect(themeSelect).toBeInTheDocument();
    expect(themeSelect.value).toBe('professional_clean');
  });

  it('renders initial LOGIN view with pristine submit button disabled', () => {
    render(<AIAssistantApp />);
    expect(screen.getByText('Sign in to AI Assistant')).toBeInTheDocument();
    const submitBtn = screen.getByRole('button', { name: /continue to workspace/i });
    expect(submitBtn).toBeDisabled();
    expect(submitBtn).toHaveStyle({ opacity: '0.6' });
  });

  it('displays real-time validation error only after email field is dirty', () => {
    render(<AIAssistantApp />);
    const emailInput = screen.getByPlaceholderText('name@organization.com');
    
    // Pristine - no error text
    expect(screen.queryByText(/valid email/i)).not.toBeInTheDocument();

    // Type invalid email
    fireEvent.change(emailInput, { target: { value: 'not-an-email' } });
    expect(screen.getByText(/valid email/i)).toBeInTheDocument();

    // Type valid email
    fireEvent.change(emailInput, { target: { value: 'alex@company.com' } });
    expect(screen.queryByText(/valid email/i)).not.toBeInTheDocument();
  });

  it('allows entering admin credentials (admin@gmail.com / admin) without client-side blocking', async () => {
    render(<AIAssistantApp />);
    const emailInput = screen.getByPlaceholderText('name@organization.com');
    const passwordInput = screen.getByPlaceholderText('••••••••••••');
    const submitBtn = screen.getByRole('button', { name: /continue to workspace/i });

    fireEvent.change(emailInput, { target: { value: 'admin@gmail.com' } });
    fireEvent.change(passwordInput, { target: { value: 'admin' } });

    expect(screen.queryByText(/Must be 8\+ chars/i)).not.toBeInTheDocument();
    expect(submitBtn).not.toBeDisabled();

    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Welcome back/i)).toBeInTheDocument();
    });
  });

  it('transitions to WELCOME dashboard on valid credentials and derives name from email', async () => {
    render(<AIAssistantApp />);
    const emailInput = screen.getByPlaceholderText('name@organization.com');
    const passwordInput = screen.getByPlaceholderText('••••••••••••');
    const submitBtn = screen.getByRole('button', { name: /continue to workspace/i });

    fireEvent.change(emailInput, { target: { value: 'sarah.connor@sky.net' } });
    fireEvent.change(passwordInput, { target: { value: 'Cyberdyne2026!' } });

    expect(submitBtn).not.toBeDisabled();
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Welcome back, Sarah Connor/i)).toBeInTheDocument();
    });
    expect(screen.getByText('Analyze System Architecture')).toBeInTheDocument();
    expect(screen.getByText('Generate Theme Integration Scripts')).toBeInTheDocument();
    expect(screen.getByText('Audit Security Credentials')).toBeInTheDocument();
    expect(screen.getByText('Open Conversation Workspace')).toBeInTheDocument();
  });

  it('clicking an action chip transitions to CHAT view with query immediately posted', async () => {
    render(<AIAssistantApp />);
    fireEvent.change(screen.getByPlaceholderText('name@organization.com'), { target: { value: 'alex@work.com' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), { target: { value: 'SecurePass999$' } });
    fireEvent.click(screen.getByRole('button', { name: /continue to workspace/i }));

    await waitFor(() => {
      expect(screen.getByText('Analyze System Architecture')).toBeInTheDocument();
    });

    const chip = screen.getByText('Analyze System Architecture');
    fireEvent.click(chip);

    expect(screen.getByText('Conversational AI Workspace')).toBeInTheDocument();
    expect(screen.getByText('Analyze System Architecture')).toBeInTheDocument();
    expect(screen.getByText('Return to Hub')).toBeInTheDocument();
  });

  it('routes back to WELCOME dashboard when clicking Return to Hub in CHAT view', async () => {
    render(<AIAssistantApp />);
    fireEvent.change(screen.getByPlaceholderText('name@organization.com'), { target: { value: 'user@test.com' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), { target: { value: 'ValidPass123!' } });
    fireEvent.click(screen.getByRole('button', { name: /continue to workspace/i }));

    await waitFor(() => {
      expect(screen.getByText('Open Conversation Workspace')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Open Conversation Workspace'));
    expect(screen.getByText('Conversational AI Workspace')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Return to Hub'));
    expect(screen.getByText(/Welcome back/i)).toBeInTheDocument();
  });

  it('navigates to PROFILE view, displays immutable email, and allows editing user details', async () => {
    render(<AIAssistantApp />);
    fireEvent.change(screen.getByPlaceholderText('name@organization.com'), { target: { value: 'john.doe@org.com' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), { target: { value: 'MyPassword123!' } });
    fireEvent.click(screen.getByRole('button', { name: /continue to workspace/i }));

    await waitFor(() => {
      expect(screen.getByText(/Welcome back/i)).toBeInTheDocument();
    });

    // Click on Profile / User Info trigger in header
    const profileBtn = screen.getByTitle('View & Edit Profile');
    fireEvent.click(profileBtn);

    // Profile view rendered
    expect(screen.getByText('User Profile & Account Details')).toBeInTheDocument();
    expect(screen.getByText('Email cannot be changed')).toBeInTheDocument();
    
    const emailField = screen.getByDisplayValue('john.doe@org.com');
    expect(emailField).toBeDisabled();

    // Edit First Name & Last Name
    const firstNameInput = screen.getByLabelText(/first name/i);
    fireEvent.change(firstNameInput, { target: { value: 'Jonathan' } });

    const saveBtn = screen.getByRole('button', { name: /save changes/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(screen.getByText(/Profile updated successfully/i)).toBeInTheDocument();
    });
  });
});
