#!/usr/bin/env python3
"""mnome — create and manage GNOME .desktop launchers."""

from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import customtkinter as ctk
from PIL import Image
from tkinter import filedialog, messagebox

APP_TITLE = "mnome"
SUBTITLE = "GNOME launcher manager"
FOOTER = "by sudocode"
CREATE_TAB = "Create"
MANAGE_TAB = "Manage"
MANAGED_KEY = "X-Mnome-Managed"
CREATED_KEY = "X-Mnome-Created"

DATA_HOME = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
APPS_DIR = DATA_HOME / "applications"
ICON_DIRS = [
    DATA_HOME / "icons",
    Path.home() / ".icons",
    Path("/usr/local/share/icons"),
    Path("/usr/share/icons"),
    Path("/usr/share/pixmaps"),
]
CATEGORIES = ["Utility", "Development", "Education", "Finance", "Game", "Graphics",
              "Network", "Office", "Science", "Settings", "System"]

# design tokens
CARD = ("gray93", "gray17")
CARD_BORDER = ("gray82", "gray24")
MUTED = "gray"
RADIUS = 14
ICON_BOX = 92          # preview icon box, adapts to window height
THUMB = 40             # launcher thumb in the manage list


# --------------------------------------------------------------------------- #
# .desktop helpers
# --------------------------------------------------------------------------- #
def parse_desktop(path: Path) -> dict[str, str]:
    """Read the [Desktop Entry] group of a .desktop file."""
    entry: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return entry

    in_group = False
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            in_group = line == "[Desktop Entry]"
        elif in_group and "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            entry[key.strip()] = value.strip()
    return entry


def resolve_icon(value: str) -> Path | None:
    """Accept both an absolute icon path and a themed icon name."""
    if not value:
        return None
    candidate = Path(os.path.expanduser(value))
    if candidate.is_file():
        return candidate
    if candidate.suffix:
        return None

    for root in ICON_DIRS:
        if not root.is_dir():
            continue
        for pattern in (f"**/{candidate}.png", f"**/{candidate}.svg", f"**/{candidate}.xpm"):
            for hit in sorted(root.glob(pattern)):
                if hit.is_file():
                    return hit
    return None


def load_icon(path: Path | None, size: int):
    """Load an icon file into a CTkImage, or None when it is not a raster image."""
    if path is None:
        return None
    try:
        with Image.open(path) as img:
            img = img.convert("RGBA")
            img.thumbnail((size, size), Image.LANCZOS)
            return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
    except Exception:
        return None


def scan_launchers() -> list[dict]:
    """Every launcher in the user applications directory."""
    if not APPS_DIR.is_dir():
        return []

    launchers = []
    for desktop in sorted(APPS_DIR.glob("*.desktop")):
        entry = parse_desktop(desktop)
        if not entry.get("Exec") or entry.get("NoDisplay", "false").lower() == "true":
            continue
        launchers.append({
            "path": desktop,
            "name": entry.get("Name") or desktop.stem,
            "exec": entry.get("Exec", ""),
            "icon": entry.get("Icon", ""),
            "comment": entry.get("Comment", ""),
            "categories": entry.get("Categories", ""),
            "terminal": entry.get("Terminal", "false").lower() == "true",
            "managed": entry.get(MANAGED_KEY, "").lower() == "true",
        })
    return launchers


