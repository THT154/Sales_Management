"""
Build the application-wide QSS stylesheet from design tokens.

Usage::

    from client.styles.theme import build_stylesheet
    app.setStyleSheet(build_stylesheet(check_svg_path))

The stylesheet is generated at runtime so every rule can reference
``Colors.*`` constants without hard-coding hex strings in two places.
"""
from __future__ import annotations

from .colors import Colors


def build_stylesheet(check_icon_path: str) -> str:
    """Return the full QSS string with all Color tokens substituted.

    Parameters
    ----------
    check_icon_path:
        Absolute POSIX path to the checkbox checkmark image (PNG/SVG).
        Generated at runtime from qtawesome by ``client.views.launch``.
    """
    C = Colors  # short alias for readability inside the template

    return f"""
/* ── Global base ─────────────────────────────────────────── */
QWidget {{
    background: {C.BACKGROUND};
    color: {C.TEXT_PRIMARY};
    font-family: "Segoe UI";
    font-size: 13px;
}}
QDialog {{ background: {C.BACKGROUND}; }}

/* ── Form inputs ─────────────────────────────────────────── */
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {{
    min-height: 26px;
    background: {C.WHITE};
    border: 1px solid {C.BORDER};
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 13px;
    selection-background-color: {C.PRIMARY};
}}
QLineEdit:hover, QComboBox:hover, QDateEdit:hover,
QSpinBox:hover, QDoubleSpinBox:hover {{ border-color: {C.PRIMARY_PALE}; }}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1.5px solid {C.PRIMARY};
    background: #FFFFFF;
}}
QLineEdit:disabled, QComboBox:disabled,
QDateEdit:disabled, QSpinBox:disabled {{
    color: {C.TEXT_MUTED};
    background: {C.BACKGROUND};
}}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 30px;
    border: 0;
}}
QComboBox QAbstractItemView {{
    background: {C.WHITE};
    border: 1px solid {C.BORDER};
    selection-background-color: #EAF3FF;
    selection-color: {C.NAVY};
    outline: 0;
    padding: 4px;
    font-size: 13px;
}}
QComboBox QAbstractItemView::item {{
    min-height: 36px;
    padding: 7px 10px;
}}

/* ── Buttons ─────────────────────────────────────────────── */
QPushButton {{
    min-height: 22px;
    background: {C.PRIMARY};
    color: {C.WHITE};
    border: 1px solid {C.PRIMARY};
    border-radius: 8px;
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton:hover  {{ background: {C.PRIMARY_LIGHT}; border-color: {C.PRIMARY_LIGHT}; }}
QPushButton:pressed {{ background: {C.NAVY_DARK}; }}
QPushButton:disabled {{ background: #C7D5E8; color: #F7FAFD; border-color: #C7D5E8; }}
QPushButton:focus {{ outline: 0; border: 1.5px solid {C.NAVY_DARK}; }}

QPushButton[variant="secondary"] {{
    background: {C.WHITE};
    color: {C.TEXT_SECONDARY};
    border: 1px solid {C.BORDER};
}}
QPushButton[variant="secondary"]:hover {{
    background: #EEF5FE;
    color: {C.PRIMARY};
    border-color: {C.PRIMARY_PALE};
}}
QPushButton[variant="success"] {{ background: {C.SUCCESS}; border-color: {C.SUCCESS}; }}
QPushButton[variant="success"]:hover {{ background: #378f55; border-color: #378f55; }}
QPushButton[variant="danger"]  {{ background: {C.DANGER};  border-color: {C.DANGER};  }}
QPushButton[variant="danger"]:hover  {{ background: #c9323b; border-color: #c9323b; }}

/* ── Checkbox ────────────────────────────────────────────── */
QCheckBox {{
    spacing: 8px;
    font-size: 13px;
    background: transparent;
    color: {C.TEXT_SECONDARY};
}}
QCheckBox::indicator {{
    width: 18px; height: 18px;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    background: {C.WHITE};
}}
QCheckBox::indicator:hover {{ border-color: {C.PRIMARY}; }}
QCheckBox::indicator:checked {{
    background: {C.PRIMARY};
    border-color: {C.PRIMARY};
    image: url("{check_icon_path}");
}}

/* ── Tooltip ─────────────────────────────────────────────── */
QToolTip {{
    background: {C.NAVY_DARK};
    color: {C.WHITE};
    border: 0;
    padding: 5px 9px;
    border-radius: 5px;
    font-size: 12px;
}}

/* ── Scrollbars ──────────────────────────────────────────── */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 3px; }}
QScrollBar::handle:vertical {{ background: #C9D5E4; min-height: 28px; border-radius: 5px; }}
QScrollBar::handle:vertical:hover {{ background: {C.TEXT_MUTED}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 3px; }}
QScrollBar::handle:horizontal {{ background: #C9D5E4; min-width: 28px; border-radius: 5px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

/* ── Table ───────────────────────────────────────────────── */
QTableWidget {{
    background: {C.WHITE};
    alternate-background-color: #F7FAFD;
    border: 1px solid {C.BORDER};
    border-radius: 9px;
    gridline-color: transparent;
    selection-background-color: #EAF3FF;
    selection-color: {C.NAVY};
    outline: 0;
    padding: 3px;
    font-size: 13px;
}}
QTableWidget::item {{ padding: 6px 9px; border-bottom: 1px solid {C.BORDER}; }}
QTableWidget::item:hover {{ background: #F1F7FF; }}
/* Shared selected-row treatment for every selectable table in the app. */
QTableWidget::item:selected {{
    background: #D7E9FF; color: #103366; border-bottom: 1px solid #AFCBED;
}}
QTableWidget::item:selected:hover {{ background: #CBE1FC; }}
QTableWidget#productTable::item:selected {{
    background: #D7E9FF;
    color: #103366;
    border-bottom: 1px solid #AFCBED;
}}
QTableWidget#productTable::item:selected:hover {{ background: #CBE1FC; }}
QTableWidget#inventoryTable::item:selected {{
    background: #D7E9FF; color: #103366; border-bottom: 1px solid #AFCBED;
}}
QTableWidget#inventoryTable::item:selected:hover {{ background: #CBE1FC; }}
QPushButton#cartQuantityButton {{
    min-width: 22px; max-width: 22px;
    min-height: 24px; max-height: 24px;
    padding: 0; border-radius: 6px;
    font-size: 14px; font-weight: 700;
}}
QPushButton#cartQuantityButton:disabled {{
    background: #F4F7FB; color: {C.TEXT_MUTED}; border-color: {C.BORDER};
}}
QLabel#cartQuantityValue {{
    min-width: 18px; background: transparent;
    color: {C.TEXT_PRIMARY}; font-weight: 600;
}}
QHeaderView::section {{
    background: #F4F7FB;
    color: {C.TEXT_SECONDARY};
    padding: 8px 9px;
    border: 0;
    border-bottom: 2px solid {C.BORDER};
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.3px;
}}

/* ── Sidebar ─────────────────────────────────────────────── */
#sidebar {{ background: {C.NAVY}; color: {C.WHITE}; }}
#sidebar QWidget#sideBrandRow {{ background: transparent; }}
#sidebar QLabel#sideBrandLogo {{ padding: 0; background: transparent; }}
#sidebar QLabel {{ color: {C.PRIMARY_PALE}; padding: 7px; background: transparent; }}
#sidebar QLabel#navGroupLabel {{
    color: #91A9C7;
    padding: 11px 14px 3px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.5px;
}}
#sidebar QFrame#sidebarDivider {{ background: #FFFFFF35; margin: 8px 12px; }}
#sideBrand {{ color: {C.WHITE}; font-size: 20px; font-weight: 700; padding: 0; background: transparent; }}
#sidebar QLabel#sideIdentity {{
    color: #D9E7FA;
    background: #0D2E60;
    border: 1px solid #244A78;
    border-radius: 8px;
    padding: 10px 12px;
    margin: 4px 3px 14px 3px;
    font-size: 12px;
    font-weight: 600;
}}
#navButton {{
    min-height: 24px;
    background: transparent;
    color: {C.PRIMARY_PALE};
    text-align: left;
    padding: 11px 14px;
    border: 1px solid transparent;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 500;
}}
#navButton:hover {{ background: #194478; color: {C.WHITE}; }}
#navButton[active="true"] {{
    background: {C.PRIMARY};
    color: {C.WHITE};
    border-color: {C.PRIMARY};
    border-left: 3px solid #45C4D2;
    padding-left: 11px;
    font-weight: 600;
}}

/* ── Page headers ────────────────────────────────────────── */
#pageTitle {{ font-size: 22px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QLabel#pageSubtitle {{ font-size: 13px; color: {C.TEXT_SECONDARY}; background: transparent; }}

/* ── KPI metric cards (shared) ───────────────────────────── */
QLabel#metricCaption {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}

/* ── Dashboard ───────────────────────────────────────────── */
QFrame#dashboardMetric {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 12px; }}
QLabel#dashboardMetricIcon {{ border: 0; }}
QLabel#dashboardMetricValue {{ font-size: 22px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QLabel#dashboardPeriod {{
    background: {C.WHITE}; color: {C.TEXT_SECONDARY};
    border: 1px solid {C.BORDER}; border-radius: 8px;
    padding: 7px 13px; font-size: 12px; font-weight: 600;
}}
QFrame#dashboardCard {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 12px; }}
QLabel#dashboardSectionTitle {{ font-size: 14px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}

/* ── Products ────────────────────────────────────────────── */
QFrame#productMetric {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 11px; }}
QLabel#productMetricIcon {{ border: 0; }}
QLabel#productMetricValue {{ font-size: 18px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QFrame#productChartCard, QFrame#productTableCard {{
    background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 11px;
}}
QFrame#productFormPanel {{
    background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 12px;
}}
QLabel#productFormImagePreview {{
    background: #F7FAFD; color: {C.TEXT_MUTED};
    border: 1px dashed #B8C8DB; border-radius: 10px; font-size: 15px;
}}
QLabel#productFormLabel {{
    background: transparent; color: {C.TEXT_PRIMARY}; font-size: 13px; font-weight: 600;
}}
QLabel#productFormHint {{
    background: transparent; color: {C.TEXT_MUTED}; font-size: 11px;
}}

/* ── Customers ───────────────────────────────────────────── */
QFrame#customerMetric {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 11px; }}
QLabel#customerMetricIcon {{ border: 0; }}
QLabel#customerMetricValue {{ font-size: 18px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QFrame#customerCard, QFrame#customerProfile {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 11px; }}
QLabel#customerResultCount {{ font-size: 12px; color: {C.TEXT_MUTED}; background: transparent; }}
QLabel#customerPageLabel {{ font-size: 13px; color: {C.TEXT_SECONDARY}; padding: 0 5px; background: transparent; }}
QLabel#customerAvatar {{
    background: #EAF3FF; color: {C.PRIMARY};
    border: 1px solid #D8E8FC; border-radius: 29px;
    font-size: 20px; font-weight: 800;
}}
QLabel#customerName {{ font-size: 15px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QLabel#customerMeta {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#customerTag {{
    background: #EAF7F0; color: {C.SUCCESS};
    border: 1px solid #C5E8D0; border-radius: 10px;
    padding: 4px 10px; font-size: 11px; font-weight: 700;
}}
QLabel#customerSummaryValue {{
    background: #F7FAFD; border: 1px solid {C.BORDER}; border-radius: 8px;
    padding: 10px; font-size: 13px; font-weight: 600; color: {C.TEXT_PRIMARY};
}}
QListWidget#customerHistoryList {{ background: transparent; border: 0; outline: 0; padding: 0; }}
QListWidget#customerHistoryList::item {{
    background: #F7FAFD; border: 1px solid {C.BORDER}; border-radius: 7px;
    padding: 10px 8px; margin: 2px 0; color: {C.TEXT_PRIMARY}; font-size: 12px;
}}
QListWidget#customerHistoryList::item:hover {{
    background: #EEF5FE; border-color: {C.PRIMARY_PALE};
}}

/* ── Inventory ───────────────────────────────────────────── */
QFrame#inventoryMetric {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 10px; }}
QLabel#inventoryMetricIcon {{ border: 0; }}
QLabel#inventoryMetricValue {{ font-size: 18px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QFrame#inventoryCard {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 10px; }}
QFrame#inventoryFormField {{ background: transparent; border: 0; }}
QLabel#inventoryReceiveEstimate {{
    background: #EEF5FE; color: {C.NAVY}; border: 1px solid #D7E7FA;
    border-radius: 8px; padding: 10px 12px; font-size: 13px; font-weight: 700;
}}
QLabel#inventoryProductImage {{ background: #F7FAFD; border: 1px solid {C.BORDER}; border-radius: 8px; }}
QLabel#inventoryProductName {{ font-size: 14px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QLabel#inventoryProductMeta {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#inventoryStatus {{ font-size: 13px; font-weight: 600; background: transparent; }}

/* ── Voucher campaigns ───────────────────────────────────── */
QTableWidget#promotionTable {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 10px; }}

/* ── Invoices ────────────────────────────────────────────── */
QFrame#invoiceCard {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 10px; }}
QFrame#receiptPreview {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 10px; }}
QLabel#filterLabel {{ font-size: 13px; font-weight: 600; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#receiptBrand {{ font-size: 15px; font-weight: 800; color: {C.PRIMARY}; background: transparent; letter-spacing: 1px; }}
QLabel#receiptTitle {{ font-size: 13px; font-weight: 700; color: {C.TEXT_PRIMARY}; background: transparent; }}
QLabel#receiptMeta {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#receiptTotal {{
    font-size: 14px; font-weight: 800; color: {C.TEXT_PRIMARY}; background: transparent;
    border-top: 1px solid {C.BORDER}; padding-top: 8px;
}}
QLabel#receiptThanks {{ font-size: 12px; color: {C.TEXT_SECONDARY}; font-style: italic; background: transparent; }}
QFrame#receiptDivider {{ color: {C.BORDER}; background: {C.BORDER}; max-height: 1px; }}
QTableWidget#receiptItems {{ border: 0; border-radius: 0; background: {C.WHITE}; font-size: 12px; padding: 0; }}
QTableWidget#receiptItems::item {{ padding: 5px 3px; border-bottom: 1px dashed {C.BORDER}; }}
QTableWidget#receiptItems QHeaderView::section {{ font-size: 11px; padding: 5px 3px; background: {C.WHITE}; }}

/* ── POS / Sales ─────────────────────────────────────────── */
QFrame#posPanel {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 12px; }}
QFrame#posProductCard {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 10px; }}
QFrame#posProductCard:hover {{ border: 2px solid {C.PRIMARY}; background: #FBFDFF; }}
QLabel#posProductName {{ color: {C.TEXT_PRIMARY}; font-size: 13px; font-weight: 600; background: transparent; }}
QLabel#posProductPrice {{ color: {C.PRIMARY}; font-size: 15px; font-weight: 700; background: transparent; }}
QLabel#posProductStock {{ color: {C.TEXT_MUTED}; font-size: 12px; background: transparent; }}
QLabel#posCartTitle {{ color: {C.TEXT_PRIMARY}; font-size: 18px; font-weight: 700; background: transparent; }}
QFrame#posSummary {{ background: {C.BACKGROUND}; border: 1px solid {C.BORDER}; border-radius: 8px; }}
QLabel#posTotal {{ color: {C.PRIMARY}; font-size: 22px; font-weight: 800; background: transparent; }}
QLabel#posVoucherStatus {{ font-size: 11px; color: {C.SUCCESS}; background: transparent; }}
QLabel#posCustomerInfo {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#posDiscount {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#paymentDialogTitle {{ font-size: 19px; font-weight: 700; color: {C.NAVY}; background: transparent; }}
QLabel#paymentDialogMeta {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#paymentDialogAmount {{ font-size: 25px; font-weight: 800; color: {C.PRIMARY}; background: transparent; }}
QLabel#paymentDialogInstruction {{ font-size: 12px; color: {C.TEXT_SECONDARY}; background: transparent; }}
QLabel#paymentDialogMemo {{ font-size: 12px; font-weight: 600; color: {C.TEXT_PRIMARY}; background: transparent; }}
QLabel#paymentQrImage {{
    background: {C.WHITE}; color: {C.TEXT_MUTED}; border: 1px dashed {C.BORDER};
    border-radius: 10px; padding: 8px; font-size: 12px;
}}
QPushButton#posPayButton {{ min-height: 34px; font-size: 15px; font-weight: 700; }}
QFrame#posToast[state="success"] {{ background: #EAF7F0; border: 1px solid #B7E4C7; border-radius: 8px; }}
QFrame#posToast[state="error"]   {{ background: #FFF0F0; border: 1px solid #F2B8B8; border-radius: 8px; }}
QLabel#posToastIcon {{ color: {C.SUCCESS}; font-size: 16px; font-weight: 700; background: transparent; }}
QLabel#posToastText {{ color: {C.TEXT_PRIMARY}; font-size: 13px; background: transparent; }}
QPushButton#posToastClose {{ background: transparent; color: {C.TEXT_MUTED}; border: 0; padding: 2px 7px; font-size: 15px; }}
QToolButton {{
    background: {C.WHITE}; color: {C.TEXT_SECONDARY};
    border: 1px solid {C.BORDER}; border-radius: 7px; padding: 6px;
}}
QToolButton:hover {{ background: #EEF5FE; color: {C.PRIMARY}; border-color: {C.PRIMARY_PALE}; }}
QToolButton#posRowDelete {{ border: 0; color: {C.DANGER}; padding: 4px; }}
QToolButton#posRowDelete:hover {{ background: #FFF0F0; color: {C.DANGER}; }}

/* ── Login ───────────────────────────────────────────────── */
QFrame#loginBrandPanel {{ background: {C.NAVY}; }}
QWidget#loginRightPanel {{ background: {C.BACKGROUND}; }}
QFrame#loginCard {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 14px; }}
#loginCard QLabel {{ background: transparent; color: {C.TEXT_PRIMARY}; }}
QLabel#loginTitle {{ font-size: 26px; font-weight: 700; color: {C.NAVY_DARK}; }}
QLabel#loginSubtitle {{ color: {C.TEXT_SECONDARY}; font-size: 13px; }}
QLineEdit#loginInput {{
    min-height: 26px; padding: 9px 11px;
    border: 1px solid {C.BORDER}; border-radius: 7px;
    background: {C.WHITE}; font-size: 13px;
}}
QLineEdit#loginInput:focus {{ border: 1.5px solid {C.PRIMARY_LIGHT}; }}
QLabel#loginError {{ color: {C.DANGER}; font-size: 12px; }}
QPushButton#loginSubmit {{ min-height: 34px; font-size: 14px; font-weight: 700; }}
QLabel#loginVersion {{ background: transparent; color: {C.TEXT_MUTED}; font-size: 11px; }}

/* ── Misc ────────────────────────────────────────────────── */
#metric {{ background: {C.WHITE}; border: 1px solid {C.BORDER}; border-radius: 12px; padding: 12px; }}
#metricValue {{ font-size: 22px; font-weight: 700; color: {C.PRIMARY}; background: transparent; }}
QLabel#brand {{ font-size: 28px; font-weight: 800; color: {C.PRIMARY}; }}
"""
