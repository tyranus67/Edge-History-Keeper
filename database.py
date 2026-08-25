import sqlite3


class HistoryDatabase:

    def __init__(self, db_path):
        self.db_path = db_path

    def connect(self):
        con = sqlite3.connect(self.db_path)
        con.execute("PRAGMA foreign_keys = ON")
        return con

    # =========================================================
    # INITIALIZE / MIGRATE
    # =========================================================

    def initialize(self):
        con = self.connect()

        try:
            self._migrate_if_needed(con)

            # -------------------------------------------------
            # URLS
            # -------------------------------------------------

            con.execute("""
                CREATE TABLE IF NOT EXISTS urls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    browser TEXT NOT NULL,
                    source_id INTEGER NOT NULL,
                    url TEXT NOT NULL,
                    title TEXT,
                    visit_count INTEGER,
                    typed_count INTEGER,
                    last_visit_time INTEGER,
                    UNIQUE(browser, url)
                )
            """)

            # -------------------------------------------------
            # VISITS
            # -------------------------------------------------

            con.execute("""
                CREATE TABLE IF NOT EXISTS visits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    browser TEXT NOT NULL,
                    url_id INTEGER NOT NULL,
                    visit_time INTEGER,
                    transition INTEGER,
                    UNIQUE(browser, url_id, visit_time),
                    FOREIGN KEY(url_id)
                        REFERENCES urls(id)
                        ON DELETE CASCADE
                )
            """)

            # -------------------------------------------------
            # INDEX
            # -------------------------------------------------

            con.execute("""
                CREATE INDEX IF NOT EXISTS idx_urls_last_visit
                ON urls(last_visit_time)
            """)

            con.execute("""
                CREATE INDEX IF NOT EXISTS idx_urls_browser
                ON urls(browser)
            """)

            con.execute("""
                CREATE INDEX IF NOT EXISTS idx_visits_time
                ON visits(visit_time)
            """)

            con.execute("""
                CREATE INDEX IF NOT EXISTS idx_visits_browser
                ON visits(browser)
            """)

            con.commit()

        finally:
            con.close()

    # =========================================================
    # MIGRATION
    # =========================================================

    def _migrate_if_needed(self, con):

        tables = {
            row[0]
            for row in con.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type='table'
                """
            ).fetchall()
        }

        # =====================================================
        # DATABASE MỚI
        # =====================================================

        if "urls" not in tables and "visits" not in tables:
            return

        # =====================================================
        # KIỂM TRA URLS
        # =====================================================

        urls_columns = []

        if "urls" in tables:
            urls_columns = [
                row[1]
                for row in con.execute(
                    "PRAGMA table_info(urls)"
                ).fetchall()
            ]

        urls_has_browser = "browser" in urls_columns
        urls_has_source_id = "source_id" in urls_columns

        # =====================================================
        # MIGRATE URLS
        # =====================================================

        if "urls" in tables and (
            not urls_has_browser
            or not urls_has_source_id
        ):

            con.execute(
                "ALTER TABLE urls RENAME TO urls_old"
            )

            con.execute("""
                CREATE TABLE urls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    browser TEXT NOT NULL,
                    source_id INTEGER NOT NULL,
                    url TEXT NOT NULL,
                    title TEXT,
                    visit_count INTEGER,
                    typed_count INTEGER,
                    last_visit_time INTEGER,
                    UNIQUE(browser, url)
                )
            """)

            old_columns = {
                row[1]
                for row in con.execute(
                    "PRAGMA table_info(urls_old)"
                ).fetchall()
            }

            if "url" in old_columns:

                con.execute("""
                    INSERT INTO urls (
                        browser,
                        source_id,
                        url,
                        title,
                        visit_count,
                        typed_count,
                        last_visit_time
                    )
                    SELECT
                        'edge',
                        id,
                        url,
                        title,
                        visit_count,
                        typed_count,
                        last_visit_time
                    FROM urls_old
                    WHERE url IS NOT NULL
                """)

            con.execute(
                "DROP TABLE urls_old"
            )

            # refresh table list
            tables.add("urls")

        # =====================================================
        # KIỂM TRA VISITS
        # =====================================================

        visits_columns = []

        if "visits" in tables:
            visits_columns = [
                row[1]
                for row in con.execute(
                    "PRAGMA table_info(visits)"
                ).fetchall()
            ]

        visits_has_browser = "browser" in visits_columns
        visits_has_url_id = "url_id" in visits_columns

        # =====================================================
        # MIGRATE VISITS
        # =====================================================

        if "visits" in tables and (
            not visits_has_browser
            or not visits_has_url_id
        ):

            con.execute(
                "ALTER TABLE visits RENAME TO visits_old"
            )

            con.execute("""
                CREATE TABLE visits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    browser TEXT NOT NULL,
                    url_id INTEGER NOT NULL,
                    visit_time INTEGER,
                    transition INTEGER,
                    UNIQUE(browser, url_id, visit_time),
                    FOREIGN KEY(url_id)
                        REFERENCES urls(id)
                        ON DELETE CASCADE
                )
            """)

            old_visit_columns = {
                row[1]
                for row in con.execute(
                    "PRAGMA table_info(visits_old)"
                ).fetchall()
            }

            # -------------------------------------------------
            # Database cũ của app
            # -------------------------------------------------

            if (
                "url_id" in old_visit_columns
                and "visit_time" in old_visit_columns
            ):

                transition_expression = (
                    "transition"
                    if "transition" in old_visit_columns
                    else "NULL"
                )

                con.execute(f"""
                    INSERT INTO visits (
                        browser,
                        url_id,
                        visit_time,
                        transition
                    )
                    SELECT
                        'edge',
                        url_id,
                        visit_time,
                        {transition_expression}
                    FROM visits_old
                """)

            con.execute(
                "DROP TABLE visits_old"
            )

        con.commit()

    # =========================================================
    # SAVE URLS
    # =========================================================

    def save_urls(self, browser, rows):

        con = self.connect()
        mapping = {}

        try:

            for row in rows:

                (
                    source_id,
                    url,
                    title,
                    visit_count,
                    typed_count,
                    last_visit_time
                ) = row

                if not url:
                    continue

                con.execute("""
                    INSERT INTO urls (
                        browser,
                        source_id,
                        url,
                        title,
                        visit_count,
                        typed_count,
                        last_visit_time
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)

                    ON CONFLICT(browser, url)
                    DO UPDATE SET
                        source_id =
                            excluded.source_id,

                        title =
                            excluded.title,

                        visit_count =
                            excluded.visit_count,

                        typed_count =
                            excluded.typed_count,

                        last_visit_time =
                            excluded.last_visit_time
                """, (
                    browser,
                    source_id,
                    url,
                    title,
                    visit_count,
                    typed_count,
                    last_visit_time
                ))

                db_row = con.execute("""
                    SELECT id
                    FROM urls
                    WHERE browser = ?
                      AND url = ?
                """, (
                    browser,
                    url
                )).fetchone()

                if db_row:
                    mapping[source_id] = db_row[0]

            con.commit()

        finally:
            con.close()

        return mapping

    # =========================================================
    # SAVE VISITS
    # =========================================================

    def save_visits(self, browser, rows, url_id_map):

        con = self.connect()

        try:

            for (
                _source_id,
                source_url_id,
                visit_time,
                transition
            ) in rows:

                url_id = url_id_map.get(
                    source_url_id
                )

                if url_id is None:
                    continue

                con.execute("""
                    INSERT OR IGNORE INTO visits (
                        browser,
                        url_id,
                        visit_time,
                        transition
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    browser,
                    url_id,
                    visit_time,
                    transition
                ))

            con.commit()

        finally:
            con.close()

    # =========================================================
    # READ
    # =========================================================

    def count_visits(self, browser=None):

        con = self.connect()

        try:

            if browser:

                row = con.execute("""
                    SELECT COUNT(*)
                    FROM visits
                    WHERE browser = ?
                """, (
                    browser,
                )).fetchone()

            else:

                row = con.execute("""
                    SELECT COUNT(*)
                    FROM visits
                """).fetchone()

            return row[0]

        finally:
            con.close()

    def get_browsers(self):

        con = self.connect()

        try:

            rows = con.execute("""
                SELECT DISTINCT browser
                FROM urls
                ORDER BY browser
            """).fetchall()

            return [
                row[0]
                for row in rows
            ]

        finally:
            con.close()