import time
import yaml
import schedule
from datetime import datetime

from notifier import TelegramNotifier
from dart_fetcher import fetch_disclosures, get_corp_code
from news_fetcher import fetch_news
from price_fetcher import get_price_info


def load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def format_disclosure(item: dict, price_info: dict) -> str:
    lines = [
        f"📋 <b>공시 알림</b>",
        f"🏢 {item['corp_name']}",
        f"📌 {item['title']}",
        f"📅 발행: {item['date']}",
    ]
    if price_info.get("price"):
        lines.append(f"💰 현재가 : {price_info['price']:,} 원")
    if price_info.get("cap"):
        lines.append(f"📊 시총 : {price_info['cap']:,} 억원")
    lines.append(f'\n🔗 <a href="{item["url"]}">공시 보기</a>')
    lines.append(f"\n⏰ 포착 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return "\n".join(lines)


def format_news(item: dict) -> str:
    lines = [
        f"📰 <b>뉴스 알림</b>",
        f"🔑 키워드: <b>{item['keyword']}</b>",
        f"📌 {item['title']}",
        f"📅 발행: {item['published']}",
        f'\n🔗 <a href="{item["link"]}">기사 보기</a>',
        f"\n⏰ 포착 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    return "\n".join(lines)


def run_dart_check(notifier: TelegramNotifier, watchlist: list, dart_api_key: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 공시 확인 중...")
    for item in watchlist:
        ticker = item["ticker"]
        name = item["name"]
        corp_code = item.get("corp_code")
        if not corp_code:
            print(f"  corp_code 없음, 건너뜀: {name}")
            continue
        disclosures = fetch_disclosures(dart_api_key, corp_code, name)
        for d in disclosures:
            price_info = get_price_info(ticker)
            msg = format_disclosure(d, price_info)
            notifier.send(msg)
            print(f"  [공시 전송] {name}: {d['title']}")


def run_news_check(notifier: TelegramNotifier, keywords: list):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 뉴스 확인 중...")
    for kw in keywords:
        news_items = fetch_news(kw)
        for n in news_items:
            msg = format_news(n)
            notifier.send(msg)
            print(f"  [뉴스 전송] {kw}: {n['title'][:40]}")


def main():
    cfg = load_config()

    token = cfg["telegram"]["token"]
    chat_id = str(cfg["telegram"]["chat_id"])
    dart_api_key = cfg["dart"]["api_key"]
    keywords = cfg.get("news_keywords", [])
    watchlist_raw = cfg.get("watchlist", [])

    notifier = TelegramNotifier(token, chat_id)

    # chat_id 미설정 시 자동 조회
    if not chat_id or chat_id == "null":
        print("chat_id가 설정되지 않았습니다. getUpdates로 조회 중...")
        ids = notifier.get_chat_id()
        if ids:
            print("발견된 chat_id 목록:")
            for i in ids:
                print(f"  id={i['id']}  title/username={i['title']}")
            print("config.yaml의 telegram.chat_id에 위 값 중 하나를 입력하세요.")
        else:
            print("업데이트 없음. 봇에게 먼저 메시지를 보낸 뒤 다시 실행하세요.")
        return

    # corp_code 자동 조회 및 캐싱
    print("corp_code 조회 중 (최초 실행 시 시간이 걸릴 수 있습니다)...")
    watchlist = []
    for w in watchlist_raw:
        corp_code = get_corp_code(dart_api_key, w["ticker"])
        if corp_code:
            watchlist.append({**w, "corp_code": corp_code})
            print(f"  {w['name']} ({w['ticker']}) → corp_code: {corp_code}")
        else:
            print(f"  [경고] corp_code 조회 실패: {w['name']} ({w['ticker']})")

    notifier.send("✅ dartbot 시작됨\n공시(5분) · 뉴스(2분) 모니터링 중...")
    print("봇 시작. Ctrl+C로 종료.")

    # 스케줄 등록
    schedule.every(5).minutes.do(run_dart_check, notifier, watchlist, dart_api_key)
    schedule.every(2).minutes.do(run_news_check, notifier, keywords)

    # 즉시 1회 실행
    run_dart_check(notifier, watchlist, dart_api_key)
    run_news_check(notifier, keywords)

    while True:
        schedule.run_pending()
        time.sleep(10)


if __name__ == "__main__":
    main()
