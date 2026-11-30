
'use client';

import React, { useState } from 'react';
import { X } from 'lucide-react';

interface NewIssueModalProps {
  isOpen: boolean;
  onClose: () => void;
  projects: any[];
  users: any[];
  labels: any[];
  onCreated: () => void;
}

export function NewIssueModal({ isOpen, onClose, projects, users, labels, onCreated }: NewIssueModalProps) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [projectId, setProjectId] = useState(projects[0]?.id || '');
  const [priority, setPriority] = useState('MEDIUM');
  const [status, setStatus] = useState('BACKLOG');
  const [assigneeId, setAssigneeId] = useState(users[0]?.id || '');
  const [selectedLabels, setSelectedLabels] = useState<string[]>([]);
  const [dueDate, setDueDate] = useState('');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title || !projectId) return;

    setLoading(true);
    try {
      const res = await fetch('/api/issues', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title,
          description,
          projectId,
          priority,
          status,
          assigneeId: assigneeId || null,
          labelIds: selectedLabels,
          dueDate: dueDate ? new Date(dueDate).toISOString() : null,
        }),
      });

      if (res.ok) {
        setTitle('');
        setDescription('');
        setDueDate('');
        setSelectedLabels([]);
        onCreated();
        onClose();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-lg bg-charcoal-800 border border-linear-border rounded-xl shadow-2xl overflow-hidden flex flex-col">
        <div className="flex items-center justify-between px-6 py-4 border-b border-linear-border bg-charcoal-900">
          <h3 className="font-semibold text-linear-text">Create New Issue</h3>
          <button onClick={onClose} className="p-1 rounded text-linear-muted hover:text-white">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-linear-muted">Project *</label>
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
              required
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name} ({p.key})</option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-linear-muted">Title *</label>
            <input
              type="text"
              placeholder="Issue title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
              required
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-linear-muted">Description</label>
            <textarea
              placeholder="Add detailed description..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500 resize-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
              >
                <option value="BACKLOG">Backlog</option>
                <option value="TODO">Todo</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="IN_REVIEW">In Review</option>
                <option value="DONE">Done</option>
              </select>
            </div>

            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
              >
                <option value="URGENT">Urgent</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Assignee</label>
              <select
                value={assigneeId}
                onChange={(e) => setAssigneeId(e.target.value)}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
              >
                <option value="">Unassigned</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>{u.name}</option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Due Date</label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500 text-linear-text"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3 mt-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg bg-charcoal-700 text-sm font-medium text-linear-text hover:bg-charcoal-600 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-sm font-medium text-white hover:bg-indigo-500 transition shadow-md shadow-indigo-600/20 disabled:opacity-50"
            >
              {loading ? 'Creating...' : 'Create Issue'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

interface NewProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCreated: () => void;
}

export function NewProjectModal({ isOpen, onClose, onCreated }: NewProjectModalProps) {
  const [name, setName] = useState('');
  const [key, setKey] = useState('');
  const [description, setDescription] = useState('');
  const [color, setColor] = useState('#6366f1');
  const [deadline, setDeadline] = useState('');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setName(val);
    if (!key || key === name.slice(0, 3).toUpperCase()) {
      setKey(val.slice(0, 3).toUpperCase().replace(/[^A-Z]/g, ''));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !key) return;

    setLoading(true);
    try {
      const res = await fetch('/api/projects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          key,
          description,
          color,
          deadline: deadline ? new Date(deadline).toISOString() : null,
        }),
      });

      if (res.ok) {
        setName('');
        setKey('');
        setDescription('');
        setDeadline('');
        onCreated();
        onClose();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-charcoal-800 border border-linear-border rounded-xl shadow-2xl overflow-hidden flex flex-col">
        <div className="flex items-center justify-between px-6 py-4 border-b border-linear-border bg-charcoal-900">
          <h3 className="font-semibold text-linear-text">Create New Project</h3>
          <button onClick={onClose} className="p-1 rounded text-linear-muted hover:text-white">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 flex flex-col gap-4">
          <div className="flex gap-4">
            <div className="flex-1 flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Project Name *</label>
              <input
                type="text"
                placeholder="e.g. Design System"
                value={name}
                onChange={handleNameChange}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
                required
              />
            </div>
            <div className="w-24 flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Key *</label>
              <input
                type="text"
                placeholder="DSN"
                value={key}
                onChange={(e) => setKey(e.target.value.toUpperCase())}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500 uppercase font-mono"
                required
              />
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-linear-muted">Description</label>
            <textarea
              placeholder="What is this project about?"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500 resize-none"
            />
          </div>

          <div className="flex gap-4">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Project Color</label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={color}
                  onChange={(e) => setColor(e.target.value)}
                  className="w-9 h-9 rounded-lg bg-charcoal-900 border border-linear-border cursor-pointer p-1"
                />
                <span className="text-xs font-mono text-linear-muted">{color}</span>
              </div>
            </div>

            <div className="flex-1 flex flex-col gap-1.5">
              <label className="text-xs font-medium text-linear-muted">Deadline</label>
              <input
                type="date"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500 text-linear-text"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3 mt-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg bg-charcoal-700 text-sm font-medium text-linear-text hover:bg-charcoal-600 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-sm font-medium text-white hover:bg-indigo-500 transition shadow-md shadow-indigo-600/20 disabled:opacity-50"
            >
              {loading ? 'Creating...' : 'Create Project'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
