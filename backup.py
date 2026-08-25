import os

from config import BROWSERS
from database import HistoryDatabase
from browser_readers import make_reader, BrowserReadError


class HistoryBackup:

    def __init__(self, backup_dir, browsers=None):

        self.backup_dir = backup_dir

        # Cho phép truyền danh sách trình duyệt tuỳ chỉnh 
        # mặc định dùng toàn bộ danh sách trong config.py.
        self.browsers = browsers if browsers is not None else BROWSERS

        self.db_path = os.path.join(
            backup_dir,
            "edge_history_keeper.db"
        )

    def run(self):
        """

        dict:
            {
                "total_count": tổng số lượt truy cập đã lưu (mọi trình duyệt),
                "browsers": [
                    {"browser": "edge", "name": "Microsoft Edge",
                     "status": "ok" | "not_found" | "error",
                     "count": int, "error": str hoặc None},
                    ...
                ]
            }

        Ném FileNotFoundError nếu KHÔNG trình duyệt nào được tìm thấy
        trên máy.
        """

        os.makedirs(self.backup_dir, exist_ok=True)

        database = HistoryDatabase(self.db_path)
        database.initialize()

        results = []
        any_found = False

        for browser in self.browsers:
            reader = make_reader(browser)

            if not reader.exists():
                results.append({
                    "browser": browser["id"],
                    "name": browser["name"],
                    "status": "not_found",
                    "count": 0,
                    "error": None,
                })
                continue

            any_found = True

            temp_path = os.path.join(
                self.backup_dir,
                f"History_temp_{browser['id']}"
            )

            try:
                reader.create_temp_copy(temp_path)

                url_rows = reader.read_urls(temp_path)
                visit_rows = reader.read_visits(temp_path)

                url_id_map = database.save_urls(browser["id"], url_rows)
                database.save_visits(browser["id"], visit_rows, url_id_map)

                count = database.count_visits(browser["id"])

                results.append({
                    "browser": browser["id"],
                    "name": browser["name"],
                    "status": "ok",
                    "count": count,
                    "error": None,
                })

            except BrowserReadError as e:
                results.append({
                    "browser": browser["id"],
                    "name": browser["name"],
                    "status": "error",
                    "count": 0,
                    "error": str(e),
                })

            except Exception as e:
                # Bất kỳ lỗi bất ngờ nào khác (DB, IO...) cũng chỉ nên
                # làm hỏng trình duyệt hiện tại, không dừng toàn bộ backup.
                results.append({
                    "browser": browser["id"],
                    "name": browser["name"],
                    "status": "error",
                    "count": 0,
                    "error": str(e),
                })

            finally:
                if os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except OSError:
                        pass

        if not any_found:
            raise FileNotFoundError(
                "Không tìm thấy lịch sử của bất kỳ trình duyệt nào được "
                "hỗ trợ trên máy này."
            )

        return {
            "total_count": database.count_visits(),
            "browsers": results,
        }


def detect_browsers(browsers=None):
    """
    Trả về danh sách tên các trình duyệt được tìm thấy trên máy (không
    đọc dữ liệu, chỉ kiểm tra file lịch sử có tồn tại hay không). Dùng để
    hiển thị thông tin cho người dùng ngay khi mở ứng dụng.
    """

    browsers = browsers if browsers is not None else BROWSERS

    detected = []

    for browser in browsers:
        try:
            if make_reader(browser).exists():
                detected.append(browser["name"])
        except Exception:
            # Không để lỗi phát hiện trình duyệt làm crash lúc khởi động.
            continue

    return detected
