# --- Imports ---
# tkinter is Python's built-in GUI library. messagebox handles popups, ttk provides
# themed widgets. defaultdict is used to group folders by their top-level parent.
# cleaner_logic provides the core config/deletion/logging functions. theme applies
# Kevin's standard dark/light colour scheme and remembers the chosen variant.
import os
import sys
import webbrowser
import tkinter as tk
from tkinter import messagebox, ttk
from collections import defaultdict
from cleaner_logic import get_full_paths, delete_folder_contents, get_log_path, BASE_DIR
import theme

def main():
    # --- Window Setup ---
    # Creates the main application window and sets its title.
    root = tk.Tk()
    root.title("Folder Cleaner")

    style = ttk.Style(root)
    current_theme = {"name": theme.load_theme_preference()}

    # --- Header ---
    # Holds the title and the light/dark theme toggle button.
    header = ttk.Frame(root)
    header.pack(fill="x", side="top")
    header.columnconfigure(0, weight=1)

    title_label = ttk.Label(header, text="Folder Cleaner", font=(theme.FONT_FAMILY, 12, "bold"))
    title_label.grid(row=0, column=0, sticky="w", padx=10, pady=8)

    theme_btn = ttk.Button(header, text="")
    theme_btn.grid(row=0, column=1, sticky="e", padx=10, pady=8)

    # --- Scrollable Frame ---
    # Builds a scrollable area to hold the folder checkboxes. This ensures the UI
    # stays usable even if the config defines a large number of folders.
    # Structure: a container Frame holds a Canvas + Scrollbar side by side.
    # The actual checkbox widgets live in scrollable_frame, which sits inside the Canvas.
    # The <Configure> binding keeps the scroll region in sync as the content grows.
    container = ttk.Frame(root)
    container.pack(fill="both", expand=True)

    canvas = tk.Canvas(container)
    scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    scrollable_frame = ttk.Frame(canvas)

    scrollable_frame.bind(
        "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # --- Load Folder Paths ---
    # Reads folders_config.txt via cleaner_logic and returns a dict of
    # {relative_path: full_path}. validate_paths=False skips existence checks here
    # since missing folders are handled separately below.
    folders_dict = get_full_paths(validate_paths=False)
    folder_keys = list(folders_dict.keys())

    # --- Missing Folder Warning ---
    # Checks which configured folders don't actually exist on disk and shows a
    # warning popup listing them, so the user knows before they try to clean anything.
    missing_folders = [rel for rel, path in folders_dict.items() if not os.path.exists(path)]
    if missing_folders:
        message = "Warning: The following folders do not exist:\n\n" + "\n".join(missing_folders)
        messagebox.showwarning("Missing Folders", message)

    # --- Group Folders by Top-Level Parent ---
    # Organises the flat list of relative paths into a dict keyed by the top-level
    # folder name, with its subfolders as a list of values. This drives the
    # parent/child checkbox layout.
    # e.g. {"Downloads": ["Downloads\Old", "Downloads\Temp"], "Desktop": []}
    grouped = defaultdict(list)
    for key in folder_keys:
        parts = key.split(os.sep)
        if len(parts) > 1:
            grouped[parts[0]].append(key)
        else:
            grouped[key]  # create entry for top-level even if no children

    selections = {}
    top_vars = {}

    # --- Parent Checkbox Toggle ---
    # When a top-level checkbox is ticked/unticked, this function sets all of its
    # child subfolder checkboxes to match, acting as a "select all" for that group.
    def toggle_subfolders(top_key):
        state = top_vars[top_key].get()
        for subkey in grouped[top_key]:
            selections[subkey].set(state)

    # --- Build Checkbox UI ---
    # Renders one checkbox per folder. Top-level folders are indented less (padx=10)
    # and their checkboxes call toggle_subfolders to control their children.
    # Subfolders are indented further (padx=30) and are controlled independently or
    # via their parent. Each checkbox's BooleanVar is stored in `selections` so the
    # delete function can check which ones are ticked.
    for top_key in sorted(grouped.keys()):
        if grouped[top_key]:
            var = tk.BooleanVar()
            chk = ttk.Checkbutton(scrollable_frame, text=top_key, variable=var,
                                   command=lambda k=top_key: toggle_subfolders(k))
            chk.pack(anchor='w', padx=10, pady=2)
            top_vars[top_key] = var

            for subkey in sorted(grouped[top_key]):
                sub_var = tk.BooleanVar()
                sub_chk = ttk.Checkbutton(scrollable_frame, text=subkey, variable=sub_var)
                sub_chk.pack(anchor='w', padx=30, pady=1)
                selections[subkey] = sub_var
        else:
            var = tk.BooleanVar()
            chk = ttk.Checkbutton(scrollable_frame, text=top_key, variable=var)
            chk.pack(anchor='w', padx=10, pady=2)
            selections[top_key] = var

    # --- Recycle Bin Option ---
    # A checkbox that lets the user choose between sending files to the OS recycle bin
    # (recoverable) or deleting them permanently. Passed directly to delete_folder_contents.
    recycle_bin_var = tk.BooleanVar()
    recycle_chk = ttk.Checkbutton(scrollable_frame, text="Move to Recycle Bin (instead of permanent delete)", variable=recycle_bin_var)
    recycle_chk.pack(anchor='w', padx=10, pady=10)

    # --- Delete Handler ---
    # Called when the Delete button is pressed. Shows a confirmation popup listing
    # exactly which folders were selected and whether the deletion is permanent or
    # via the recycle bin — if the user cancels, nothing happens. Otherwise it loops
    # through all checkboxes, and for every ticked folder calls delete_folder_contents,
    # writing a line per folder to a timestamped log file. A completion popup is shown
    # once all selected folders have been processed.
    def delete_selected():
        chosen = [key for key, var in selections.items() if var.get()]
        if not chosen:
            messagebox.showinfo("Nothing Selected", "No folders were selected.")
            return

        use_recycle_bin = recycle_bin_var.get()
        mode = "Recycle Bin" if use_recycle_bin else "PERMANENT delete"
        folder_list = "\n".join(f"  - {key}" for key in sorted(chosen))
        confirm = messagebox.askyesno(
            "Confirm",
            f"Mode: {mode}\n\nThe contents of these folders will be deleted:\n\n{folder_list}\n\nContinue?"
        )
        if not confirm:
            return

        log_path = get_log_path()
        with open(log_path, 'w', encoding='utf-8') as log_file:
            def log_func(message):
                log_file.write(message + "\n")

            for key in chosen:
                path = folders_dict[key]
                delete_folder_contents(path, use_recycle_bin=use_recycle_bin, log_func=log_func)

        messagebox.showinfo("Done", f"Selected folders cleaned.\n\nLog written to:\n{log_path}")

    # --- Delete Button ---
    # Triggers delete_selected when clicked.
    btn = ttk.Button(scrollable_frame, text="Delete Selected Folders", command=delete_selected)
    btn.pack(pady=10)

    # --- Footer ---
    # Minimal footer bar: just a link that opens README.md in the OS default
    # viewer. No copyright/tagline/nav-link block since this isn't part of a
    # larger site.
    footer = ttk.Frame(root, style="Footer.TFrame")
    footer.pack(fill="x", side="bottom")

    def open_readme():
        readme_path = os.path.join(BASE_DIR, "README.md")
        if not os.path.exists(readme_path):
            messagebox.showwarning("README Not Found", f"Could not find:\n{readme_path}")
            return
        try:
            os.startfile(readme_path)
        except OSError:
            webbrowser.open(readme_path)

    readme_link = ttk.Label(footer, text="README", style="FooterLink.TLabel", cursor="hand2")
    readme_link.pack(side="right", padx=10, pady=6)
    readme_link.bind("<Button-1>", lambda e: open_readme())

    # --- Theme Application ---
    # Applies the current palette to every themed widget, updates the toggle
    # button's label, and persists the choice so it's remembered next launch.
    def apply_current_theme():
        theme.apply_theme(root, style, canvas, current_theme["name"])
        theme_btn.configure(text="Light Mode" if current_theme["name"] == "dark" else "Dark Mode")

    def toggle_theme():
        current_theme["name"] = "light" if current_theme["name"] == "dark" else "dark"
        theme.save_theme_preference(current_theme["name"])
        apply_current_theme()

    theme_btn.configure(command=toggle_theme)
    apply_current_theme()

    # --- Start the GUI ---
    # Hands control to tkinter's event loop, which keeps the window open and
    # responsive until the user closes it.
    root.mainloop()

if __name__ == "__main__":
    main()