def refresh_menu() -> None:
    if shutil.which("update-desktop-database"):
        subprocess.Popen(["update-desktop-database", str(APPS_DIR)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def open_folder(folder: Path) -> None:
    if folder.is_dir():
        subprocess.Popen(["xdg-open", str(folder)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def set_entry(entry: ctk.CTkEntry, value: str) -> None:
    entry.delete(0, "end")
    entry.insert(0, value)


def safe_stem(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


# --------------------------------------------------------------------------- #
# Small widgets
# --------------------------------------------------------------------------- #
def card(parent, **kwargs) -> ctk.CTkFrame:
    return ctk.CTkFrame(parent, corner_radius=RADIUS, fg_color=CARD,
                        border_width=1, border_color=CARD_BORDER, **kwargs)


def field_label(parent, text: str, row: int, column: int = 0) -> ctk.CTkLabel:
    label = ctk.CTkLabel(parent, text=text, anchor="w", text_color=MUTED,
                         font=ctk.CTkFont(size=11, weight="bold"))
    label.grid(row=row, column=column, sticky="w", padx=20, pady=(16, 6))
    return label


def browse_row(parent, row: int, placeholder: str, command,
               column: int = 0, padx: int = 20) -> ctk.CTkEntry:
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    frame.grid(row=row, column=column, sticky="ew", padx=padx)
    frame.grid_columnconfigure(0, weight=1)
    entry = ctk.CTkEntry(frame, placeholder_text=placeholder, height=34,
                         border_width=1, border_color=CARD_BORDER)
    entry.grid(row=0, column=0, sticky="ew")
    ctk.CTkButton(frame, text="Browse", width=84, height=34, corner_radius=8,
                  fg_color="transparent", border_width=1, border_color=CARD_BORDER,
                  command=command).grid(row=0, column=1, padx=(8, 0))
    return entry


def text_field(parent, row: int, placeholder: str, column: int = 0,
               padx: int = 20) -> ctk.CTkEntry:
    entry = ctk.CTkEntry(parent, placeholder_text=placeholder, height=34,
                         border_width=1, border_color=CARD_BORDER)
    entry.grid(row=row, column=column, sticky="ew", padx=padx)
    return entry


def mono(size: int = 11) -> ctk.CTkFont:
    return ctk.CTkFont(family="monospace", size=size)


# --------------------------------------------------------------------------- #
# GUI
# --------------------------------------------------------------------------- #
class Mnome(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.icons: dict[str, object] = {}
        self.entries: dict[str, ctk.CTkEntry] = {}
        self._resize_job: str | None = None

        self.title(APP_TITLE)
        self.geometry("900x680")
        self.minsize(720, 520)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_tabs()
        self._build_create_tab()
        self._build_manage_tab()

        ctk.CTkLabel(self, text=FOOTER, text_color="gray",
                     font=ctk.CTkFont(size=10)).grid(row=2, column=0, pady=(8, 6))

        self.bind("<Configure>", self._on_resize)
        self.after(120, self._center)
        self.after(200, self.refresh_list)

    def _center(self) -> None:
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_width()) // 2
        y = (self.winfo_screenheight() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    # ------------------------------------------------------------------ chrome
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        self.title_label = ctk.CTkLabel(header, text=APP_TITLE,
                                        font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.pack(side="left")
        ctk.CTkLabel(header, text=SUBTITLE, text_color=MUTED).pack(
            side="left", padx=(12, 0), pady=(10, 0))

    def _build_tabs(self) -> None:
        self.tabs = ctk.CTkTabview(self, fg_color="transparent", corner_radius=RADIUS)
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 4))
        self.create_tab = self.tabs.add(CREATE_TAB)
        self.manage_tab = self.tabs.add(MANAGE_TAB)
        self.tabs.configure(command=self.refresh_list)

    def _on_resize(self, event) -> None:
        if event.widget is not self:
            return
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(120, self._apply_metrics)

    def _apply_metrics(self) -> None:
        """Keep the layout balanced while the window is resized."""
        self._resize_job = None
        height = self.winfo_height()
        box = 96 if height >= 720 else 76 if height >= 600 else 64
        self.title_label.configure(font=ctk.CTkFont(size=24 if height >= 700 else 20,
                                                    weight="bold"))
        self.preview_icon.configure(width=box, height=box,
                                    font=ctk.CTkFont(size=int(box * 0.45)))
        self.create_button.configure(height=46 if height >= 700 else 40)

    # ------------------------------------------------------------------ create
    def _build_create_tab(self) -> None:
        tab = self.create_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        scroll = ctk.CTkScrollableFrame(tab, corner_radius=0, fg_color="transparent")
        scroll.grid(row=0, column=0, sticky="nsew")
        inner = ctk.CTkFrame(scroll, fg_color="transparent")
        inner.grid(row=0, column=0, sticky="nsew", padx=(6, 10), pady=(8, 8))
        inner.grid_columnconfigure(0, weight=3, uniform="")
        inner.grid_columnconfigure(1, weight=2, uniform="")
        inner.grid_rowconfigure(0, weight=1)

        # ---- form
        form = card(inner)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        form.grid_columnconfigure(0, weight=1)

        self.entries["name"] = text_field(form, 1, "Telegram")
        field_label(form, "Name", 0)
        self.entries["exec"] = browse_row(form, 3, "/usr/bin/telegram-desktop", self.pick_executable)
        field_label(form, "Executable", 2)
        self.entries["args"] = text_field(form, 5, "--no-sandbox")
        field_label(form, "Arguments (optional)", 4)
        self.entries["icon"] = browse_row(form, 7, "/usr/share/icons/…/telegram.png", self.pick_icon)
        field_label(form, "Icon", 6)

        field_label(form, "Category", 8)
        self.category = ctk.CTkOptionMenu(form, values=CATEGORIES, height=34,
                                          corner_radius=8, command=self.pick_category)
        self.category.grid(row=9, column=0, sticky="ew", padx=20)
        self.entries["categories"] = text_field(form, 10, "Network;InstantMessaging;")
        self.entries["comment"] = text_field(form, 12, "Telegram Desktop")
        field_label(form, "Comment", 11)

        self.terminal = ctk.CTkSwitch(form, text="Run in a terminal", command=self.update_preview)
        self.terminal.grid(row=13, column=0, sticky="w", padx=20, pady=(18, 4))

        self.create_button = ctk.CTkButton(form, text="Create launcher", height=44,
                                           corner_radius=10,
                                           font=ctk.CTkFont(size=14, weight="bold"),
                                           command=self.create_launcher)
        self.create_button.grid(row=14, column=0, sticky="ew", padx=20, pady=(10, 20))
        form.grid_rowconfigure(15, weight=1)

        for entry in self.entries.values():
            entry.bind("<KeyRelease>", self.update_preview)

        # ---- preview
        side = card(inner)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(side, text="Preview", text_color=MUTED, anchor="w",
                     font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=20, pady=(18, 0))

        self.preview_icon = ctk.CTkLabel(side, text="▣", width=ICON_BOX, height=ICON_BOX,
                                         corner_radius=16, font=ctk.CTkFont(size=42))
        self.preview_icon.grid(row=1, column=0, pady=(18, 0))
        self.preview_name = ctk.CTkLabel(side, text="—", font=ctk.CTkFont(size=16, weight="bold"),
                                         wraplength=220)
        self.preview_name.grid(row=2, column=0, padx=20, pady=(16, 2))
        self.preview_cmd = ctk.CTkLabel(side, text="Pick an executable", text_color=MUTED,
                                        font=mono(), wraplength=220, justify="center")
        self.preview_cmd.grid(row=3, column=0, padx=20, pady=(2, 0))

        divider = ctk.CTkFrame(side, height=1, fg_color=CARD_BORDER)
        divider.grid(row=4, column=0, sticky="ew", padx=20, pady=20)
        ctk.CTkLabel(side, text="Target file", text_color=MUTED, anchor="w",
                     font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=5, column=0, sticky="w", padx=20)
        self.preview_path = ctk.CTkLabel(side, text="", text_color=MUTED, font=mono(10),
                                         wraplength=220, justify="center")
        self.preview_path.grid(row=6, column=0, sticky="ew", padx=20, pady=(6, 0))
        ctk.CTkButton(side, text="Open applications folder", height=32, corner_radius=8,
                      fg_color="transparent", border_width=1, border_color=CARD_BORDER,
                      command=lambda: open_folder(APPS_DIR)).grid(
            row=7, column=0, sticky="ew", padx=20, pady=(20, 20))
        side.grid_rowconfigure(8, weight=1)

    def pick_executable(self) -> None:
        path = filedialog.askopenfilename(title="Select executable")
        if path:
            set_entry(self.entries["exec"], path)
            if not self.entries["name"].get().strip():
                set_entry(self.entries["name"], Path(path).name)
            self.update_preview()

    def pick_icon(self) -> None:
        path = filedialog.askopenfilename(
            title="Select icon",
            filetypes=[("Images", "*.png *.svg *.xpm *.jpg *.jpeg"), ("All files", "*.*")])
        if path:
            set_entry(self.entries["icon"], path)
            self.update_preview()

    def pick_category(self, value: str) -> None:
        set_entry(self.entries["categories"], f"{value};")

    def update_preview(self, *_args) -> None:
        name = self.entries["name"].get().strip() or Path(
            self.entries["exec"].get().strip() or "app").name
        command = " ".join(p for p in (self.entries["exec"].get().strip(),
                                       self.entries["args"].get().strip()) if p)

        self.preview_name.configure(text=name)
        self.preview_cmd.configure(text=command or "Pick an executable")
        self.preview_path.configure(text=(APPS_DIR / f"mnome-{safe_stem(name)}.desktop").as_posix())

        value = self.entries["icon"].get().strip()
        if value and value not in self.icons:
            self.icons[value] = load_icon(resolve_icon(value), ICON_BOX - 24)
        image = self.icons.get(value)
        if image is not None:
            self.preview_icon.configure(image=image, text="")
        else:
            self.preview_icon.configure(image=None, text="▣")

    # ------------------------------------------------------------------ manage
    def _build_manage_tab(self) -> None:
        tab = self.manage_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=10, pady=(12, 4))
        bar.grid_columnconfigure(0, weight=1)
        self.search = ctk.CTkEntry(bar, placeholder_text="Search launchers…", height=34,
                                   border_width=1, border_color=CARD_BORDER)
        self.search.grid(row=0, column=0, sticky="ew")
        self.search.bind("<KeyRelease>", lambda _e: self.refresh_list())
        ctk.CTkButton(bar, text="Rescan", width=96, height=34, corner_radius=8,
                      fg_color="transparent", border_width=1, border_color=CARD_BORDER,
                      command=self.refresh_list).grid(row=0, column=1, padx=(10, 0))

        info = ctk.CTkFrame(tab, fg_color="transparent")
        info.grid(row=1, column=0, sticky="ew", padx=12, pady=(4, 6))
        self.count = ctk.CTkLabel(info, text="", text_color=MUTED, font=ctk.CTkFont(size=12))
        self.count.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(info, text="Open folder", width=110, height=28, corner_radius=8,
                      fg_color="transparent", border_width=1, border_color=CARD_BORDER,
                      command=lambda: open_folder(APPS_DIR)).grid(row=0, column=1)

        self.list = ctk.CTkScrollableFrame(tab, corner_radius=0, fg_color="transparent")
        self.list.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.list.grid_columnconfigure(0, weight=1)

    def refresh_list(self) -> None:
        for child in self.list.winfo_children():
            child.destroy()

        items = scan_launchers()
        query = self.search.get().strip().lower()
        if query:
            items = [i for i in items
                     if query in i["name"].lower() or query in i["path"].name.lower()]
        managed = sum(1 for i in items if i["managed"])
        self.count.configure(text=f"{len(items)} launcher(s)  ·  {managed} created by mnome")

        if not items:
            ctk.CTkLabel(self.list, text="Nothing here yet.\nCreate one on the Create tab.",
                         text_color=MUTED).grid(row=0, column=0, pady=40)
            return
        for row, item in enumerate(items):
            self._render_card(item, row)

    def _render_card(self, item: dict, row: int) -> None:
        holder = card(self.list)
        holder.grid(row=row, column=0, sticky="ew", pady=4, padx=2)
        holder.grid_columnconfigure(1, weight=1)
        holder.grid_columnconfigure(2, weight=0)

        key = item["icon"] or item["path"].name
        if key not in self.icons:
            self.icons[key] = load_icon(resolve_icon(item["icon"]), THUMB)
        thumb = ctk.CTkLabel(holder, text="▣", width=THUMB, height=THUMB, corner_radius=10,
                             font=ctk.CTkFont(size=20))
        if self.icons[key] is not None:
            thumb.configure(image=self.icons[key], text="")
        thumb.grid(row=0, column=0, rowspan=2, padx=(16, 12), pady=14)

        title = ctk.CTkFrame(holder, fg_color="transparent")
        title.grid(row=0, column=1, sticky="ew", pady=(12, 0))
        ctk.CTkLabel(title, text=item["name"], anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")
        if item["managed"]:
            ctk.CTkLabel(title, text="mnome", text_color=MUTED,
                         font=ctk.CTkFont(size=11)).pack(side="left", padx=(8, 0))
        ctk.CTkLabel(holder, text=item["path"].name, anchor="w", text_color=MUTED,
                     font=mono(11)).grid(row=1, column=1, sticky="ew", pady=(2, 12))

        buttons = ctk.CTkFrame(holder, fg_color="transparent")
        buttons.grid(row=0, column=2, rowspan=2, padx=16)
        ctk.CTkButton(buttons, text="Edit", width=70, height=30, corner_radius=8,
                      fg_color="transparent", border_width=1, border_color=CARD_BORDER,
                      command=lambda: self.load(item)).pack(side="left")
        ctk.CTkButton(buttons, text="Delete", width=76, height=30, corner_radius=8,
                      fg_color="#b3261e", hover_color="#8c1d18",
                      command=lambda: self.delete(item)).pack(side="left", padx=(8, 0))

    def load(self, item: dict) -> None:
        """Load an existing launcher back into the create form."""
        entry = parse_desktop(item["path"])
        exec_value = entry.get("Exec", "")
        args = ""
        if " " in exec_value:
            parts = exec_value.split()
            args, exec_value = " ".join(parts[1:]), parts[0]

        self.tabs.set(CREATE_TAB)
        for key, value in (("name", item["name"]), ("exec", exec_value), ("args", args),
                           ("icon", entry.get("Icon", "")), ("categories", item["categories"]),
                           ("comment", item["comment"])):
            set_entry(self.entries[key], value)
        self.terminal.set(item["terminal"])
        self.update_preview()

    def delete(self, item: dict) -> None:
        if not messagebox.askyesno(APP_TITLE,
                                   f"Delete this launcher?\n\n{item['name']}\n{item['path']}",
                                   parent=self):
            return
        try:
            item["path"].unlink()
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"Delete failed:\n{exc}", parent=self)
            return
        self.icons.clear()
        refresh_menu()
        self.refresh_list()

    # ------------------------------------------------------------------ action
    def create_launcher(self) -> None:
        exec_path = os.path.expanduser(self.entries["exec"].get().strip())
        icon_path = os.path.expanduser(self.entries["icon"].get().strip())

        if not exec_path:
            messagebox.showerror(APP_TITLE, "Executable path is required.", parent=self)
            return
        if not os.path.exists(exec_path) and not messagebox.askyesno(
                APP_TITLE, f"Not found:\n{exec_path}\n\nCreate it anyway?", parent=self):
            return
        if icon_path and not os.path.exists(icon_path) and not messagebox.askyesno(
                APP_TITLE, f"Icon not found:\n{icon_path}\n\nCreate it without an icon?",
                parent=self):
            return

        name = self.entries["name"].get().strip() or Path(exec_path).name
        target = APPS_DIR / f"mnome-{safe_stem(name)}.desktop"
        if target.exists() and not messagebox.askyesno(
                APP_TITLE, f"{target.name} already exists.\nOverwrite it?", parent=self):
            return

        lines = [
            "[Desktop Entry]",
            "Version=1.0",
            "Type=Application",
            f"Name={name}",
            f"Exec={' '.join(p for p in (exec_path, self.entries['args'].get().strip()) if p)}",
            f"Icon={icon_path}",
            f"Terminal={'true' if self.terminal.get() else 'false'}",
            f"Categories={self.entries['categories'].get().strip() or 'Utility;'}",
            f"Comment={self.entries['comment'].get().strip()}",
            "StartupNotify=true",
            f"{MANAGED_KEY}=true",
            f"{CREATED_KEY}={datetime.now():%Y-%m-%dT%H:%M:%S}",
        ]

        try:
            APPS_DIR.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(lines) + "\n", encoding="utf-8")
            target.chmod(0o755)
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"Could not write launcher:\n{exc}", parent=self)
            return

        refresh_menu()
        messagebox.showinfo(APP_TITLE, f"Launcher created:\n{target}", parent=self)
        self.tabs.set(MANAGE_TAB)
        self.refresh_list()


def main() -> None:
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")
    Mnome().mainloop()


if __name__ == "__main__":
    main()