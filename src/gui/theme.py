"""Theme constants and ttk styling for the Contact Search Management System GUI."""

import tkinter as tk
from tkinter import ttk


COLORS = {
    "sidebar_bg": "#0F172A",
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#2563EB",
    "sidebar_text": "#E2E8F0",
    "sidebar_muted": "#94A3B8",
    "bg": "#F1F5F9",
    "surface": "#FFFFFF",
    "border": "#CBD5E1",
    "text": "#0F172A",
    "text_muted": "#64748B",
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "success": "#059669",
    "warning": "#D97706",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "row_alt": "#F8FAFC",
    "row_select": "#DBEAFE",
    "badge_bg": "#EFF6FF",
}

FONTS = {
    "brand": ("Segoe UI", 14, "bold"),
    "brand_sub": ("Segoe UI", 9),
    "page_title": ("Segoe UI", 18, "bold"),
    "page_sub": ("Segoe UI", 10),
    "section_title": ("Segoe UI", 11, "bold"),
    "stat_value": ("Segoe UI", 24, "bold"),
    "stat_label": ("Segoe UI", 10, "bold"),
    "body": ("Segoe UI", 10),
    "body_bold": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "nav": ("Segoe UI", 10, "bold"),
}


def configure_theme(root: tk.Tk) -> ttk.Style:
    """Configure ttk widget styles using a clean modern palette."""
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    root.configure(bg=COLORS["bg"])

    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Surface.TFrame", background=COLORS["surface"])
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"], font=FONTS["body"])
    style.configure(
        "Surface.TLabel",
        background=COLORS["surface"],
        foreground=COLORS["text"],
        font=FONTS["body"],
    )
    style.configure(
        "Muted.TLabel",
        background=COLORS["surface"],
        foreground=COLORS["text_muted"],
        font=FONTS["small"],
    )
    style.configure(
        "Section.TLabel",
        background=COLORS["surface"],
        foreground=COLORS["text"],
        font=FONTS["section_title"],
    )

    # Buttons
    style.configure(
        "Primary.TButton",
        background=COLORS["primary"],
        foreground="#FFFFFF",
        font=FONTS["body_bold"],
        borderwidth=0,
        padding=(12, 7),
    )
    style.map(
        "Primary.TButton",
        background=[("active", COLORS["primary_hover"]), ("disabled", "#93C5FD")],
        foreground=[("disabled", "#F8FAFC")],
    )

    style.configure(
        "Secondary.TButton",
        background="#E2E8F0",
        foreground=COLORS["text"],
        font=FONTS["body_bold"],
        borderwidth=0,
        padding=(10, 7),
    )
    style.map(
        "Secondary.TButton",
        background=[("active", "#CBD5E1"), ("disabled", "#F1F5F9")],
        foreground=[("disabled", "#94A3B8")],
    )

    style.configure(
        "Danger.TButton",
        background=COLORS["danger"],
        foreground="#FFFFFF",
        font=FONTS["body_bold"],
        borderwidth=0,
        padding=(10, 7),
    )
    style.map(
        "Danger.TButton",
        background=[("active", COLORS["danger_hover"]), ("disabled", "#FCA5A5")],
    )

    style.configure(
        "Fav.TButton",
        background="#FEF3C7",
        foreground="#92400E",
        font=FONTS["body_bold"],
        borderwidth=0,
        padding=(10, 7),
    )
    style.map(
        "Fav.TButton",
        background=[("active", "#FDE68A")],
    )

    # Inputs
    style.configure(
        "TEntry",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        padding=(8, 6),
        font=FONTS["body"],
    )
    style.configure(
        "TCombobox",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text"],
        padding=(6, 5),
        font=FONTS["body"],
    )

    # Treeview table styling
    style.configure(
        "Modern.Treeview",
        background=COLORS["surface"],
        foreground=COLORS["text"],
        fieldbackground=COLORS["surface"],
        rowheight=32,
        borderwidth=0,
        font=FONTS["body"],
    )
    style.map(
        "Modern.Treeview",
        background=[("selected", COLORS["row_select"])],
        foreground=[("selected", COLORS["text"])],
    )
    style.configure(
        "Modern.Treeview.Heading",
        background="#E2E8F0",
        foreground=COLORS["text"],
        font=FONTS["body_bold"],
        relief="flat",
        padding=(8, 8),
    )
    style.map(
        "Modern.Treeview.Heading",
        background=[("active", "#CBD5E1")],
    )

    return style
