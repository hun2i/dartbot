import feedparser
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

KST = timezone(timedelta(hours=9))

# 이미 알림 보낸 뉴스 링크 추적
_notified: set = set()


def fetch_news(keyword: str) -> list[dict]:
    """네이버 뉴스 RSS에서 키워드 뉴스 조회"""
    import urllib.parse
    encoded = urllib.parse.quote(keyword)
    url = f"https://news.naver.com/search/rss?query={encoded}&sm=tab_jum"

    try:
        feed = feedparser.parse(url)
        results = []
        for entry in feed.entries:
            link = entry.get("link", "")
            if link in _notified:
                continue
            _notified.add(link)

            # 발행 시간 파싱
            pub_str = ""
            if entry.get("published"):
                try:
                    dt = parsedate_to_datetime(entry.published).astimezone(KST)
                    pub_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    pub_str = entry.published

            results.append({
                "keyword": keyword,
                "title": entry.get("title", ""),
                "link": link,
                "published": pub_str,
                "summary": entry.get("summary", "")[:100],
            })
        return results
    except Exception as e:
        print(f"[뉴스 조회 오류] {keyword}: {e}")
        return []
