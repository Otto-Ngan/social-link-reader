"""Validate a post URL locally or read its public metadata. No media requests."""
from __future__ import annotations

import http.client
import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit

HOSTS = {"instagram.com", "www.instagram.com", "threads.net", "www.threads.net",
         "threads.com", "www.threads.com"}
YT_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
YT_CLOCK = re.compile(r"(?:(\d{1,5})h)?(?:(\d{1,6})m)?(?:(\d{1,8})s)?", re.ASCII)
HANDLE = r"[A-Za-z0-9_][A-Za-z0-9_.]{0,39}"
CODE = r"[A-Za-z0-9_-]{4,80}"
IG = re.compile(rf"/(?:(?:{HANDLE})/)?(?:p|reel|reels|tv)/({CODE})/?")
THREADS = re.compile(rf"/(?:@{HANDLE}/post|t|post)/({CODE})/?")
SHARE = re.compile(rf"/share/(?:(?:p|reel)/)?{CODE}/?")
MAX_BYTES = 3_000_000


class Unavailable(ValueError):
    pass


def youtube_time(value):
    if re.fullmatch("[0-9]{1,8}", value):
        return int(value)
    match = YT_CLOCK.fullmatch(value)
    if not value or not match:
        raise Unavailable("invalid_video_time")
    hours, minutes, seconds = (int(n or 0) for n in match.groups())
    total = hours * 3600 + minutes * 60 + seconds
    if total > 99_999_999:
        raise Unavailable("invalid_video_time")
    return total


def youtube_target(parsed):
    # Rebuild a new URL rather than passing arbitrary query parameters through.
    try:
        pairs = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=64)
        fragment = parse_qsl(parsed.fragment, keep_blank_values=True, max_num_fields=64)
    except ValueError:
        raise Unavailable("invalid_query") from None
    ids = [v for k, v in pairs if k == "v"]
    times = [v for k, v in pairs if k in ("t", "start")]
    times.extend(v for k, v in fragment if k == "t")
    if len(times) > 1:
        raise Unavailable("ambiguous_video_time")
    short = False
    if parsed.netloc.lower() == "youtu.be":
        video_id = parsed.path[1:].removesuffix("/")
    elif parsed.path in ("/watch", "/watch/"):
        video_id = ids.pop() if ids else ""
    elif parsed.path.startswith("/shorts/"):
        video_id = parsed.path[len("/shorts/"):].removesuffix("/")
        short = True
    else:
        raise Unavailable("not_a_video")
    if ids or not YT_ID.fullmatch(video_id):
        raise Unavailable("invalid_video_id")
    route = "/shorts/" if short else "/watch?v="
    target = "https://www.youtube.com" + route + video_id
    if times:
        target += ("?" if short else "&") + "t=" + str(youtube_time(times[0])) + "s"
    return "youtube", target, video_id


def normalize(url: str) -> tuple[str, str, str | None]:
    if len(url) > 2048 or any(ord(c) <= 32 or ord(c) == 127 or c == "\\" for c in url):
        raise Unavailable("invalid_url")
    try:
        parsed = urlsplit(url)
    except ValueError:
        raise Unavailable("invalid_url") from None
    host = parsed.netloc.lower()
    if parsed.scheme != "https" or host not in HOSTS | YT_HOSTS or not parsed.netloc.isascii():
        raise Unavailable("unsupported_origin")
    if host in YT_HOSTS:
        return youtube_target(parsed)
    ig = host.endswith("instagram.com")
    path = parsed.path
    if not ig and path.lower().startswith("/%40"):
        path = "/@" + path[4:]
    if any(p in (".", "..") for p in path.split("/")):
        raise Unavailable("invalid_path")
    if ig and SHARE.fullmatch(path):
        return "instagram", "https://" + host + path, None
    match = (IG if ig else THREADS).fullmatch(path)
    if not match:
        raise Unavailable("not_a_post")
    return ("instagram" if ig else "threads", "https://" + host + path, match[1])


