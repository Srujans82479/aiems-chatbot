import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ChatWidget } from '@/chatbot/ChatWidget';

describe('ChatWidget', () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it('shows AURA title with full form, streams response, hides technical tags, and shows clean source links', async () => {
    const encoder = new TextEncoder();
    const sseChunks = [
      `data: ${JSON.stringify({
        type: 'meta',
        mode: 'retrieval_only',
        grounded: true,
        session_id: 'test-session',
        interaction_id: 42,
        related_questions: ['What is the fee for engineering?', 'What is the CSE intake?'],
        sources: [
          {
            title: 'AIEMS Courses & Departments',
            source_file: 'courses_and_departments.txt',
            source_url: 'https://aiems.edu.in/admissions/',
            category: 'Academics',
            excerpt: 'AIEMS offers B.E. programs in CSE, AIML, ISE, ECE, Mechanical, and Civil.',
            score: 0.87,
          },
          {
            title: 'AIEMS Courses & Departments',
            source_file: 'courses_and_departments.txt',
            source_url: 'https://aiems.edu.in/admissions/',
            category: 'Academics',
            excerpt: 'Duplicate chunk from the same official page.',
            score: 0.81,
          },
        ],
      })}\n\n`,
      `data: ${JSON.stringify({
        type: 'token',
        content: 'AIEMS offers B.E., MBA, M.Tech, and Diploma programs.',
      })}\n\n`,
      `data: ${JSON.stringify({ type: 'done' })}\n\n`,
    ];

    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(
          JSON.stringify({
            status: 'ok',
            llm_provider: 'retrieval_only',
            embedding_model: 'sentence-transformers/all-MiniLM-L6-v2',
            indexed_chunks: 18,
            documents_count: 6,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.includes('/api/chat/stream')) {
        const stream = new ReadableStream({
          start(controller) {
            sseChunks.forEach((chunk) => controller.enqueue(encoder.encode(chunk)));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      if (url.includes('/api/feedback')) {
        return new Response(JSON.stringify({ status: 'saved' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    expect(
      screen.getByRole('dialog', { name: /AURA — AIEMS Unified Retrieval Assistant/i }),
    ).toBeInTheDocument();
    expect(screen.getByText('AIEMS Unified Retrieval Assistant')).toBeInTheDocument();
    expect(screen.queryByText(/chunks/i)).not.toBeInTheDocument();

    const input = screen.getByLabelText(/Ask AURA a question about AIEMS/i);
    await user.type(input, 'What courses are offered?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/AIEMS offers B\.E\., MBA, M\.Tech, and Diploma programs\./i),
      ).toBeInTheDocument();
    });

    // Technical internal badges & filenames should be hidden from normal users
    expect(screen.queryByText(/RAG Retrieval/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Verified Source/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/courses_and_departments\.txt/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/87%/)).not.toBeInTheDocument();

    // Related questions should appear right after AURA's reply
    expect(screen.getByText(/Related questions/i)).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'What is the fee for engineering?' }),
    ).toBeInTheDocument();

    // Expand clean deduplicated source link
    await user.click(screen.getByRole('button', { name: /^Source$/i }));
    expect(screen.getByText('AIEMS Courses & Departments')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Official page/i })).toHaveAttribute(
      'href',
      'https://aiems.edu.in/admissions/',
    );

    // Chats should not be persisted in localStorage
    expect(window.localStorage.getItem('aiems_chat_messages_v1')).toBeNull();

    // Submit positive feedback
    await user.click(screen.getByRole('button', { name: /Helpful response/i }));
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/feedback',
      expect.objectContaining({ method: 'POST' }),
    );
  });

  it('starts fresh after a page refresh (does not load old chats from localStorage)', async () => {
    window.localStorage.setItem(
      'aiems_chat_messages_v1',
      JSON.stringify([
        {
          id: 'old-1',
          role: 'user',
          content: 'Old message from before refresh',
          timestamp: '2026-01-01T00:00:00Z',
        },
      ]),
    );
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    expect(screen.queryByText('Old message from before refresh')).not.toBeInTheDocument();
    expect(window.localStorage.getItem('aiems_chat_messages_v1')).toBeNull();
  });

  it('shows a clean friendly error without internal jargon when offline', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Network down'));

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hostel fees?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(screen.getByText(/couldn't get a response right now/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/FastAPI/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/port 8000/i)).not.toBeInTheDocument();
  });

  it('clears conversation history when clear button is clicked', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));
    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hello AURA');
    await user.click(screen.getByRole('button', { name: /Send message/i }));
    expect(screen.getByText('Hello AURA')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Clear conversation/i }));
    expect(screen.queryByText('Hello AURA')).not.toBeInTheDocument();
    expect(screen.getByText(/Hi! I'm/i)).toBeInTheDocument();
  });

  it('supports KCET Rank Checker and graceful voice-input fallback', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));

    // Open KCET Rank Checker and verify input strips non-numeric characters
    await user.click(screen.getByRole('button', { name: /Try KCET Rank Checker/i }));
    expect(screen.getByRole('heading', { name: /KCET Rank Checker/i })).toBeInTheDocument();
    const rankInput = screen.getByLabelText(/Enter KCET rank/i);
    await user.type(rankInput, 'abc180000!@#');
    expect(rankInput).toHaveValue('180000');
    expect(screen.getAllByText(/Within reach/i).length).toBeGreaterThanOrEqual(4);

    // Switch to 2026 provisional R2 -> CSE (146,117) should be Above cutoff
    await user.click(screen.getByRole('button', { name: '2026' }));
    expect(screen.getAllByText(/Above cutoff/i).length).toBeGreaterThanOrEqual(2);

    // Voice recognition stays auto (no dropdown), while Reply language toggle lets users choose English or Kannada
    expect(screen.queryByLabelText(/Voice language/i)).not.toBeInTheDocument();
    expect(screen.getByRole('group', { name: /Reply language/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'ಕನ್ನಡ' }));
    expect(screen.getByRole('button', { name: 'ಕನ್ನಡ' })).toHaveAttribute('aria-pressed', 'true');
    await user.click(screen.getByRole('button', { name: /Start voice input/i }));
    expect(screen.getByText(/Voice input works in Chrome or Edge/i)).toBeInTheDocument();

    // Asking an unrelated question automatically closes the KCET Rank Checker
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hostel facilities?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));
    expect(screen.queryByRole('heading', { name: /KCET Rank Checker/i })).not.toBeInTheDocument();
  });

  it('auto-sends voice transcript with proper spacing and speaks error reasons clearly', async () => {
    const encoder = new TextEncoder();
    const instances: MockRecognition[] = [];

    class MockRecognition {
      lang = 'en-IN';
      continuous = false;
      interimResults = true;
      maxAlternatives = 1;
      onresult: ((e: { results: { length: number; [k: number]: { [j: number]: { transcript: string } } } }) => void) | null = null;
      onerror: ((e: { error?: string }) => void) | null = null;
      onend: (() => void) | null = null;
      start() {
        instances.push(this);
      }
      stop() {
        this.onend?.();
      }
      abort() {}
    }

    (window as unknown as { SpeechRecognition?: typeof MockRecognition }).SpeechRecognition =
      MockRecognition;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(JSON.stringify({ status: 'ok' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/api/chat/stream')) {
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({
                  type: 'meta',
                  mode: 'retrieval_only',
                  grounded: true,
                  session_id: 'voice-s',
                  interaction_id: 99,
                  sources: [],
                })}\n\n`,
              ),
            );
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({ type: 'token', content: 'The B.E. fee is Rs 1,21,610.' })}\n\n`,
              ),
            );
            controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: 'done' })}\n\n`));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);
    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));

    // Trigger voice input, simulate two separate Chrome segments lacking spaces
    await user.click(screen.getByRole('button', { name: /Start voice input/i }));
    expect(instances.length).toBeGreaterThanOrEqual(1);
    const first = instances[instances.length - 1];
    act(() => {
      first.onresult?.({
        results: {
          length: 2,
          0: { 0: { transcript: 'what is the' } },
          1: { 0: { transcript: 'fee for cse' } },
        },
      });
      first.onend?.();
    });

    // Properly spaced spoken query auto-sent and answered!
    await waitFor(() => {
      expect(screen.getByText('what is the fee for cse')).toBeInTheDocument();
      expect(screen.getByText('The B.E. fee is Rs 1,21,610.')).toBeInTheDocument();
    });

    // Simulate mic blocked error -> exact helpful message shown
    await user.click(screen.getByRole('button', { name: /Start voice input/i }));
    const second = instances[instances.length - 1];
    act(() => {
      second.onerror?.({ error: 'not-allowed' });
    });
    await waitFor(() => {
      expect(screen.getByText(/Microphone permission is blocked/i)).toBeInTheDocument();
    });

    delete (window as unknown as { SpeechRecognition?: typeof MockRecognition }).SpeechRecognition;
  });

  it('shows intro teaser bubble 3s after load for 5s and on hovering Ask AURA', async () => {
    vi.useFakeTimers();
    const { fireEvent } = await import('@testing-library/react');
    render(<ChatWidget />);

    // Hidden initially
    expect(screen.queryByText(/finds any AIEMS info in seconds/i)).not.toBeInTheDocument();

    // Appears right after 3 seconds
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(screen.getByText(/finds any AIEMS info in seconds/i)).toBeInTheDocument();

    // Still visible after 4.9s, then disappears at 5s
    act(() => {
      vi.advanceTimersByTime(4900);
    });
    expect(screen.getByText(/finds any AIEMS info in seconds/i)).toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(100);
    });
    expect(screen.queryByText(/finds any AIEMS info in seconds/i)).not.toBeInTheDocument();

    // Reappears immediately on hover and hides on mouse leave
    const launcher = screen.getByRole('button', { name: /^Ask AURA$/i });
    fireEvent.mouseEnter(launcher);
    expect(screen.getByText(/finds any AIEMS info in seconds/i)).toBeInTheDocument();
    fireEvent.mouseLeave(launcher);
    expect(screen.queryByText(/finds any AIEMS info in seconds/i)).not.toBeInTheDocument();

    vi.useRealTimers();
  });

  it('shows admission callback form on admission questions and submits name and contact number', async () => {
    const encoder = new TextEncoder();
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(JSON.stringify({ status: 'ok' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/api/chat/stream')) {
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({
                  type: 'meta',
                  mode: 'retrieval_only',
                  grounded: true,
                  session_id: 'adm-s1',
                  interaction_id: 77,
                  sources: [],
                })}\n\n`,
              ),
            );
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({ type: 'token', content: 'Admissions are open for B.E. and MBA.' })}\n\n`,
              ),
            );
            controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: 'done' })}\n\n`));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      if (url.includes('/api/enquiries')) {
        return new Response(
          JSON.stringify({
            id: 1,
            name: 'Kiran S',
            phone: '9876543210',
            question: 'How do I apply for admission?',
            created_at: '2026-12-26T14:40:00Z',
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        );
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(
      screen.getByLabelText(/Ask AURA a question about AIEMS/i),
      'How do I apply for admission?',
    );
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(screen.getByText(/Request an Admissions Callback/i)).toBeInTheDocument();
    });

    await user.type(screen.getByLabelText(/Your full name/i), 'Kiran S');
    await user.type(screen.getByLabelText(/Contact number/i), '9876543210');
    await user.click(screen.getByRole('button', { name: /Submit Details/i }));

    await waitFor(() => {
      expect(screen.getByText(/Your contact details have been saved/i)).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/enquiries',
      expect.objectContaining({ method: 'POST' }),
    );
  });

  it('ends chat with a thank you message and lets the user start a new chat', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));
    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hello');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await user.click(screen.getByRole('button', { name: /^End chat$/i }));
    expect(screen.getByText(/Thank you for chatting with AURA/i)).toBeInTheDocument();
    expect(screen.getByText(/This conversation has ended/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^Start New Chat$/i }));
    expect(screen.queryByText(/Thank you for chatting with AURA/i)).not.toBeInTheDocument();
    expect(screen.getByLabelText(/Ask AURA a question about AIEMS/i)).toBeInTheDocument();
  });

  it('expands smoothly from Ask AURA and collapses back before unmounting', async () => {
    vi.useFakeTimers();
    const { fireEvent } = await import('@testing-library/react');
    render(<ChatWidget />);

    fireEvent.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    const dialog = screen.getByRole('dialog', {
      name: /AURA — AIEMS Unified Retrieval Assistant/i,
    });
    expect(dialog).toHaveClass('aura-panel-open');

    fireEvent.click(screen.getByRole('button', { name: /Close AURA assistant/i }));
    expect(dialog).toHaveClass('aura-panel-close');

    act(() => {
      vi.advanceTimersByTime(220);
    });
    expect(
      screen.queryByRole('dialog', { name: /AURA — AIEMS Unified Retrieval Assistant/i }),
    ).not.toBeInTheDocument();

    vi.useRealTimers();
  });

  it('supports Escape close, Retry on error, dislike reason feedback, and End Chat actions', async () => {
    const encoder = new TextEncoder();
    let chatCalls = 0;
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(JSON.stringify({ status: 'ok' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/api/chat/stream')) {
        chatCalls += 1;
        if (chatCalls === 1) {
          throw new Error('Temporary failure');
        }
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({
                  type: 'meta',
                  mode: 'retrieval_only',
                  grounded: true,
                  session_id: 'ess-s1',
                  interaction_id: 123,
                  sources: [],
                })}\n\n`,
              ),
            );
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({ type: 'token', content: 'AIEMS is located in Bidadi.' })}\n\n`,
              ),
            );
            controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: 'done' })}\n\n`));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      if (url.includes('/api/feedback')) {
        return new Response(JSON.stringify({ status: 'saved' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Where is AIEMS?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /^Retry$/i })).toBeInTheDocument();
    });
    expect(screen.getByRole('link', { name: /Call Admissions/i })).toHaveAttribute(
      'href',
      'tel:+919036568150',
    );

    // Retry re-sends cleanly and succeeds
    await user.click(screen.getByRole('button', { name: /^Retry$/i }));
    await waitFor(() => {
      expect(screen.getByText('AIEMS is located in Bidadi.')).toBeInTheDocument();
    });

    // Thumbs-down opens quick reason picker and posts comment
    await user.click(screen.getByRole('button', { name: /Not helpful/i }));
    await user.click(screen.getByRole('button', { name: /^Outdated$/i }));
    expect(screen.getByText(/noted as/i)).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/feedback',
      expect.objectContaining({
        method: 'POST',
        body: expect.stringContaining('"comment":"Outdated"'),
      }),
    );

    // End Chat offers Save Chat + Call/Email handoff
    await user.click(screen.getByRole('button', { name: /^End chat$/i }));
    expect(screen.getByRole('button', { name: /Save Chat/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Call Admissions/i })).toBeInTheDocument();

    // Pressing Escape starts collapse
    await user.keyboard('{Escape}');
    expect(
      screen.getByRole('dialog', { name: /AURA — AIEMS Unified Retrieval Assistant/i }),
    ).toHaveClass('aura-panel-close');
  });

  it('prevents wheel scrolling inside the chatbot from chaining to the homepage', async () => {
    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    const dialog = screen.getByRole('dialog', {
      name: /AURA — AIEMS Unified Retrieval Assistant/i,
    });

    const wheelEvent = new WheelEvent('wheel', { deltaY: 120, bubbles: true, cancelable: true });
    dialog.dispatchEvent(wheelEvent);
    expect(wheelEvent.defaultPrevented).toBe(true);
  });

  it('applies readable Kannada font styling and spaces mixed English-Kannada text', async () => {
    const encoder = new TextEncoder();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(JSON.stringify({ status: 'ok' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/api/chat/stream')) {
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({
                  type: 'meta',
                  mode: 'retrieval_only',
                  grounded: true,
                  session_id: 'kn-s1',
                  interaction_id: 501,
                  sources: [],
                })}\n\n`,
              ),
            );
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({ type: 'token', content: 'MBAವಿಭಾಗಕ್ಕೆ ಸ್ವಾಗತ.' })}\n\n`,
              ),
            );
            controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: 'done' })}\n\n`));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);
    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'MBA shulka?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(screen.getByText('MBA ವಿಭಾಗಕ್ಕೆ ಸ್ವಾಗತ.')).toBeInTheDocument();
    });
    expect(screen.getByText('MBA ವಿಭಾಗಕ್ಕೆ ಸ್ವಾಗತ.').closest('[lang="kn"]')).toHaveClass('aura-kn');
  });

  it('auto-expands after the 2nd question and returns to compact view without closing when idle', async () => {
    vi.useFakeTimers();
    const { fireEvent } = await import('@testing-library/react');
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));

    render(<ChatWidget />);
    fireEvent.click(screen.getByRole('button', { name: /^Ask AURA$/i }));

    const dialog = screen.getByRole('dialog', {
      name: /AURA — AIEMS Unified Retrieval Assistant/i,
    });
    const input = screen.getByLabelText(/Ask AURA a question about AIEMS/i);
    const sendBtn = screen.getByRole('button', { name: /Send message/i });

    // Starts compact
    expect(dialog).toHaveClass('max-w-[404px]');

    // Question 1 -> stays compact
    fireEvent.change(input, { target: { value: 'First question' } });
    await act(async () => {
      fireEvent.click(sendBtn);
      await Promise.resolve();
    });
    expect(dialog).toHaveClass('max-w-[404px]');

    // Question 2 -> auto-expands
    fireEvent.change(input, { target: { value: 'Second question' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /Send message/i }));
      await Promise.resolve();
    });
    expect(dialog).toHaveClass('max-w-[540px]');

    // Activity at 15s resets idle timer -> still expanded at 25s
    act(() => {
      vi.advanceTimersByTime(15000);
      fireEvent.keyDown(dialog, { key: 'ArrowDown' });
      vi.advanceTimersByTime(15000);
    });
    expect(dialog).toHaveClass('max-w-[540px]');

    // After full 25s idle -> returns to compact, dialog stays OPEN
    act(() => {
      vi.advanceTimersByTime(10000);
    });
    expect(dialog).toBeInTheDocument();
    expect(dialog).toHaveClass('max-w-[404px]');

    vi.useRealTimers();
  });

  it('asks "Anything else I can help you with?" after every 2 answered questions', async () => {
    const encoder = new TextEncoder();
    let count = 0;
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(JSON.stringify({ status: 'ok' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/api/chat/stream')) {
        count += 1;
        const text = `Answer number ${count}.`;
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({
                  type: 'meta',
                  mode: 'retrieval_only',
                  grounded: true,
                  session_id: 'fu-s1',
                  interaction_id: 600 + count,
                  related_questions: ['What about hostel fees?'],
                  sources: [],
                })}\n\n`,
              ),
            );
            controller.enqueue(
              encoder.encode(`data: ${JSON.stringify({ type: 'token', content: text })}\n\n`),
            );
            controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: 'done' })}\n\n`));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);
    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));

    // After Q1: hidden
    const input = screen.getByLabelText(/Ask AURA a question about AIEMS/i);
    await user.type(input, 'Question one');
    await user.click(screen.getByRole('button', { name: /Send message/i }));
    await waitFor(() => expect(screen.getByText('Answer number 1.')).toBeInTheDocument());
    expect(screen.queryByText(/Anything else I can help you with/i)).not.toBeInTheDocument();

    // After Q2: appears as a dialogue BEFORE Related questions, and "No, end chat" transitions to Thank You
    await user.type(input, 'Question two');
    await user.click(screen.getByRole('button', { name: /Send message/i }));
    await waitFor(() => expect(screen.getByText('Answer number 2.')).toBeInTheDocument());
    const followUp = screen.getByRole('region', { name: /Follow-up check/i });
    const related = screen.getByText(/Related questions/i);
    expect(followUp).toHaveTextContent(/Anything else I can help you with/i);
    expect(
      Boolean(followUp.compareDocumentPosition(related) & Node.DOCUMENT_POSITION_FOLLOWING),
    ).toBe(true);

    await user.click(screen.getByRole('button', { name: /No, end chat/i }));
    expect(screen.getByText(/Thank you for chatting with AURA/i)).toBeInTheDocument();
  });
});
