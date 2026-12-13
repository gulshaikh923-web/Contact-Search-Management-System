"""Main Tkinter desktop application for the Contact Search Management System."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional

from src.database.db_manager import DatabaseError
from src.gui.dialogs import ContactFormDialog
from src.gui.theme import COLORS, FONTS, configure_theme
from src.gui.widgets import ContactTable, StatCard
from src.models.contact import Contact
from src.services.benchmark import BenchmarkMetric, run_dsa_benchmarks
from src.services.contact_service import ContactService, SearchHistoryEntry


class ContactManagerApp:
    """Modern responsive Tkinter GUI for managing and searching contacts."""

    PAGE_META = {
        "dashboard": (
            "Dashboard Overview",
            "Live statistics, quick actions, and DSA-powered search insights",
        ),
        "contacts": (
            "All Contacts",
            "Trie autocomplete, Binary Search / Hash Table / Linear Search, and Merge Sort",
        ),
        "favorites": (
            "Favourite Contacts",
            "Quick access to starred contacts sorted with Merge Sort",
        ),
        "history": (
            "Recent Search History",
            "FIFO Queue of recent search queries and the DSA engines used",
        ),
        "tools": (
            "Data Tools & DSA Benchmarks",
            "CSV Import/Export, SQLite Backup/Restore, and 1,000+ Contact Performance Tests",
        ),
    }

    SORT_LABEL_TO_KEY = {
        "Name": "name",
        "Phone": "phone",
        "Email": "email",
        "Category": "category",
        "Date Added": "created_at",
    }

    def __init__(
        self,
        service: Optional[ContactService] = None,
        root: Optional[tk.Tk] = None,
    ) -> None:
        self.root = root if root is not None else tk.Tk()
        self.root.title("Contact Search Management System — DSA Project")
        self.root.geometry("1220x740")
        self.root.minsize(980, 640)

        configure_theme(self.root)

        try:
            self.service = service if service is not None else ContactService()
        except DatabaseError as exc:
            messagebox.showerror("Database Error", f"Could not initialize database:\n{exc}")
            raise

        self.current_page = "dashboard"
        self.sort_by_key = "name"
        self.sort_reverse = False
        self.active_search_query = ""
        self.active_search_filter = "Name"
        self.active_category_filter = "All"

        self.nav_buttons: Dict[str, tk.Button] = {}
        self.pages: Dict[str, tk.Frame] = {}
        self.undo_buttons: List[ttk.Button] = []
        self.redo_buttons: List[ttk.Button] = []
        self._history_by_iid: Dict[str, SearchHistoryEntry] = {}
        self._autocomplete_matches: List[Contact] = []

        self._build_layout()
        self._bind_shortcuts()
        self.refresh_all_views("Ready — Data loaded from SQLite into DSA structures.")
        self.show_page("dashboard")

    def _bind_shortcuts(self) -> None:
        """Register global keyboard shortcuts for Undo and Redo."""
        self.root.bind("<Control-z>", lambda _e: self._shortcut_undo())
        self.root.bind("<Control-Z>", lambda _e: self._shortcut_undo())
        self.root.bind("<Control-y>", lambda _e: self._shortcut_redo())
        self.root.bind("<Control-Y>", lambda _e: self._shortcut_redo())

    def _shortcut_undo(self) -> None:
        """Trigger Undo shortcut only when no modal dialog holds a grab."""
        if self.root.grab_current() is None:
            self.handle_undo()

    def _shortcut_redo(self) -> None:
        """Trigger Redo shortcut only when no modal dialog holds a grab."""
        if self.root.grab_current() is None:
            self.handle_redo()

    # ------------------------------------------------------------------
    # Layout Construction
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        """Build the responsive sidebar + main workspace + status bar."""
        self.root.columnconfigure(0, weight=0)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        self._build_sidebar()

        self.workspace = tk.Frame(self.root, bg=COLORS["bg"])
        self.workspace.grid(row=0, column=1, sticky="nsew")
        self.workspace.columnconfigure(0, weight=1)
        self.workspace.rowconfigure(1, weight=1)

        self._build_header()

        self.page_container = tk.Frame(self.workspace, bg=COLORS["bg"])
        self.page_container.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 14))
        self.page_container.columnconfigure(0, weight=1)
        self.page_container.rowconfigure(0, weight=1)

        self._build_dashboard_page()
        self._build_contacts_page()
        self._build_favorites_page()
        self._build_history_page()
        self._build_tools_page()

        self._build_status_bar()

    def _build_sidebar(self) -> None:
        """Create the left navigation sidebar with menu items and project info."""
        sidebar = tk.Frame(self.root, bg=COLORS["sidebar_bg"], width=235)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(8, weight=1)

        brand_frame = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], padx=20, pady=22)
        brand_frame.grid(row=0, column=0, sticky="ew")

        tk.Label(
            brand_frame,
            text="Contact Manager",
            bg=COLORS["sidebar_bg"],
            fg="#FFFFFF",
            font=FONTS["brand"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand_frame,
            text="DSA & SQLite System",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_muted"],
            font=FONTS["brand_sub"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        tk.Frame(sidebar, bg="#1E293B", height=1).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(0, 12)
        )

        nav_items = [
            ("dashboard", "  Dashboard"),
            ("contacts", "  All Contacts"),
            ("favorites", "  Favourite Contacts"),
            ("history", "  Search History"),
            ("tools", "  Data & Benchmarks"),
        ]

        for idx, (page_key, label) in enumerate(nav_items, start=2):
            btn = tk.Button(
                sidebar,
                text=label,
                bg=COLORS["sidebar_bg"],
                fg=COLORS["sidebar_text"],
                activebackground=COLORS["sidebar_hover"],
                activeforeground="#FFFFFF",
                font=FONTS["nav"],
                anchor="w",
                bd=0,
                relief="flat",
                padx=18,
                pady=11,
                cursor="hand2",
                command=lambda key=page_key: self.show_page(key),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=12, pady=3)
            self.nav_buttons[page_key] = btn

        footer = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], padx=18, pady=16)
        footer.grid(row=9, column=0, sticky="ew")
        tk.Frame(footer, bg="#1E293B", height=1).pack(fill="x", pady=(0, 10))
        tk.Label(
            footer,
            text="Project Team",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_muted"],
            font=FONTS["small"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            footer,
            text="Ghulam Qadir (075)\nGul Mohammad (097)",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_text"],
            font=FONTS["small"],
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

    def _build_header(self) -> None:
        """Create the top header bar with page title and global action buttons."""
        header = tk.Frame(self.workspace, bg=COLORS["bg"], padx=24, pady=18)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        title_block = tk.Frame(header, bg=COLORS["bg"])
        title_block.grid(row=0, column=0, sticky="w")

        self.page_title_var = tk.StringVar()
        self.page_subtitle_var = tk.StringVar()

        tk.Label(
            title_block,
            textvariable=self.page_title_var,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=FONTS["page_title"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            title_block,
            textvariable=self.page_subtitle_var,
            bg=COLORS["bg"],
            fg=COLORS["text_muted"],
            font=FONTS["page_sub"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        actions = tk.Frame(header, bg=COLORS["bg"])
        actions.grid(row=0, column=1, sticky="e")

        self.header_undo_btn = ttk.Button(
            actions,
            text="Undo",
            style="Secondary.TButton",
            command=self.handle_undo,
        )
        self.header_undo_btn.pack(side="left", padx=(0, 6))
        self.undo_buttons.append(self.header_undo_btn)

        self.header_redo_btn = ttk.Button(
            actions,
            text="Redo",
            style="Secondary.TButton",
            command=self.handle_redo,
        )
        self.header_redo_btn.pack(side="left", padx=(0, 10))
        self.redo_buttons.append(self.header_redo_btn)

        ttk.Button(
            actions,
            text="+ Add Contact",
            style="Primary.TButton",
            command=lambda: self.open_add_dialog(default_favorite=False),
        ).pack(side="left")

    def _build_status_bar(self) -> None:
        """Create the bottom status bar showing operation and DSA algorithm feedback."""
        bar = tk.Frame(
            self.workspace,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=7,
        )
        bar.grid(row=2, column=0, sticky="ew")
        bar.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="Ready")
        tk.Label(
            bar,
            textvariable=self.status_var,
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=FONTS["small"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------

    def _build_dashboard_page(self) -> None:
        """Create the Dashboard page with KPI cards, quick actions, and previews."""
        page = tk.Frame(self.page_container, bg=COLORS["bg"])
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        self.pages["dashboard"] = page

        stats_row = tk.Frame(page, bg=COLORS["bg"])
        stats_row.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        for col in range(3):
            stats_row.columnconfigure(col, weight=1, uniform="stats")

        self.total_card = StatCard(
            stats_row,
            title="Total Contacts",
            accent_color=COLORS["primary"],
            caption="Stored in SQLite, Linked List, BST & Trie",
        )
        self.total_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self.fav_card = StatCard(
            stats_row,
            title="Favourite Contacts",
            accent_color=COLORS["warning"],
            caption="Starred quick-access contacts",
        )
        self.fav_card.grid(row=0, column=1, sticky="nsew", padx=5)

        self.recent_search_card = StatCard(
            stats_row,
            title="Recent Searches",
            accent_color=COLORS["success"],
            caption="Tracked in FIFO Queue",
        )
        self.recent_search_card.grid(row=0, column=2, sticky="nsew", padx=(10, 0))

        quick_card = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=18,
            pady=14,
        )
        quick_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        quick_card.columnconfigure(1, weight=1)

        tk.Label(
            quick_card,
            text="Quick Actions",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 18))

        btn_bar = tk.Frame(quick_card, bg=COLORS["surface"])
        btn_bar.grid(row=0, column=1, sticky="w")

        ttk.Button(
            btn_bar,
            text="+ New Contact",
            style="Primary.TButton",
            command=lambda: self.open_add_dialog(default_favorite=False),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            btn_bar,
            text="Browse All Contacts",
            style="Secondary.TButton",
            command=lambda: self.show_page("contacts"),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            btn_bar,
            text="View Favourites",
            style="Fav.TButton",
            command=lambda: self.show_page("favorites"),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            btn_bar,
            text="Data & Benchmarks",
            style="Secondary.TButton",
            command=lambda: self.show_page("tools"),
        ).pack(side="left", padx=(0, 8))

        dash_undo_btn = ttk.Button(
            btn_bar,
            text="Undo",
            style="Secondary.TButton",
            command=self.handle_undo,
        )
        dash_undo_btn.pack(side="left", padx=(0, 6))
        self.undo_buttons.append(dash_undo_btn)

        dash_redo_btn = ttk.Button(
            btn_bar,
            text="Redo",
            style="Secondary.TButton",
            command=self.handle_redo,
        )
        dash_redo_btn.pack(side="left")
        self.redo_buttons.append(dash_redo_btn)

        split = tk.Frame(page, bg=COLORS["bg"])
        split.grid(row=2, column=0, sticky="nsew")
        split.columnconfigure(0, weight=3)
        split.columnconfigure(1, weight=2)
        split.rowconfigure(0, weight=1)

        left_card = tk.Frame(
            split,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left_card.columnconfigure(0, weight=1)
        left_card.rowconfigure(1, weight=1)

        left_header = tk.Frame(left_card, bg=COLORS["surface"])
        left_header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        tk.Label(
            left_header,
            text="Contacts Snapshot (Double-click to Edit)",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
        ).pack(side="left")
        ttk.Button(
            left_header,
            text="Open All",
            style="Secondary.TButton",
            command=lambda: self.show_page("contacts"),
        ).pack(side="right")

        self.dashboard_contacts_table = ContactTable(
            left_card,
            on_double_click=self.open_edit_dialog_by_id,
            compact=True,
        )
        self.dashboard_contacts_table.grid(row=1, column=0, sticky="nsew")

        right_card = tk.Frame(
            split,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        right_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_card.columnconfigure(0, weight=1)
        right_card.rowconfigure(1, weight=1)

        right_header = tk.Frame(right_card, bg=COLORS["surface"])
        right_header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        tk.Label(
            right_header,
            text="Recent Search History (Double-click to Re-run)",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
        ).pack(side="left")

        self.dashboard_history_tree = ttk.Treeview(
            right_card,
            columns=("query", "filter", "results"),
            show="headings",
            style="Modern.Treeview",
            selectmode="browse",
        )
        self.dashboard_history_tree.heading("query", text="Query", anchor="w")
        self.dashboard_history_tree.heading("filter", text="Filter", anchor="center")
        self.dashboard_history_tree.heading("results", text="Hits", anchor="center")
        self.dashboard_history_tree.column("query", width=150, anchor="w", stretch=True)
        self.dashboard_history_tree.column("filter", width=75, anchor="center", stretch=False)
        self.dashboard_history_tree.column("results", width=55, anchor="center", stretch=False)
        self.dashboard_history_tree.grid(row=1, column=0, sticky="nsew")
        self.dashboard_history_tree.bind(
            "<Double-1>",
            lambda _e: self._rerun_history_from_tree(self.dashboard_history_tree),
        )

    def _build_contacts_page(self) -> None:
        """Create the All Contacts page with Trie autocomplete, filters, and CRUD."""
        page = tk.Frame(self.page_container, bg=COLORS["bg"])
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)
        self.pages["contacts"] = page

        search_card = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        search_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        search_card.columnconfigure(1, weight=1)

        tk.Label(
            search_card,
            text="Search:",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["body_bold"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))

        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_card, textvariable=self.search_var)
        self.search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<Return>", lambda _e: self._on_search_enter())
        self.search_entry.bind("<KeyRelease>", self._on_search_key_release)
        self.search_entry.bind("<Down>", self._focus_autocomplete)
        self.search_entry.bind("<Escape>", lambda _e: self._hide_autocomplete())

        self.filter_var = tk.StringVar(value="Name")
        self.filter_combo = ttk.Combobox(
            search_card,
            textvariable=self.filter_var,
            values=("Name", "Phone", "Email"),
            state="readonly",
            width=9,
        )
        self.filter_combo.grid(row=0, column=2, padx=(0, 8))
        self.filter_combo.bind("<<ComboboxSelected>>", lambda _e: self._hide_autocomplete())

        ttk.Button(
            search_card,
            text="Search",
            style="Primary.TButton",
            command=self.handle_search,
        ).grid(row=0, column=3, padx=(0, 6))

        ttk.Button(
            search_card,
            text="Clear",
            style="Secondary.TButton",
            command=self.clear_search,
        ).grid(row=0, column=4, padx=(0, 12))

        tk.Label(
            search_card,
            text="Category:",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["body_bold"],
        ).grid(row=0, column=5, padx=(0, 6))

        self.category_filter_var = tk.StringVar(value="All")
        self.category_filter_combo = ttk.Combobox(
            search_card,
            textvariable=self.category_filter_var,
            values=("All",),
            state="readonly",
            width=12,
        )
        self.category_filter_combo.grid(row=0, column=6, padx=(0, 12))
        self.category_filter_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self.handle_category_filter_change(),
        )

        tk.Label(
            search_card,
            text="Sort:",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["body_bold"],
        ).grid(row=0, column=7, padx=(0, 6))

        self.sort_by_var = tk.StringVar(value="Name")
        sort_combo = ttk.Combobox(
            search_card,
            textvariable=self.sort_by_var,
            values=("Name", "Phone", "Email", "Category", "Date Added"),
            state="readonly",
            width=11,
        )
        sort_combo.grid(row=0, column=8, padx=(0, 6))
        sort_combo.bind("<<ComboboxSelected>>", lambda _e: self.handle_sort_change())

        self.sort_order_var = tk.StringVar(value="Ascending")
        order_combo = ttk.Combobox(
            search_card,
            textvariable=self.sort_order_var,
            values=("Ascending", "Descending"),
            state="readonly",
            width=11,
        )
        order_combo.grid(row=0, column=9)
        order_combo.bind("<<ComboboxSelected>>", lambda _e: self.handle_sort_change())

        # Action Toolbar
        toolbar = tk.Frame(page, bg=COLORS["bg"])
        toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        ttk.Button(
            toolbar,
            text="+ Add Contact",
            style="Primary.TButton",
            command=lambda: self.open_add_dialog(default_favorite=False),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="Edit Selected",
            style="Secondary.TButton",
            command=lambda: self.handle_edit_selected(self.contacts_table),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="★ Toggle Favourite",
            style="Fav.TButton",
            command=lambda: self.handle_toggle_favorite(self.contacts_table),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="Delete Selected",
            style="Danger.TButton",
            command=lambda: self.handle_delete_selected(self.contacts_table),
        ).pack(side="left", padx=(0, 8))

        contacts_undo_btn = ttk.Button(
            toolbar,
            text="Undo",
            style="Secondary.TButton",
            command=self.handle_undo,
        )
        contacts_undo_btn.pack(side="left", padx=(0, 6))
        self.undo_buttons.append(contacts_undo_btn)

        contacts_redo_btn = ttk.Button(
            toolbar,
            text="Redo",
            style="Secondary.TButton",
            command=self.handle_redo,
        )
        contacts_redo_btn.pack(side="left")
        self.redo_buttons.append(contacts_redo_btn)

        # Table Container
        table_card = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        self.contacts_table = ContactTable(
            table_card,
            on_double_click=self.open_edit_dialog_by_id,
            on_sort_column=self.handle_column_sort,
        )
        self.contacts_table.grid(row=0, column=0, sticky="nsew")

        # Floating Autocomplete Popup inside contacts page (placed when typing)
        self.autocomplete_frame = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["primary"],
            highlightthickness=1,
            bd=0,
        )
        self.autocomplete_listbox = tk.Listbox(
            self.autocomplete_frame,
            font=FONTS["body"],
            bg=COLORS["surface"],
            fg=COLORS["text"],
            selectbackground=COLORS["row_select"],
            selectforeground=COLORS["text"],
            activestyle="none",
            borderwidth=0,
            highlightthickness=0,
            height=6,
        )
        self.autocomplete_listbox.pack(fill="both", expand=True)
        self.autocomplete_listbox.bind("<ButtonRelease-1>", lambda _e: self._apply_autocomplete())
        self.autocomplete_listbox.bind("<Return>", lambda _e: self._apply_autocomplete())
        self.autocomplete_listbox.bind("<Escape>", lambda _e: self._hide_autocomplete())

    def _build_favorites_page(self) -> None:
        """Create the dedicated Favourite Contacts page."""
        page = tk.Frame(self.page_container, bg=COLORS["bg"])
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        self.pages["favorites"] = page

        toolbar = tk.Frame(page, bg=COLORS["bg"])
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ttk.Button(
            toolbar,
            text="+ Add Favourite Contact",
            style="Primary.TButton",
            command=lambda: self.open_add_dialog(default_favorite=True),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="Edit Selected",
            style="Secondary.TButton",
            command=lambda: self.handle_edit_selected(self.favorites_table),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="☆ Remove from Favourites",
            style="Fav.TButton",
            command=lambda: self.handle_toggle_favorite(self.favorites_table),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="Delete Selected",
            style="Danger.TButton",
            command=lambda: self.handle_delete_selected(self.favorites_table),
        ).pack(side="left", padx=(0, 8))

        fav_undo_btn = ttk.Button(
            toolbar,
            text="Undo",
            style="Secondary.TButton",
            command=self.handle_undo,
        )
        fav_undo_btn.pack(side="left", padx=(0, 6))
        self.undo_buttons.append(fav_undo_btn)

        fav_redo_btn = ttk.Button(
            toolbar,
            text="Redo",
            style="Secondary.TButton",
            command=self.handle_redo,
        )
        fav_redo_btn.pack(side="left")
        self.redo_buttons.append(fav_redo_btn)

        table_card = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        self.favorites_table = ContactTable(
            table_card,
            on_double_click=self.open_edit_dialog_by_id,
            on_sort_column=self.handle_column_sort,
        )
        self.favorites_table.grid(row=0, column=0, sticky="nsew")

    def _build_history_page(self) -> None:
        """Create the Recent Search History page backed by the FIFO Queue."""
        page = tk.Frame(self.page_container, bg=COLORS["bg"])
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        self.pages["history"] = page

        toolbar = tk.Frame(page, bg=COLORS["bg"])
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ttk.Button(
            toolbar,
            text="Re-run Selected Search",
            style="Primary.TButton",
            command=lambda: self._rerun_history_from_tree(self.history_tree),
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            toolbar,
            text="Clear Search History",
            style="Danger.TButton",
            command=self.handle_clear_history,
        ).pack(side="left")

        card = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        card.grid(row=1, column=0, sticky="nsew")
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        self.history_tree = ttk.Treeview(
            card,
            columns=("order", "query", "filter", "results", "algorithm", "timestamp"),
            show="headings",
            style="Modern.Treeview",
            selectmode="browse",
        )
        cols = [
            ("order", "#", 45, "center", False),
            ("query", "Search Query", 180, "w", True),
            ("filter", "Filter", 90, "center", False),
            ("results", "Matches", 80, "center", False),
            ("algorithm", "DSA Algorithm Used", 280, "w", True),
            ("timestamp", "Timestamp", 155, "w", False),
        ]
        for col_id, label, width, anchor, stretch in cols:
            self.history_tree.heading(col_id, text=label, anchor=anchor)
            self.history_tree.column(col_id, width=width, anchor=anchor, stretch=stretch)

        y_scroll = ttk.Scrollbar(card, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=y_scroll.set)
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")

        self.history_tree.bind(
            "<Double-1>",
            lambda _e: self._rerun_history_from_tree(self.history_tree),
        )

    def _build_tools_page(self) -> None:
        """Create CSV Import/Export, SQLite Backup/Restore, and DSA Benchmark page."""
        page = tk.Frame(self.page_container, bg=COLORS["bg"])
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        self.pages["tools"] = page

        # Top row: CSV card + Backup/Restore card
        top_split = tk.Frame(page, bg=COLORS["bg"])
        top_split.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        top_split.columnconfigure(0, weight=1, uniform="tools")
        top_split.columnconfigure(1, weight=1, uniform="tools")

        csv_card = tk.Frame(
            top_split,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=18,
            pady=16,
        )
        csv_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(
            csv_card,
            text="CSV Contact Import & Export",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            csv_card,
            text="Export all contacts to CSV or import contacts with duplicate & format validation.",
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=FONTS["small"],
            anchor="w",
            wraplength=420,
            justify="left",
        ).pack(fill="x", pady=(4, 12))

        csv_btns = tk.Frame(csv_card, bg=COLORS["surface"])
        csv_btns.pack(fill="x")
        ttk.Button(
            csv_btns,
            text="Export Contacts (CSV)",
            style="Primary.TButton",
            command=self.handle_export_csv,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            csv_btns,
            text="Import Contacts (CSV)",
            style="Secondary.TButton",
            command=self.handle_import_csv,
        ).pack(side="left")

        db_card = tk.Frame(
            top_split,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=18,
            pady=16,
        )
        db_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(
            db_card,
            text="SQLite Database Backup & Restore",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            db_card,
            text="Create a consistent SQLite backup or restore from a validated .db backup.",
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=FONTS["small"],
            anchor="w",
            wraplength=420,
            justify="left",
        ).pack(fill="x", pady=(4, 12))

        db_btns = tk.Frame(db_card, bg=COLORS["surface"])
        db_btns.pack(fill="x")
        ttk.Button(
            db_btns,
            text="Backup Database (.db)",
            style="Primary.TButton",
            command=self.handle_backup_db,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            db_btns,
            text="Restore Database (.db)",
            style="Danger.TButton",
            command=self.handle_restore_db,
        ).pack(side="left")

        # Bottom card: DSA Performance Benchmarks
        bench_card = tk.Frame(
            page,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        bench_card.grid(row=1, column=0, sticky="nsew")
        bench_card.columnconfigure(0, weight=1)
        bench_card.rowconfigure(1, weight=1)

        bench_header = tk.Frame(bench_card, bg=COLORS["surface"])
        bench_header.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        tk.Label(
            bench_header,
            text="DSA Performance Benchmark (1,000+ Sample Contacts)",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["section_title"],
        ).pack(side="left")

        bench_controls = tk.Frame(bench_header, bg=COLORS["surface"])
        bench_controls.pack(side="right")

        tk.Label(
            bench_controls,
            text="Sample Size:",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["body_bold"],
        ).pack(side="left", padx=(0, 6))

        self.benchmark_size_var = tk.StringVar(value="1000")
        ttk.Combobox(
            bench_controls,
            textvariable=self.benchmark_size_var,
            values=("1000", "2000", "5000"),
            state="readonly",
            width=8,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            bench_controls,
            text="Run DSA Benchmark",
            style="Primary.TButton",
            command=self.handle_run_benchmark,
        ).pack(side="left")

        self.benchmark_tree = ttk.Treeview(
            bench_card,
            columns=("algorithm", "operation", "size", "time_ms", "complexity", "verified"),
            show="headings",
            style="Modern.Treeview",
            selectmode="browse",
        )
        bench_cols = [
            ("algorithm", "DSA Structure / Algorithm", 180, "w", False),
            ("operation", "Measured Workload", 260, "w", True),
            ("size", "Contacts", 85, "center", False),
            ("time_ms", "Elapsed (ms)", 105, "e", False),
            ("complexity", "Big O Complexity", 165, "w", False),
            ("verified", "Verified", 85, "center", False),
        ]
        for col_id, label, width, anchor, stretch in bench_cols:
            self.benchmark_tree.heading(col_id, text=label, anchor=anchor)
            self.benchmark_tree.column(col_id, width=width, anchor=anchor, stretch=stretch)

        y_scroll = ttk.Scrollbar(bench_card, orient="vertical", command=self.benchmark_tree.yview)
        self.benchmark_tree.configure(yscrollcommand=y_scroll.set)
        self.benchmark_tree.grid(row=1, column=0, sticky="nsew")
        y_scroll.grid(row=1, column=1, sticky="ns")

    # ------------------------------------------------------------------
    # Navigation & Refresh Helpers
    # ------------------------------------------------------------------

    def show_page(self, page_key: str) -> None:
        """Switch active page and highlight the corresponding sidebar button."""
        if page_key not in self.pages:
            return
        self._hide_autocomplete()
        self.current_page = page_key
        self.pages[page_key].tkraise()

        title, subtitle = self.PAGE_META[page_key]
        self.page_title_var.set(title)
        self.page_subtitle_var.set(subtitle)

        for key, btn in self.nav_buttons.items():
            if key == page_key:
                btn.configure(bg=COLORS["sidebar_active"], fg="#FFFFFF")
            else:
                btn.configure(bg=COLORS["sidebar_bg"], fg=COLORS["sidebar_text"])

    def refresh_all_views(self, status_message: Optional[str] = None) -> None:
        """Reload statistics, category options, tables, search history, and Undo/Redo state."""
        total, fav_count, search_count = self.service.get_statistics()
        self.total_card.set_value(total, "Stored in SQLite, Linked List, BST & Trie")
        self.fav_card.set_value(fav_count, "Starred quick-access contacts")
        self.recent_search_card.set_value(search_count, "Tracked in FIFO Queue")

        categories = ["All", *self.service.get_categories()]
        self.category_filter_combo.configure(values=tuple(categories))
        if self.active_category_filter not in categories:
            self.active_category_filter = "All"
            self.category_filter_var.set("All")

        all_sorted = self.service.get_all_contacts(
            sort_by=self.sort_by_key,
            reverse=self.sort_reverse,
        )
        self.dashboard_contacts_table.set_contacts(all_sorted)

        if self.active_search_query:
            result = self.service.search_contacts(
                query=self.active_search_query,
                filter_by=self.active_search_filter,
                sort_by=self.sort_by_key,
                reverse=self.sort_reverse,
                category=self.active_category_filter,
                record_history=False,
            )
            self.contacts_table.set_contacts(result.contacts)
        else:
            filtered = self.service.get_all_contacts(
                sort_by=self.sort_by_key,
                reverse=self.sort_reverse,
                category=self.active_category_filter,
            )
            self.contacts_table.set_contacts(filtered)

        favorites = self.service.get_favorite_contacts(
            sort_by=self.sort_by_key,
            reverse=self.sort_reverse,
        )
        self.favorites_table.set_contacts(favorites)

        self._refresh_history_views()
        self._sync_undo_redo_buttons()

        if status_message is not None:
            self.status_var.set(status_message)

    def _refresh_history_views(self) -> None:
        """Populate both dashboard and full-page search history tables from Queue."""
        entries: List[SearchHistoryEntry] = self.service.get_recent_searches()
        self._history_by_iid.clear()

        for tree in (self.dashboard_history_tree, self.history_tree):
            for iid in tree.get_children():
                tree.delete(iid)

        for idx, entry in enumerate(entries, start=1):
            dash_iid = f"dash_{idx}"
            hist_iid = f"hist_{idx}"
            self._history_by_iid[dash_iid] = entry
            self._history_by_iid[hist_iid] = entry

            self.dashboard_history_tree.insert(
                "",
                0,
                iid=dash_iid,
                values=(entry.query, entry.filter_by, entry.result_count),
            )
            self.history_tree.insert(
                "",
                0,
                iid=hist_iid,
                values=(
                    idx,
                    entry.query,
                    entry.filter_by,
                    entry.result_count,
                    entry.algorithm_used,
                    entry.timestamp,
                ),
            )

    def _sync_undo_redo_buttons(self) -> None:
        """Enable or disable Undo and Redo buttons based on Stack states."""
        undo_state = "normal" if self.service.can_undo() else "disabled"
        undo_label = self.service.peek_undo_label()
        for btn in self.undo_buttons:
            btn.configure(state=undo_state)
        self.header_undo_btn.configure(text=f"Undo ({undo_label})" if undo_label else "Undo")

        redo_state = "normal" if self.service.can_redo() else "disabled"
        redo_label = self.service.peek_redo_label()
        for btn in self.redo_buttons:
            btn.configure(state=redo_state)
        self.header_redo_btn.configure(text=f"Redo ({redo_label})" if redo_label else "Redo")

    # ------------------------------------------------------------------
    # Trie Autocomplete Handlers
    # ------------------------------------------------------------------

    def _on_search_key_release(self, event: tk.Event) -> None:
        """Update Trie-powered autocomplete suggestions as the user types a Name query."""
        if event.keysym in ("Return", "Escape", "Down", "Up"):
            return

        if self.filter_var.get() != "Name":
            self._hide_autocomplete()
            return

        prefix = self.search_var.get().strip()
        if not prefix:
            self._hide_autocomplete()
            return

        matches = self.service.autocomplete_names(prefix, limit=6)
        if not matches:
            self._hide_autocomplete()
            return

        self._autocomplete_matches = matches
        self.autocomplete_listbox.delete(0, "end")
        for contact in matches:
            self.autocomplete_listbox.insert("end", f"{contact.name}  ({contact.phone})")

        self.search_entry.update_idletasks()
        page = self.pages["contacts"]
        x = self.search_entry.winfo_rootx() - page.winfo_rootx()
        y = (
            self.search_entry.winfo_rooty()
            - page.winfo_rooty()
            + self.search_entry.winfo_height()
            + 2
        )
        width = max(240, self.search_entry.winfo_width())
        self.autocomplete_listbox.configure(height=min(6, len(matches)))
        self.autocomplete_frame.place(x=x, y=y, width=width)
        self.autocomplete_frame.lift()

    def _focus_autocomplete(self, _event: tk.Event) -> Optional[str]:
        if self.autocomplete_frame.winfo_ismapped() and self.autocomplete_listbox.size() > 0:
            self.autocomplete_listbox.focus_set()
            self.autocomplete_listbox.selection_clear(0, "end")
            self.autocomplete_listbox.selection_set(0)
            return "break"
        return None

    def _apply_autocomplete(self) -> None:
        selection = self.autocomplete_listbox.curselection()
        if not selection:
            return
        idx = int(selection[0])
        if 0 <= idx < len(self._autocomplete_matches):
            chosen = self._autocomplete_matches[idx]
            self.search_var.set(chosen.name)
            self._hide_autocomplete()
            self.handle_search()
            self.search_entry.focus_set()

    def _on_search_enter(self) -> None:
        self._hide_autocomplete()
        self.handle_search()

    def _hide_autocomplete(self) -> None:
        self.autocomplete_frame.place_forget()
        self._autocomplete_matches = []

    # ------------------------------------------------------------------
    # User Actions (CRUD, Search, Sort, Favourite, Undo/Redo, CSV, Backup)
    # ------------------------------------------------------------------

    def open_add_dialog(self, default_favorite: bool = False) -> None:
        """Open the Add Contact modal dialog and persist valid input."""

        def _submit(
            name: str,
            phone: str,
            email: str,
            address: str,
            category: str,
            is_fav: bool,
        ) -> Contact:
            return self.service.add_contact(
                name=name,
                phone=phone,
                email=email,
                address=address,
                category=category,
                is_favorite=is_fav,
            )

        dialog = ContactFormDialog(
            self.root,
            on_submit=_submit,
            contact=None,
            default_favorite=default_favorite,
            categories=self.service.get_categories(),
        )
        self.root.wait_window(dialog)

        if dialog.result_contact is not None:
            saved = dialog.result_contact
            self.refresh_all_views(f"Added contact '{saved.name}' and pushed Undo action to Stack.")
            if saved.contact_id is not None:
                self.contacts_table.select_contact_by_id(saved.contact_id)

    def open_edit_dialog_by_id(self, contact_id: int) -> None:
        """Open the Edit Contact modal dialog for a specific contact ID."""
        try:
            contact = self.service.get_contact_by_id(contact_id)
        except (ValueError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
            return

        if contact is None:
            messagebox.showwarning("Not Found", "The selected contact no longer exists.")
            self.refresh_all_views()
            return

        def _submit(
            name: str,
            phone: str,
            email: str,
            address: str,
            category: str,
            is_fav: bool,
        ) -> Contact:
            updated = self.service.update_contact(
                contact_id=contact_id,
                name=name,
                phone=phone,
                email=email,
                address=address,
                category=category,
                is_favorite=is_fav,
            )
            if updated is None:
                raise DatabaseError("Contact could not be found during update.")
            return updated

        dialog = ContactFormDialog(
            self.root,
            on_submit=_submit,
            contact=contact,
            categories=self.service.get_categories(),
        )
        self.root.wait_window(dialog)

        if dialog.result_contact is not None:
            saved = dialog.result_contact
            self.refresh_all_views(f"Updated contact '{saved.name}' (saved to SQLite & Undo Stack).")
            if saved.contact_id is not None:
                self.contacts_table.select_contact_by_id(saved.contact_id)

    def handle_edit_selected(self, table: ContactTable) -> None:
        selected = table.get_selected_contact()
        if selected is None or selected.contact_id is None:
            messagebox.showinfo("Select Contact", "Please select a contact to edit.")
            return
        self.open_edit_dialog_by_id(selected.contact_id)

    def handle_delete_selected(self, table: ContactTable) -> None:
        selected = table.get_selected_contact()
        if selected is None or selected.contact_id is None:
            messagebox.showinfo("Select Contact", "Please select a contact to delete.")
            return

        confirmed = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete '{selected.name}' ({selected.phone})?",
            icon="warning",
        )
        if not confirmed:
            return

        try:
            deleted = self.service.delete_contact(selected.contact_id)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", f"Failed to delete contact:\n{exc}")
            return

        if deleted:
            self.refresh_all_views(
                f"Deleted '{selected.name}'. Click Undo to restore from Stack."
            )
        else:
            self.refresh_all_views("Contact was already removed.")

    def handle_toggle_favorite(self, table: ContactTable) -> None:
        selected = table.get_selected_contact()
        if selected is None or selected.contact_id is None:
            messagebox.showinfo("Select Contact", "Please select a contact first.")
            return

        try:
            updated = self.service.toggle_favorite(selected.contact_id)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", f"Failed to update favourite status:\n{exc}")
            return

        if updated is not None:
            state_label = "added to" if updated.is_favorite else "removed from"
            self.refresh_all_views(f"'{updated.name}' {state_label} Favourites.")

    def handle_search(self) -> None:
        """Execute search using the selected filter (Name/Phone/Email) and record in Queue."""
        self._hide_autocomplete()
        query = self.search_var.get().strip()
        filter_by = self.filter_var.get()
        category = self.category_filter_var.get()

        if not query:
            self.clear_search()
            return

        self.active_search_query = query
        self.active_search_filter = filter_by
        self.active_category_filter = category

        result = self.service.search_contacts(
            query=query,
            filter_by=filter_by,
            sort_by=self.sort_by_key,
            reverse=self.sort_reverse,
            category=category,
            record_history=True,
        )
        self.contacts_table.set_contacts(result.contacts)
        self.recent_search_card.set_value(len(self.service.get_recent_searches()))
        self._refresh_history_views()

        count = len(result.contacts)
        self.status_var.set(
            f"Found {count} match(es) for '{query}' [{filter_by}] using {result.algorithm_used}."
        )

    def clear_search(self) -> None:
        """Reset active search filter and display all Merge-Sorted contacts."""
        self._hide_autocomplete()
        self.search_var.set("")
        self.active_search_query = ""
        self.refresh_all_views("Search cleared — showing contacts sorted via Merge Sort.")

    def handle_category_filter_change(self) -> None:
        """Filter All Contacts by selected category."""
        self.active_category_filter = self.category_filter_var.get()
        self.refresh_all_views(f"Filtered by category: {self.active_category_filter}.")

    def handle_sort_change(self) -> None:
        """Apply Merge Sort using the selected field and order."""
        selected_label = self.sort_by_var.get()
        self.sort_by_key = self.SORT_LABEL_TO_KEY.get(selected_label, "name")
        self.sort_reverse = self.sort_order_var.get() == "Descending"
        order_label = "descending" if self.sort_reverse else "ascending"
        self.refresh_all_views(
            f"Sorted contacts by {selected_label} ({order_label}) using Merge Sort (O(n log n))."
        )

    def handle_column_sort(self, sort_key: str) -> None:
        """Sort contacts when a Treeview column header is clicked."""
        if self.sort_by_key == sort_key:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_by_key = sort_key
            self.sort_reverse = False

        reverse_label_map = {v: k for k, v in self.SORT_LABEL_TO_KEY.items()}
        self.sort_by_var.set(reverse_label_map.get(sort_key, "Name"))
        self.sort_order_var.set("Descending" if self.sort_reverse else "Ascending")
        self.handle_sort_change()

    def handle_undo(self) -> None:
        """Undo the most recent operation from the Undo Stack."""
        if not self.service.can_undo():
            self.status_var.set("Nothing to undo.")
            return

        try:
            message = self.service.undo_last_action()
        except DatabaseError as exc:
            messagebox.showerror("Undo Failed", f"Could not undo last action:\n{exc}")
            return

        if message:
            self.refresh_all_views(message)

    def handle_redo(self) -> None:
        """Redo the most recently undone operation from the Redo Stack."""
        if not self.service.can_redo():
            self.status_var.set("Nothing to redo.")
            return

        try:
            message = self.service.redo_last_action()
        except DatabaseError as exc:
            messagebox.showerror("Redo Failed", f"Could not redo action:\n{exc}")
            return

        if message:
            self.refresh_all_views(message)

    def _rerun_history_from_tree(self, tree: ttk.Treeview) -> None:
        """Re-execute a selected search entry from the Queue history table."""
        selection = tree.selection()
        if not selection:
            messagebox.showinfo("Select Search", "Please select a search entry to re-run.")
            return

        entry = self._history_by_iid.get(selection[0])
        if entry is None:
            return

        self.search_var.set(entry.query)
        self.filter_var.set(entry.filter_by if entry.filter_by in ("Name", "Phone", "Email") else "Name")
        self.show_page("contacts")
        self.handle_search()

    def handle_clear_history(self) -> None:
        """Clear the recent search Queue after user confirmation."""
        if not self.service.get_recent_searches():
            self.status_var.set("Search history queue is already empty.")
            return

        if messagebox.askyesno("Clear History", "Clear all recent search history?"):
            self.service.clear_search_history()
            self.refresh_all_views("Cleared recent search history Queue.")

    # ------------------------------------------------------------------
    # CSV Import / Export, Backup / Restore, and Benchmarks
    # ------------------------------------------------------------------

    def handle_export_csv(self) -> None:
        file_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export Contacts to CSV",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="contacts_export.csv",
        )
        if not file_path:
            return

        try:
            count = self.service.export_contacts_to_csv(file_path)
            self.status_var.set(f"Exported {count} contact(s) to {file_path}.")
            messagebox.showinfo("Export Complete", f"Successfully exported {count} contact(s).")
        except OSError as exc:
            messagebox.showerror("Export Failed", f"Could not write CSV file:\n{exc}")

    def handle_import_csv(self) -> None:
        file_path = filedialog.askopenfilename(
            parent=self.root,
            title="Import Contacts from CSV",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if not file_path:
            return

        try:
            summary = self.service.import_contacts_from_csv(file_path, skip_duplicates=True)
        except (OSError, ValueError, DatabaseError) as exc:
            messagebox.showerror("Import Failed", f"Could not import CSV:\n{exc}")
            return

        self.refresh_all_views(
            f"CSV Import: {summary.imported_count} added, "
            f"{summary.skipped_duplicates} duplicate(s) skipped, {summary.error_count} error(s)."
        )
        detail = (
            f"Imported: {summary.imported_count}\n"
            f"Skipped duplicates: {summary.skipped_duplicates}\n"
            f"Errors: {summary.error_count}"
        )
        if summary.errors:
            detail += "\n\nSample errors:\n" + "\n".join(summary.errors[:5])
        messagebox.showinfo("CSV Import Summary", detail)

    def handle_backup_db(self) -> None:
        file_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Backup SQLite Database",
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
            initialfile="contacts_backup.db",
        )
        if not file_path:
            return

        try:
            saved = self.service.backup_database(file_path)
            self.status_var.set(f"SQLite backup created at {saved}.")
            messagebox.showinfo("Backup Complete", f"Database backed up to:\n{saved}")
        except (OSError, DatabaseError) as exc:
            messagebox.showerror("Backup Failed", f"Could not back up database:\n{exc}")

    def handle_restore_db(self) -> None:
        file_path = filedialog.askopenfilename(
            parent=self.root,
            title="Restore SQLite Database",
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
        )
        if not file_path:
            return

        if not messagebox.askyesno(
            "Confirm Restore",
            "Restoring from a backup will replace the current contacts database. Continue?",
            icon="warning",
        ):
            return

        try:
            self.service.restore_database(file_path)
            self.refresh_all_views(f"Database restored from {file_path} and DSA indexes rebuilt.")
            messagebox.showinfo("Restore Complete", "Database restored successfully.")
        except (OSError, ValueError, DatabaseError) as exc:
            messagebox.showerror("Restore Failed", f"Could not restore database:\n{exc}")

    def handle_run_benchmark(self) -> List[BenchmarkMetric]:
        """Run DSA performance benchmarks on the selected sample size and populate table."""
        try:
            sample_size = int(self.benchmark_size_var.get())
        except ValueError:
            sample_size = 1000

        metrics = run_dsa_benchmarks(count=sample_size, lookups=200)
        for iid in self.benchmark_tree.get_children():
            self.benchmark_tree.delete(iid)

        for idx, metric in enumerate(metrics):
            tag = "even" if idx % 2 == 0 else "odd"
            self.benchmark_tree.insert(
                "",
                "end",
                iid=f"bench_{idx}",
                values=(
                    metric.algorithm,
                    metric.operation,
                    metric.dataset_size,
                    f"{metric.duration_ms:.3f}",
                    metric.complexity,
                    "PASS" if metric.verified_correct else "FAIL",
                ),
                tags=(tag,),
            )

        self.status_var.set(
            f"Completed DSA benchmarks on {sample_size} sample contacts."
        )
        return metrics

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.mainloop()
