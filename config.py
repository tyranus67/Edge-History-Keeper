import os
import configparser


APP_NAME = "Edge History Keeper"

DEFAULT_BACKUP = os.path.join(
    os.path.expanduser("~"),
    "EdgeHistoryBackup"
)

DEFAULT_INTERVAL = 5

# os.environ.get(..., "") đảm bảo code đọc file thì ko crash
LOCALAPPDATA = os.environ.get("LOCALAPPDATA", "")
APPDATA = os.environ.get("APPDATA", "")


def _firefox_profile_path():
    """
    Trả về "" nếu không tìm thấy Firefox hoặc không đọc được profiles.ini.
    """

    profiles_ini = os.path.join(
        APPDATA, "Mozilla", "Firefox", "profiles.ini"
    )

    if not os.path.isfile(profiles_ini):
        return ""

    parser = configparser.ConfigParser()

    try:
        parser.read(profiles_ini, encoding="utf-8")
    except (OSError, configparser.Error):
        return ""

    chosen_path = ""
    chosen_is_relative = True

    fallback_path = ""
    fallback_is_relative = True

    for section in parser.sections():

        if not parser.has_option(section, "Path"):
            continue

        path = parser.get(section, "Path")
        is_relative = (
            parser.get(section, "IsRelative", fallback="1") == "1"
        )
        is_default = (
            parser.get(section, "Default", fallback="0") == "1"
        )

        if not fallback_path:
            fallback_path = path
            fallback_is_relative = is_relative

        if is_default:
            chosen_path = path
            chosen_is_relative = is_relative
            break

    if not chosen_path:
        chosen_path = fallback_path
        chosen_is_relative = fallback_is_relative

    if not chosen_path:
        return ""

    if chosen_is_relative:
        return os.path.join(
            APPDATA,
            "Mozilla",
            "Firefox",
            chosen_path,
            "places.sqlite"
        )

    return os.path.join(
        chosen_path,
        "places.sqlite"
    )


def _browser_list():
    """
    kind = "chromium" -> dùng chung schema SQLite
    kind = "firefox"  -> Firefox dùng places.sqlite
    """

    return [

        # =====================================================
        # MICROSOFT EDGE
        # =====================================================

        {
            "id": "edge",
            "name": "Microsoft Edge",
            "kind": "chromium",
            "path": os.path.join(
                LOCALAPPDATA,
                r"Microsoft\Edge\User Data\Default\History"
            ),
        },

        # =====================================================
        # GOOGLE CHROME
        # =====================================================

        {
            "id": "chrome",
            "name": "Google Chrome",
            "kind": "chromium",
            "path": os.path.join(
                LOCALAPPDATA,
                r"Google\Chrome\User Data\Default\History"
            ),
        },

        # =====================================================
        # BRAVE
        # =====================================================

        {
            "id": "brave",
            "name": "Brave",
            "kind": "chromium",
            "path": os.path.join(
                LOCALAPPDATA,
                r"BraveSoftware\Brave-Browser\User Data\Default\History"
            ),
        },

        # =====================================================
        # OPERA
        # =====================================================

        {
            "id": "opera",
            "name": "Opera",
            "kind": "chromium",
            "path": os.path.join(
                APPDATA,
                r"Opera Software\Opera Stable\History"
            ),
        },

        # =====================================================
        # OPERA GX
        # =====================================================

        {
            "id": "opera_gx",
            "name": "Opera GX",
            "kind": "chromium",
            "path": os.path.join(
                APPDATA,
                r"Opera Software\Opera GX Stable\Default\History"
            ),
        },

        # =====================================================
        # VIVALDI
        # =====================================================

        {
            "id": "vivaldi",
            "name": "Vivaldi",
            "kind": "chromium",
            "path": os.path.join(
                LOCALAPPDATA,
                r"Vivaldi\User Data\Default\History"
            ),
        },

        # =====================================================
        # FIREFOX
        # =====================================================

        {
            "id": "firefox",
            "name": "Mozilla Firefox",
            "kind": "firefox",
            "path": _firefox_profile_path(),
        },
    ]


# Danh sách trình duyệt được tính khi module được import.
#
# Nếu người dùng cài thêm hoặc gỡ trình duyệt trong lúc app đang chạy,
# chỉ cần khởi động lại app để danh sách được cập nhật.

BROWSERS = _browser_list()