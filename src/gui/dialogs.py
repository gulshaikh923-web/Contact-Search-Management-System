"""Modal Add/Edit Contact dialog for the Tkinter GUI with robust validation."""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional, Sequence

from src.database.db_manager import DatabaseError, DuplicatePhoneError
from src.gui.theme import COLORS, FONTS
from src.models.contact import Contact
from src.models.validation import DEFAULT_CATEGORIES, validate_contact_inputs


class ContactFormDialog(tk.Toplevel):
    """Modal dialog for creating or editing a contact with full validation."""

    def __init__(
        self,
        parent: tk.Misc,
        on_submit: Callable[[str, str, str, str, str, bool], Contact],
        contact: Optional[Contact] = None,
        default_favorite: bool = False,
        categories: Sequence[str] = DEFAULT_CATEGORIES,
    ) -> None:
        super().__init__(parent)
        self.on_submit = on_submit
        self.contact = contact
        self.categories = tuple(categories) if categories else DEFAULT_CATEGORIES
        self.result_contact: Optional[Contact] = None

        is_edit = contact is not None
        self.title("Edit Contact" if is_edit else "Add New Contact")
        self.configure(bg=COLORS["surface"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.name_var = tk.StringVar(value=contact.name if contact else "")
        self.phone_var = tk.StringVar(value=contact.phone if contact else "")
        self.email_var = tk.StringVar(value=contact.email if contact else "")
        self.address_var = tk.StringVar(value=contact.address if contact else "")
        self.category_var = tk.StringVar(
            value=contact.category if contact and contact.category else "General"
        )
        self.favorite_var = tk.BooleanVar(
            value=contact.is_favorite if contact else default_favorite
        )
        self.error_var = tk.StringVar(value="")

        self._build_ui(is_edit=is_edit)
        self._center_on_parent(parent)

        self.bind("<Return>", lambda _e: self._handle_save())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.name_entry.focus_set()

    def _build_ui(self, is_edit: bool) -> None:
        container = tk.Frame(self, bg=COLORS["surface"], padx=24, pady=20)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)

        heading = "Update Contact Details" if is_edit else "Create New Contact"
        tk.Label(
            container,
            text=heading,
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 12))

        fields = [
            ("Full Name *", self.name_var, "name_entry"),
            ("Phone Number *", self.phone_var, "phone_entry"),
            ("Email Address", self.email_var, "email_entry"),
            ("Address", self.address_var, "address_entry"),
        ]

        row_idx = 1
        for label_text, var, attr_name in fields:
            tk.Label(
                container,
                text=label_text,
                bg=COLORS["surface"],
                fg=COLORS["text"],
                font=FONTS["body_bold"],
                anchor="w",
            ).grid(row=row_idx, column=0, sticky="ew", pady=(6, 2))
            row_idx += 1

            entry = ttk.Entry(container, textvariable=var, width=42)
            entry.grid(row=row_idx, column=0, sticky="ew", pady=(0, 4))
            setattr(self, attr_name, entry)
            row_idx += 1

        tk.Label(
            container,
            text="Category",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["body_bold"],
            anchor="w",
        ).grid(row=row_idx, column=0, sticky="ew", pady=(6, 2))
        row_idx += 1

        self.category_combo = ttk.Combobox(
            container,
            textvariable=self.category_var,
            values=self.categories,
            width=40,
        )
        self.category_combo.grid(row=row_idx, column=0, sticky="ew", pady=(0, 4))
        row_idx += 1

        fav_check = ttk.Checkbutton(
            container,
            text="Mark as Favourite Contact (★)",
            variable=self.favorite_var,
        )
        fav_check.grid(row=row_idx, column=0, sticky="w", pady=(10, 6))
        row_idx += 1

        self.error_label = tk.Label(
            container,
            textvariable=self.error_var,
            bg=COLORS["surface"],
            fg=COLORS["danger"],
            font=FONTS["small"],
            wraplength=360,
            justify="left",
            anchor="w",
        )
        self.error_label.grid(row=row_idx, column=0, sticky="ew", pady=(4, 8))
        row_idx += 1

        btn_row = tk.Frame(container, bg=COLORS["surface"])
        btn_row.grid(row=row_idx, column=0, sticky="e", pady=(6, 0))

        ttk.Button(
            btn_row,
            text="Cancel",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            btn_row,
            text="Save Changes" if is_edit else "Save Contact",
            style="Primary.TButton",
            command=self._handle_save,
        ).pack(side="left")

    def _center_on_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        pw = parent.winfo_width() or 1000
        ph = parent.winfo_height() or 700
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        w = self.winfo_reqwidth()
        h = self.winfo_reqheight()
        x = max(0, px + (pw - w) // 2)
        y = max(0, py + (ph - h) // 2)
        self.geometry(f"+{x}+{y}")

    def _validate(self) -> Optional[tuple[str, str, str, str, str, bool]]:
        try:
            name, phone, email, address, category = validate_contact_inputs(
                name=self.name_var.get(),
                phone=self.phone_var.get(),
                email=self.email_var.get(),
                address=self.address_var.get(),
                category=self.category_var.get(),
                require_two_char_name=True,
            )
            return name, phone, email, address, category, self.favorite_var.get()
        except ValueError as exc:
            message = str(exc)
            self.error_var.set(message)
            lower = message.lower()
            if "phone" in lower:
                self.phone_entry.focus_set()
            elif "email" in lower:
                self.email_entry.focus_set()
            elif "address" in lower:
                self.address_entry.focus_set()
            elif "category" in lower:
                self.category_combo.focus_set()
            else:
                self.name_entry.focus_set()
            return None

    def _handle_save(self) -> None:
        validated = self._validate()
        if validated is None:
            return

        name, phone, email, address, category, is_favorite = validated
        try:
            self.result_contact = self.on_submit(
                name, phone, email, address, category, is_favorite
            )
            self.destroy()
        except DuplicatePhoneError as exc:
            self.error_var.set(str(exc))
            self.phone_entry.focus_set()
        except (ValueError, DatabaseError) as exc:
            self.error_var.set(str(exc))
