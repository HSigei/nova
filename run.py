"""Start the companion: the brain (background service) and the face (mascot)."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


def fatal(message: str) -> None:
    """Report a startup problem even when there is no console (pythonw)."""
    try:
        (ROOT / "logs").mkdir(exist_ok=True)
        with open(ROOT / "logs" / "launcher.log", "a", encoding="utf-8") as fh:
            fh.write(message + "\n")
    except OSError:
        pass
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, message[:1500], "Companion could not start", 0x10)
        except Exception:
            pass
    else:
        print(message, file=sys.stderr)


def _port_owner_pids(port: int) -> list[int]:
    """Process ids listening on the brain port (Windows netstat; no extra packages needed)."""
    pids: list[int] = []
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=15,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except Exception:
        return pids
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[3].upper() == "LISTENING" and parts[1].endswith(f":{port}"):
            try:
                pids.append(int(parts[4]))
            except ValueError:
                pass
    return pids


def _kill(pid: int) -> None:
    """End a process and its children. Works with or without psutil."""
    if pid == os.getpid():
        return
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=15,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            pass
    else:
        try:
            os.kill(pid, 15)
        except OSError:
            pass


def _is_companion_brain(pid: int) -> bool:
    try:
        import psutil

        cmd = " ".join(psutil.Process(pid).cmdline()).lower()
        return "run.py" in cmd and "--brain" in cmd
    except ImportError:
        pass
    except Exception:
        return False
    if os.name == "nt":  # no psutil: ask Windows for the command line
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
                capture_output=True, text=True, timeout=20,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.lower()
            return "run.py" in out and "--brain" in out
        except Exception:
            return False
    return False


def stop_stale_brain() -> None:
    """A brain left over from an earlier run keeps serving OLD settings and OLD code
    (and blocks the new one from starting). Stop it - by pid file AND by who owns the port."""
    pidfile = ROOT / "data" / "brain.pid"
    candidates: set[int] = set()
    try:
        candidates.add(int(pidfile.read_text().strip()))
    except (OSError, ValueError):
        pass
    try:
        from core.config import load_config

        port = int(load_config()["brain"]["port"])
    except Exception:
        port = 8765
    candidates.update(_port_owner_pids(port))
    for pid in candidates:
        if _is_companion_brain(pid):
            _kill(pid)
    if candidates:
        time.sleep(1.0)  # let the port free up
    try:
        pidfile.unlink()
    except OSError:
        pass


def run_both(console: bool) -> int:
    from core.config import get_token

    get_token()  # create the shared secret before either side needs it
    stop_stale_brain()

    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        exe = exe[: -len("pythonw.exe")] + "python.exe"
    kwargs = {"cwd": str(ROOT)}
    if not console:
        kwargs["stdout"] = subprocess.DEVNULL
        kwargs["stderr"] = subprocess.DEVNULL
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    brain = subprocess.Popen([exe, str(ROOT / "run.py"), "--brain"], **kwargs)
    import time
    time.sleep(3)  # Wait for the brain to start before opening the UI
    try:
        from face.app_web import main as face_main
        return face_main()
    finally:
        brain.terminate()
        try:
            brain.wait(timeout=5)
        except subprocess.TimeoutExpired:
            brain.kill()


def run_cli() -> int:
    import asyncio

    from core.config import get_token, load_config
    from tools.cli import run as cli_main

    cfg = load_config()
    token = get_token()
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        exe = exe[: -len("pythonw.exe")] + "python.exe"
    kwargs = {"cwd": str(ROOT), "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    brain = subprocess.Popen([exe, str(ROOT / "run.py"), "--brain"], **kwargs)
    try:
        return asyncio.run(cli_main(cfg["brain"]["host"], int(cfg["brain"]["port"]), token, cfg))
    finally:
        if brain.poll() is None:
            brain.terminate()
            try:
                brain.wait(timeout=5)
            except subprocess.TimeoutExpired:
                brain.kill()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--brain", action="store_true", help="run only the brain")
    parser.add_argument("--face", action="store_true", help="run only the mascot")
    parser.add_argument("--cli", action="store_true", help="run the interactive terminal client")
    parser.add_argument("--console", action="store_true", help="show brain output in this console")
    args = parser.parse_args()
    try:
        if args.brain:
            from brain.server import main as brain_main

            brain_main()
            return 0
        if args.face:
            from face.app_web import main as face_main

            return face_main()
        if args.cli:
            return run_cli()
        return run_both(args.console)
    except ImportError as exc:
        fatal(f"A required package is missing ({exc}).\n\nRun install.bat once, then try again.")
        return 1
    except Exception:
        fatal("Unexpected error:\n\n" + traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())

