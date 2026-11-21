import { Terminal, FolderOpen, FileCode, Search } from "lucide-react";

interface Props {
  onSend: (prompt: string) => void;
}

const SUGGESTIONS = [
  { label: "Run a command", prompt: "Run the command Get-ChildItem", icon: Terminal },
  { label: "Explore workspace", prompt: "What's in my workspace?", icon: FolderOpen },
  { label: "Create a script", prompt: "Create a python script that prints hello world", icon: FileCode },
  { label: "Find files", prompt: "Find all python files in my projects", icon: Search },
];

export function PromptSuggestions({ onSend }: Props) {
  return (
    <div className="mb-6 w-full max-w-2xl">
      <p className="mb-3 text-xs text-muted/70">Try asking:</p>
      <div className="grid gap-2 grid-cols-2 sm:grid-cols-4">
        {SUGGESTIONS.map(({ label, prompt, icon: Icon }) => (
          <button
            key={prompt}
            onClick={() => onSend(prompt)}
            className="group tuff-card p-3 text-left hover:border-accent/50 hover:bg-white/5 transition-all duration-150"
          >
            <div className="mb-1.5 flex items-center gap-2">
              <Icon size={16} className="text-accent" />
              <span className="font-medium text-sm">{label}</span>
            </div>
            <p className="text-xs text-muted/70 font-mono truncate">{prompt}</p>
          </button>
        ))}
      </div>
    </div>
  );
}