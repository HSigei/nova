
'use client';

import React, { useState, useEffect, useCallback } from 'react';
import Sidebar from '@/components/Sidebar';
import CommandPalette from '@/components/CommandPalette';
import { NewIssueModal, NewProjectModal } from '@/components/Modals';
import '@/app/globals.css';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const [projects, setProjects] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [labels, setLabels] = useState<any[]>([]);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isNewIssueOpen, setIsNewIssueOpen] = useState(false);
  const [isNewProjectOpen, setIsNewProjectOpen] = useState(false);

  const fetchData = useCallback(async () => {
    try {
      const [projRes, userRes, labelRes] = await Promise.all([
        fetch('/api/projects'),
        fetch('/api/users'),
        fetch('/api/labels'),
      ]);
      const [projData, userData, labelData] = await Promise.all([
        projRes.json(),
        userRes.json(),
        labelRes.json(),
      ]);
      if (Array.isArray(projData)) setProjects(projData);
      if (Array.isArray(userData)) setUsers(userData);
      if (Array.isArray(labelData)) setLabels(labelData);
    } catch (err) {
      console.error(err);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setIsSearchOpen(prev => !prev);
      }
      if (e.key.toLowerCase() === 'c' && !['INPUT', 'TEXTAREA', 'SELECT'].includes((e.target as HTMLElement).tagName)) {
        e.preventDefault();
        setIsNewIssueOpen(true);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [fetchData]);

  return (
    <html lang="en">
      <body className="flex h-screen bg-charcoal-900 text-linear-text antialiased overflow-hidden">
        <Sidebar 
          projects={projects}
          onNewProject={() => setIsNewProjectOpen(true)}
          onNewIssue={() => setIsNewIssueOpen(true)}
          onOpenSearch={() => setIsSearchOpen(true)}
        />
        
        <main className="flex-1 flex flex-col overflow-hidden bg-charcoal-900">
          {children}
        </main>

        <CommandPalette
          isOpen={isSearchOpen}
          onClose={() => setIsSearchOpen(false)}
          onNewIssue={() => setIsNewIssueOpen(true)}
          onNewProject={() => setIsNewProjectOpen(true)}
        />

        <NewIssueModal
          isOpen={isNewIssueOpen}
          onClose={() => setIsNewIssueOpen(false)}
          projects={projects}
          users={users}
          labels={labels}
          onCreated={fetchData}
        />

        <NewProjectModal
          isOpen={isNewProjectOpen}
          onClose={() => setIsNewProjectOpen(false)}
          onCreated={fetchData}
        />
      </body>
    </html>
  );
}
