import { useState } from "react";
import { Sparkles, Terminal, FolderOpen, FileCode, Search } from "lucide-react";
import { getGreeting } from "../lib/format";

interface Props {
  onSendPrompt: (prompt: string) => void;
}

const SUGGESTIONS = [
  { label: "Run a command", prompt: "Run the command Get-ChildItem", icon: Terminal },
  { label: "Explore workspace", prompt: "What's in my workspace?", icon: FolderOpen },
  { label: "Create a script", prompt: "Create a python script that prints hello world", icon: FileCode },
  { label: "Find files", prompt: "Find all python files in my projects", icon: Search },
];

export function EmptyState({ onSendPrompt }: Props) {
  const [visible, setVisible] = useState(true);

  return (
    <div
      className="flex h-full flex-col items-center justify-center px-6 text-center animate-fade-in"
    >
      <div className="mb-6 max-w-md">
        <h1 className="mb-2 text-2xl font-semibold tracking-tight">
          {getGreeting()}, Harry.
        </h1>
        <p className="text-muted text-base">What are we working on?</p>
      </div>

      <div className="grid w-full max-w-2xl gap-3 grid-cols-2">
        {SUGGESTIONS.map(({ label, prompt, icon: Icon }) => (
          <button
            key={prompt}
            onClick={() => {
              onSendPrompt(prompt);
              setVisible(false);
            }}
            className="group tuff-card p-4 text-left hover:border-accent/50 hover:bg-white/5 transition-all duration-150"
          >
            <div className="mb-2 flex items-center gap-2">
              <Icon size={18} className="text-accent" />
              <span className="font-medium text-sm">{label}</span>
            </div>
            <p className="text-xs text-muted/70 font-mono truncate">{prompt}</p>
          </button>
        ))}
      </div>
    </div>
  );
}