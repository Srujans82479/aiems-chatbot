import { useCallback, useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import {
  ArrowLeft,
  BarChart3,
  CheckCircle2,
  Download,
  Eye,
  EyeOff,
  FileText,
  Globe,
  HelpCircle,
  Lock,
  LogOut,
  Pencil,
  PhoneCall,
  Plus,
  RefreshCw,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  Upload,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  adminLogin,
  deleteAdminDocument,
  deleteAdminEnquiry,
  deleteCustomQA,
  fetchAdminAnalytics,
  listAdminDocuments,
  listAdminEnquiries,
  listCustomQA,
  polishCustomQA,
  readAdminDocument,
  reindexAdminKnowledgeBase,
  saveAdminNote,
  saveCustomQA,
  syncOfficialWebsite,
  uploadAdminFile,
  type AdminAnalytics,
  type AdminDocument,
  type AdmissionEnquiryItem,
  type CustomQAItem,
} from '@/chatbot/chatApi';

const SESSION_TOKEN_KEY = 'aura_admin_token_v1';
const SESSION_USER_KEY = 'aura_admin_user_v1';

const CATEGORIES = [
  'College Information',
  'Academics',
  'Admissions',
  'Fees & Scholarships',
  'Hostel',
  'Library',
  'Transportation',
  'Placements',
  'Events & Circulars',
  'Contact',
  'General',
];

interface AdminPanelProps {
  onBackToChat: () => void;
  onKnowledgeUpdated: () => void;
}

type EditorState = {
  mode: 'create' | 'edit';
  filename?: string;
  title: string;
  category: string;
  source_url: string;
  content: string;
};

export function AdminPanel({ onBackToChat, onKnowledgeUpdated }: AdminPanelProps) {
  const [token, setToken] = useState<string | null>(() => {
    try {
      return window.sessionStorage.getItem(SESSION_TOKEN_KEY);
    } catch {
      return null;
    }
  });
  const [adminUser, setAdminUser] = useState<string | null>(() => {
    try {
      return window.sessionStorage.getItem(SESSION_USER_KEY);
    } catch {
      return null;
    }
  });

  // Login state
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  // Dashboard state
  const [activeTab, setActiveTab] = useState<'docs' | 'analytics' | 'qa' | 'leads'>('docs');
  const [docs, setDocs] = useState<AdminDocument[]>([]);
  const [analytics, setAnalytics] = useState<AdminAnalytics | null>(null);
  const [qaItems, setQaItems] = useState<CustomQAItem[]>([]);
  const [enquiries, setEnquiries] = useState<AdmissionEnquiryItem[]>([]);
  const [qaEditor, setQaEditor] = useState<{
    editId?: number;
    question_triggers: string;
    answer: string;
    category: string;
    source_url: string;
    auto_format?: boolean;
  } | null>(null);
  const [polishingQA, setPolishingQA] = useState(false);
  const [editor, setEditor] = useState<EditorState | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const clearSession = useCallback(() => {
    setToken(null);
    setAdminUser(null);
    setDocs([]);
    setAnalytics(null);
    setQaItems([]);
    setEnquiries([]);
    setQaEditor(null);
    setEditor(null);
    try {
      window.sessionStorage.removeItem(SESSION_TOKEN_KEY);
      window.sessionStorage.removeItem(SESSION_USER_KEY);
    } catch {
      // Ignore
    }
  }, []);

  const loadDocuments = useCallback(
    async (activeToken: string) => {
      setBusy(true);
      setError(null);
      try {
        const list = await listAdminDocuments(activeToken);
        setDocs(list);
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Could not load documents.';
        if (msg.toLowerCase().includes('log in') || msg.toLowerCase().includes('expired')) {
          clearSession();
        }
        setError(msg);
      } finally {
        setBusy(false);
      }
    },
    [clearSession],
  );

  const loadAnalytics = useCallback(async (activeToken: string) => {
    setBusy(true);
    setError(null);
    try {
      const data = await fetchAdminAnalytics(activeToken);
      setAnalytics(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load analytics.');
    } finally {
      setBusy(false);
    }
  }, []);

  const loadQA = useCallback(async (activeToken: string) => {
    setBusy(true);
    setError(null);
    try {
      const items = await listCustomQA(activeToken);
      setQaItems(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load Q&A entries.');
    } finally {
      setBusy(false);
    }
  }, []);

  const loadEnquiries = useCallback(async (activeToken: string) => {
    setBusy(true);
    setError(null);
    try {
      const items = await listAdminEnquiries(activeToken);
      setEnquiries(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load enquiries.');
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    if (!token) return;
    if (activeTab === 'docs') void loadDocuments(token);
    else if (activeTab === 'analytics') void loadAnalytics(token);
    else if (activeTab === 'qa') void loadQA(token);
    else void loadEnquiries(token);
  }, [token, activeTab, loadDocuments, loadAnalytics, loadQA, loadEnquiries]);

  const showSuccess = (msg: string) => {
    setNotice(msg);
    setError(null);
    window.setTimeout(() => setNotice(null), 4000);
  };

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password) return;
    setBusy(true);
    setError(null);
    try {
      const result = await adminLogin(username.trim(), password);
      setToken(result.token);
      setAdminUser(result.username);
      setPassword('');
      try {
        window.sessionStorage.setItem(SESSION_TOKEN_KEY, result.token);
        window.sessionStorage.setItem(SESSION_USER_KEY, result.username);
      } catch {
        // Ignore
      }
      showSuccess(`Signed in as ${result.username}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleStartCreate = () => {
    setError(null);
    setEditor({
      mode: 'create',
      title: '',
      category: 'General',
      source_url: 'https://aiems.edu.in/',
      content: '',
    });
  };

  const handleStartEdit = async (filename: string) => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const detail = await readAdminDocument(token, filename);
      if (!detail.editable) {
        setError('PDF files cannot be edited inline. Upload a new PDF to replace it.');
        return;
      }
      setEditor({
        mode: 'edit',
        filename: detail.filename,
        title: detail.title,
        category: detail.category,
        source_url: detail.source_url ?? '',
        content: detail.content,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open document.');
    } finally {
      setBusy(false);
    }
  };

  const handleSaveEditor = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || !editor) return;
    setBusy(true);
    setError(null);
    try {
      const res = await saveAdminNote(
        token,
        {
          filename: editor.filename,
          title: editor.title.trim(),
          category: editor.category.trim() || 'General',
          source_url: editor.source_url.trim() || undefined,
          content: editor.content.trim(),
        },
        editor.mode === 'edit',
      );
      setEditor(null);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Saved & re-indexed (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save information.');
    } finally {
      setBusy(false);
    }
  };

  const handleUploadChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file || !token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await uploadAdminFile(token, file);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Uploaded ${file.name} (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (filename: string) => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await deleteAdminDocument(token, filename);
      setConfirmDelete(null);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Deleted ${filename} (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete document.');
    } finally {
      setBusy(false);
    }
  };

  const handleReindex = async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await reindexAdminKnowledgeBase(token);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Re-indexed cleanly (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Re-index failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleSyncOfficialSite = async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await syncOfficialWebsite(token);
      await loadDocuments(token);
      onKnowledgeUpdated();
      if (res.pages_fetched === 0) {
        setError('Could not reach aiems.edu.in right now. Previous data was kept safely.');
      } else if (res.changed) {
        showSuccess(
          `Synced ${res.pages_fetched}/${res.pages_checked} pages & updated index (${res.documents_indexed} docs).`,
        );
      } else {
        showSuccess(
          `Official site already up to date (${res.pages_fetched}/${res.pages_checked} pages checked).`,
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Website sync failed.');
    } finally {
      setBusy(false);
    }
  };

  const handlePolishQA = async () => {
    if (!token || !qaEditor || qaEditor.answer.trim().length < 2) return;
    setPolishingQA(true);
    setError(null);
    try {
      const res = await polishCustomQA(token, {
        question_triggers: qaEditor.question_triggers.trim(),
        answer: qaEditor.answer.trim(),
      });
      setQaEditor((prev) =>
        prev ? { ...prev, answer: res.polished_answer, auto_format: false } : prev,
      );
      showSuccess(
        res.used_ai
          ? 'Answer polished with AI — review and click Save Q&A.'
          : 'Answer formatted cleanly — review and click Save Q&A.',
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not polish answer.');
    } finally {
      setPolishingQA(false);
    }
  };

  const handleSaveQA = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || !qaEditor) return;
    setBusy(true);
    setError(null);
    try {
      await saveCustomQA(
        token,
        {
          question_triggers: qaEditor.question_triggers.trim(),
          answer: qaEditor.answer.trim(),
          category: qaEditor.category.trim() || 'General',
          source_url: qaEditor.source_url.trim() || undefined,
          auto_format: qaEditor.auto_format ?? true,
        },
        qaEditor.editId,
      );
      setQaEditor(null);
      await loadQA(token);
      onKnowledgeUpdated();
      showSuccess(
        (qaEditor.auto_format ?? true)
          ? 'Custom Q&A polished & saved — AURA answers this immediately!'
          : 'Custom Q&A saved — AURA answers this immediately!',
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save Q&A entry.');
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteQA = async (id: number) => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      await deleteCustomQA(token, id);
      await loadQA(token);
      showSuccess('Deleted custom Q&A entry.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete Q&A entry.');
    } finally {
      setBusy(false);
    }
  };

  /* ── View 1: Friendly Admin Login ────────────────────────────────────────── */
  if (!token) {
    return (
      <div className="aura-scroll flex flex-1 flex-col justify-between overflow-y-auto bg-[#faf9f7] p-4">
        <div className="space-y-4">
          <button
            type="button"
            onClick={onBackToChat}
            className="inline-flex items-center gap-1.5 text-[11.5px] font-medium text-[#4c5769] transition-colors hover:text-[#192f59]"
          >
            <ArrowLeft className="h-3.5 w-3.5" strokeWidth={1.6} />
            <span>Back to AURA Chat</span>
          </button>

          <div className="rounded-[6px] border border-[#dce0e7] bg-white p-4">
            <div className="mb-3.5 flex items-center gap-2.5 border-b border-[#eceef2] pb-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-[4px] bg-[#192f59] text-white">
                <Lock className="h-3.5 w-3.5" strokeWidth={1.6} aria-hidden="true" />
              </div>
              <div>
                <h3
                  className="text-[15px] leading-tight font-semibold text-[#192f59]"
                  style={{ fontFamily: 'var(--font-aura-serif)' }}
                >
                  AURA Admin Login
                </h3>
                <p className="mt-0.5 text-[11px] text-[#647084]">
                  Update college info &amp; upload PDFs securely
                </p>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className="mb-3 rounded-[4px] border border-[#e6c4c2] bg-[#fdf5f4] px-3 py-2 text-[11.5px] text-[#7c2520]"
              >
                {error}
              </div>
            )}

            <form onSubmit={(e) => void handleLogin(e)} className="space-y-3">
              <div>
                <label
                  htmlFor="aura-admin-user"
                  className="mb-1 block text-[11px] font-medium text-[#3b4557]"
                >
                  Admin Username
                </label>
                <input
                  id="aura-admin-user"
                  type="text"
                  autoComplete="username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="h-9 w-full rounded-[4px] border border-[#cfd5df] bg-[#faf9f7] px-3 text-[13px] text-[#1c2533] focus:border-[#192f59] focus:bg-white focus:outline-none"
                  required
                />
              </div>

              <div>
                <label
                  htmlFor="aura-admin-pass"
                  className="mb-1 block text-[11px] font-medium text-[#3b4557]"
                >
                  Admin Password
                </label>
                <div className="relative">
                  <input
                    id="aura-admin-pass"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter admin password"
                    className="h-9 w-full rounded-[4px] border border-[#cfd5df] bg-[#faf9f7] pr-9 pl-3 text-[13px] text-[#1c2533] placeholder:text-[#8c95a6] focus:border-[#192f59] focus:bg-white focus:outline-none"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute top-1/2 right-2.5 -translate-y-1/2 text-[#8a94a6] hover:text-[#192f59]"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" strokeWidth={1.6} /> : <Eye className="h-4 w-4" strokeWidth={1.6} />}
                  </button>
                </div>
              </div>

              <Button type="submit" disabled={busy} className="w-full rounded-[4px]" variant="default">
                {busy ? 'Signing in...' : 'Sign In to Manage AURA'}
              </Button>
            </form>
          </div>
        </div>

        <p className="mt-4 text-center text-[10.5px] leading-relaxed text-[#647084]">
          Credentials are verified strictly on the FastAPI backend via{' '}
          <code className="rounded-[3px] bg-[#eceef2] px-1 py-0.5 text-[10px] text-[#2b3648]">backend/.env</code>.
          Only authorized college staff should manage AURA&apos;s knowledge base.
        </p>
      </div>
    );
  }

  /* ── View 2: Inline Create / Edit Form ───────────────────────────────────── */
  if (editor) {
    return (
      <div className="aura-scroll overscroll-contain flex flex-1 flex-col overflow-y-auto bg-[#faf9f7] p-3.5">
        <button
          type="button"
          onClick={() => setEditor(null)}
          className="mb-2.5 inline-flex w-fit items-center gap-1.5 text-xs font-semibold text-[#192f59] hover:text-[#f36b3b]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to Documents</span>
        </button>

        <form
          onSubmit={(e) => void handleSaveEditor(e)}
          className="flex flex-1 flex-col gap-2.5 rounded-[6px] border border-[#dce0e7] bg-white p-3.5 shadow-xs"
        >
          <h3 className="text-sm font-bold text-[#192f59]">
            {editor.mode === 'edit' ? `Edit: ${editor.filename}` : 'Add New AIEMS Information'}
          </h3>

          {error && (
            <div className="rounded-[4px] border border-[#e6c4c2] bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
              {error}
            </div>
          )}

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-700">Title</label>
            <input
              type="text"
              value={editor.title}
              onChange={(e) => setEditor({ ...editor, title: e.target.value })}
              placeholder="e.g. Updated Exam Schedule 2026"
              className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-slate-50 px-2.5 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              required
              minLength={2}
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-700">
                Category
              </label>
              <select
                value={editor.category}
                onChange={(e) => setEditor({ ...editor, category: e.target.value })}
                className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-slate-50 px-2 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-700">
                Official URL
              </label>
              <input
                type="url"
                value={editor.source_url}
                onChange={(e) => setEditor({ ...editor, source_url: e.target.value })}
                placeholder="https://aiems.edu.in/..."
                className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-slate-50 px-2.5 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-1 flex-col">
            <label className="mb-1 block text-[11px] font-semibold text-slate-700">
              Information Content (plain text)
            </label>
            <textarea
              value={editor.content}
              onChange={(e) => setEditor({ ...editor, content: e.target.value })}
              placeholder="Write verified AIEMS details here. AURA will automatically split, embed, and answer from this right after saving."
              className="min-h-[150px] flex-1 resize-y rounded-[4px] border border-[#cfd5df] bg-slate-50 p-2.5 text-xs leading-relaxed text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              required
              minLength={10}
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-1">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setEditor(null)}
              disabled={busy}
            >
              Cancel
            </Button>
            <Button type="submit" variant="green" size="sm" disabled={busy}>
              {busy ? 'Saving & Indexing...' : 'Save & Re-index'}
            </Button>
          </div>
        </form>
      </div>
    );
  }

  /* ── View 2B: Custom Q&A Editor Form ────────────────────────────────────── */
  if (qaEditor) {
    return (
      <div className="aura-scroll overscroll-contain flex flex-1 flex-col overflow-y-auto bg-[#faf9f7] p-3.5">
        <button
          type="button"
          onClick={() => setQaEditor(null)}
          className="mb-2.5 inline-flex w-fit items-center gap-1.5 text-xs font-semibold text-[#192f59] hover:text-[#f36b3b]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back</span>
        </button>
        <form
          onSubmit={(e) => void handleSaveQA(e)}
          className="flex flex-1 flex-col gap-2.5 rounded-[6px] border border-[#dce0e7] bg-white p-3.5 shadow-xs"
        >
          <h3 className="text-sm font-bold text-[#192f59]">
            {qaEditor.editId ? 'Edit Custom Q&A' : 'Add Instant Q&A Answer'}
          </h3>
          {error && (
            <div className="rounded-[4px] border border-[#e6c4c2] bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
              {error}
            </div>
          )}
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-700">
              Question phrases (comma-separated)
            </label>
            <input
              type="text"
              value={qaEditor.question_triggers}
              onChange={(e) => setQaEditor({ ...qaEditor, question_triggers: e.target.value })}
              placeholder="e.g. hostel fee, mess fee, hostel cost"
              className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-slate-50 px-2.5 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              required
              minLength={2}
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-700">Category</label>
              <select
                value={qaEditor.category}
                onChange={(e) => setQaEditor({ ...qaEditor, category: e.target.value })}
                className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-slate-50 px-2 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-700">Official URL</label>
              <input
                type="url"
                value={qaEditor.source_url}
                onChange={(e) => setQaEditor({ ...qaEditor, source_url: e.target.value })}
                placeholder="https://aiems.edu.in/"
                className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-slate-50 px-2.5 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              />
            </div>
          </div>
          <div className="flex flex-1 flex-col">
            <div className="mb-1 flex items-center justify-between gap-2">
              <label className="block text-[11px] font-semibold text-slate-700">Answer</label>
              <button
                type="button"
                onClick={() => void handlePolishQA()}
                disabled={busy || polishingQA || qaEditor.answer.trim().length < 2}
                className="inline-flex items-center gap-1 rounded-[4px] border border-[#cfd5df] bg-white px-2 py-0.5 text-[10px] font-semibold text-[#192f59] transition-colors hover:border-[#192f59] hover:bg-[#eef1f6] disabled:opacity-50"
              >
                <Sparkles className="h-3 w-3" strokeWidth={1.7} />
                <span>{polishingQA ? 'Polishing...' : 'Polish with AI'}</span>
              </button>
            </div>
            <textarea
              value={qaEditor.answer}
              onChange={(e) => setQaEditor({ ...qaEditor, answer: e.target.value })}
              placeholder="Write rough notes — AURA polishes wording & bullets while keeping every fact exact."
              className="min-h-[120px] flex-1 resize-y rounded-[4px] border border-[#cfd5df] bg-slate-50 p-2.5 text-xs leading-relaxed text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              required
              minLength={2}
            />
            <label className="mt-1.5 inline-flex cursor-pointer items-center gap-1.5 text-[10.5px] text-[#5b6472]">
              <input
                type="checkbox"
                checked={qaEditor.auto_format ?? true}
                onChange={(e) => setQaEditor({ ...qaEditor, auto_format: e.target.checked })}
                className="h-3.5 w-3.5 rounded border-[#cfd5df] accent-[#192f59]"
              />
              <span>Auto-format wording into a clean student-friendly reply on save</span>
            </label>
          </div>
          <div className="flex items-center justify-end gap-2 pt-1">
            <Button type="button" variant="outline" size="sm" onClick={() => setQaEditor(null)} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" variant="green" size="sm" disabled={busy}>
              {busy ? 'Saving...' : 'Save Q&A'}
            </Button>
          </div>
        </form>
      </div>
    );
  }

  /* ── View 3: Friendly Knowledge-Base Dashboard ───────────────────────────── */
  const totalChunks = docs.reduce((sum, d) => sum + d.chunk_count, 0);

  return (
    <div className="aura-scroll flex flex-1 flex-col overflow-hidden bg-[#faf9f7]">
      {/* Top toolbar */}
      <div className="border-b border-[#dde1e8] bg-white px-3.5 py-2.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onBackToChat}
              className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] font-semibold text-[#192f59] hover:bg-slate-100"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Chat</span>
            </button>
            <span className="text-[11px] text-slate-400">|</span>
            <span className="text-[11px] font-semibold text-[#192f59]">
              {docs.length} docs · {totalChunks} chunks
            </span>
          </div>
          <button
            type="button"
            onClick={clearSession}
            title={`Log out (${adminUser ?? 'admin'})`}
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-slate-600 hover:bg-red-50 hover:text-red-700"
          >
            <LogOut className="h-3 w-3" />
            <span>Logout</span>
          </button>
        </div>

        {/* Admin section tabs */}
        <div className="mt-2 grid grid-cols-4 gap-0.5 rounded-[4px] border border-[#dce0e7] bg-[#f4f3f0] p-0.5 text-[10.5px] font-medium">
          <button
            type="button"
            onClick={() => setActiveTab('docs')}
            className={`inline-flex items-center justify-center gap-1 rounded-[3px] py-1.5 transition-colors ${
              activeTab === 'docs' ? 'bg-white text-[#192f59] shadow-[0_1px_2px_rgba(25,47,89,0.08)]' : 'text-[#5b6472] hover:text-[#192f59]'
            }`}
          >
            <FileText className="h-3 w-3" strokeWidth={1.6} />
            Docs
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('analytics')}
            className={`inline-flex items-center justify-center gap-1 rounded-[3px] py-1.5 transition-colors ${
              activeTab === 'analytics' ? 'bg-white text-[#192f59] shadow-[0_1px_2px_rgba(25,47,89,0.08)]' : 'text-[#5b6472] hover:text-[#192f59]'
            }`}
          >
            <BarChart3 className="h-3 w-3" strokeWidth={1.6} />
            Analytics
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('qa')}
            className={`inline-flex items-center justify-center gap-1 rounded-[3px] py-1.5 transition-colors ${
              activeTab === 'qa' ? 'bg-white text-[#192f59] shadow-[0_1px_2px_rgba(25,47,89,0.08)]' : 'text-[#5b6472] hover:text-[#192f59]'
            }`}
          >
            <HelpCircle className="h-3 w-3" strokeWidth={1.6} />
            Q&amp;A
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('leads')}
            className={`inline-flex items-center justify-center gap-1 rounded-[3px] py-1.5 transition-colors ${
              activeTab === 'leads' ? 'bg-white text-[#192f59] shadow-[0_1px_2px_rgba(25,47,89,0.08)]' : 'text-[#5b6472] hover:text-[#192f59]'
            }`}
          >
            <PhoneCall className="h-3 w-3" strokeWidth={1.6} />
            Leads
          </button>
        </div>

        {/* Action buttons for Docs tab */}
        {activeTab === 'docs' && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            <Button type="button" size="sm" variant="default" onClick={handleStartCreate} disabled={busy}>
              <Plus className="h-3.5 w-3.5" />
              Add Info
            </Button>
            <Button
              type="button"
              size="sm"
              variant="orange"
              onClick={() => fileInputRef.current?.click()}
              disabled={busy}
            >
              <Upload className="h-3.5 w-3.5" />
              Upload PDF/TXT
            </Button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.txt"
              onChange={(e) => void handleUploadChange(e)}
              className="hidden"
            />
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => void handleReindex()}
              disabled={busy}
              title="Rebuild FAISS index"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? 'animate-spin' : ''}`} />
              Re-index
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => void handleSyncOfficialSite()}
              disabled={busy}
              title="Fetch latest public pages from aiems.edu.in"
            >
              <Globe className="h-3.5 w-3.5" />
              Sync Site
            </Button>
          </div>
        )}
      </div>

      {/* Status banners */}
      <div className="space-y-2 px-3.5 pt-2.5">
        {notice && (
          <div className="flex items-center gap-1.5 rounded-lg border border-[#3db166]/30 bg-[#eaf7ef] px-2.5 py-1.5 text-[11px] font-medium text-[#0f6b32]">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
            <span>{notice}</span>
          </div>
        )}
        {error && (
          <div
            role="alert"
            className="rounded-[4px] border border-[#e6c4c2] bg-red-50 px-2.5 py-1.5 text-[11px] text-red-700"
          >
            {error}
          </div>
        )}
      </div>

      {/* Tab Body: Analytics */}
      {activeTab === 'analytics' && (
        <div className="aura-scroll flex-1 space-y-3 overflow-y-auto px-3.5 py-2.5">
          {!analytics ? (
            <p className="py-8 text-center text-xs text-[#647084]">Loading analytics...</p>
          ) : (
            <>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-[6px] border border-[#dce0e7] bg-white p-2.5">
                  <p className="text-[10px] font-medium uppercase tracking-[0.08em] text-[#647084]">
                    Total Chats
                  </p>
                  <p className="mt-0.5 text-lg font-semibold tabular-nums text-[#192f59]">
                    {analytics.total_chats}
                  </p>
                  <p className="text-[10px] text-[#647084]">
                    {analytics.total_chats > 0
                      ? `${Math.round((analytics.grounded_count / analytics.total_chats) * 100)}% answered`
                      : 'No data yet'}
                  </p>
                </div>
                <div className="rounded-[6px] border border-[#dce0e7] bg-white p-2.5">
                  <p className="text-[10px] font-medium uppercase tracking-[0.08em] text-[#647084]">
                    Feedback
                  </p>
                  <div className="mt-1 flex items-center gap-3 text-xs font-semibold tabular-nums">
                    <span className="inline-flex items-center gap-1 text-[#1b5e36]">
                      <ThumbsUp className="h-3.5 w-3.5" strokeWidth={1.6} /> {analytics.feedback_up}
                    </span>
                    <span className="inline-flex items-center gap-1 text-[#9b2c2c]">
                      <ThumbsDown className="h-3.5 w-3.5" strokeWidth={1.6} /> {analytics.feedback_down}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[10px] text-[#647084]">
                    {analytics.custom_qa_count} custom Q&amp;A entries
                  </p>
                </div>
              </div>

              <div className="rounded-[6px] border border-[#e4c6b7] bg-[#fcf7f4] p-2.5">
                <h4 className="text-[11px] font-semibold text-[#8a3a19]">
                  Unanswered Questions ({analytics.fallback_count})
                </h4>
                {analytics.unanswered_questions.length === 0 ? (
                  <p className="mt-1 text-[11px] text-[#647084]">
                    All questions so far were answered cleanly!
                  </p>
                ) : (
                  <div className="mt-1.5 space-y-1">
                    {analytics.unanswered_questions.map((item) => (
                      <div
                        key={item.question}
                        className="flex items-center justify-between gap-2 rounded-[4px] border border-[#e8d5ca] bg-white px-2 py-1.5 text-[11px]"
                      >
                        <span className="min-w-0 truncate text-[#283141]">
                          {item.question}{' '}
                          <span className="text-[10px] tabular-nums text-[#8a94a6]">({item.count}×)</span>
                        </span>
                        <button
                          type="button"
                          onClick={() => {
                            setActiveTab('qa');
                            setQaEditor({
                              question_triggers: item.question,
                              answer: '',
                              category: 'General',
                              source_url: 'https://aiems.edu.in/',
                            });
                          }}
                          className="shrink-0 rounded-[4px] bg-[#192f59] px-2 py-0.5 text-[10px] font-medium text-white transition-colors hover:bg-[#142442]"
                        >
                          Add Answer
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-[6px] border border-[#dce0e7] bg-white p-2.5">
                <h4 className="text-[11px] font-semibold text-[#192f59]">Top Asked Questions</h4>
                {analytics.top_questions.length === 0 ? (
                  <p className="mt-1 text-[11px] text-[#647084]">No chat history yet.</p>
                ) : (
                  <div className="mt-1.5 divide-y divide-[#eceef2]">
                    {analytics.top_questions.map((item) => (
                      <div key={item.question} className="flex items-center justify-between gap-2 py-1 text-[11px]">
                        <span className="truncate text-[#283141]">{item.question}</span>
                        <Badge variant="default" className="shrink-0 rounded-[3px] px-1.5 py-0 text-[10px] tabular-nums">
                          {item.count}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {analytics.recent_feedback && analytics.recent_feedback.length > 0 && (
                <div className="rounded-[6px] border border-[#e3c6c5] bg-[#fdf6f5] p-2.5">
                  <h4 className="text-[11px] font-semibold text-[#8a312c]">
                    Dislike Feedback Reasons ({analytics.recent_feedback.length})
                  </h4>
                  <div className="mt-1.5 space-y-1.5">
                    {analytics.recent_feedback.map((item, idx) => (
                      <div
                        key={`${item.created_at}-${idx}`}
                        className="flex items-start justify-between gap-2 rounded-[4px] border border-[#ebd2d1] bg-white px-2 py-1.5 text-[11px]"
                      >
                        <div className="min-w-0 flex-1">
                          <p className="truncate font-medium text-[#283141]">{item.question}</p>
                          <p className="mt-0.5 text-[10px] text-[#8a312c]">
                            {item.comment || 'No reason selected'}
                          </p>
                        </div>
                        <button
                          type="button"
                          onClick={() => {
                            setActiveTab('qa');
                            setQaEditor({
                              question_triggers: item.question,
                              answer: '',
                              category: 'General',
                              source_url: 'https://aiems.edu.in/',
                            });
                          }}
                          className="shrink-0 rounded-[4px] bg-[#192f59] px-2 py-0.5 text-[10px] font-medium text-white transition-colors hover:bg-[#142442]"
                        >
                          Fix Q&amp;A
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* Tab Body: Custom Q&A Bank */}
      {activeTab === 'qa' && (
        <div className="aura-scroll flex-1 space-y-2 overflow-y-auto px-3.5 py-2.5">
          <div className="flex items-center justify-between">
            <p className="text-[11px] text-[#5b6472]">
              Instant answers checked <strong>first</strong> (no Python edits needed).
            </p>
            <Button
              type="button"
              size="sm"
              variant="default"
              className="rounded-[4px]"
              onClick={() =>
                setQaEditor({
                  question_triggers: '',
                  answer: '',
                  category: 'General',
                  source_url: 'https://aiems.edu.in/',
                })
              }
            >
              <Plus className="h-3.5 w-3.5" strokeWidth={1.6} />
              New Q&amp;A
            </Button>
          </div>
          {qaItems.length === 0 ? (
            <p className="py-6 text-center text-xs text-[#647084]">
              No custom Q&amp;A entries yet. Click <strong>New Q&amp;A</strong> or fix an unanswered
              question from the <strong>Analytics</strong> tab.
            </p>
          ) : (
            qaItems.map((item) => (
              <div key={item.id} className="rounded-[6px] border border-[#dce0e7] bg-white p-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-xs font-semibold text-[#192f59]">
                      {item.question_triggers}
                    </p>
                    <p className="mt-0.5 line-clamp-2 text-[11px] text-[#5b6472]">{item.answer}</p>
                    <Badge variant="default" className="mt-1 rounded-[3px] px-1.5 py-0 text-[10px]">
                      {item.category}
                    </Badge>
                  </div>
                  <div className="flex shrink-0 items-center gap-0.5">
                    <button
                      type="button"
                      onClick={() =>
                        setQaEditor({
                          editId: item.id,
                          question_triggers: item.question_triggers,
                          answer: item.answer,
                          category: item.category,
                          source_url: item.source_url ?? '',
                        })
                      }
                      aria-label={`Edit Q&A ${item.question_triggers}`}
                      className="rounded-[4px] p-1.5 text-[#8a94a6] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
                    >
                      <Pencil className="h-3.5 w-3.5" strokeWidth={1.6} />
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDeleteQA(item.id)}
                      aria-label={`Delete Q&A ${item.question_triggers}`}
                      className="rounded-[4px] p-1.5 text-[#8a94a6] transition-colors hover:bg-[#fdf2f2] hover:text-[#9b2c2c]"
                    >
                      <Trash2 className="h-3.5 w-3.5" strokeWidth={1.6} />
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab Body: Admission Enquiries (Leads) */}
      {activeTab === 'leads' && (
        <div className="aura-scroll flex-1 space-y-2 overflow-y-auto px-3.5 py-2.5">
          <div className="flex items-center justify-between gap-2">
            <p className="text-[11px] text-[#5b6472]">
              Saved callbacks: <strong className="tabular-nums text-[#192f59]">{enquiries.length}</strong>
            </p>
            {enquiries.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  const csvCell = (val: string | null | undefined) => {
                    const s = String(val ?? '');
                    const safe = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
                    return `"${safe.replace(/"/g, '""')}"`;
                  };
                  const rows = [
                    ['Name', 'Phone', 'Question', 'Date'].join(','),
                    ...enquiries.map((e) =>
                      [csvCell(e.name), csvCell(e.phone), csvCell(e.question), csvCell(e.created_at)].join(','),
                    ),
                  ].join('\n');
                  const blob = new Blob([rows], { type: 'text/csv;charset=utf-8;' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = 'aiems-admission-enquiries.csv';
                  a.click();
                  URL.revokeObjectURL(url);
                }}
                className="inline-flex items-center gap-1 rounded-[4px] border border-[#cfd5df] bg-white px-2 py-1 text-[10.5px] font-medium text-[#192f59] transition-colors hover:border-[#192f59] hover:bg-[#f2f3f6]"
              >
                <Download className="h-3 w-3" strokeWidth={1.6} />
                Export CSV
              </button>
            )}
          </div>
          {enquiries.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#647084]">
              No admission enquiries saved yet. When visitors ask admission-related questions, they
              can leave their name and contact number right in the chat.
            </p>
          ) : (
            enquiries.map((item) => (
              <div key={item.id} className="rounded-[6px] border border-[#dce0e7] bg-white p-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-xs font-semibold text-[#192f59]">{item.name}</p>
                    <a
                      href={`tel:${item.phone.replace(/[^\d+]/g, '')}`}
                      className="mt-0.5 inline-block text-[11.5px] font-medium tabular-nums text-[#2f855a] underline decoration-[#2f855a]/30 underline-offset-2 hover:text-[#1b5e36]"
                    >
                      {item.phone}
                    </a>
                    {item.question && (
                      <p className="mt-1 line-clamp-2 text-[10.5px] text-[#5b6472]">
                        Asked: &ldquo;{item.question}&rdquo;
                      </p>
                    )}
                    <p className="mt-0.5 text-[10px] text-[#8a94a6]">
                      {new Date(item.created_at).toLocaleString()}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={async () => {
                      if (!token) return;
                      try {
                        await deleteAdminEnquiry(token, item.id);
                        setEnquiries((prev) => prev.filter((e) => e.id !== item.id));
                        showSuccess('Enquiry deleted.');
                      } catch (err) {
                        setError(err instanceof Error ? err.message : 'Could not delete enquiry.');
                      }
                    }}
                    aria-label={`Delete enquiry ${item.name}`}
                    className="rounded-[4px] p-1.5 text-[#8a94a6] transition-colors hover:bg-[#fdf2f2] hover:text-[#9b2c2c]"
                  >
                    <Trash2 className="h-3.5 w-3.5" strokeWidth={1.6} />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab Body: Documents */}
      {activeTab === 'docs' && (
      <div className="aura-scroll flex-1 space-y-2 overflow-y-auto px-3.5 py-2.5">
        {docs.length === 0 && !busy ? (
          <p className="py-8 text-center text-xs text-[#647084]">
            No knowledge-base documents yet. Click <strong>Add Info</strong> or{' '}
            <strong>Upload PDF/TXT</strong>.
          </p>
        ) : (
          docs.map((doc) => (
            <div
              key={doc.filename}
              className="rounded-[6px] border border-[#dce0e7] bg-white p-2.5"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <FileText className="h-3.5 w-3.5 shrink-0 text-[#192f59]" strokeWidth={1.6} />
                    <p className="truncate text-xs font-semibold text-[#192f59]">{doc.title}</p>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5">
                    <Badge variant="default" className="rounded-[3px] px-1.5 py-0 text-[10px]">
                      {doc.category}
                    </Badge>
                    <span className="text-[10px] tabular-nums text-[#647084]">
                      {doc.filename} · {doc.chunk_count} chunks
                    </span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-0.5">
                  {doc.filename.endsWith('.txt') && (
                    <button
                      type="button"
                      onClick={() => void handleStartEdit(doc.filename)}
                      disabled={busy}
                      aria-label={`Edit ${doc.title}`}
                      className="rounded-[4px] p-1.5 text-[#8a94a6] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
                    >
                      <Pencil className="h-3.5 w-3.5" strokeWidth={1.6} />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() =>
                      setConfirmDelete((prev) => (prev === doc.filename ? null : doc.filename))
                    }
                    disabled={busy}
                    aria-label={`Delete ${doc.title}`}
                    className="rounded-[4px] p-1.5 text-[#8a94a6] transition-colors hover:bg-[#fdf2f2] hover:text-[#9b2c2c]"
                  >
                    <Trash2 className="h-3.5 w-3.5" strokeWidth={1.6} />
                  </button>
                </div>
              </div>

              {confirmDelete === doc.filename && (
                <div className="mt-2 flex items-center justify-between gap-2 rounded-[4px] border border-[#e6c4c2] bg-[#fdf5f4] px-2.5 py-1.5 text-[11px]">
                  <span className="text-[#7c2520]">Delete &amp; re-index?</span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => setConfirmDelete(null)}
                      className="font-medium text-[#5b6472] hover:text-[#192f59]"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDelete(doc.filename)}
                      className="rounded-[3px] bg-[#9b2c2c] px-2 py-0.5 font-medium text-white hover:bg-[#7c2520]"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
      )}
    </div>
  );
}
