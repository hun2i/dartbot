import requests
from datetime import datetime


DART_API_URL = "https://opendart.fss.or.kr/api/list.json"

# 이미 알림 보낸 공시 ID 추적 (메모리)
_notified: set = set()


def fetch_disclosures(api_key: str, corp_code: str, corp_name: str) -> list[dict]:
    """DART에서 최신 공시 목록 조회 (오늘 날짜 기준)"""
    today = datetime.now().strftime("%Y%m%d")
    params = {
        "crtfc_key": api_key,
        "corp_code": corp_code,
        "bgn_de": today,
        "end_de": today,
        "page_count": 10,
    }
    try:
        resp = requests.get(DART_API_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "000":
            return []

        results = []
        for item in data.get("list", []):
            rcpt_no = item.get("rcept_no")
            if rcpt_no in _notified:
                continue
            _notified.add(rcpt_no)
            results.append({
                "corp_name": corp_name,
                "title": item.get("report_nm", ""),
                "date": item.get("rcept_dt", ""),
                "url": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcpt_no}",
                "rcpt_no": rcpt_no,
            })
        return results
    except requests.RequestException as e:
        print(f"[DART 조회 오류] {corp_name}: {e}")
        return []


def get_corp_code(api_key: str, stock_code: str) -> str | None:
    """주식 종목코드 → DART 고유번호 변환"""
    import zipfile
    import io
    import xml.etree.ElementTree as ET

    url = "https://opendart.fss.or.kr/api/corpCode.xml"
    params = {"crtfc_key": api_key}
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
            with z.open("CORPCODE.xml") as f:
                tree = ET.parse(f)
                root = tree.getroot()
                for corp in root.findall("list"):
                    if corp.findtext("stock_code") == stock_code:
                        return corp.findtext("corp_code")
    except Exception as e:
        print(f"[corp_code 조회 오류] {stock_code}: {e}")
    return None
