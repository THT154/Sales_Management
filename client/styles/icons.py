"""Icon helpers for the SalesHub desktop client.

All icons are rendered by **qtawesome** (Font Awesome 6 bundled in the package).
No inline SVG paths are defined here; every icon can be verified by its
upstream name on https://fontawesome.com/icons?s=solid.

Icon set used
-------------
``fa6s.*`` — Font Awesome 6 Solid (1 402 icons, bundled in qtawesome 1.4.x)

The only exception is ``app_logo`` which uses a custom SVG because it
represents the product brand identity, not a generic UI symbol.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import qtawesome as qta
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer

from .colors import Colors


# ---------------------------------------------------------------------------
# Icon name tables
#
# Format: "logical_name": "fa6s.<icon-name>"
# Browse all names at https://fontawesome.com/icons?s=solid
# ---------------------------------------------------------------------------

# Action / navigation icons — used by AppIcons.named()
_NAMED: dict[str, str] = {
    # Sidebar navigation
    "dashboard":  "fa6s.table-cells-large",       # https://fontawesome.com/icons/table-cells-large
    "cart":       "fa6s.cart-shopping",            # https://fontawesome.com/icons/cart-shopping
    "receipt":    "fa6s.receipt",                  # https://fontawesome.com/icons/receipt
    "package":    "fa6s.box",                      # https://fontawesome.com/icons/box
    "customers":  "fa6s.users",                    # https://fontawesome.com/icons/users
    "warehouse":  "fa6s.warehouse",                # https://fontawesome.com/icons/warehouse
    "chart":      "fa6s.chart-line",               # https://fontawesome.com/icons/chart-line
    "user":       "fa6s.user",                     # https://fontawesome.com/icons/user
    "lock":       "fa6s.lock",                     # https://fontawesome.com/icons/lock
    "logout":     "fa6s.right-from-bracket",       # https://fontawesome.com/icons/right-from-bracket
    # Toolbar / button actions
    "search":     "fa6s.magnifying-glass",         # https://fontawesome.com/icons/magnifying-glass
    "plus":       "fa6s.plus",                     # https://fontawesome.com/icons/plus
    "edit":       "fa6s.pencil",                   # https://fontawesome.com/icons/pencil
    "image":      "fa6s.image",                    # https://fontawesome.com/icons/image
    "archive":    "fa6s.box-archive",              # https://fontawesome.com/icons/box-archive
    "trash":      "fa6s.trash",                    # https://fontawesome.com/icons/trash
    "refresh":    "fa6s.arrows-rotate",            # https://fontawesome.com/icons/arrows-rotate
    "history":    "fa6s.clock-rotate-left",         # https://fontawesome.com/icons/clock-rotate-left
    "tag":        "fa6s.tag",                       # https://fontawesome.com/icons/tag
    "scan":       "fa6s.qrcode",                    # https://fontawesome.com/icons/qrcode
    "print":      "fa6s.print",                    # https://fontawesome.com/icons/print
    "payment":    "fa6s.cash-register",            # https://fontawesome.com/icons/cash-register
    "check":      "fa6s.circle-check",             # https://fontawesome.com/icons/circle-check
    "file":       "fa6s.file-lines",               # https://fontawesome.com/icons/file-lines
    # Misc (kept for forward compatibility)
    "globe":      "fa6s.globe",                    # https://fontawesome.com/icons/globe
    "settings":   "fa6s.gear",                     # https://fontawesome.com/icons/gear
    "filter":     "fa6s.filter",                   # https://fontawesome.com/icons/filter
    "close":      "fa6s.xmark",                    # https://fontawesome.com/icons/xmark
}

# KPI badge icons — coloured fills for metric cards
# Used by AppIcons.metric(); tuple is (fa6s name, hex colour).
_METRIC: dict[str, tuple[str, str]] = {
    "product":          ("fa6s.box",                  Colors.PRIMARY),   # product count
    "active":           ("fa6s.circle-check",         Colors.SUCCESS),   # active products
    "revenue":          ("fa6s.chart-column",         Colors.SUCCESS),   # revenue trend
    "invoice":          ("fa6s.receipt",              Colors.SUCCESS),   # invoice count
    "low_stock":        ("fa6s.triangle-exclamation", Colors.WARNING),   # low stock alert
    "inventory_value":  ("fa6s.coins",                "#6830B5"),        # inventory value
    "customers":        ("fa6s.users",                Colors.PRIMARY),   # customer count
}


# ---------------------------------------------------------------------------
# AppIcons factory
# ---------------------------------------------------------------------------

class AppIcons:
    """Factory for QIcon objects used throughout the UI.

    Every public method returns a ``QIcon`` that can be passed to
    ``QWidget.setWindowIcon``, ``QPushButton.setIcon``, or
    ``QLabel.setPixmap(icon.pixmap(w, h))``.
    """

    @classmethod
    def named(
        cls,
        name: str,
        size: int = 20,
        color: str | None = None,
        filled: bool = False,   # API-compat; FA6 Solid is always filled
    ) -> QIcon:
        """Return a QIcon for the given logical *name* (see ``_NAMED`` table).

        Parameters
        ----------
        name:
            One of the keys in ``_NAMED`` (e.g. ``"search"``, ``"plus"``).
            Falls back to ``"file"`` if the key is unknown.
        color:
            Optional hex string.  Defaults to ``Colors.TEXT_SECONDARY``.
        """
        qta_name = _NAMED.get(name, _NAMED["file"])
        return qta.icon(qta_name, color=color or Colors.TEXT_SECONDARY, scale_factor=1.0)

    @classmethod
    def metric(cls, name: str, size: int = 24) -> QIcon:
        """Return a coloured QIcon for a KPI metric badge (see ``_METRIC`` table).

        The *size* parameter is accepted for API compatibility with
        ``label.setPixmap(icon.pixmap(n, n))`` but qtawesome scales automatically.
        """
        qta_name, color = _METRIC.get(name, _METRIC["product"])
        return qta.icon(qta_name, color=color, scale_factor=1.0)

    # --- Login form icons ---------------------------------------------------

    @classmethod
    def user(cls, size: int = 20) -> QIcon:
        """User silhouette — username field leading icon."""
        return qta.icon("fa6s.user", color=Colors.TEXT_SECONDARY, scale_factor=1.0)

    @classmethod
    def lock(cls, size: int = 20) -> QIcon:
        """Padlock — password field leading icon."""
        return qta.icon("fa6s.lock", color=Colors.TEXT_SECONDARY, scale_factor=1.0)

    @classmethod
    def eye(cls, size: int = 20) -> QIcon:
        """Open eye — show-password trailing action."""
        return qta.icon("fa6s.eye", color=Colors.TEXT_SECONDARY, scale_factor=1.0)

    @classmethod
    def eye_off(cls, size: int = 20) -> QIcon:
        """Slashed eye — hide-password trailing action."""
        return qta.icon("fa6s.eye-slash", color=Colors.TEXT_SECONDARY, scale_factor=1.0)

    # --- POS search convenience alias ---------------------------------------

    @classmethod
    def search(cls, size: int = 20) -> QIcon:
        """Magnifying glass — shortcut used by SalesPage search input."""
        return qta.icon("fa6s.magnifying-glass", color=Colors.TEXT_SECONDARY, scale_factor=1.0)

    # --- Brand logo (custom SVG, no FA equivalent) --------------------------

    @classmethod
    def app_logo(cls, size: int = 42) -> QIcon:
        """SalesHub shield logo — window icon and sidebar brand mark.

        This is the only custom SVG in the codebase.  Every other icon is
        served by qtawesome / Font Awesome 6 Solid.
        """
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
          <path d="M32 4 8 14v16c0 15.5 10.2 28.6 24 32 13.8-3.4 24-16.5 24-32V14L32 4Z"
            fill="{Colors.NAVY}" stroke="{Colors.PRIMARY_LIGHT}" stroke-width="3"/>
          <path d="M17 27 27 20l7 3 13-11M47 12h-8m8 0v8" fill="none"
            stroke="{Colors.PRIMARY_LIGHT}" stroke-width="3"
            stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="19" y="35" width="6" height="12" rx="1.5" fill="#fff"/>
          <rect x="29" y="30" width="6" height="17" rx="1.5" fill="{Colors.PRIMARY_LIGHT}"/>
          <rect x="39" y="25" width="6" height="22" rx="1.5" fill="#fff"/>
        </svg>"""
        from PyQt5.QtCore import QByteArray
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        renderer.render(painter)
        painter.end()
        return QIcon(pixmap)


