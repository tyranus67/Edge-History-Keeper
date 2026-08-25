import os
import threading
from datetime import datetime

import tkinter as tk
from tkinter import ttk, filedialog

from config import (
    APP_NAME,
    DEFAULT_BACKUP,
    DEFAULT_INTERVAL,
    BROWSERS
)

from backup import HistoryBackup, detect_browsers
from monitor import BackupMonitor
from gui.search_window import SearchWindow


class MainWindow:

    def __init__(self, root):

        self.root = root

        self.root.title(APP_NAME)
        self.root.geometry("1050x650")
        self.root.minsize(850, 500)

        self.backup_dir = tk.StringVar(
            value=DEFAULT_BACKUP
        )

        self.interval = tk.IntVar(
            value=DEFAULT_INTERVAL
        )

        self.running = False
        self.backup_in_progress = False

        self.build_ui()

        self.log(
            "Edge History Keeper started."
        )

        self.report_detected_browsers()

    # =========================================================
    # BUILD UI
    # =========================================================

    def build_ui(self):

        top = ttk.Frame(
            self.root,
            padding=10
        )

        top.pack(fill="x")

        ttk.Label(
            top,
            text="Backup folder:"
        ).grid(
            row=0,
            column=0,
            sticky="w"
        )

        ttk.Entry(
            top,
            textvariable=self.backup_dir
        ).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=6
        )

        ttk.Button(
            top,
            text="Browse",
            command=self.choose_folder
        ).grid(
            row=0,
            column=2
        )

        ttk.Label(
            top,
            text="Auto backup (minutes):"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            pady=(8, 0)
        )

        ttk.Spinbox(
            top,
            from_=1,
            to=1440,
            textvariable=self.interval,
            width=8
        ).grid(
            row=1,
            column=1,
            sticky="w",
            padx=6,
            pady=(8, 0)
        )

        self.start_btn = ttk.Button(
            top,
            text="Start monitoring",
            command=self.start
        )

        self.start_btn.grid(
            row=1,
            column=2,
            pady=(8, 0)
        )

        self.stop_btn = ttk.Button(
            top,
            text="Stop",
            command=self.stop,
            state="disabled"
        )

        self.stop_btn.grid(
            row=1,
            column=3,
            padx=6,
            pady=(8, 0)
        )

        top.columnconfigure(
            1,
            weight=1
        )

        info = ttk.LabelFrame(
            self.root,
            text="Status",
            padding=10
        )

        info.pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        self.status = tk.StringVar(
            value="Ready"
        )

        self.last_backup = tk.StringVar(
            value="Never"
        )

        self.count = tk.StringVar(
            value="Saved history rows: 0"
        )

        ttk.Label(
            info,
            textvariable=self.status
        ).pack(anchor="w")

        ttk.Label(
            info,
            textvariable=self.last_backup
        ).pack(anchor="w")

        ttk.Label(
            info,
            textvariable=self.count
        ).pack(anchor="w")

        buttons = ttk.Frame(
            self.root,
            padding=(10, 0, 10, 10)
        )

        buttons.pack(fill="x")

        self.backup_now_btn = ttk.Button(
            buttons,
            text="Backup now",
            command=self.backup_now
        )

        self.backup_now_btn.pack(side="left")

        ttk.Button(
            buttons,
            text="Open backup folder",
            command=self.open_backup
        ).pack(
            side="left",
            padx=6
        )

        ttk.Button(
            buttons,
            text="Search saved history",
            command=self.search_history
        ).pack(side="left")

        log_frame = ttk.LabelFrame(
            self.root,
            text="Log",
            padding=6
        )

        log_frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

        self.log_box = tk.Text(
            log_frame,
            wrap="word",
            state="disabled"
        )

        self.log_box.pack(
            side="left",
            fill="both",
            expand=True
        )

    # =========================================================
    # BROWSER DETECTION (startup)
    # =========================================================

    def report_detected_browsers(self):

        try:
            found = detect_browsers()
        except Exception as e:
            self.log(f"Could not detect browsers: {e}")
            return

        if found:
            self.log(
                "Detected browsers: " + ", ".join(found)
            )
        else:
            self.log(
                "No supported browser history was found on this machine. "
                "Supported browsers: "
                + ", ".join(b["name"] for b in BROWSERS)
            )

    # =========================================================
    # FOLDER ACTIONS
    # =========================================================

    def choose_folder(self):

        folder = filedialog.askdirectory(
            initialdir=self.backup_dir.get()
        )

        if folder:
            self.backup_dir.set(folder)

    def open_backup(self):

        folder = self.backup_dir.get()

        os.makedirs(
            folder,
            exist_ok=True
        )

        try:
            os.startfile(folder)
        except AttributeError:
            # os.startfile chỉ tồn tại trên Windows. Trên hệ điều hành
            # khác, chỉ báo cho người dùng biết đường dẫn thay vì crash.
            self.log(
                f"Cannot open folder automatically on this OS. "
                f"Backup folder: {folder}"
            )

    # =========================================================
    # BACKUP
    # =========================================================

    def backup_now(self):

        if self.backup_in_progress:
            # Tránh chạy 2 backup song song ghi cùng lúc vào một
            # database SQLite (có thể gây lỗi "database is locked").
            # Guard này dùng chung cho cả backup thủ công và backup tự
            # động (do BackupMonitor gọi self.perform_backup trực tiếp).
            return

        threading.Thread(
            target=self.perform_backup,
            daemon=True
        ).start()

    def perform_backup(self):
        """
        CHẠY TRÊN BACKGROUND THREAD (gọi bởi backup_now() hoặc bởi
        BackupMonitor lúc tự động backup). Tkinter không thread-safe,
        nên hàm này KHÔNG được đụng trực tiếp vào bất kỳ widget/biến
        Tkinter nào - toàn bộ việc cập nhật UI được chuyển về main
        thread thông qua self.root.after(...).
        """

        if self.backup_in_progress:
            return

        self.backup_in_progress = True
        self.root.after(0, self._set_backup_running_ui)

        try:
            backup = HistoryBackup(
                self.backup_dir.get()
            )

            result = backup.run()

            self.root.after(
                0, self._apply_backup_result, result, None
            )

        except Exception as e:

            self.root.after(
                0, self._apply_backup_result, None, e
            )

    def _set_backup_running_ui(self):

        self.status.set(
            "Backing up..."
        )

        self.backup_now_btn.configure(
            state="disabled"
        )

    def _apply_backup_result(self, result, error):
        """Luôn chạy trên main thread (được lên lịch qua root.after)."""

        try:
            if error is not None:
                self.status.set(
                    "Backup failed."
                )

                self.log(
                    f"ERROR: {error}"
                )

                return

            count = result["total_count"]

            self.status.set(
                "Backup completed successfully."
            )

            self.count.set(
                f"Saved history rows: {count:,}"
            )

            self.last_backup.set(
                "Last backup: "
                + datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )

            for browser_result in result["browsers"]:

                if browser_result["status"] == "ok":
                    self.log(
                        f"{browser_result['name']}: "
                        f"{browser_result['count']:,} visits saved."
                    )

                elif browser_result["status"] == "error":
                    self.log(
                        f"{browser_result['name']}: "
                        f"ERROR - {browser_result['error']}"
                    )

                # "not_found" -> trình duyệt không cài trên máy này,
                # không cần log để tránh làm rối log với thông tin không

            self.log(
                f"Backup completed. {count:,} visit records stored "
                f"in total."
            )

        finally:
            self.backup_in_progress = False
            self.backup_now_btn.configure(state="normal")

    # =========================================================
    # MONITORING
    # =========================================================

    def start(self):

        if self.running:
            return

        self.running = True

        self.start_btn.configure(
            state="disabled"
        )

        self.stop_btn.configure(
            state="normal"
        )

        self.monitor = BackupMonitor(
            self.perform_backup,
            self.interval.get()
        )

        self.monitor.start()

        self.log(
            "Automatic monitoring started."
        )

    def stop(self):

        self.running = False

        if hasattr(self, "monitor"):
            self.monitor.stop()

        self.start_btn.configure(
            state="normal"
        )

        self.stop_btn.configure(
            state="disabled"
        )

        self.log(
            "Automatic monitoring stopped."
        )

    # =========================================================
    # SEARCH
    # =========================================================

    def search_history(self):

        db_path = os.path.join(
            self.backup_dir.get(),
            "edge_history_keeper.db"
        )

        SearchWindow(
            self.root,
            db_path
        )

    # =========================================================
    # LOG
    # =========================================================

    def log(self, message):

        self.log_box.configure(
            state="normal"
        )

        self.log_box.insert(
            "end",
            f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
            f"{message}\n"
        )

        self.log_box.see("end")

        self.log_box.configure(
            state="disabled"
        )
