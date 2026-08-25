"""
Phân loại một URL vào một nhóm website rộng (Search Engine, Social Media,
Shopping...) dựa trên tên miền/đường dẫn.
"""

from urllib.parse import urlparse


# Thứ tự các luật RẤT quan trọng: luật đứng trước được kiểm tra trước.
# Vd: "mail.google.com" phải được xếp vào Email trước khi luật
# "google.com" (Search Engine) có cơ hội "vơ" luôn domain đó.
_RULES = [
    ("Email", (
        "mail.google.com", "outlook.live.com", "outlook.office",
        "mail.yahoo.com", "protonmail.com", "mail.zoho.com",
    )),
    ("Work & Productivity", (
        "docs.google.com", "drive.google.com", "sheets.google.com",
        "slides.google.com", "calendar.google.com", "meet.google.com",
        "github.com", "gitlab.com", "bitbucket.org", "notion.so",
        "slack.com", "atlassian.net", "trello.com", "office.com",
        "sharepoint.com", "figma.com", "asana.com", "zoom.us",
        "teams.microsoft.com",
    )),
    ("AI Tools", (
        "chatgpt.com", "openai.com", "claude.ai", "anthropic.com",
        "gemini.google.com", "bard.google.com", "perplexity.ai",
        "copilot.microsoft.com",
    )),
    ("Video & Streaming", (
        "youtube.com", "youtu.be", "netflix.com", "twitch.tv",
        "vimeo.com", "dailymotion.com", "hbomax.com", "disneyplus.com",
    )),
    ("Music", (
        "music.youtube.com", "spotify.com", "soundcloud.com",
        "music.apple.com",
    )),
    ("Social Media", (
        "facebook.com", "instagram.com", "twitter.com", "x.com",
        "tiktok.com", "linkedin.com", "reddit.com", "threads.net",
        "pinterest.com", "zalo.me",
    )),
    ("Shopping", (
        "amazon.", "shopee.", "lazada.", "tiki.vn", "ebay.com",
        "aliexpress.com", "walmart.com", "sendo.vn",
    )),
    ("News", (
        "vnexpress.net", "tuoitre.vn", "thanhnien.vn", "cnn.com",
        "bbc.co", "nytimes.com", "reuters.com", "zingnews.vn",
        "dantri.com.vn",
    )),
    ("Search Engine", (
        "google.com", "bing.com", "search.yahoo.com", "duckduckgo.com",
        "baidu.com", "yandex.com", "coccoc.com",
    )),
]

OTHER_CATEGORY = "Other"


def categorize_url(url):
    """Trả về tên nhóm cho một URL. Không bao giờ ném lỗi."""

    if not url:
        return OTHER_CATEGORY

    try:
        parsed = urlparse(url)
        haystack = f"{parsed.netloc}{parsed.path}".lower()
    except (ValueError, AttributeError):
        haystack = ""

    if not haystack:
        haystack = str(url).lower()

    for category, keywords in _RULES:
        for keyword in keywords:
            if keyword in haystack:
                return category

    return OTHER_CATEGORY


def all_category_names():
    """Sort tất theo thứ tự hợp lý"""

    return [name for name, _ in _RULES] + [OTHER_CATEGORY]
