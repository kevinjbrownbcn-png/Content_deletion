# --- Imports & Setup ---
# Standard library modules for file/folder operations, system info, and timestamps.
# send2trash is a third-party library that moves files to the OS recycle bin
# instead of deleting them permanently.
import os
import sys
import shutil
import datetime
from send2trash import send2trash

# --- Base Directory Detection ---
# Determines where the script/executable is located so that config and log paths
# are always resolved relative to it. Handles two cases:
#   - Running as a compiled EXE (e.g. via PyInstaller): uses sys.executable
#   - Running as a normal .py script: uses __file__
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(__file__)

# --- Config & Log Paths ---
# CONFIG_FILE: expects a folders_config.txt next to the script/executable,
#              which defines the base path and folder structure to clean.
# LOG_DIR: a logs/ folder next to the script/executable where deletion logs are saved.
#          Created automatically if it doesn't already exist.
CONFIG_FILE = os.path.join(BASE_DIR, "folders_config.txt")
LOG_DIR = os.path.join(BASE_DIR, "logs")

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

def parse_config_file():
    """Parses base path and folder structure from the config file."""
    # --- parse_config_file ---
    # Reads folders_config.txt and builds a list of relative folder paths.
    # Expected config format:
    #   @base=C:\Users\You\Documents   <- sets the root directory
    #   ParentFolder                   <- top-level folder
    #       SubFolder                  <- nested using tabs or 4 spaces per level
    #           DeepFolder
    #
    # Rules:
    #   - Lines starting with # or blank lines are ignored (comments/whitespace)
    #   - @base= sets the root path all other folders are relative to
    #   - Indentation determines nesting: 1 tab = 1 level, 4 spaces = 1 level
    #   - A path_stack tracks the current folder hierarchy to build full relative paths
    if not os.path.exists(CONFIG_FILE):
        raise FileNotFoundError(f"Config file not found: {CONFIG_FILE}")

    base_folder = None
    subfolders = []
    path_stack = []

    with open(CONFIG_FILE, 'r') as f:
        for line_no, line in enumerate(f, start=1):
            raw_line = line.rstrip('\n')
            stripped = raw_line.strip()

            if not stripped or stripped.startswith("#"):
                continue

            if stripped.lower().startswith("@base="):
                base_folder = stripped[len("@base="):].strip()
                continue

            leading_whitespace = raw_line[:len(raw_line) - len(raw_line.lstrip())]
            # Normalise tabs and spaces to one unit (1 tab == 4 spaces) so
            # mixed indentation can't produce a different level than intended.
            normalised = leading_whitespace.replace('\t', '    ')
            if len(normalised) % 4 != 0:
                raise ValueError(
                    f"folders_config.txt line {line_no}: indentation must be in "
                    f"units of 1 tab or 4 spaces: {raw_line!r}"
                )
            level = len(normalised) // 4

            if level > len(path_stack):
                raise ValueError(
                    f"folders_config.txt line {line_no}: indentation jumps from "
                    f"level {len(path_stack)} to {level} — skipped a parent folder: {stripped!r}"
                )
            path_stack = path_stack[:level]

            folder_name = stripped.rstrip("\\/")
            path_stack.append(folder_name)
            rel_path = os.path.join(*path_stack)
            subfolders.append(rel_path)

    if not base_folder:
        raise ValueError("Missing @base=... line in folders_config.txt")

    return base_folder, subfolders

def get_full_paths(validate_paths=True):
    """Returns a dict of {relative_path: full_path} based on config file."""
    # --- get_full_paths ---
    # Calls parse_config_file() and joins each relative folder path onto the base
    # directory to produce absolute paths. Returns a dict of {relative: full_path}.
    # If validate_paths=True, prints a warning for any path that doesn't exist on disk.
    base_folder, rel_paths = parse_config_file()
    base_abs = os.path.abspath(base_folder)
    full_paths = {}

    for rel in rel_paths:
        full_path = os.path.abspath(os.path.join(base_folder, rel))
        if os.path.commonpath([base_abs, full_path]) != base_abs:
            raise ValueError(
                f"folders_config.txt: '{rel}' resolves outside of @base "
                f"({full_path}) — refusing to load it."
            )
        if validate_paths and not os.path.exists(full_path):
            print(f"⚠️ Warning: Path does not exist: {full_path}")
        full_paths[rel] = full_path

    return full_paths

def get_log_path():
    """Returns the path to a new timestamped log file."""
    # --- get_log_path ---
    # Generates a unique log file path using the current date and time,
    # e.g. logs/deletion_log_2026-04-06_14-30-00.txt
    # A new file is produced for each cleaning run so logs are never overwritten.
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return os.path.join(LOG_DIR, f"deletion_log_{timestamp}.txt")

def delete_folder_contents(path, use_recycle_bin=False, log_func=None):
    """Deletes contents inside a given folder."""
    # --- delete_folder_contents ---
    # The core deletion function. Clears everything inside a given folder (not the
    # folder itself). Behaviour:
    #   - Skips silently if the path doesn't exist or is already empty
    #   - use_recycle_bin=True: sends items to the OS recycle bin via send2trash (recoverable)
    #   - use_recycle_bin=False: permanently deletes files (os.unlink) and folders (shutil.rmtree)
    #   - Tracks any failures individually so a partial deletion is still reported
    #   - log_func is a callback — the caller decides how/where to write log output
    if not os.path.exists(path):
        if log_func:
            log_func(f"⚠️ Skipping: Path not found: {path}")
        return

    contents = os.listdir(path)
    if not contents:
        if log_func:
            log_func(f"ℹ️ No contents to delete in {path}")
        return

    success = True
    failures = []

    for item in contents:
        item_path = os.path.join(path, item)
        try:
            if use_recycle_bin:
                send2trash(item_path)
            else:
                if os.path.isfile(item_path) or os.path.islink(item_path):
                    os.unlink(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
        except Exception as e:
            failures.append((item_path, str(e)))
            success = False

    if log_func:
        if success:
            log_func(f"✅ Contents of {path} deleted ({'recycle bin' if use_recycle_bin else 'permanent'})")
        else:
            log_func(f"⚠️ Partial deletion in {path}. Failures:")
            for fail_path, reason in failures:
                log_func(f"   ❌ {fail_path} — {reason}")
