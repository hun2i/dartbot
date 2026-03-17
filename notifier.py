import requests


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{token}"

    def send(self, message: str) -> bool:
        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }
        try:
            resp = requests.post(url, json=payload, timeout=10)
            resp.raise_for_status()
            return True
        except requests.RequestException as e:
            print(f"[Telegram 오류] {e}")
            return False

    def get_chat_id(self) -> list:
        """getUpdates로 chat_id 확인용"""
        url = f"{self.base_url}/getUpdates"
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            updates = resp.json().get("result", [])
            ids = []
            for u in updates:
                msg = u.get("message") or u.get("channel_post") or {}
                chat = msg.get("chat", {})
                if chat:
                    ids.append({"id": chat.get("id"), "title": chat.get("title") or chat.get("username")})
            return ids
        except requests.RequestException as e:
            print(f"[getUpdates 오류] {e}")
            return []
