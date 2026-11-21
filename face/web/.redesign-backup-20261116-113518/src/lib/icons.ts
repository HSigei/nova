import {
  type LucideIcon,
  Terminal,
  FileText,
  Search,
  Globe,
  FolderOpen,
  Trash2,
  ArrowRightLeft,
  Code,
  Settings,
  Wrench,
  Database,
  Eye,
  Clock,
  Zap,
  Shield,
  Key,
  Link,
  Image,
  Video,
  Music,
  File,
  Folder,
  Download,
  Upload,
  Copy,
  Edit,
  Delete,
  Move,
  Plus,
  Minus,
  Check,
  X,
  AlertTriangle,
  Info,
  HelpCircle,
  ChevronRight,
  ChevronLeft,
  ChevronDown,
  ChevronUp,
  MoreHorizontal,
  MoreVertical,
  Menu,
  X as XIcon,
  Send,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Settings as SettingsIcon,
  User,
  Bot,
  Wifi,
  WifiOff,
  Loader2,
  CheckCircle2,
  XCircle,
  AlertCircle,
  MessageSquare,
  FileSearch,
  FolderKanban,
  LayoutDashboard,
  Activity,
  HardDrive,
  Cpu,
  MemoryStick,
  Network,
  Server,
  Database as DatabaseIcon,
  Cloud,
  CloudOff,
  Lock,
  Unlock,
  Key as KeyIcon,
  Shield as ShieldIcon,
  AlertTriangle as AlertTriangleIcon,
  CheckCircle,
  XCircle as XCircleIcon,
  RotateCcw,
  RefreshCw,
  Copy as CopyIcon,
  Trash,
  Edit2,
  Save,
  Download as DownloadIcon,
  Upload as UploadIcon,
  Search as SearchIcon,
  Filter,
  SortAsc,
  SortDesc,
  Columns,
  Grid,
  List,
  Calendar,
  Clock as ClockIcon,
  Timer,
  History,
  ArrowUpRight,
  ArrowDownLeft,
  Expand,
  Minimize,
  Maximize,
  Minimize2,
  PanelLeft,
  PanelRight,
  PanelTop,
  PanelBottom,
  Sidebar,
  Layout,
  Split,
  Merge,
  GitBranch,
  GitCommit,
  GitMerge,
  GitPullRequest,
  GitCompare,
  GitFork,
  GitBranch as GitBranchIcon,
  Recycle,
} from "lucide-react";

export type ToolIconName =
  | "Terminal"
  | "FileText"
  | "Search"
  | "Globe"
  | "FolderOpen"
  | "Trash2"
  | "ArrowRightLeft"
  | "Code"
  | "Settings"
  | "Wrench"
  | "Database"
  | "Eye"
  | "Clock"
  | "Zap"
  | "Shield"
  | "Key"
  | "Link"
  | "Image"
  | "Video"
  | "Music"
  | "File"
  | "Folder"
  | "Download"
  | "Upload"
  | "Copy"
  | "Edit"
  | "Delete"
  | "Move"
  | "Plus"
  | "Minus"
  | "Check"
  | "X"
  | "AlertTriangle"
  | "Info"
  | "HelpCircle"
  | "ChevronRight"
  | "ChevronLeft"
  | "ChevronDown"
  | "ChevronUp"
  | "MoreHorizontal"
  | "MoreVertical"
  | "Menu"
  | "XIcon"
  | "Send"
  | "Mic"
  | "MicOff"
  | "Volume2"
  | "VolumeX"
  | "SettingsIcon"
  | "User"
  | "Bot"
  | "Wifi"
  | "WifiOff"
  | "Loader2"
  | "CheckCircle2"
  | "XCircle"
  | "AlertCircle"
  | "MessageSquare"
  | "FileSearch"
  | "FolderKanban"
  | "LayoutDashboard"
  | "Activity"
  | "HardDrive"
  | "Cpu"
  | "MemoryStick"
  | "Network"
  | "Server"
  | "DatabaseIcon"
  | "Cloud"
  | "CloudOff"
  | "Lock"
  | "Unlock"
  | "KeyIcon"
  | "ShieldIcon"
  | "AlertTriangleIcon"
  | "CheckCircle"
  | "XCircleIcon"
  | "RotateCcw"
  | "RefreshCw"
  | "CopyIcon"
  | "Trash"
  | "Edit2"
  | "Save"
  | "DownloadIcon"
  | "UploadIcon"
  | "SearchIcon"
  | "Filter"
  | "SortAsc"
  | "SortDesc"
  | "Columns"
  | "Grid"
  | "List"
  | "Calendar"
  | "ClockIcon"
  | "Timer"
  | "History"
  | "ArrowUpRight"
  | "ArrowDownLeft"
  | "Expand"
  | "Minimize"
  | "Maximize"
  | "Minimize2"
  | "PanelLeft"
  | "PanelRight"
  | "PanelTop"
  | "PanelBottom"
  | "Sidebar"
  | "Layout"
  | "Split"
  | "Merge"
  | "GitBranch"
  | "GitCommit"
  | "GitMerge"
  | "GitPullRequest"
  | "GitCompare"
  | "GitFork"
  | "GitBranchIcon"
  | "Recycle";

