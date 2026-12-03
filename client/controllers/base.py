"""BaseController — chuẩn hóa gọi API và quản lý cache cơ bản.

Mọi feature controller kế thừa lớp này để:
- Gọi HTTP thông qua các phương thức _get / _post / _put / _delete
  thay vì gọi trực tiếp self.api.call(...) lặp lại khắp nơi.
- Dùng chung _cache_get / _cache_set / _cache_delete cho image cache
  (và có thể mở rộng cho bất kỳ resource nào cần client-side caching).
"""
from __future__ import annotations

from typing import Any


class BaseController:
    """Lớp cha cho tất cả feature controllers.

    Parameters
    ----------
    api:
        Instance của ``client.api.Api`` đã được xác thực.
    """

    def __init__(self, api: Any) -> None:
        self.api = api
        self._cache: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # HTTP helpers — wrap api.call để code ở subclass ngắn gọn hơn
    # ------------------------------------------------------------------

    def _get(self, path: str, **params) -> Any:
        """Gửi GET request; params được truyền dưới dạng query string."""
        return self.api.call("GET", path, params=params or None)

    def _post(self, path: str, body: dict | None = None, **kwargs) -> Any:
        """Gửi POST request với JSON body."""
        return self.api.call("POST", path, json=body, **kwargs)

    def _put(self, path: str, body: dict | None = None) -> Any:
        """Gửi PUT request với JSON body."""
        return self.api.call("PUT", path, json=body)

    def _delete(self, path: str) -> Any:
        """Gửi DELETE request."""
        return self.api.call("DELETE", path)

    # ------------------------------------------------------------------
    # Cache helpers — lưu trữ theo string key
    # ------------------------------------------------------------------

    def _cache_get(self, key: str) -> Any | None:
        """Trả về giá trị đang cache, hoặc None nếu chưa có."""
        return self._cache.get(key)

    def _cache_set(self, key: str, value: Any) -> None:
        """Lưu giá trị vào cache."""
        self._cache[key] = value

    def _cache_delete(self, key: str) -> None:
        """Xóa một entry khỏi cache (ví dụ sau upload ảnh)."""
        self._cache.pop(key, None)

    def _cache_clear(self) -> None:
        """Xóa toàn bộ cache của controller này."""
        self._cache.clear()