# ---------------------------------------------------------------------------
# Product image helper
# ---------------------------------------------------------------------------

@lru_cache(maxsize=12)
def _product_placeholder(size: int) -> QPixmap:
    """Decode and scale the bundled fallback once per requested display size."""
    path = Path(__file__).resolve().parents[1] / "resources" / "product_placeholder.png"
    pixmap = QPixmap(str(path)) if path.is_file() else QPixmap()
    if pixmap.isNull():
        return pixmap
    return pixmap.scaled(QSize(size, size), Qt.KeepAspectRatio, Qt.SmoothTransformation)


def product_image_pixmap(data: bytes, size: int = 52) -> QPixmap:
    """Decode a product image from the server into a scaled QPixmap.

    Accepts:
    - Raw PNG / JPEG / WebP bytes (uploaded by the user via the UI).
    - The PNG placeholder returned by the server when no image exists.

    Falls back to the bundled PNG placeholder if decoding fails.
    """
    pixmap = QPixmap()

    is_svg = data.lstrip().startswith(b"<svg") or b"<svg" in data[:256]
    if is_svg:
        renderer = QSvgRenderer(data)   # QSvgRenderer accepts raw bytes
        if renderer.isValid():
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            renderer.render(painter)
            painter.end()
    else:
        pixmap.loadFromData(data)

    if pixmap.isNull():
        return _product_placeholder(size)

    return pixmap.scaled(QSize(size, size), Qt.KeepAspectRatio, Qt.SmoothTransformation)