const iconMap: Record<ToolIconName, LucideIcon> = {
  Terminal,
  FileText,
  Search,
  Globe,
  FolderOpen,
  Trash2,
  ArrowRightLeft,
  Code,
  Settings,
  Wrench,
  Database,
  Eye,
  Clock,
  Zap,
  Shield,
  Key,
  Link,
  Image,
  Video,
  Music,
  File,
  Folder,
  Download,
  Upload,
  Copy,
  Edit,
  Delete,
  Move,
  Plus,
  Minus,
  Check,
  X,
  AlertTriangle,
  Info,
  HelpCircle,
  ChevronRight,
  ChevronLeft,
  ChevronDown,
  ChevronUp,
  MoreHorizontal,
  MoreVertical,
  Menu,
  XIcon,
  Send,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  SettingsIcon,
  User,
  Bot,
  Wifi,
  WifiOff,
  Loader2,
  CheckCircle2,
  XCircle,
  AlertCircle,
  MessageSquare,
  FileSearch,
  FolderKanban,
  LayoutDashboard,
  Activity,
  HardDrive,
  Cpu,
  MemoryStick,
  Network,
  Server,
  DatabaseIcon,
  Cloud,
  CloudOff,
  Lock,
  Unlock,
  KeyIcon,
  ShieldIcon,
  AlertTriangleIcon,
  CheckCircle,
  XCircleIcon,
  RotateCcw,
  RefreshCw,
  CopyIcon,
  Trash,
  Edit2,
  Save,
  DownloadIcon,
  UploadIcon,
  SearchIcon,
  Filter,
  SortAsc,
  SortDesc,
  Columns,
  Grid,
  List,
  Calendar,
  ClockIcon,
  Timer,
  History,
  ArrowUpRight,
  ArrowDownLeft,
  Expand,
  Minimize,
  Maximize,
  Minimize2,
  PanelLeft,
  PanelRight,
  PanelTop,
  PanelBottom,
  Sidebar,
  Layout,
  Split,
  Merge,
  GitBranch,
  GitCommit,
  GitMerge,
  GitPullRequest,
  GitCompare,
  GitFork,
  GitBranchIcon,
  Recycle,
};

export function getToolIcon(toolName: string): ToolIconName {
  const tool = toolName.toLowerCase();
  if (tool.includes("shell") || tool.includes("bash") || tool.includes("run_") || tool.includes("command")) {
    return "Terminal";
  }
  if (tool.includes("read") || tool.includes("write") || tool.includes("edit") || tool.includes("file")) {
    return "FileText";
  }
  if (tool.includes("find") || tool.includes("grep") || tool.includes("glob") || tool.includes("search")) {
    return "Search";
  }
  if (tool.includes("web") || tool.includes("fetch") || tool.includes("http")) {
    return "Globe";
  }
  if (tool.includes("open") || tool.includes("path")) {
    return "FolderOpen";
  }
  if (tool.includes("delete") || tool.includes("remove") || tool.includes("rm")) {
    return "Trash2";
  }
  if (tool.includes("move") || tool.includes("rename")) {
    return "ArrowRightLeft";
  }
  if (tool.includes("skill") || tool.includes("learn")) {
    return "Code";
  }
  if (tool.includes("remind") || tool.includes("timer") || tool.includes("alarm")) {
    return "Clock";
  }
  if (tool.includes("camera") || tool.includes("vision") || tool.includes("look") || tool.includes("describe")) {
    return "Eye";
  }
  if (tool.includes("memory") || tool.includes("recall") || tool.includes("remember")) {
    return "Database";
  }
  return "Wrench";
}

export function getIconComponent(name: ToolIconName) {
  return iconMap[name] || Wrench;
}