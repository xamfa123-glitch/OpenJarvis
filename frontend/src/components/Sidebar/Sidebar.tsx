import { useState } from 'react';
import { useNavigate, useLocation } from 'react-router';
import {
  MessageSquare,
  Plus,
  BarChart3,
  Settings,
  Search,
  PanelLeftClose,
  PanelLeft,
  Cpu,
  Rocket,
  Bot,
  Sun,
  Moon,
  Monitor,
  Loader2,
  ScrollText,
  Database,
} from 'lucide-react';
import { ConversationList } from './ConversationList';
import { useAppStore } from '../../lib/store';

export function Sidebar() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchQuery, setSearchQuery] = useState('');

  const sidebarOpen = useAppStore((s) => s.sidebarOpen);
  const toggleSidebar = useAppStore((s) => s.toggleSidebar);
  const createConversation = useAppStore((s) => s.createConversation);
  const selectedModel = useAppStore((s) => s.selectedModel);
  const serverInfo = useAppStore((s) => s.serverInfo);
  const setCommandPaletteOpen = useAppStore((s) => s.setCommandPaletteOpen);
  const modelLoading = useAppStore((s) => s.modelLoading);
  const deepResearch = useAppStore((s) => s.deepResearch);

  const settings = useAppStore((s) => s.settings);
  const updateSettings = useAppStore((s) => s.updateSettings);

  const ThemeIcon = settings.theme === 'light' ? Sun : settings.theme === 'dark' ? Moon : Monitor;
  const nextTheme = settings.theme === 'light' ? 'dark' : settings.theme === 'dark' ? 'system' : 'light';

  const messages = useAppStore((s) => s.messages);
  const handleNewChat = () => {
    // Don't create a new chat if the current one is empty
    if (messages.length === 0) {
      navigate('/');
      return;
    }
    createConversation(selectedModel);
    navigate('/');
  };

  const navItems = [
    { path: '/', icon: MessageSquare, label: 'Chat' },
    { path: '/dashboard', icon: BarChart3, label: 'Dashboard' },
    { path: '/data-sources', icon: Database, label: 'Data Sources' },
    { path: '/agents', icon: Bot, label: 'Agents' },
    { path: '/logs', icon: ScrollText, label: 'Logs' },
    { path: '/settings', icon: Settings, label: 'Settings' },
    { path: '/get-started', icon: Rocket, label: 'Get Started' },
  ];

  return (
    <>
      {!sidebarOpen && (
        <button
          onClick={toggleSidebar}
          className="fixed top-4 left-4 z-30 flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--color-border)] bg-[color:var(--color-bg-secondary)]/90 text-[var(--color-text-secondary)] shadow-sm transition-all duration-200 cursor-pointer hover:border-[var(--color-border)] hover:bg-[color:var(--color-bg-tertiary)]"
          aria-label="Open sidebar"
        >
          <PanelLeft size={18} />
        </button>
      )}

      <aside
        className={`
          flex h-full shrink-0 flex-col overflow-hidden transition-all duration-200 ease-in-out
          fixed md:relative z-30
          ${sidebarOpen ? 'w-[280px]' : 'w-0'}
        `}
        style={{
          background: 'linear-gradient(180deg, color-mix(in srgb, var(--color-sidebar) 92%, transparent), rgba(255,255,255,0.01))',
          backdropFilter: 'blur(20px)',
          WebkitBackdropFilter: 'blur(20px)',
          borderRight: sidebarOpen ? '1px solid var(--color-border)' : 'none',
        }}
      >
        <div className="flex h-full w-[280px] flex-col px-3 py-3">
          <div className="mb-3 flex items-center justify-between rounded-2xl border border-[var(--color-border)] bg-[color:var(--color-bg-secondary)]/80 px-2 py-2">
            <button
              onClick={toggleSidebar}
              className="flex h-9 w-9 items-center justify-center rounded-xl text-[var(--color-text-secondary)] transition-colors cursor-pointer hover:bg-[color:var(--color-bg-tertiary)]"
              aria-label="Close sidebar"
            >
              <PanelLeftClose size={18} />
            </button>
            <div className="flex items-center gap-1.5">
              <button
                onClick={() => updateSettings({ theme: nextTheme })}
                className="flex h-9 w-9 items-center justify-center rounded-xl text-[var(--color-text-secondary)] transition-colors cursor-pointer hover:bg-[color:var(--color-bg-tertiary)]"
                title={`Theme: ${settings.theme} (click for ${nextTheme})`}
                aria-label="Toggle theme"
              >
                <ThemeIcon size={16} />
              </button>
              <button
                onClick={handleNewChat}
                className="flex h-9 w-9 items-center justify-center rounded-xl text-[var(--color-text-secondary)] transition-colors cursor-pointer hover:bg-[color:var(--color-bg-tertiary)]"
                title="New chat"
                aria-label="New chat"
              >
                <Plus size={18} />
              </button>
            </div>
          </div>

          <button
            onClick={() => setCommandPaletteOpen(true)}
            className="mb-3 flex items-center gap-3 rounded-2xl border border-[var(--color-border)] bg-[color:var(--color-bg-secondary)]/80 px-3 py-2.5 text-left text-xs transition-all duration-200 cursor-pointer hover:border-[color:var(--color-accent)]/40 hover:bg-[color:var(--color-bg-tertiary)]"
          >
            {modelLoading ? (
              <Loader2 size={14} className="animate-spin" style={{ color: 'var(--color-accent)' }} />
            ) : (
              <Cpu size={14} style={{ color: 'var(--color-text-secondary)' }} />
            )}
            <div className="min-w-0 flex-1">
              <span
                className="block truncate text-left text-[13px] font-medium"
                style={{ color: deepResearch ? 'var(--color-accent)' : 'var(--color-text)' }}
              >
                {deepResearch
                  ? 'Deep Research'
                  : selectedModel || serverInfo?.model || 'Select model'}
              </span>
              {modelLoading && (
                <span className="mt-0.5 block text-left text-[10px]" style={{ color: 'var(--color-accent)' }}>
                  Loading model...
                </span>
              )}
            </div>
            {!modelLoading && (
              <kbd
                className="rounded-md border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] font-mono"
                style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-tertiary)' }}
              >
                ⌘K
              </kbd>
            )}
          </button>

          <div className="mb-3 px-0.5">
            <div
              className="flex items-center gap-2 rounded-2xl border border-[var(--color-border)] bg-[color:var(--color-bg-secondary)]/80 px-3 py-2 text-sm"
            >
              <Search size={14} style={{ color: 'var(--color-text-tertiary)' }} />
              <input
                type="text"
                placeholder="Search chats..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="flex-1 bg-transparent text-sm outline-none placeholder:text-[var(--color-text-tertiary)]"
                style={{ color: 'var(--color-text)' }}
              />
            </div>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto px-1">
            <ConversationList searchQuery={searchQuery} />
          </div>

          <nav className="mt-3 flex flex-col gap-1 rounded-2xl border border-[var(--color-border)] bg-[color:var(--color-bg-secondary)]/70 p-1.5" style={{ borderTop: '1px solid var(--color-border)' }}>
            {navItems.map((item) => {
              const isActive = location.pathname === item.path;
              return (
                <button
                  key={item.path}
                  onClick={() => navigate(item.path)}
                  className="relative flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm transition-colors cursor-pointer"
                  style={{
                    background: isActive ? 'var(--color-accent-subtle)' : 'transparent',
                    color: isActive ? 'var(--color-text)' : 'var(--color-text-secondary)',
                    fontWeight: isActive ? 600 : 400,
                    boxShadow: isActive ? 'inset 0 0 0 1px color-mix(in srgb, var(--color-accent) 18%, transparent)' : 'none',
                  }}
                  onMouseEnter={(e) => {
                    if (!isActive) e.currentTarget.style.background = 'var(--color-bg-tertiary)';
                  }}
                  onMouseLeave={(e) => {
                    if (!isActive) e.currentTarget.style.background = 'transparent';
                  }}
                >
                  <item.icon size={16} style={isActive ? { color: 'var(--color-accent)' } : undefined} />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>
      </aside>
    </>
  );
}
