"""Reusable Tkinter/ttk widgets for the Contact Search Management System."""

import tkinter as tk
from tkinter import ttk
from typing import Callable, List, Optional

from src.gui.theme import COLORS, FONTS
from src.models.contact import Contact


class StatCard(tk.Frame):
    """Modern dashboard KPI card displaying a metric title, value, and caption."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        accent_color: str,
        caption: str = "",
    ) -> None:
        super().__init__(
            parent,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )
        self.columnconfigure(1, weight=1)

        accent = tk.Frame(self, bg=accent_color, width=5)
        accent.grid(row=0, column=0, rowspan=3, sticky="ns")

        self.title_label = tk.Label(
            self,
            text=title,
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=FONTS["stat_label"],
            anchor="w",
        )
        self.title_label.grid(row=0, column=1, sticky="ew", padx=(14, 14), pady=(14, 2))

        self.value_var = tk.StringVar(value="0")
        self.value_label = tk.Label(
            self,
            textvariable=self.value_var,
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["stat_value"],
            anchor="w",
        )
        self.value_label.grid(row=1, column=1, sticky="ew", padx=(14, 14), pady=2)

        self.caption_var = tk.StringVar(value=caption)
        self.caption_label = tk.Label(
            self,
            textvariable=self.caption_var,
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=FONTS["small"],
            anchor="w",
        )
        self.caption_label.grid(row=2, column=1, sticky="ew", padx=(14, 14), pady=(2, 14))

    def set_value(self, value: int, caption: Optional[str] = None) -> None:
        """Update the displayed statistic value and optional caption."""
        self.value_var.set(str(value))
        if caption is not None:
            self.caption_var.set(caption)


class ContactTable(ttk.Frame):
    """Responsive Treeview table for displaying Contact records with scrollbars."""

    COLUMNS = ("fav", "id", "name", "phone", "email", "category", "address", "created_at")

    def __init__(
        self,
        parent: tk.Misc,
        on_double_click: Optional[Callable[[int], None]] = None,
        on_sort_column: Optional[Callable[[str], None]] = None,
        compact: bool = False,
    ) -> None:
        super().__init__(parent, style="Surface.TFrame")
        self.on_double_click = on_double_click
        self.on_sort_column = on_sort_column
        self._contacts_by_iid: dict[str, Contact] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        columns = ("fav", "name", "phone", "category") if compact else self.COLUMNS
        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            style="Modern.Treeview",
            selectmode="browse",
        )

        headings = {
            "fav": ("★", 48, "center", None),
            "id": ("ID", 52, "center", None),
            "name": ("Name", 180, "w", "name"),
            "phone": ("Phone", 145, "w", "phone"),
            "email": ("Email", 180, "w", "email"),
            "category": ("Category", 105, "center", "category"),
            "address": ("Address", 180, "w", None),
            "created_at": ("Created At", 145, "w", "created_at"),
        }

        for col in columns:
            label, width, anchor, sort_key = headings[col]
            if sort_key and self.on_sort_column is not None:
                self.tree.heading(
                    col,
                    text=label,
                    anchor=anchor,
                    command=lambda key=sort_key: self.on_sort_column(key),  # type: ignore[misc]
                )
            else:
                self.tree.heading(col, text=label, anchor=anchor)
            stretch = col in ("name", "email", "address")
            self.tree.column(col, width=width, minwidth=44, anchor=anchor, stretch=stretch)

        self.tree.tag_configure("even", background=COLORS["surface"])
        self.tree.tag_configure("odd", background=COLORS["row_alt"])

        y_scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        if not compact:
            x_scroll.grid(row=1, column=0, sticky="ew")

        if self.on_double_click is not None:
            self.tree.bind("<Double-1>", self._handle_double_click)

    def _handle_double_click(self, _event: tk.Event) -> None:
        contact = self.get_selected_contact()
        if contact is not None and contact.contact_id is not None and self.on_double_click is not None:
            self.on_double_click(contact.contact_id)

    def set_contacts(self, contacts: List[Contact]) -> None:
        """Replace table contents with the given list of Contact objects."""
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._contacts_by_iid.clear()

        columns = self.tree["columns"]
        for index, contact in enumerate(contacts):
            iid = str(contact.contact_id) if contact.contact_id is not None else f"row_{index}"
            fav_symbol = "★" if contact.is_favorite else "☆"
            row_map = {
                "fav": fav_symbol,
                "id": contact.contact_id or "",
                "name": contact.name,
                "phone": contact.phone,
                "email": contact.email or "—",
                "category": contact.category or "General",
                "address": contact.address or "—",
                "created_at": contact.created_at or "—",
            }
            values = tuple(row_map[col] for col in columns)
            tag = "even" if index % 2 == 0 else "odd"
            self.tree.insert("", "end", iid=iid, values=values, tags=(tag,))
            self._contacts_by_iid[iid] = contact

    def get_selected_contact(self) -> Optional[Contact]:
        """Return the currently selected Contact, or None if no row is selected."""
        selection = self.tree.selection()
        if not selection:
            return None
        return self._contacts_by_iid.get(selection[0])

    def select_contact_by_id(self, contact_id: int) -> bool:
        """Select a row by contact ID if present in the table."""
        iid = str(contact_id)
        if self.tree.exists(iid):
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)
            return True
        return False
