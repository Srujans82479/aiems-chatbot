import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AdminPanel } from '@/chatbot/AdminPanel';

describe('AURA AdminPanel', () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    vi.restoreAllMocks();
  });

  it('logs in, lists documents, opens inline editor, and saves changes', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? 'GET';

      if (url.endsWith('/api/admin/login') && method === 'POST') {
        return new Response(
          JSON.stringify({ token: 'tok-123', username: 'admin', expires_at: 9999999999 }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/api/admin/documents') && method === 'GET') {
        return new Response(
          JSON.stringify([
            {
              id: 1,
              filename: 'library.txt',
              title: 'Central Library',
              category: 'Library',
              source_url: 'https://aiems.edu.in/library/',
              chunk_count: 2,
              updated_at: '2026-12-19T10:00:00Z',
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/api/admin/documents/library.txt') && method === 'GET') {
        return new Response(
          JSON.stringify({
            filename: 'library.txt',
            title: 'Central Library',
            category: 'Library',
            source_url: 'https://aiems.edu.in/library/',
            content: 'Library timings: 9 am to 7 pm.',
            editable: true,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/api/admin/documents/library.txt') && method === 'PUT') {
        return new Response(
          JSON.stringify({
            status: 'updated_and_indexed',
            documents_indexed: 8,
            chunks_indexed: 40,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      throw new Error(`Unexpected call: ${method} ${url}`);
    });

    const onUpdated = vi.fn();
    const user = userEvent.setup();
    render(<AdminPanel onBackToChat={vi.fn()} onKnowledgeUpdated={onUpdated} />);

    // Login screen shown
    expect(screen.getByText('AURA Admin Login')).toBeInTheDocument();
    await user.type(screen.getByLabelText('Admin Password'), 'secret-pass');
    await user.click(screen.getByRole('button', { name: /Sign In to Manage AURA/i }));

    // Dashboard loads
    await waitFor(() => {
      expect(screen.getByText('Central Library')).toBeInTheDocument();
    });

    // Edit document inline
    await user.click(screen.getByRole('button', { name: /Edit Central Library/i }));
    await waitFor(() => {
      expect(screen.getByText('Edit: library.txt')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Save & Re-index/i }));
    await waitFor(() => {
      expect(onUpdated).toHaveBeenCalledTimes(1);
      expect(screen.getByText(/Saved & re-indexed/i)).toBeInTheDocument();
    });
  });

  it('shows clear error on invalid password', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Incorrect admin username or password.' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const user = userEvent.setup();
    render(<AdminPanel onBackToChat={vi.fn()} onKnowledgeUpdated={vi.fn()} />);

    await user.type(screen.getByLabelText('Admin Password'), 'wrong');
    await user.click(screen.getByRole('button', { name: /Sign In to Manage AURA/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/Incorrect admin username or password/i);
    });
  });

  it('shows Analytics tab and lets admin fix an unanswered question via Q&A Bank', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? 'GET';

      if (url.endsWith('/api/admin/login') && method === 'POST') {
        return new Response(
          JSON.stringify({ token: 'tok-999', username: 'admin', expires_at: 9999999999 }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/api/admin/documents') && method === 'GET') {
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.endsWith('/api/admin/analytics') && method === 'GET') {
        return new Response(
          JSON.stringify({
            total_chats: 5,
            grounded_count: 4,
            fallback_count: 1,
            feedback_up: 3,
            feedback_down: 1,
            custom_qa_count: 0,
            top_questions: [{ question: 'B.e details?', count: 3 }],
            unanswered_questions: [{ question: 'hostel mess fee?', count: 1 }],
            recent_feedback: [
              {
                question: 'MBA fees?',
                comment: 'Outdated',
                created_at: '2026-12-26T09:50:00Z',
              },
            ],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/api/admin/qa') && method === 'POST') {
        return new Response(
          JSON.stringify({
            id: 1,
            question_triggers: 'hostel mess fee?',
            answer: 'Contact hostel warden for current mess fee.',
            category: 'General',
            source_url: 'https://aiems.edu.in/',
            updated_at: '2026-12-26T10:00:00Z',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/api/admin/qa') && method === 'GET') {
        return new Response(
          JSON.stringify([
            {
              id: 1,
              question_triggers: 'hostel mess fee?',
              answer: 'Contact hostel warden for current mess fee.',
              category: 'General',
              source_url: 'https://aiems.edu.in/',
              updated_at: '2026-12-26T10:00:00Z',
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      throw new Error(`Unexpected call: ${method} ${url}`);
    });

    const user = userEvent.setup();
    render(<AdminPanel onBackToChat={vi.fn()} onKnowledgeUpdated={vi.fn()} />);

    await user.type(screen.getByLabelText('Admin Password'), 'secret-pass');
    await user.click(screen.getByRole('button', { name: /Sign In to Manage AURA/i }));

    await waitFor(() => expect(screen.getByRole('button', { name: /Analytics/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Analytics/i }));

    await waitFor(() => {
      expect(screen.getByText('hostel mess fee?')).toBeInTheDocument();
      expect(screen.getByText('80% answered')).toBeInTheDocument();
      expect(screen.getByText(/Dislike Feedback Reasons/i)).toBeInTheDocument();
      expect(screen.getByText('Outdated')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Add Answer/i }));
    expect(screen.getByRole('button', { name: /Polish with AI/i })).toBeInTheDocument();
    expect(
      screen.getByLabelText(/Auto-format wording into a clean student-friendly reply/i),
    ).toBeChecked();
    await user.type(
      screen.getByPlaceholderText(/Write rough notes/i),
      'Contact hostel warden for current mess fee.',
    );
    await user.click(screen.getByRole('button', { name: /Save Q&A/i }));

    await waitFor(() => {
      expect(screen.getByText(/Custom Q&A.*saved/i)).toBeInTheDocument();
    });
  });
});
