"""Shared UI component package."""
from .base_page import BasePage, money, notify_error
from .crud_page import CrudPage
from .base_dialog import BaseFormDialog
from .stat_card import StatCard
from .chart_widget import ChartWidget

__all__ = [
    "BasePage", "money", "notify_error",
    "CrudPage",
    "BaseFormDialog",
    "StatCard",
    "ChartWidget",
]
