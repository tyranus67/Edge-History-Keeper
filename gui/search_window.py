import os
import tkinter as tk
from tkinter import ttk, messagebox

from search import HistorySearcher


ALL_BROWSERS_LABEL = "All browsers"


class SearchWindow:

    MONTH_NAMES = {
        1: "January", 2: "February", 3: "March", 4: "April",
        5: "May", 6: "June", 7: "July", 8: "August",
        9: "September", 10: "October", 11: "November", 12: "December"
    }

    def __init__(self, parent, db_path):

        # =====================================================
        # CHECK DATABASE
        # =====================================================

        if not os.path.exists(db_path):

            messagebox.showinfo(
                "Edge History Keeper",
                "Chưa có database backup.\n\n"
                "Hãy bấm 'Backup now' trước."
            )

            return

        self.db_path = db_path
        self.searcher = HistorySearcher(self.db_path)

        # "month" hoặc "category" - cho biết bộ lọc nào đang được dùng
        # để quyết định search() sẽ gọi search_month() hay
        # search_category().
        self.filter_mode = None

        self.selected_year = None
        self.selected_month = None
        self.selected_category = None

        # id trình duyệt (vd "edge") hoặc None nếu chọn "All browsers".
        self.selected_browser = None
        self.browser_label_to_id = {}

        # =====================================================
        # WINDOW
        # =====================================================

        self.window = tk.Toplevel(parent)

        self.window.title(
            "Search saved Edge history"
        )

        self.window.geometry("1200x700")
        self.window.minsize(900, 500)

        # =====================================================
        # BUILD UI
        # =====================================================

        self.build_ui()

        # =====================================================
        # LOAD DATA
        # =====================================================

        self.load_browsers()
        self.load_months()
        self.load_categories()

    # =========================================================
    # BUILD UI
    # =========================================================

    def build_ui(self):

        # =====================================================
        # SEARCH BAR
        # =====================================================

        search_frame = ttk.Frame(self.window, padding=8)
        search_frame.pack(fill="x")

        ttk.Label(
            search_frame,
            text="Search URL/title:"
        ).pack(side="left")

        self.search_var = tk.StringVar()

        self.search_entry = ttk.Entry(
            search_frame,
            textvariable=self.search_var
        )

        self.search_entry.pack(
            side="left", fill="x", expand=True, padx=8
        )

        self.search_button = ttk.Button(
            search_frame,
            text="Search",
            command=self.search
        )

        self.search_button.pack(side="left")

        # =====================================================
        # BROWSER SELECTOR (MỚI)
        # =====================================================

        ttk.Label(
            search_frame,
            text="Browser:"
        ).pack(side="left", padx=(12, 4))

        self.browser_var = tk.StringVar(value=ALL_BROWSERS_LABEL)

        self.browser_combo = ttk.Combobox(
            search_frame,
            textvariable=self.browser_var,
            state="readonly",
            width=18,
            values=[ALL_BROWSERS_LABEL]
        )

        self.browser_combo.pack(side="left")

        self.browser_combo.bind(
            "<<ComboboxSelected>>",
            self.browser_changed
        )

        # =====================================================
        # MAIN FRAME
        # =====================================================

        main_frame = ttk.Frame(self.window)

        main_frame.pack(
            fill="both", expand=True, padx=8, pady=(0, 8)
        )

        # =====================================================
        # LEFT: FILTER NOTEBOOK (Time period / Categories) (MỚI)
        # =====================================================

        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side="left", fill="y")

        self.filter_notebook = ttk.Notebook(left_frame, width=260)
        self.filter_notebook.pack(side="left", fill="y")

        self.filter_notebook.bind(
            "<<NotebookTabChanged>>",
            self.filter_tab_changed
        )

        # ---- Tab: Time period ----

        month_tab = ttk.Frame(self.filter_notebook)
        self.filter_notebook.add(month_tab, text="Time period")

        self.month_tree = ttk.Treeview(
            month_tab, show="tree", selectmode="browse", height=28
        )

        self.month_tree.pack(side="left", fill="y", expand=True)

        month_scrollbar = ttk.Scrollbar(
            month_tab, orient="vertical", command=self.month_tree.yview
        )

        month_scrollbar.pack(side="right", fill="y")

        self.month_tree.configure(
            yscrollcommand=month_scrollbar.set
        )

        self.month_tree.bind(
            "<<TreeviewSelect>>",
            self.month_selected
        )

        # ---- Tab: Categories (MỚI) ----

        category_tab = ttk.Frame(self.filter_notebook)
        self.filter_notebook.add(category_tab, text="Categories")

        self.category_tree = ttk.Treeview(
            category_tab, show="tree", selectmode="browse", height=28
        )

        self.category_tree.pack(side="left", fill="y", expand=True)

        category_scrollbar = ttk.Scrollbar(
            category_tab,
            orient="vertical",
            command=self.category_tree.yview
        )

        category_scrollbar.pack(side="right", fill="y")

        self.category_tree.configure(
            yscrollcommand=category_scrollbar.set
        )

        self.category_tree.bind(
            "<<TreeviewSelect>>",
            self.category_selected
        )

        # =====================================================
        # RIGHT FRAME
        # =====================================================

        right_frame = ttk.Frame(main_frame)

        right_frame.pack(
            side="left", fill="both", expand=True, padx=(8, 0)
        )

        # =====================================================
        # PERIOD / CATEGORY TITLE
        # =====================================================

        self.period_var = tk.StringVar(
            value="Select a month or a category"
        )

        ttk.Label(
            right_frame,
            textvariable=self.period_var,
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 3))

        # =====================================================
        # INFO BAR
        # =====================================================

        info_frame = ttk.Frame(right_frame)
        info_frame.pack(fill="x", pady=(0, 5))

        self.result_var = tk.StringVar(value="0 results")

        ttk.Label(
            info_frame, textvariable=self.result_var
        ).pack(side="left")

        self.copy_button = ttk.Button(
            info_frame,
            text="Copy URL",
            command=self.copy_selected_url,
            state="disabled"
        )

        self.copy_button.pack(side="right")

        # =====================================================
        # TABLE FRAME
        # =====================================================

        table_frame = ttk.Frame(right_frame)
        table_frame.pack(fill="both", expand=True)

        self.history_tree = ttk.Treeview(
            table_frame,
            columns=("time", "title", "url"),
            show="headings",
            selectmode="browse"
        )

        self.history_tree.heading("time", text="Time")
        self.history_tree.heading("title", text="Title")
        self.history_tree.heading("url", text="URL")

        self.history_tree.column(
            "time", width=160, minwidth=160, stretch=False
        )

        self.history_tree.column(
            "title", width=300, minwidth=200, stretch=False
        )

        self.history_tree.column(
            "url", width=600, minwidth=300, stretch=False
        )

        vertical_scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.history_tree.yview
        )

        horizontal_scrollbar = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.history_tree.xview
        )

        self.history_tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set
        )

        self.history_tree.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.history_tree.bind("<MouseWheel>", self.mouse_wheel)

        self.history_tree.bind(
            "<<TreeviewSelect>>", self.history_selected
        )

        self.history_tree.bind(
            "<Double-1>", self.copy_selected_url
        )

        self.history_tree.bind(
            "<Control-c>", self.copy_selected_url
        )

        self.search_entry.bind(
            "<Return>", lambda event: self.search()
        )

    # =========================================================
    # LOAD BROWSERS (MỚI)
    # =========================================================

    def load_browsers(self):

        try:
            browsers = self.searcher.get_browsers()
        except Exception as e:
            messagebox.showerror(
                "Database error",
                f"Không thể đọc danh sách trình duyệt.\n\n{e}"
            )
            browsers = []

        # Nhãn hiển thị thân thiện hơn cho một vài id phổ biến, còn lại
        # hiển thị nguyên id nếu không nằm trong danh sách này (vd nếu
        # database được tạo từ một trình duyệt lạ trong tương lai).
        friendly_names = {
            "edge": "Microsoft Edge",
            "chrome": "Google Chrome",
            "brave": "Brave",
            "opera": "Opera",
            "vivaldi": "Vivaldi",
            "firefox": "Mozilla Firefox",
        }

        self.browser_label_to_id = {ALL_BROWSERS_LABEL: None}

        values = [ALL_BROWSERS_LABEL]

        for browser_id in browsers:
            label = friendly_names.get(browser_id, browser_id)
            self.browser_label_to_id[label] = browser_id
            values.append(label)

        self.browser_combo.configure(values=values)

        if self.browser_var.get() not in self.browser_label_to_id:
            self.browser_var.set(ALL_BROWSERS_LABEL)

    def browser_changed(self, event=None):

        label = self.browser_var.get()
        self.selected_browser = self.browser_label_to_id.get(label)

        # Đổi trình duyệt -> danh sách tháng/nhóm website có thể thay đổi
        # (vd một trình duyệt không có dữ liệu tháng đó), nên tải lại cả
        # hai, và xoá bộ lọc đang chọn để tránh hiển thị kết quả sai
        # trình duyệt.
        self.selected_year = None
        self.selected_month = None
        self.selected_category = None
        self.filter_mode = None

        self.load_months()
        self.load_categories()

        self.clear_history()

        self.period_var.set("Select a month or a category")
        self.result_var.set("0 results")

    # =========================================================
    # LOAD MONTHS
    # =========================================================

    def load_months(self):

        for item in self.month_tree.get_children():
            self.month_tree.delete(item)

        try:
            months = self.searcher.get_months(self.selected_browser)
        except Exception as e:
            messagebox.showerror(
                "Database error",
                f"Không thể đọc danh sách tháng.\n\n{e}"
            )
            return

        years = {}

        for data in months:
            year = data["year"]
            years.setdefault(year, []).append(data)

        for year in sorted(years.keys(), reverse=True):

            year_id = self.month_tree.insert(
                "", "end", text=str(year), open=True
            )

            for data in sorted(
                years[year], key=lambda x: x["month"], reverse=True
            ):

                month = data["month"]
                count = data["count"]

                month_name = self.MONTH_NAMES.get(month, str(month))

                self.month_tree.insert(
                    year_id, "end",
                    text=f"{month_name} ({count:,})",
                    values=(year, month)
                )

    # =========================================================
    # LOAD CATEGORIES (MỚI)
    # =========================================================

    def load_categories(self):

        for item in self.category_tree.get_children():
            self.category_tree.delete(item)

        try:
            categories = self.searcher.get_categories(self.selected_browser)
        except Exception as e:
            messagebox.showerror(
                "Database error",
                f"Không thể đọc danh sách nhóm website.\n\n{e}"
            )
            return

        for data in categories:

            self.category_tree.insert(
                "", "end",
                text=f"{data['category']} ({data['count']:,})",
                values=(data["category"],)
            )

    # =========================================================
    # NOTEBOOK TAB CHANGED (MỚI)
    # =========================================================

    def filter_tab_changed(self, event=None):
        # Chuyển tab không tự động chạy tìm kiếm - chỉ khi người dùng
        # thực sự chọn một mục trong tab đó (month_selected /
        # category_selected) mới kích hoạt tìm kiếm. Điều này tránh việc
        # hiển thị kết quả gây nhầm lẫn khi người dùng chỉ đang xem qua
        # các tab.
        pass

    # =========================================================
    # MONTH SELECTED
    # =========================================================

    def month_selected(self, event=None):

        selected = self.month_tree.selection()

        if not selected:
            return

        item = self.month_tree.item(selected[0])
        values = item.get("values", ())

        # Nếu click vào YEAR (không có values) thì không làm gì.
        if len(values) != 2:
            return

        try:
            self.selected_year = int(values[0])
            self.selected_month = int(values[1])
        except (TypeError, ValueError):
            return

        self.filter_mode = "month"

        month_name = self.MONTH_NAMES.get(
            self.selected_month, str(self.selected_month)
        )

        self.period_var.set(
            f"{month_name} {self.selected_year}"
        )

        self.search()

    # =========================================================
    # CATEGORY SELECTED (MỚI)
    # =========================================================

    def category_selected(self, event=None):

        selected = self.category_tree.selection()

        if not selected:
            return

        item = self.category_tree.item(selected[0])
        values = item.get("values", ())

        if not values:
            return

        self.selected_category = str(values[0])
        self.filter_mode = "category"

        self.period_var.set(
            f"Category: {self.selected_category}"
        )

        self.search()

    # =========================================================
    # SEARCH
    # =========================================================

    def search(self):

        if self.filter_mode not in ("month", "category"):

            self.clear_history()

            self.result_var.set(
                "Select a month or a category first."
            )

            self.copy_button.configure(state="disabled")

            return

        self.clear_history()

        keyword = self.search_var.get().strip()

        try:

            if self.filter_mode == "month":
                results = self.searcher.search_month(
                    self.selected_year,
                    self.selected_month,
                    keyword,
                    self.selected_browser
                )
            else:
                results = self.searcher.search_category(
                    self.selected_category,
                    keyword,
                    self.selected_browser
                )

        except Exception as e:

            messagebox.showerror(
                "Search error",
                f"Không thể tìm kiếm lịch sử.\n\n{e}"
            )

            return

        for time, title, url in results:

            self.history_tree.insert(
                "", "end", values=(time, title, url)
            )

        self.result_var.set(
            f"{len(results):,} results"
        )

        self.copy_button.configure(state="disabled")

    # =========================================================
    # CLEAR HISTORY
    # =========================================================

    def clear_history(self):

        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

    # =========================================================
    # HISTORY SELECTED
    # =========================================================

    def history_selected(self, event=None):

        selected = self.history_tree.selection()

        self.copy_button.configure(
            state="normal" if selected else "disabled"
        )

    # =========================================================
    # COPY SELECTED URL
    # =========================================================

    def copy_selected_url(self, event=None):

        selected = self.history_tree.selection()

        if not selected:
            return "break"

        values = self.history_tree.item(selected[0], "values")

        if len(values) < 3:
            return "break"

        url = str(values[2])

        if not url:
            return "break"

        try:
            self.window.clipboard_clear()
            self.window.clipboard_append(url)
            self.window.update()

            self.result_var.set(
                "URL copied to clipboard."
            )

        except Exception as e:
            messagebox.showerror(
                "Copy error",
                f"Không thể sao chép URL.\n\n{e}"
            )

        return "break"

    # =========================================================
    # MOUSE WHEEL
    # =========================================================

    def mouse_wheel(self, event):

        self.history_tree.yview_scroll(
            int(-event.delta / 120), "units"
        )
