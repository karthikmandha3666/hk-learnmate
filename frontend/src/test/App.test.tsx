import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { AppRoutes } from '../App';
import { AppStateProvider } from '../context/AppStateContext';

function renderAt(route: string, authenticated = true) {
  return render(
    <AppStateProvider initialAuthenticated={authenticated}>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AppStateProvider>
  );
}

describe('HK LearnMate Frontend Phase 1', () => {
  it('protects private routes, validates login inputs, and navigates to Dashboard', async () => {
    renderAt('/dashboard', false);
    expect(screen.getByRole('heading', { name: /Sign in to HK LearnMate/i })).toBeInTheDocument();

    const emailInput = screen.getByLabelText(/Email Address/i);
    const passwordInput = screen.getByLabelText(/^Password/i);
    fireEvent.change(emailInput, { target: { value: 'invalid-email' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/valid email/i);

    fireEvent.change(emailInput, { target: { value: 'karthik@example.local' } });
    fireEvent.change(passwordInput, { target: { value: 'secret12' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Welcome back/i })).toBeInTheDocument();
    });
  });

  it('validates registration mismatches before navigating', async () => {
    renderAt('/register', false);
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Karthik M' } });
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'k@example.local' },
    });
    fireEvent.change(screen.getByLabelText(/Password \(8\+ chars\)/i), {
      target: { value: 'password123' },
    });
    fireEvent.change(screen.getByLabelText(/Confirm Password/i), {
      target: { value: 'mismatch123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Create Demo Account/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/do not match/i);
  });

  it('supports AI Learning Advisor generation and Plan Review editing/reordering', async () => {
    renderAt('/advisor', true);
    fireEvent.change(screen.getByLabelText(/What do you want to learn/i), {
      target: { value: 'I want to learn DevOps and Docker pipelines.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Generate Mock Learning Plan/i }));

    await waitFor(() => {
      expect(screen.getByText(/Personalised DevOps & Cloud Delivery Plan/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Review & Customize Plan/i }));
    expect(screen.getByRole('heading', { name: /Learning Plan Review/i })).toBeInTheDocument();

    const newModInput = screen.getByPlaceholderText(/New module title/i);
    fireEvent.change(newModInput, { target: { value: 'Observability & Tracing' } });
    fireEvent.click(screen.getByRole('button', { name: /Add Module/i }));
    expect(screen.getByDisplayValue('Observability & Tracing')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Approve in Frontend Preview/i }));
    expect(screen.getByText(/Locally Approved \(Frontend Preview\)/i)).toBeInTheDocument();
  });

  it('filters Course Library, opens Course Details, and interacts with Learning Classroom', async () => {
    renderAt('/library', true);
    expect(screen.getByText(/Complete Python Development/i)).toBeInTheDocument();
    expect(screen.getByText(/FLM's AI Mastery/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Search courses/i), { target: { value: 'Playwright' } });
    expect(screen.getByText(/Playwright Automation Testing/i)).toBeInTheDocument();
    expect(screen.queryByText(/Complete Python Development/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /View Course/i }));
    expect(screen.getByRole('heading', { name: /Course Curriculum/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Enrol in Sample Course/i }));
    expect(screen.getByText(/Video Lesson Placeholder/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Mark Lesson Complete/i }));
    expect(screen.getByRole('button', { name: /Reopen Lesson/i })).toBeInTheDocument();
  });

  it('supports Notes search/creation, Progress overview, and Light/Dark theme switch', async () => {
    renderAt('/notes', true);
    fireEvent.click(screen.getByRole('button', { name: /New Note/i }));
    fireEvent.change(screen.getByLabelText(/Note Title/i), {
      target: { value: 'Vitest Verification Note' },
    });
    fireEvent.change(screen.getByLabelText(/Markdown Content/i), {
      target: { value: '- Verified interactive note creation.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Save Note/i }));
    expect(screen.getByText('Vitest Verification Note')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('link', { name: /Progress/i }));
    expect(screen.getByRole('heading', { name: /Progress & Learning Analytics/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('link', { name: /Profile & Settings/i }));
    fireEvent.click(screen.getByRole('button', { name: /^Dark$/i }));
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: /^Light$/i }));
    expect(document.documentElement.classList.contains('dark')).toBe(false);
  });

  it('filters My Learning enrolments and handles ApiClient HTTP/network errors cleanly', async () => {
    const { ApiClient, ApiError } = await import('../services/apiClient');

    renderAt('/my-learning', true);
    expect(screen.getByRole('heading', { name: /My Learning/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /Completed \(0\)/i }));
    expect(screen.getByText(/No enrolled courses in this view/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: /In Progress/i }));
    expect(screen.getByText(/Complete Python Development/i)).toBeInTheDocument();

    const client = new ApiClient('http://localhost:8000/api/v1', 200);
    const originalFetch = globalThis.fetch;
    globalThis.fetch = async () =>
      new Response(JSON.stringify({ detail: 'Unauthorized access' }), {
        status: 401,
        headers: { 'content-type': 'application/json' },
      });
    try {
      await expect(client.get('/me')).rejects.toThrow(ApiError);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});
