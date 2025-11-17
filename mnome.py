#!/usr/bin/env python3
import os
import sys

# --- Check GNOME desktop environment ---
desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
if "GNOME" not in desktop:
    print("Error: GNOME Desktop Environment not detected.")
    sys.exit(1)

# --- Check tkinter installation ---
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
except Exception:
    print("Error: tkinter GUI library is not installed.")
    sys.exit(1)

# --- GUI App ---
def create_launcher():
    exec_path = entry_exec.get().strip()
    icon_path = entry_icon.get().strip()

    if not exec_path or not os.path.isfile(exec_path):
        messagebox.showerror("Error", "Executable path is invalid.")
        return

    app_name = os.path.splitext(os.path.basename(exec_path))[0]
    desktop_path = os.path.expanduser(f"~/.local/share/applications/{app_name}.desktop")

    desktop_entry = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={app_name}",
        f"Exec={exec_path}",
        "Terminal=false",
        "Categories=Utility;"
    ]

    if icon_path and os.path.isfile(icon_path):
        desktop_entry.append(f"Icon={icon_path}")

    try:
        with open(desktop_path, "w") as f:
            f.write("\n".join(desktop_entry))
        os.chmod(desktop_path, 0o755)
        messagebox.showinfo("Success", f"Launcher added:\n{desktop_path}")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to write .desktop file:\n{e}")


# --- GUI Window ---
root = tk.Tk()
root.title("GNOME Menu Launcher Creator")
root.geometry("430x220")
root.resizable(False, False)

# Executable
tk.Label(root, text="Executable Path:").pack(anchor="w", padx=10, pady=5)
frame1 = tk.Frame(root)
frame1.pack(fill="x", padx=10)
entry_exec = tk.Entry(frame1, width=40)
entry_exec.pack(side="left", fill="x", expand=True)
tk.Button(frame1, text="Browse", command=lambda: entry_exec.insert(0, filedialog.askopenfilename())).pack(side="right")

# Icon
tk.Label(root, text="Icon Path (optional):").pack(anchor="w", padx=10, pady=5)
frame2 = tk.Frame(root)
frame2.pack(fill="x", padx=10)
entry_icon = tk.Entry(frame2, width=40)
entry_icon.pack(side="left", fill="x", expand=True)
tk.Button(frame2, text="Browse", command=lambda: entry_icon.insert(0, filedialog.askopenfilename())).pack(side="right")

# Button
tk.Button(root, text="Create Launcher", command=create_launcher, height=2).pack(pady=15)

root.mainloop()
