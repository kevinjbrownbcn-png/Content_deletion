# --- build_exe.py ---
# Builds the Folder Cleaner executable with PyInstaller, targeting launcher.py
# as the entry point. Supports four modes:
#
#   regular  - windowed onedir build (default distributable)
#   onefile  - single-file windowed exe
#   onedir   - explicit onedir build, functionally the same as regular; kept
#              as its own named mode for parity with the documented convention
#   debug    - onedir build with a console attached and PyInstaller's own
#              debug output enabled, for troubleshooting a broken build. Pair
#              with `python launcher.py --debug` to also see the app's own
#              dev-tools diagnostic output at runtime.
#
# Usage:
#   python build_exe.py --mode regular
#   python build_exe.py --mode onefile
#   python build_exe.py --mode onedir
#   python build_exe.py --mode debug
import argparse
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENTRY_POINT = os.path.join(BASE_DIR, "launcher.py")
CONFIG_TEMPLATE = os.path.join(BASE_DIR, "folders_config_template.txt")


def build(mode):
    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--name", "cleaner_gui",
    ]

    args.append("--onefile" if mode == "onefile" else "--onedir")
    if mode == "debug":
        args += ["--console", "--debug=all"]
    else:
        args.append("--windowed")

    # Ship the template config so a fresh build has something to copy from;
    # the real folders_config.txt is user-provided and gitignored.
    if os.path.exists(CONFIG_TEMPLATE):
        sep = ";" if os.name == "nt" else ":"
        args += ["--add-data", f"{CONFIG_TEMPLATE}{sep}."]

    args.append(ENTRY_POINT)

    print(f"Running: {' '.join(args)}")
    subprocess.run(args, check=True, cwd=BASE_DIR)


def main():
    parser = argparse.ArgumentParser(description="Build the Folder Cleaner executable.")
    parser.add_argument(
        "--mode", choices=["regular", "onefile", "onedir", "debug"], default="regular",
        help="Build mode (default: regular = windowed onedir build)."
    )
    args = parser.parse_args()
    build(args.mode)


if __name__ == "__main__":
    main()
