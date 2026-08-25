import os
import shutil
import sqlite3


# 1601-01-01 ( Chromium) và 1970-01-01
# (Unix epoch, Firefox ).
#Lưu cả hai về cùng định dạng để search.py có thể đọc
UNIX_EPOCH_IN_CHROMIUM_SECONDS = 11644473600


class BrowserReadError(Exception):
    """
    Có lỗi thì test:V
    """


class ChromiumHistoryReader:

    def __init__(self, history_path):
        self.history_path = history_path

    def exists(self):
        return bool(self.history_path) and os.path.isfile(self.history_path)

    def create_temp_copy(self, temp_path):
        try:
            shutil.copy2(self.history_path, temp_path)

        except PermissionError as e:
            raise BrowserReadError(
                "Không thể đọc file lịch sử vì trình duyệt đang mở và "
                "khoá file này. Hãy đóng trình duyệt rồi thử lại."
            ) from e

        except OSError as e:
            raise BrowserReadError(
                f"Không thể sao chép file lịch sử: {e}"
            ) from e

    def read_urls(self, db_path):
        con = sqlite3.connect(db_path)

        try:
            rows = con.execute("""
                SELECT id, url, title, visit_count, typed_count,
                       last_visit_time
                FROM urls
            """).fetchall()

        except sqlite3.DatabaseError as e:
            raise BrowserReadError(
                f"File lịch sử không hợp lệ hoặc bị hỏng: {e}"
            ) from e

        finally:
            con.close()

        return rows

    def read_visits(self, db_path):
        con = sqlite3.connect(db_path)

        try:
            # LƯU Ý: trong schema thật của Chromium, cột khoá ngoại trỏ
            # tới urls.id được đặt tên là "url" (KHÔNG PHẢI "url_id").
            # Bản cũ của code này SELECT nhầm cột "url_id" -> luôn ném
            # sqlite3.OperationalError: no such column: url_id, khiến
            # backup luôn thất bại ngay khi bấm "Backup now". Đây là bug
            # đã được sửa ở đây.
            rows = con.execute("""
                SELECT id, url, visit_time, transition
                FROM visits
            """).fetchall()

        except sqlite3.DatabaseError as e:
            raise BrowserReadError(
                f"File lịch sử không hợp lệ hoặc bị hỏng: {e}"
            ) from e

        finally:
            con.close()

        return rows


class FirefoxHistoryReader:

    def __init__(self, history_path):
        self.history_path = history_path

    def exists(self):
        return bool(self.history_path) and os.path.isfile(self.history_path)

    def create_temp_copy(self, temp_path):
        try:
            shutil.copy2(self.history_path, temp_path)

        except PermissionError as e:
            raise BrowserReadError(
                "Không thể đọc file lịch sử Firefox vì trình duyệt đang "
                "mở và khoá file này. Hãy đóng Firefox rồi thử lại."
            ) from e

        except OSError as e:
            raise BrowserReadError(
                f"Không thể sao chép file lịch sử Firefox: {e}"
            ) from e

    def read_urls(self, db_path):
        con = sqlite3.connect(db_path)

        try:
            rows = con.execute("""
                SELECT id, url, title, visit_count, typed, last_visit_date
                FROM moz_places
                WHERE url IS NOT NULL
            """).fetchall()

        except sqlite3.DatabaseError as e:
            raise BrowserReadError(
                f"File lịch sử Firefox không hợp lệ hoặc bị hỏng: {e}"
            ) from e

        finally:
            con.close()

        result = []

        for place_id, url, title, visit_count, typed, last_visit_date in rows:
            result.append((
                place_id,
                url,
                title,
                visit_count,
                typed,
                self._to_chromium_time(last_visit_date),
            ))

        return result

    def read_visits(self, db_path):
        con = sqlite3.connect(db_path)

        try:
            rows = con.execute("""
                SELECT id, place_id, visit_date, visit_type
                FROM moz_historyvisits
            """).fetchall()

        except sqlite3.DatabaseError as e:
            raise BrowserReadError(
                f"File lịch sử Firefox không hợp lệ hoặc bị hỏng: {e}"
            ) from e

        finally:
            con.close()

        result = []

        for visit_id, place_id, visit_date, visit_type in rows:
            result.append((
                visit_id,
                place_id,
                self._to_chromium_time(visit_date),
                visit_type,
            ))

        return result

    @staticmethod
    def _to_chromium_time(value):
        if not value:
            return None

        return int(value) + UNIX_EPOCH_IN_CHROMIUM_SECONDS * 1_000_000


def make_reader(browser):
    """=> reader phù hợp cho một mục trong config.BROWSERS."""

    if browser["kind"] == "firefox":
        return FirefoxHistoryReader(browser["path"])

    return ChromiumHistoryReader(browser["path"])
