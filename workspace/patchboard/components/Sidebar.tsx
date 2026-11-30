
'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { 
  LayoutDashboard, 
  FolderKanban, 
  Kanban as KanbanIcon, 
  CheckSquare, 
  Search, 
  Plus, 
  ChevronLeft, 
  ChevronRight, 
  Layers, 
  Sparkles,
  Command
} from 'lucide-react';

interface SidebarProps {
  projects: any[];
  onNewProject: () => void;
  onNewIssue: () => void;
  onOpenSearch: () => void;
}

export default function Sidebar({ projects, onNewProject, onNewIssue, onOpenSearch }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();

  const navItems = [
    { name: 'Dashboard', href: '/', icon: LayoutDashboard },
    { name: 'Projects', href: '/projects', icon: FolderKanban },
    { name: 'Kanban Board', href: '/kanban', icon: KanbanIcon },
    { name: 'Issues', href: '/issues', icon: CheckSquare },
  ];

  return (
    <aside className={`flex flex-col border-r border-linear-border bg-charcoal-800 transition-all duration-300 ${collapsed ? 'w-16' : 'w-64'} select-none`}>
      {/* App Header */}
      <div className="flex items-center justify-between h-14 px-4 border-b border-linear-border">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-white shadow-md shadow-indigo-500/20">
              P
            </div>
            <span className="font-semibold tracking-tight text-linear-text">Patchboard</span>
          </div>
        )}
        <button 
          onClick={() => setCollapsed(!collapsed)}
          className="p-1.5 rounded-md text-linear-muted hover:text-linear-text hover:bg-charcoal-700 transition"
        >
          {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
        </button>
      </div>

      {/* Quick Search & Actions */}
      <div className="p-3 border-b border-linear-border flex flex-col gap-2">
        <button
          onClick={onOpenSearch}
          className={`flex items-center gap-2 px-3 py-2 rounded-lg bg-charcoal-900 border border-linear-border text-linear-muted hover:text-linear-text hover:border-charcoal-500 transition text-sm ${collapsed ? 'justify-center' : 'justify-between'}`}
        >
          <div className="flex items-center gap-2">
            <Search size={15} />
            {!collapsed && <span>Search...</span>}
          </div>
          {!collapsed && (
            <kbd className="px-1.5 py-0.5 text-[10px] bg-charcoal-700 text-linear-muted rounded border border-linear-border">
              ⌘K
            </kbd>
          )}
        </button>

        <button
          onClick={onNewIssue}
          className={`flex items-center gap-2 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium shadow-sm transition text-sm ${collapsed ? 'justify-center' : 'justify-start'}`}
        >
          <Plus size={16} />
          {!collapsed && <span>New Issue</span>}
        </button>
      </div>

      {/* Navigation Links */}
      <div className="flex-1 overflow-y-auto px-3 py-4 flex flex-col gap-6">
        <div className="flex flex-col gap-1">
          {!collapsed && <span className="px-3 text-[11px] font-semibold text-linear-muted uppercase tracking-wider mb-1">Menu</span>}
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.name}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  active 
                    ? 'bg-charcoal-600 text-white' 
                    : 'text-linear-muted hover:text-linear-text hover:bg-charcoal-700'
                } ${collapsed ? 'justify-center' : 'justify-start'}`}
                title={collapsed ? item.name : undefined}
              >
                <Icon size={18} className={active ? 'text-indigo-400' : ''} />
                {!collapsed && <span>{item.name}</span>}
              </Link>
            );
          })}
        </div>

        {/* Projects List */}
        <div className="flex flex-col gap-1">
          {!collapsed && (
            <div className="flex items-center justify-between px-3 mb-1">
              <span className="text-[11px] font-semibold text-linear-muted uppercase tracking-wider">Projects</span>
              <button 
                onClick={onNewProject}
                className="text-linear-muted hover:text-white transition p-0.5"
                title="New Project"
              >
                <Plus size={14} />
              </button>
            </div>
          )}

          {projects.map((proj) => {
            const active = pathname === `/projects/${proj.id}`;
            return (
              <Link
                key={proj.id}
                href={`/projects/${proj.id}`}
                className={`flex items-center gap-3 px-3 py-1.5 rounded-lg text-sm transition ${
                  active 
                    ? 'bg-charcoal-600 text-white' 
                    : 'text-linear-muted hover:text-linear-text hover:bg-charcoal-700'
                } ${collapsed ? 'justify-center' : 'justify-start'}`}
                title={collapsed ? proj.name : undefined}
              >
                <div 
                  className="w-2.5 h-2.5 rounded-full flex-shrink-0" 
                  style={{ backgroundColor: proj.color || '#6366f1' }} 
                />
                {!collapsed && (
                  <span className="truncate text-xs font-medium">{proj.name}</span>
                )}
              </Link>
            );
          })}
        </div>
      </div>

      {/* Footer / User Profile */}
      {!collapsed && (
        <div className="p-3 border-t border-linear-border flex items-center gap-3 bg-charcoal-900/50">
          <div className="w-8 h-8 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center font-bold text-sm border border-indigo-500/30">
            H
          </div>
          <div className="flex flex-col truncate">
            <span className="text-xs font-medium text-linear-text truncate">Harry</span>
            <span className="text-[10px] text-linear-muted truncate">harry@patchboard.dev</span>
          </div>
        </div>
      )}
    </aside>
  );
}
