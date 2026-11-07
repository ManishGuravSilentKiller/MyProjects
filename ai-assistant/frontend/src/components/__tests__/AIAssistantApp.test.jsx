import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import AIAssistantApp from '../AIAssistantApp';

describe('AIAssistantApp - Agentic Conversational UI Tests', () => {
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

  it('allows entering admin credentials and transitions directly to conversational CHAT view', async () => {
    render(<AIAssistantApp />);
    const emailInput = screen.getByPlaceholderText('name@organization.com');
    const passwordInput = screen.getByPlaceholderText('••••••••••••');
    const submitBtn = screen.getByRole('button', { name: /continue to workspace/i });

    fireEvent.change(emailInput, { target: { value: 'admin@gmail.com' } });
    fireEvent.change(passwordInput, { target: { value: 'admin' } });

    expect(submitBtn).not.toBeDisabled();
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText('Gemini Deep Agent')).toBeInTheDocument();
    });
    expect(screen.getByText('Admin Console')).toBeInTheDocument();
    expect(screen.getByText('Saved Memories')).toBeInTheDocument();
  });

  it('transitions to CHAT view with conversational greeting and prompt starters on login', async () => {
    render(<AIAssistantApp />);
    const emailInput = screen.getByPlaceholderText('name@organization.com');
    const passwordInput = screen.getByPlaceholderText('••••••••••••');
    const submitBtn = screen.getByRole('button', { name: /continue to workspace/i });

    fireEvent.change(emailInput, { target: { value: 'sarah.connor@sky.net' } });
    fireEvent.change(passwordInput, { target: { value: 'Cyberdyne2026!' } });

    expect(submitBtn).not.toBeDisabled();
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/How can I help you today, Sarah/i)).toBeInTheDocument();
    });
    expect(screen.getByText('Remember a preference')).toBeInTheDocument();
    expect(screen.getByText('Recall stored memories')).toBeInTheDocument();
  });

  it('clicking a conversational prompt starter immediately sends the message to agent', async () => {
    render(<AIAssistantApp />);
    fireEvent.change(screen.getByPlaceholderText('name@organization.com'), { target: { value: 'alex@work.com' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), { target: { value: 'SecurePass999$' } });
    fireEvent.click(screen.getByRole('button', { name: /continue to workspace/i }));

    await waitFor(() => {
      expect(screen.getByText('Remember a preference')).toBeInTheDocument();
    });

    const suggestion = screen.getByText('Remember a preference');
    fireEvent.click(suggestion);

    expect(screen.getByText(/Remember that my primary programming languages/i)).toBeInTheDocument();
  });

  it('opens and closes the Saved Memories modal', async () => {
    render(<AIAssistantApp />);
    fireEvent.change(screen.getByPlaceholderText('name@organization.com'), { target: { value: 'user@test.com' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), { target: { value: 'ValidPass123!' } });
    fireEvent.click(screen.getByRole('button', { name: /continue to workspace/i }));

    await waitFor(() => {
      expect(screen.getByText('Saved Memories')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Saved Memories'));
    expect(screen.getByText('Saved Semantic Memories')).toBeInTheDocument();
    expect(screen.getByText('MongoDB + Qdrant')).toBeInTheDocument();
  });

  it('navigates to PROFILE view, displays immutable email, and allows editing user details', async () => {
    render(<AIAssistantApp />);
    fireEvent.change(screen.getByPlaceholderText('name@organization.com'), { target: { value: 'john.doe@org.com' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), { target: { value: 'MyPassword123!' } });
    fireEvent.click(screen.getByRole('button', { name: /continue to workspace/i }));

    await waitFor(() => {
      expect(screen.getByTitle('View & Edit Profile')).toBeInTheDocument();
    });

    const profileBtn = screen.getByTitle('View & Edit Profile');
    fireEvent.click(profileBtn);

    expect(screen.getByText('User Profile & Account Details')).toBeInTheDocument();
    expect(screen.getByText('Email cannot be changed')).toBeInTheDocument();
    
    const emailField = screen.getByDisplayValue('john.doe@org.com');
    expect(emailField).toBeDisabled();

    const firstNameInput = screen.getByLabelText(/first name/i);
    fireEvent.change(firstNameInput, { target: { value: 'Jonathan' } });

    const saveBtn = screen.getByRole('button', { name: /save changes/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(screen.getByText(/Profile updated successfully/i)).toBeInTheDocument();
    });
  });
});
