"""ChartWidget — wrapper nhúng Matplotlib Figure vào QFrame.

Dùng chung cho Dashboard, ProductPage, InventoryPage.

Usage::

    chart = ChartWidget(title="Doanh thu 7 ngày", figsize=(5.4, 2.45))
    layout.addWidget(chart, stretch=3)
    ax = chart.fresh_axes()          # xóa figure và trả về axes mới
    ax.plot(...)
    chart.canvas.draw_idle()
"""
from __future__ import annotations

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout

from ...styles.colors import Colors


class ChartWidget(QFrame):
    """A labelled Matplotlib canvas inside a card-style QFrame.

    Parameters
    ----------
    title:
        Section title shown above the chart.
    figsize:
        Matplotlib figure size tuple (width, height) in inches.
    min_canvas_height:
        Minimum height in pixels for the canvas widget.
    object_name:
        QSS object name for the outer QFrame.
    """

    def __init__(
        self,
        title: str,
        figsize: tuple[float, float] = (5.0, 2.5),
        min_canvas_height: int = 180,
        object_name: str = "dashboardCard",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(object_name)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(7)

        self._title_label = QLabel(title)
        self._title_label.setObjectName("dashboardSectionTitle")
        layout.addWidget(self._title_label)

        self.figure = Figure(figsize=figsize, tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setMinimumHeight(min_canvas_height)
        layout.addWidget(self.canvas, 1)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fresh_axes(self):
        """Clear the figure and return a new axes object ready for drawing."""
        self.figure.clear()
        return self.figure.add_subplot(111)

    def style_axes(self, ax) -> None:
        """Apply the standard SalesHub axes styling (spines, grid, ticks)."""
        ax.set_facecolor("white")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(Colors.BORDER)
        ax.spines["bottom"].set_color(Colors.BORDER)
        ax.tick_params(colors=Colors.TEXT_SECONDARY, labelsize=8, length=0, pad=6)
        ax.grid(axis="y", color=Colors.GRID, linewidth=0.8)
        ax.set_axisbelow(True)

    def set_title(self, text: str) -> None:
        self._title_label.setText(text)
