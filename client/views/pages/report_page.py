"""ReportPage — thống kê doanh thu theo ngày, xuất Excel."""
from __future__ import annotations

from datetime import date

from PyQt5.QtWidgets import (
    QDateEdit, QFileDialog, QHBoxLayout, QLabel,
    QMessageBox, QPushButton,
)

from ...styles.colors import Colors
from ...styles.icons import AppIcons
from ..components.base_page import BasePage, money, notify_error
from ..components.chart_widget import ChartWidget


class ReportPage(BasePage):
    """Revenue analytics: date range filter, line chart, stats summary, Excel export."""

    def __init__(self, controller) -> None:
        super().__init__(controller)
        self.heading("Thống kê · Báo cáo",
                     "Doanh thu chỉ tính hóa đơn đã thanh toán; hóa đơn hủy được loại trừ")

        # ── Filter bar ────────────────────────────────────────────
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Từ ngày"))
        self.start = QDateEdit()
        self.start.setCalendarPopup(True)
        self.start.setDate(date.today().replace(day=1))
        bar.addWidget(self.start)
        bar.addWidget(QLabel("Đến ngày"))
        self.end = QDateEdit()
        self.end.setCalendarPopup(True)
        self.end.setDate(date.today())
        bar.addWidget(self.end)
        run_btn = QPushButton("Thống kê")
        run_btn.setIcon(AppIcons.named("chart", color=Colors.WHITE))
        run_btn.clicked.connect(self.refresh)
        bar.addWidget(run_btn)
        export_btn = QPushButton("Xuất Excel")
        export_btn.setIcon(AppIcons.named("file"))
        export_btn.setProperty("variant", "secondary")
        export_btn.clicked.connect(self._export)
        bar.addWidget(export_btn)
        self.layout.addLayout(bar)

        # ── Stats label + chart ───────────────────────────────────
        self.stats = QLabel()
        self.layout.addWidget(self.stats)
        self._chart = ChartWidget("Doanh thu theo ngày", figsize=(8, 4), min_canvas_height=300)
        self.layout.addWidget(self._chart, 1)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def _params(self) -> dict:
        return {
            "start": self.start.date().toString("yyyy-MM-dd"),
            "end": self.end.date().toString("yyyy-MM-dd"),
        }

    def refresh(self) -> None:
        self.run_async(self.controller.load, self._on_data, None, **self._params())

    def _on_data(self, d: dict) -> None:
        self.stats.setText(
            f"Doanh thu: {money(d['total'])}    Số hóa đơn: {d['count']}"
            f"    Trung bình: {money(d['average'])}    Độ lệch chuẩn: {money(d['stddev'])}"
        )
        ax = self._chart.fresh_axes()
        if d["daily"]:
            ax.plot(
                [x["date"] for x in d["daily"]],
                [x["revenue"] for x in d["daily"]],
                marker="o",
                color=Colors.CHART_BLUE,
            )
            ax.tick_params(axis="x", rotation=35)
        else:
            ax.text(0.5, 0.5, "Chưa có hóa đơn trong khoảng thời gian này",
                    ha="center", va="center")
        ax.set_title("Doanh thu theo ngày", color=Colors.TEXT_PRIMARY)
        ax.grid(color=Colors.GRID, alpha=0.9)
        self._chart.canvas.draw()

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export(self) -> None:
        def _do():
            return self.controller.export_excel(**self._params())

        def _ok(data):
            path, _ = QFileDialog.getSaveFileName(
                self, "Lưu báo cáo", "sales-report.xlsx", "Excel (*.xlsx)"
            )
            if path:
                with open(path, "wb") as f:
                    f.write(data)
                QMessageBox.information(self, "Đã xuất", f"Đã lưu {path}")

        self.run_async(_do, _ok)
