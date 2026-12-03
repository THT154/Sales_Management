"""StatCard — thẻ KPI tái sử dụng cho Dashboard, Product, Customer, Inventory.

Mỗi thẻ hiển thị: icon badge (màu nền riêng) + tiêu đề + giá trị động.

Usage::

    card = StatCard("Doanh thu tháng", "revenue", "#DDF8E7", object_name="dashboardMetric")
    card.set_value(money(1_500_000))
    layout.addWidget(card, stretch=1)
"""
from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QVBoxLayout,
)

from ...styles.icons import AppIcons


class StatCard(QFrame):
    """A KPI metric card: coloured icon badge + caption + value label.

    Parameters
    ----------
    caption:
        Short descriptive text shown below the value (e.g. "Doanh thu tháng").
    icon_name:
        Key into ``AppIcons._METRIC`` (e.g. ``"revenue"``, ``"product"``).
    tile_color:
        Background hex color for the icon badge (e.g. ``"#DDF8E7"``).
    icon_size:
        Pixel size for the icon inside the badge (default 24).
    badge_size:
        Pixel size of the square badge widget (default 42).
    object_name:
        QSS object name applied to the outer QFrame.
    value_object_name:
        QSS object name applied to the value QLabel.
    """

    def __init__(
        self,
        caption: str,
        icon_name: str,
        tile_color: str,
        icon_size: int = 24,
        badge_size: int = 42,
        object_name: str = "dashboardMetric",
        value_object_name: str = "dashboardMetricValue",
        min_height: int = 90,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setMinimumHeight(min_height)

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 14, 14, 14)
        row.setSpacing(12)

        # Coloured icon badge
        badge = QLabel()
        badge.setObjectName(f"{object_name}Icon")
        badge.setPixmap(AppIcons.metric(icon_name, icon_size).pixmap(icon_size, icon_size))
        badge.setFixedSize(badge_size, badge_size)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"background:{tile_color};border-radius:{badge_size // 4}px;border:0;")
        row.addWidget(badge, 0, Qt.AlignTop)

        # Caption + value
        text = QVBoxLayout()
        text.setSpacing(4)

        self._caption = QLabel(caption)
        self._caption.setObjectName("metricCaption")
        text.addWidget(self._caption)

        self._value = QLabel("—")
        self._value.setObjectName(value_object_name)
        text.addWidget(self._value)

        row.addLayout(text, 1)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_value(self, text: str) -> None:
        """Update the displayed value."""
        self._value.setText(text)

    def set_caption(self, text: str) -> None:
        """Update the caption text (rarely needed)."""
        self._caption.setText(text)
