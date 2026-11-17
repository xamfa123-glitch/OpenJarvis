import { useEffect, useState } from 'react';
import { Outlet, useNavigate } from 'react-router';
import { ApprovalBell } from './ApprovalBell';
import { Sidebar } from './Sidebar/Sidebar';
import { SystemPulse } from './SystemPulse';
import { useAppStore } from '../lib/store';
import { checkHealth } from '../lib/api';

export function Layout() {
  const sidebarOpen = useAppStore((s) => s.sidebarOpen);
  const [apiReachable, setApiReachable] = useState<boolean | null>(null);

  useEffect(() => {
    const check = () => checkHealth().then(setApiReachable);
    check();
    const interval = setInterval(check, 30000);
    const onFocus = () => check();
    window.addEventListener('focus', onFocus);
    return () => {
      clearInterval(interval);
      window.removeEventListener('focus', onFocus);
    };
  }, []);

  const navigate = useNavigate();

  return (
    <div className="flex h-full w-full overflow-hidden bg-[radial-gradient(circle_at_top_left,_rgba(8,145,178,0.18),_transparent_30%),radial-gradient(circle_at_bottom_right,_rgba(139,92,246,0.12),_transparent_25%)] p-2 md:p-3">
      <div className="relative flex h-full w-full overflow-hidden rounded-[28px] border border-[var(--color-border)] bg-[color:var(--color-surface)]/80 shadow-[var(--shadow-lg)] backdrop-blur-xl">
        <div className="hud-backdrop" aria-hidden="true" />
        <SystemPulse apiReachable={apiReachable} />
        <ApprovalBell />

        {/* Health check banner */}
        {apiReachable === false && (
          <div
            className="absolute inset-x-4 top-4 z-30 flex items-center gap-3 rounded-xl border px-4 py-2 text-sm shadow-sm"
            style={{
              background: 'color-mix(in srgb, var(--color-error) 8%, transparent)',
              borderColor: 'color-mix(in srgb, var(--color-error) 15%, transparent)',
              color: 'var(--color-text)',
            }}
          >
            <span
              className="w-1.5 h-1.5 rounded-full shrink-0"
              style={{ background: 'var(--color-error)' }}
            />
            <span>Cannot reach OpenJarvis backend</span>
            <button
              onClick={() => navigate('/settings')}
              className="text-sm underline cursor-pointer ml-auto shrink-0"
              style={{ color: 'var(--color-accent)' }}
            >
              Change URL
            </button>
          </div>
        )}

        <div className="flex flex-1 min-h-0 relative z-10 pt-3">
          <Sidebar />
          {sidebarOpen && (
            <div
              className="fixed inset-0 z-20 bg-black/40 md:hidden"
              onClick={() => useAppStore.getState().setSidebarOpen(false)}
            />
          )}
          <main className="flex-1 flex flex-col min-w-0 h-full relative overflow-hidden px-2 pb-2 md:px-3 md:pb-3">
            <div className="flex-1 flex flex-col min-w-0 min-h-0 relative z-[2] overflow-hidden rounded-[22px] border border-[var(--color-border)] bg-[color:var(--color-bg)]/60">
              <Outlet />
            </div>
          </main>
        </div>
      </div>
    </div>
  );
}
