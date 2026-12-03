"""DashboardPage — tổng quan KPI, biểu đồ doanh thu, top sản phẩm."""
from __future__ import annotations

from datetime import date

import matplotlib.ticker as mticker
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QTableWidgetItem, QVBoxLayout,
)

from ...styles.colors import Colors
from ..components.base_page import BasePage, money
from ..components.chart_widget import ChartWidget
from ..components.stat_card import StatCard


class DashboardPage(BasePage):
    """Main dashboard: 4 KPI cards, revenue line chart, top-5 bar chart,
    recent invoices table, and low-stock alert table."""

    def __init__(self, controller) -> None:
        super().__init__(controller)
        self.layout.setContentsMargins(18, 16, 18, 18)
        self.layout.setSpacing(11)

        # ── Header row ────────────────────────────────────────────
        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(3)
        t = QLabel("Tổng quan cửa hàng")
        t.setObjectName("pageTitle")
        titles.addWidget(t)
        s = QLabel("Theo dõi nhanh tình hình kinh doanh và tồn kho")
        s.setObjectName("pageSubtitle")
        titles.addWidget(s)
        header.addLayout(titles)
        header.addStretch()
        self.period = QLabel(date.today().strftime("Tháng %m, %Y"))
        self.period.setObjectName("dashboardPeriod")
        header.addWidget(self.period, 0, Qt.AlignVCenter)
        self.layout.addLayout(header)

        # ── KPI cards ─────────────────────────────────────────────
        _specs = [
            ("Doanh thu tháng", "month_revenue", "revenue",         "#DDF8E7"),
            ("Tổng hóa đơn",    "invoices",      "invoice",         "#DDF8E7"),
            ("Sản phẩm đã bán", "units_sold",    "product",         "#E1F1FF"),
            ("Tồn kho",         "stock_units",   "inventory_value", "#F0E4FF"),
        ]
        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self._kpi_cards: dict[str, StatCard] = {}
        for label, key, icon, color in _specs:
            card = StatCard(label, icon, color, object_name="dashboardMetric",
                            value_object_name="dashboardMetricValue", min_height=105)
            cards_row.addWidget(card, 1)
            self._kpi_cards[key] = card
        self.layout.addLayout(cards_row)

        # ── Charts row ────────────────────────────────────────────
        charts = QHBoxLayout()
        charts.setSpacing(14)
        self._revenue_chart = ChartWidget("Doanh thu theo thời gian", figsize=(5.4, 2.45),
                                          min_canvas_height=205)
        self._top_chart = ChartWidget("Top 5 sản phẩm bán chạy", figsize=(4.7, 2.45),
                                      min_canvas_height=205)
        charts.addWidget(self._revenue_chart, 6)
        charts.addWidget(self._top_chart, 5)
        self.layout.addLayout(charts, 3)

        # ── Lower tables row ──────────────────────────────────────
        lower = QHBoxLayout()
        lower.setSpacing(14)

        recent_card = QFrame()
        recent_card.setObjectName("dashboardCard")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(14, 12, 14, 12)
        recent_layout.setSpacing(8)
        recent_title = QLabel("Hóa đơn hôm nay")
        recent_title.setObjectName("dashboardSectionTitle")
        recent_layout.addWidget(recent_title)
        self._recent = self.table(["Mã hóa đơn", "Ngày bán", "Tổng tiền", "Trạng thái"])
        self._recent.verticalHeader().setDefaultSectionSize(32)
        self._recent.setMaximumHeight(220)
        recent_layout.addWidget(self._recent)

        low_card = QFrame()
        low_card.setObjectName("dashboardCard")
        low_layout = QVBoxLayout(low_card)
        low_layout.setContentsMargins(14, 12, 14, 12)
        low_layout.setSpacing(8)
        low_title = QLabel("Sản phẩm sắp hết hàng")
        low_title.setObjectName("dashboardSectionTitle")
        low_layout.addWidget(low_title)
        self._low = self.table(["Mã", "Sản phẩm", "Tồn"])
        self._low.verticalHeader().setDefaultSectionSize(32)
        self._low.setMaximumHeight(220)
        low_layout.addWidget(self._low)

        lower.addWidget(recent_card, 7)
        lower.addWidget(low_card, 5)
        self.layout.addLayout(lower, 2)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        self.run_async(self.controller.load, self._on_data)

    def _on_data(self, d: dict) -> None:
        # Update KPI cards
        self._kpi_cards["month_revenue"].set_value(money(d["month_revenue"]))
        self._kpi_cards["invoices"].set_value(f"{int(d['invoices']):,}")
        self._kpi_cards["units_sold"].set_value(f"{int(d['units_sold']):,}")
        self._kpi_cards["stock_units"].set_value(f"{int(d['stock_units']):,}")

        self._draw_revenue(d.get("revenue_trend", []))
        self._draw_top(d.get("top", []))

        invoice_status = {
            "PAID": "Đã thanh toán",
            "PENDING": "Chờ thanh toán",
            "VOID": "Đã hủy",
            "CANCELLED": "Đã hủy",
        }
        recent = [
            {**row, "status": invoice_status.get(row.get("status", ""), row.get("status", "—"))}
            for row in d.get("today_invoices", [])[:5]
        ]
        low = [{**r, "stock": "Còn " + str(r.get("stock_qty", 0))} for r in d.get("low_stock", [])[:5]]
        self.fill(self._recent, recent, ["invoice_no", "date", "total", "status"])
        self.fill(self._low, low, ["sku", "name", "stock"])
        if not low:
            self._low.setRowCount(1)
            self._low.setItem(0, 0, QTableWidgetItem("✓"))
            self._low.setItem(0, 1, QTableWidgetItem("Tồn kho ổn định"))
            self._low.setItem(0, 2, QTableWidgetItem("—"))

    def _draw_revenue(self, rows: list[dict]) -> None:
        ax = self._revenue_chart.fresh_axes()
        self._revenue_chart.style_axes(ax)
        weekdays = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        labels = [weekdays[date.fromisoformat(r["date"]).weekday()] for r in rows]
        values = [r["revenue"] for r in rows]
        if values:
            x = list(range(len(values)))
            ax.fill_between(x, values, color=Colors.CHART_BLUE, alpha=0.13)
            ax.plot(x, values, color=Colors.CHART_BLUE, linewidth=2.3, marker="o", markersize=4)
            ax.set_xticks(x, labels)
            ax.set_ylabel("Doanh thu", fontsize=8, color=Colors.TEXT_SECONDARY)
            ax.yaxis.set_major_formatter(
                mticker.FuncFormatter(
                    lambda v, _: f"{v/1_000_000:g}M" if v >= 1_000_000
                    else (f"{v/1000:g}K" if v else "0")
                )
            )
        else:
            ax.text(0.5, 0.5, "Chưa có dữ liệu bán hàng",
                    ha="center", va="center", transform=ax.transAxes, color=Colors.TEXT_MUTED)
        self._revenue_chart.canvas.draw_idle()

    def _draw_top(self, rows: list[dict]) -> None:
        ax = self._top_chart.fresh_axes()
        ax.set_facecolor("white")
        if rows:
            names = [str(r["name"])[:24] for r in reversed(rows)]
            quantities = [r["quantity"] for r in reversed(rows)]
            bars = ax.barh(names, quantities, color=Colors.CHART_BLUE, height=0.56)
            ax.bar_label(bars, padding=4, fontsize=8, color=Colors.TEXT_SECONDARY)
            ax.set_xlim(0, max(quantities) * 1.18 if quantities else 1)
            ax.tick_params(axis="y", labelsize=8, colors=Colors.TEXT_PRIMARY, length=0)
            ax.tick_params(axis="x", labelsize=7, colors=Colors.TEXT_MUTED, length=0)
            ax.grid(axis="x", color=Colors.GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            for spine in ("top", "right", "left"):
                ax.spines[spine].set_visible(False)
            ax.spines["bottom"].set_color(Colors.BORDER)
        else:
            ax.text(0.5, 0.5, "Chưa có dữ liệu bán hàng",
                    ha="center", va="center", transform=ax.transAxes, color=Colors.TEXT_MUTED)
            ax.set_axis_off()
        self._top_chart.canvas.draw_idle()