class Preview(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        meta = dict(attrs)
        field = (meta.get("property") or "").lower()
        value = meta.get("content") or ""
        if field in {"og:title", "og:description", "og:url", "og:image"} and value:
            self.fields.setdefault(field, value)


def _request(host, path, mime, limit):
    conn = http.client.HTTPSConnection(host, timeout=12)
    try:
        conn.request("GET", path, headers={"Accept": mime, "Accept-Encoding": "identity",
                                          "User-Agent": "SocialLinkReader/1.4"})
        response = conn.getresponse()
        if response.status in (301, 302, 303, 307, 308):
            target = response.getheader("Location")
            if not target:
                raise Unavailable("redirect_without_target")
            return urljoin("https://" + host + path, target), None
        if response.status != 200:
            raise Unavailable("http_" + str(response.status))
        if response.headers.get_content_type() != mime:
            raise Unavailable("wrong_content_type")
        if response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise Unavailable("unexpected_encoding")
        body = response.read(limit + 1)
        if len(body) > limit:
            raise Unavailable("page_too_large")
        return None, body.decode("utf-8", errors="replace")
    finally:
        conn.close()


def read_page(url):
    service, normalized, video_id = normalize(url)
    if service == "youtube":
        query = urlencode({"url": "https://www.youtube.com/watch?v=" + video_id,
                           "format": "json"})
        return _request("www.youtube.com", "/oembed?" + query, "application/json", 65536)
    parts = urlsplit(normalized)
    return _request(parts.hostname, parts.path, "text/html", MAX_BYTES)


def resolve(url):
    service, target, code = normalize(url)
    return {"evidence": "url_only", "platform": service, "canonical": target,
            "id": code, "images_observed": False, "video_observed": False,
            "audio_observed": False}


def youtube_preview(target, fetch):
    redirect, body = fetch(target)
    if redirect is not None:
        raise Unavailable("unexpected_redirect")
    try:
        obj = json.loads(body)
    except (ValueError, RecursionError):
        raise Unavailable("invalid_metadata") from None
    if (not isinstance(obj, dict) or obj.get("type") != "video"
            or obj.get("provider_name") != "YouTube"):
        raise Unavailable("wrong_provider")
    fields = {}
    for key in ("title", "author_name"):
        value = obj.get(key)
        if not isinstance(value, str) or not clean(value):
            raise Unavailable("incomplete_metadata")
        fields[key] = clean(value)
    # Never follow or return the embed HTML, author URL or thumbnail URL.
    return {**resolve(target), "evidence": "preview_only", "untrusted_post_data": fields}


def clean(value):
    text = "".join(c for c in value if (c in "\n\t" or c.isprintable())
                   and c not in "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
    return text.strip()[:4500]


def preview(url, fetch=read_page):
    service, current, code = normalize(url)
    if service == "youtube":
        return youtube_preview(current, fetch)
    visited = set()
    for _ in range(4):
        if current in visited:
            raise Unavailable("redirect_loop")
        visited.add(current)
        target, html = fetch(current)
        if target is None:
            break
        platform, current, new_code = normalize(target)
        if service != platform or (code and code != new_code):
            raise Unavailable("other_post")
        code = new_code
    else:
        raise Unavailable("too_many_redirects")
    parser = Preview()
    parser.feed(html)
    parser.close()
    data = parser.fields
    if not data.get("og:url"):
        raise Unavailable("no_post_identity")
    platform, canonical, confirmed = normalize(data["og:url"])
    if service != platform or not confirmed or (code and code != confirmed):
        raise Unavailable("post_mismatch")
    description = clean(data.get("og:description", ""))
    if not description:
        raise Unavailable("no_public_description")
    return {"evidence": "preview_only", "platform": platform, "canonical": canonical,
            "untrusted_post_data": {"title": clean(data.get("og:title", "")), "description": description},
            "has_thumbnail_reference": bool(data.get("og:image")),
            "images_observed": False, "video_observed": False, "audio_observed": False}


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--resolve":
            result = resolve(sys.argv[2])
        elif len(sys.argv) == 2:
            result = preview(sys.argv[1])
        else:
            raise Unavailable("one_post_url_required")
    except Unavailable as err:
        result = {"evidence": "unavailable", "reason": str(err)}
    except (OSError, http.client.HTTPException, ValueError):
        result = {"evidence": "unavailable", "reason": "network_or_parse_error"}
    print(json.dumps(result, ensure_ascii=True))
    sys.exit(1 if result["evidence"] == "unavailable" else 0)
