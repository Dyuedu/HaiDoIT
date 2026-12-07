"""Luật URL tài liệu học dùng chung cho nội dung lộ trình, schema API và cố vấn CV (#121).

Một nơi giữ luật để ba chỗ không lệch nhau: `url_problem` (cú pháp), `host_allowed` (tên miền theo `resource_domains`),
`url_key` (khóa chuẩn hóa để bắt URL trùng) và `domain_problem` (mục `resource_domains` quá rộng).
"""

import re
from collections.abc import Iterable
from urllib.parse import urlsplit

_FORBIDDEN = re.compile(r"[\\@\s]")
_HOSTNAME = re.compile(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+")
SHARED_SUFFIXES = frozenset(
    {
        "github.io", "gitlab.io", "herokuapp.com", "js.org", "netlify.app", "vercel.app",
        "pages.dev", "blogspot.com", "web.app", "firebaseapp.com",
    }
)  # fmt: skip
_SECOND_LEVEL = frozenset({"co", "com", "or", "go", "ac", "gov", "edu", "net", "org"})


def url_problem(url: object) -> str | None:
    """Lý do URL sai cú pháp, hoặc `None`: chỉ https, có tên miền, không dấu gạch ngược, `@`, khoảng trắng hay cổng."""
    if not isinstance(url, str) or not url:
        return "không phải chuỗi"
    if _FORBIDDEN.search(url):
        return "chứa dấu gạch ngược, @ hoặc khoảng trắng"
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return "không đọc được"
    if parts.scheme != "https":
        return "phải bắt đầu bằng https://"
    if not parts.hostname:
        return "thiếu tên miền"
    if port is not None or ":" in parts.netloc:
        return "không được có cổng"
    return None


def url_key(url: str) -> str:
    """Khóa so trùng: tên miền viết thường, đường dẫn bỏ `/` cuối, bỏ fragment, giữ query. Chỉ dùng cho URL đã qua `url_problem`."""
    parts = urlsplit(url)
    key = f"{(parts.hostname or '').lower()}{parts.path.rstrip('/')}"
    return f"{key}?{parts.query}" if parts.query else key


def host_allowed(url: str, domains: Iterable[str]) -> bool:
    """Tên miền của URL bằng một mục của `domains` hay là tên miền phụ của nó (không khớp đuôi chuỗi)."""
    host = (urlsplit(url).hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def domain_problem(domain: object) -> str | None:
    """Lý do một mục `resource_domains` sai, hoặc `None`: tên miền viết thường, không phải hậu tố dùng chung."""
    if not isinstance(domain, str) or not _HOSTNAME.fullmatch(domain):
        return "không phải tên miền viết thường"
    if domain in SHARED_SUFFIXES:
        return "là hậu tố dùng chung, ghi đúng tên miền đang dùng"
    labels = domain.split(".")
    if len(labels) == 2 and labels[0] in _SECOND_LEVEL and len(labels[1]) == 2:
        return "là đuôi cấp hai của quốc gia, ghi đúng tên miền đang dùng"
    return None


RESOURCE_KEYS = frozenset({"title", "url", "kind", "cost"})
KIND_ORDER = {"overview": 0, "learn": 1, "practice": 2}
COSTS = ("free", "paid")
MIN_RESOURCES, MAX_RESOURCES = 2, 5
MAX_TITLE = 120


def resource_list_problem(resources: object, domains: Iterable[str] | None = None) -> str | None:
    """Lý do danh sách tài liệu của một kỹ năng sai luật, hoặc `None`.

    2 đến 5 mục, mỗi mục đủ bốn khóa, URL qua `url_problem` và không trùng theo `url_key`, có ít nhất một `learn`
    miễn phí, tối đa một `overview`, xếp theo loại rồi miễn phí trước trả phí. Có `domains` thì tên miền phải thuộc đó.
    """
    if not isinstance(resources, list) or not MIN_RESOURCES <= len(resources) <= MAX_RESOURCES:
        return f"'resources' phải là list {MIN_RESOURCES} đến {MAX_RESOURCES} tài liệu."
    allowed = None if domains is None else tuple(domains)
    seen: set[str] = set()
    for position, item in enumerate(resources):
        label = f"tài liệu thứ {position}"
        if not isinstance(item, dict) or set(item) != RESOURCE_KEYS:
            return f"{label}: phải là object có đúng các khóa {sorted(RESOURCE_KEYS)}."
        title, url = item["title"], item["url"]
        if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE:
            return f"{label}: 'title' phải là chuỗi không rỗng, tối đa {MAX_TITLE} ký tự."
        if (problem := url_problem(url)) is not None:
            return f"{label}: 'url' sai ({problem})."
        if item["kind"] not in KIND_ORDER:
            return f"{label}: 'kind' phải là một trong {sorted(KIND_ORDER)}."
        if item["cost"] not in COSTS:
            return f"{label}: 'cost' phải là một trong {list(COSTS)}."
        if (key := url_key(url)) in seen:
            return f"{label}: URL trùng trong cùng kỹ năng: {url}."
        seen.add(key)
        if allowed is not None and not host_allowed(url, allowed):
            return f"{label}: tên miền {urlsplit(url).hostname} không có trong 'resource_domains'."
    if not any(r["kind"] == "learn" and r["cost"] == "free" for r in resources):
        return "phải có ít nhất một tài liệu kind 'learn' cost 'free'."
    if sum(r["kind"] == "overview" for r in resources) > 1:
        return "tối đa một tài liệu kind 'overview'."
    keys = [(KIND_ORDER[r["kind"]], r["cost"] == "paid") for r in resources]
    if keys != sorted(keys):
        return "'resources' phải xếp theo loại (overview, learn, practice), cùng loại thì miễn phí trước."
    return None
