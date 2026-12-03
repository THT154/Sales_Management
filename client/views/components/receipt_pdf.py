"""Shared receipt layout and PDF export for POS and invoice history."""
from __future__ import annotations

import os
from datetime import datetime
from html import escape

from PyQt5.QtGui import QFont, QTextDocument
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import QFileDialog, QMessageBox

RECEIPT_WIDTH = 302  # Approx. 80 mm when QTextDocument interprets HTML widths as px.


def _money(value) -> str:
    """Format whole Vietnamese đồng without inheriting legacy encoding issues."""
    try:
        return f"{int(value or 0):,} ₫"
    except (TypeError, ValueError, OverflowError):
        return "0 ₫"


def _date_parts(value: str) -> tuple[str, str]:
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.strftime("%d/%m/%Y"), stamp.strftime("%H:%M")
    except (TypeError, ValueError):
        return str(value or "—"), ""


def _receipt_html(invoice: dict) -> str:
    """Build a fixed-width, centered receipt using QTextDocument-safe HTML."""
    width = RECEIPT_WIDTH
    store_name = escape(os.getenv("STORE_NAME", "Mộc Nhiên Coffee & Kitchen"))
    store_address = escape(os.getenv("STORE_ADDRESS", ""))
    store_phone = escape(os.getenv("STORE_PHONE", ""))
    invoice_no = escape(str(invoice.get("invoice_no", "—")))
    date_text, time_text = _date_parts(invoice.get("date", ""))
    employee = escape(str(invoice.get("employee_name") or invoice.get("employee") or "—"))
    username = escape(str(invoice.get("employee_username") or ""))
    cashier = f"{employee} ({username})" if username else employee
    customer = invoice.get("customer_name") or invoice.get("customer")
    is_void = str(invoice.get("status", "PAID")).upper() == "VOID"
    payment_labels = {
        "PERSONAL_QR_MANUAL": "QR cá nhân",
        "PERSONAL_QR": "QR cá nhân",
        "BANK_API": "Chuyển khoản ngân hàng",
        "CASH": "Tiền mặt",
    }
    payment_method = escape(payment_labels.get(invoice.get("payment_method"), "—"))

    def cell(text: str, cell_width: int, css: str = "") -> str:
        return f"<td width='{cell_width}' class='{css}'>{text}</td>"

    void_banner = ""
    if is_void:
        reason = escape(str(invoice.get("void_reason") or ""))
        void_banner = f"<tr><td class='void' width='{width}'>ĐÃ HỦY HÓA ĐƠN {reason}</td></tr>"

    item_rows = []
    for index, item in enumerate(invoice.get("items", []), start=1):
        item_rows.append(
            "<tr class='item-row'>"
            + cell(str(index), 24, "seq")
            + cell(escape(str(item.get("name", ""))), 126, "name")
            + cell(escape(str(item.get("quantity", 0))), 26, "qty")
            + cell(escape(_money(item.get("unit_price", 0))), 68, "num")
            + cell(escape(_money(item.get("line_total", 0))), 72, "num")
            + "</tr>"
        )

    voucher_code = invoice.get("voucher_code")
    voucher_line = ""
    if voucher_code:
        voucher_line = (
            f"<tr>{cell('Mã khuyến mãi', 230, 'nowrap')}"
            f"{cell(escape(str(voucher_code)), 72, 'amount')}</tr>"
        )
    address_line = f"<div>{store_address}</div>" if store_address else ""
    phone_line = f"<div>Điện thoại: {store_phone}</div>" if store_phone else ""
    customer_line = (
        f"<tr><td class='meta' width='{width}'><b>Khách hàng:</b> "
        f"{escape(str(customer))}</td></tr>" if customer else ""
    )
    time_line = (
        f"<tr><td class='meta' width='{width}'><b>Giờ tạo:</b> "
        f"{escape(time_text)}</td></tr>" if time_text else ""
    )

    return (
        "<html><head><meta charset='utf-8'><style>"
        "body{font-family:Arial,sans-serif;color:#212B4D;font-size:10pt}"
        "table{border-collapse:collapse}td,th{vertical-align:middle}"
        ".receipt{font-family:Arial,sans-serif;font-size:10pt}"
        ".brand{text-align:center;font-size:16pt;font-weight:bold;color:#103366;padding:0 0 4px}"
        ".store-meta{text-align:center;color:#5E6C8A;font-size:9.5pt;padding:1px 0}"
        ".separator{text-align:center;color:#7C8AA4;padding:5px 0}"
        ".title{text-align:center;font-size:13pt;font-weight:bold;padding:4px 0}"
        ".meta{font-size:9.5pt;padding:4px 2px}"
        ".nowrap{white-space:nowrap}"
        ".void{text-align:center;color:#E5484D;font-weight:bold;font-size:10.5pt;"
        "border:1px solid #E5484D;padding:6px 3px}"
        ".items{border:1px solid #AAB6C7;font-size:9pt}"
        ".items th{font-weight:bold;text-align:center;border-bottom:1px solid #687A94;"
        "padding:6px 2px;background:#F4F7FB;white-space:nowrap}"
        ".items td{padding:5px 2px;border-bottom:1px dotted #9AA8BC}"
        ".seq{text-align:center;white-space:nowrap}.name{text-align:left;white-space:normal}"
        ".qty{text-align:right;white-space:nowrap}.num{text-align:right;white-space:nowrap}"
        ".summary{font-size:10pt}.summary td{padding:5px 2px}"
        ".summary .amount{text-align:right;white-space:nowrap}"
        ".summary .label{white-space:nowrap}"
        ".summary .pay-label,.summary .pay-value{font-size:12pt;font-weight:bold;"
        "color:#237AE5;border-top:1px solid #237AE5;padding-top:8px}"
        ".footer{text-align:center;padding-top:10px}.thanks{font-weight:bold;color:#4BB069;"
        "font-size:10.5pt}.welcome{font-style:italic;color:#5E6C8A;font-size:9.5pt;padding-top:3px}"
        "</style></head><body>"
        f"<div align='center'><table class='receipt' width='{width}' cellspacing='0' cellpadding='0' align='center'>"
        f"<tr><td class='brand' width='{width}'>{store_name}</td></tr>"
        f"<tr><td class='store-meta' width='{width}'>{address_line}{phone_line}</td></tr>"
        f"<tr><td class='separator' width='{width}'>---------- o0o ----------</td></tr>"
        f"<tr><td class='title' width='{width}'>HÓA ĐƠN BÁN HÀNG</td></tr>"
        f"{void_banner}"
        f"<tr><td width='{width}'><table width='{width}' cellspacing='0' cellpadding='0'>"
        f"<tr>{cell(f'<b>Số:</b> <nobr>{invoice_no}</nobr>', 170, 'meta nowrap')}"
        f"{cell(f'<b>Ngày:</b> {escape(date_text)}', 132, 'meta nowrap')}</tr>"
        f"<tr><td class='meta' width='{width}' colspan='2'><b>Thu ngân:</b> {cashier}</td></tr>"
        f"<tr><td class='meta' width='{width}' colspan='2'><b>Thanh toán:</b> {payment_method}</td></tr>"
        f"{customer_line}{time_line}</table></td></tr>"
        f"<tr><td width='{width}' style='padding:6px 0 3px'>"
        f"<table class='items' width='{width}' cellspacing='0' cellpadding='0'>"
        "<tr><th width='24'>STT</th><th width='112'>Tên hàng</th><th width='26'>SL</th>"
        "<th width='68'>Đơn giá</th><th width='72'>Thành tiền</th></tr>"
        f"{''.join(item_rows)}</table></td></tr>"
        f"<tr><td width='{width}'><table class='summary' width='{width}' cellspacing='0' cellpadding='0'>"
        f"<tr>{cell('Tổng cộng', 230, 'label')}{cell(escape(_money(invoice.get('subtotal', 0))), 72, 'amount')}</tr>"
        f"{voucher_line}"
        f"<tr>{cell('Giảm giá', 230, 'label')}{cell('− ' + escape(_money(invoice.get('discount', 0))), 72, 'amount')}</tr>"
        f"<tr>{cell('Thanh toán', 230, 'pay-label nowrap')}{cell(escape(_money(invoice.get('total', 0))), 72, 'amount pay-value')}</tr>"
        "</table></td></tr>"
        f"<tr><td class='footer' width='{width}'><div class='thanks'>CẢM ƠN QUÝ KHÁCH</div>"
        "<div class='welcome'>HẸN GẶP LẠI</div></td></tr>"
        "</table></div></body></html>"
    )


def save_receipt_pdf(parent, invoice: dict) -> str | None:
    """Save the shared receipt centered on an A4 PDF page."""
    default_name = f"HoaDon_{invoice.get('invoice_no', 'SalesHub')}.pdf"
    path, _ = QFileDialog.getSaveFileName(
        parent, "Lưu hóa đơn PDF", default_name, "PDF (*.pdf)"
    )
    if not path:
        return None
    if not path.lower().endswith(".pdf"):
        path += ".pdf"

    document = QTextDocument()
    document.setDefaultFont(QFont("Arial", 10))
    document.setHtml(_receipt_html(invoice))
    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(path)
    printer.setPaperSize(QPrinter.A4)
    # QTextDocument's centered HTML table is offset right by ~10 mm when Qt
    # paginates this narrow document on A4. Compensate through the printable
    # area so the receipt itself lands at the physical page center.
    printer.setPageMargins(12, 12, 32, 12, QPrinter.Millimeter)
    document.print_(printer)
    QMessageBox.information(parent, "Đã lưu hóa đơn", f"Tệp PDF đã được lưu tại:\n{path}")
    return path
