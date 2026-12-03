import os
import requests
from dotenv import load_dotenv

load_dotenv()

class Api:
    def __init__(self):
        self.base = os.getenv("CLIENT_API_URL", "http://127.0.0.1:8000").rstrip("/")
        self.token = None

    def call(self, method, path, **kwargs):
        headers = kwargs.pop("headers", {})
        if self.token: headers["Authorization"] = f"Bearer {self.token}"
        try:
            r = requests.request(method, self.base + path, headers=headers, timeout=12, **kwargs)
        except requests.RequestException as exc:
            raise RuntimeError(f"Không kết nối được máy chủ {self.base}: {exc}") from exc
        if not r.ok:
            try: message = r.json().get("detail", r.text)
            except Exception: message = r.text
            raise RuntimeError(str(message))
        if "application/json" in r.headers.get("content-type", ""): return r.json()
        return r.content

    def login(self, username, password):
        result = self.call("POST", "/auth/login", json={"username": username, "password": password})
        self.token = result["access_token"]
        return result["user"]
