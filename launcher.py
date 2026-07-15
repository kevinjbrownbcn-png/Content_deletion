# --- launcher.py ---
# Single entry point used both for `python launcher.py` and as the PyInstaller
# build target (see build_exe.py). Wraps cleaner_gui.main() so an uncaught
# exception is written to a crash log next to the exe instead of vanishing
# silently — the windowed/console=False build has no visible stderr.
# --debug enables the app's "dev tools" mode (paired with build_exe.py's debug
# build, which attaches a console): prints startup diagnostics and re-raises
# exceptions instead of swallowing them into a crash log.
import os
import sys
import traceback
import datetime

DEBUG = "--debug" in sys.argv

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(__file__)


def _write_crash_log(exc):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    crash_path = os.path.join(BASE_DIR, f"crash_{timestamp}.log")
    with open(crash_path, 'w', encoding='utf-8') as f:
        f.write("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    return crash_path


def main():
    if DEBUG:
        print(f"[dev tools] Folder Cleaner starting in debug mode (BASE_DIR={BASE_DIR})")

    import cleaner_gui
    try:
        cleaner_gui.main()
    except Exception as exc:
        crash_path = _write_crash_log(exc)
        if DEBUG:
            raise
        try:
            from tkinter import messagebox
            messagebox.showerror(
                "Folder Cleaner - Error",
                f"An unexpected error occurred.\n\nDetails were written to:\n{crash_path}"
            )
        except Exception:
            pass


if __name__ == "__main__":
    main()
