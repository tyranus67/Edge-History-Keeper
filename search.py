import sqlite3
from datetime import datetime, timedelta

from categorize import categorize_url, all_category_names


class HistorySearcher:

    def __init__(self, db_path):
        self.db_path = db_path

    # =========================================================
    # CHROMIUM TIME <-> DATETIME
    # =========================================================

    @staticmethod
    def chromium_time_to_datetime(value):

        if value is None:
            return ""

        try:
            value = int(value)

            if value <= 0:
                return ""

            dt = (
                datetime(1601, 1, 1)
                + timedelta(microseconds=value)
            )

            return dt.strftime("%Y-%m-%d %H:%M:%S")

        except (
            OverflowError,
            OSError,
            ValueError,
            TypeError
        ):
            return ""

    @staticmethod
    def datetime_to_chromium(dt):

        epoch = datetime(1601, 1, 1)

        return int(
            (dt - epoch).total_seconds() * 1_000_000
        )

    # =========================================================
    # DATABASE CONNECTION
    # =========================================================

    def _connect(self):

        con = sqlite3.connect(self.db_path)

        con.execute("PRAGMA foreign_keys = ON")

        return con

    # =========================================================
    # DANH SÁCH TRÌNH DUYỆT
    # =========================================================

    def get_browsers(self):

        con = self._connect()

        try:

            rows = con.execute("""
                SELECT DISTINCT browser
                FROM urls
                WHERE browser IS NOT NULL
                ORDER BY browser
            """).fetchall()

        finally:
            con.close()

        return [row[0] for row in rows]

    # =========================================================
    # DANH SÁCH NĂM / THÁNG
    # =========================================================

    def get_months(self, browser=None):

        con = self._connect()

        try:

            query = """
                SELECT
                    visit_time
                FROM visits
                WHERE visit_time IS NOT NULL
            """

            params = []

            if browser:
                query += """
                    AND browser = ?
                """
                params.append(browser)

            query += """
                ORDER BY visit_time DESC
            """

            rows = con.execute(
                query,
                params
            ).fetchall()

        finally:
            con.close()

        # -----------------------------------------------------
        # Không dùng SQLite strftime ở đây.
        #
        # Ta chuyển timestamp bằng Python để tránh vấn đề
        # timezone / timestamp bất thường.
        # -----------------------------------------------------

        totals = {}

        for (visit_time,) in rows:

            try:

                dt_string = self.chromium_time_to_datetime(
                    visit_time
                )

                if not dt_string:
                    continue

                dt = datetime.strptime(
                    dt_string,
                    "%Y-%m-%d %H:%M:%S"
                )

                key = (
                    dt.year,
                    dt.month
                )

                totals[key] = totals.get(key, 0) + 1

            except (
                ValueError,
                TypeError,
                OverflowError
            ):
                continue

        result = []

        for (year, month), count in totals.items():

            result.append({
                "year": year,
                "month": month,
                "count": count
            })

        result.sort(
            key=lambda item: (
                item["year"],
                item["month"]
            ),
            reverse=True
        )

        return result

    # =========================================================
    # DANH SÁCH CATEGORY
    # =========================================================

    def get_categories(self, browser=None):

        con = self._connect()

        try:

            query = """
                SELECT
                    u.url,
                    COUNT(v.id)
                FROM urls AS u
                INNER JOIN visits AS v
                    ON v.url_id = u.id
            """

            params = []

            if browser:

                query += """
                    WHERE u.browser = ?
                    AND v.browser = ?
                """

                params.extend([
                    browser,
                    browser
                ])

            query += """
                GROUP BY u.id, u.url
            """

            rows = con.execute(
                query,
                params
            ).fetchall()

        finally:
            con.close()

        totals = {
            name: 0
            for name in all_category_names()
        }

        for url, visit_count in rows:

            category = categorize_url(url)

            totals[category] = (
                totals.get(category, 0)
                + (visit_count or 0)
            )

        result = [
            {
                "category": category,
                "count": count
            }
            for category, count in totals.items()
            if count > 0
        ]

        result.sort(
            key=lambda item: item["count"],
            reverse=True
        )

        return result

    # =========================================================
    # QUERY CHUNG
    # =========================================================

    def _run_filtered_query(
        self,
        where_sql,
        params,
        browser=None
    ):

        params = list(params)

        if browser:

            where_sql = f"""
                ({where_sql})
                AND v.browser = ?
            """

            params.append(browser)

        con = self._connect()

        try:

            rows = con.execute(
                f"""
                SELECT
                    v.visit_time,
                    u.title,
                    u.url
                FROM visits AS v
                INNER JOIN urls AS u
                    ON u.id = v.url_id
                WHERE {where_sql}
                ORDER BY v.visit_time DESC
                """,
                params
            ).fetchall()

        finally:
            con.close()

        return rows

    # =========================================================
    # FORMAT RESULT
    # =========================================================

    @staticmethod
    def _format_rows(rows):

        result = []

        for visit_time, title, url in rows:

            result.append((
                HistorySearcher.chromium_time_to_datetime(
                    visit_time
                ),
                title or "",
                url or ""
            ))

        return result

    # =========================================================
    # TÌM THEO THÁNG
    # =========================================================

    def search_month(
        self,
        year,
        month,
        keyword="",
        browser=None
    ):

        # -----------------------------------------------------
        # Ví dụ:
        #
        # July 2026
        #
        # start = 01/07/2026 00:00:00
        # end   = 01/08/2026 00:00:00
        # -----------------------------------------------------

        start = datetime(
            year,
            month,
            1
        )

        if month == 12:

            end = datetime(
                year + 1,
                1,
                1
            )

        else:

            end = datetime(
                year,
                month + 1,
                1
            )

        start_time = self.datetime_to_chromium(start)
        end_time = self.datetime_to_chromium(end)

        keyword = (keyword or "").strip()

        where_sql = """
            v.visit_time >= ?
            AND v.visit_time < ?
        """

        params = [
            start_time,
            end_time
        ]

        if keyword:

            where_sql += """
                AND (
                    u.title LIKE ?
                    OR u.url LIKE ?
                )
            """

            params.extend([
                f"%{keyword}%",
                f"%{keyword}%"
            ])

        rows = self._run_filtered_query(
            where_sql,
            params,
            browser
        )

        return self._format_rows(rows)

    # =========================================================
    # TÌM THEO CATEGORY
    # =========================================================

    def search_category(
        self,
        category,
        keyword="",
        browser=None
    ):

        keyword = (keyword or "").strip()

        where_sql = "1 = 1"

        params = []

        if keyword:

            where_sql += """
                AND (
                    u.title LIKE ?
                    OR u.url LIKE ?
                )
            """

            params.extend([
                f"%{keyword}%",
                f"%{keyword}%"
            ])

        rows = self._run_filtered_query(
            where_sql,
            params,
            browser
        )

        filtered = []

        for row in rows:

            visit_time, title, url = row

            try:

                if categorize_url(url) == category:
                    filtered.append(row)

            except Exception:
                continue

        return self._format_rows(filtered)

    # =========================================================
    # DEBUG DATABASE
    # =========================================================

    def debug_month(
        self,
        year,
        month,
        browser=None
    ):

        """
        Dùng để kiểm tra trực tiếp database nếu SearchWindow
        vẫn báo 0 results.
        """

        start = datetime(
            year,
            month,
            1
        )

        if month == 12:

            end = datetime(
                year + 1,
                1,
                1
            )

        else:

            end = datetime(
                year,
                month + 1,
                1
            )

        start_time = self.datetime_to_chromium(start)
        end_time = self.datetime_to_chromium(end)

        con = self._connect()

        try:

            query = """
                SELECT COUNT(*)
                FROM visits
                WHERE visit_time >= ?
                AND visit_time < ?
            """

            params = [
                start_time,
                end_time
            ]

            if browser:

                query += """
                    AND browser = ?
                """

                params.append(browser)

            row = con.execute(
                query,
                params
            ).fetchone()

            return row[0]

        finally:
            con.close()