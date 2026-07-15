# Folder Cleaner

A small Windows desktop utility for clearing out the contents of configured folders — either permanently or via the Recycle Bin. Built with Python/tkinter and distributable as a standalone `.exe` via PyInstaller.

---

## Files

| File | Purpose |
|---|---|
| `cleaner_logic.py` | Core logic: config parsing, path resolution, deletion, logging |
| `cleaner_gui.py` | tkinter GUI that wraps the logic |
| `theme.py` | Dark/light colour palettes, ttk styling, and theme persistence |
| `launcher.py` | App entry point — wraps `cleaner_gui.main()` with crash logging and a `--debug` dev-tools mode |
| `build_exe.py` | Builds the executable (regular / one-file / one-dir / debug modes) |
| `cleaner_gui.spec` | PyInstaller build spec (alternative to `build_exe.py`), builds from `launcher.py` |
| `folders_config_template.txt` | Included template — copy to `folders_config.txt` and update `@base=` for your machine |

---

## How It Works

### 1. `folders_config.txt` — the config file

A pre-filled template (`folders_config_template.txt`) is included. Copy or rename it to `folders_config.txt` and place it next to the script or `.exe`.

**The only thing you should normally change is the `@base=` path.** Do not alter the subfolder structure unless instructed.

```
# Configuration for folder cleaner
# Set the base path below (absolute path, no trailing slash or backslash)
@base=C:\Work\Client\projects

# List of relative subfolders to clean:
# Indent with tabs or 4 spaces to define nested folders

FolderA\
    FolderA.1
    FolderA.2
        FolderA.2.1
FolderB\
    FolderB.1
FolderC

```

**Rules:**
- `@base=` sets the root path everything else is relative to — use an absolute path with no trailing slash
- Lines starting with `#` or blank lines are ignored
- Indentation defines nesting: one tab (or four spaces) = one level. Tabs and spaces can't be mixed within an indent, and you can't skip a level (e.g. going straight from top-level to two levels deep) — the config will fail to load with a clear error instead of silently misreading the structure
- Every resolved folder must stay under `@base` — a subfolder entry that resolves outside of it (e.g. via `..\`) is rejected rather than loaded
- The cleaner deletes the **contents** of each folder, not the folder itself

### 2. `cleaner_logic.py` — the engine

Provides the functions used by the GUI (and usable independently):

**`parse_config_file()`**
Reads `folders_config.txt` and returns the base path plus a list of relative folder paths, resolving indentation into proper nested paths. Raises `ValueError` on malformed indentation.

**`get_full_paths(validate_paths=True)`**
Joins the relative paths onto the base directory to produce absolute paths, and rejects any that resolve outside `@base`. Returns a `{relative: full_path}` dict. Pass `validate_paths=False` to skip existence warnings (used by the GUI on startup).

**`delete_folder_contents(path, use_recycle_bin=False, log_func=None)`**
Clears everything inside the given folder:
- Skips silently if the folder doesn't exist or is empty
- `use_recycle_bin=True` sends items to the OS Recycle Bin via `send2trash` (recoverable)
- `use_recycle_bin=False` permanently deletes files (`os.unlink`) and subdirectories (`shutil.rmtree`)
- Failures are caught individually — a partial deletion is still reported rather than crashing
- `log_func` is an optional callback; pass any function that accepts a string to capture log output

**`get_log_path()`**
Returns a fresh timestamped log file path under `logs/`.

The GUI opens a log file via `get_log_path()` and passes it as `log_func` for every run, so each cleaning run produces its own log (e.g. `deletion_log_2026-04-06_14-30-00.txt`) — never overwritten, never automatically pruned.

### 3. `cleaner_gui.py` — the interface

Launches a tkinter window with:
- A header with the app title and a **Light Mode / Dark Mode toggle** (defaults to dark, persisted between launches — see `theme.py`)
- A scrollable list of checkboxes, one per configured folder
- Top-level folders act as group toggles — ticking a parent ticks all its children
- A "Move to Recycle Bin" option (default: permanent delete)
- A confirmation dialog that lists exactly which folders are selected and whether the deletion will be permanent or via the Recycle Bin, before anything runs
- A startup warning if any configured folders are missing on disk
- A minimal footer with a **README** link that opens this file in your OS default viewer

### 4. `theme.py` — colour scheme

Applies Kevin's standard dark/light palette via `ttk.Style`. Dark is the default; the chosen variant is saved to `ui_settings.json` next to the script/exe (gitignored, regenerated per machine) so it's remembered on the next launch.

---

## Requirements

```
pip install send2trash
```

Python's `tkinter` is included in the standard library. Everything else (`os`, `sys`, `shutil`, `datetime`, `json`, `traceback`, `webbrowser`, `collections`) is also standard.

---

## Running as a Script

```bash
python launcher.py
```

Add `--debug` to print startup diagnostics and re-raise uncaught exceptions instead of writing them to a crash log:

```bash
python launcher.py --debug
```

Make sure `folders_config.txt` is in the same directory.

---

## Building a Standalone `.exe`

### Option A — `build_exe.py` (recommended)

```bash
pip install pyinstaller
python build_exe.py --mode regular
```

Modes:
| Mode | Description |
|---|---|
| `regular` | Windowed onedir build (default distributable) |
| `onefile` | Single-file windowed exe |
| `onedir` | Explicit onedir build (same as `regular`) |
| `debug` | Onedir build with a console attached and PyInstaller debug output — pair with `python launcher.py --debug` |

### Option B — `cleaner_gui.spec`

```bash
pip install pyinstaller
pyinstaller cleaner_gui.spec
```

Both build from `launcher.py`. The output will be at `dist/cleaner_gui/cleaner_gui.exe` (or `dist/cleaner_gui.exe` for `onefile`). The `folders_config.txt` embedded at build time is a starting default — you can replace it next to the `.exe` for the live config.

---

## Notes

- The cleaner only removes **contents inside** folders — the folders themselves are never deleted
- Logs accumulate in the `logs/` subdirectory and are never automatically pruned
- `regular`/`onedir`/`debug` builds set `console=False` except `debug`, so no terminal window appears in normal use
- Not Streamlit-prepped: this is a small, mostly-static internal utility built directly against local OS APIs (Recycle Bin, filesystem paths tied to one machine), which falls outside where a Streamlit parity build adds value
- No separate module-progress/pending-items tracking docs — this is a small, low-churn utility and this README covers it
