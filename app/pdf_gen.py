"""Kvitansiya va statistik hisobot PDF generatsiyasi."""
import io
import os

from reportlab.lib.pagesizes import A4, A5
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

FONT_NAME = "AppFont"
FONT_NAME_BOLD = "AppFont-Bold"
_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\ARIALUNI.TTF",
]
_FONT_CANDIDATES_BOLD = [
    r"C:\Windows\Fonts\arialbd.ttf",
]

_registered = False


def ensure_fonts():
    global _registered
    if _registered:
        return
    font_path = next((p for p in _FONT_CANDIDATES if os.path.exists(p)), None)
    bold_path = next((p for p in _FONT_CANDIDATES_BOLD if os.path.exists(p)), None)
    if font_path:
        pdfmetrics.registerFont(TTFont(FONT_NAME, font_path))
    if bold_path:
        pdfmetrics.registerFont(TTFont(FONT_NAME_BOLD, bold_path))
    _registered = True


def _font(bold: bool = False) -> str:
    ensure_fonts()
    if bold and pdfmetrics.getRegisteredFontNames().count(FONT_NAME_BOLD):
        return FONT_NAME_BOLD
    if pdfmetrics.getRegisteredFontNames().count(FONT_NAME):
        return FONT_NAME
    return "Helvetica-Bold" if bold else "Helvetica"


def format_money(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " soʻm"


def generate_receipt_pdf(data: dict) -> bytes:
    """data: receipt_no, paid_at, student_name, jshshir, group_name, subject_name,
    amount, subject_total_paid, subject_due, staff_note
    """
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A5)
    width, height = A5

    y = height - 20 * mm
    c.setFont(_font(bold=True), 14)
    c.drawCentredString(width / 2, y, "TOʻLOV KVITANSIYASI")

    y -= 10 * mm
    c.setFont(_font(), 10)
    c.drawString(15 * mm, y, f"Kvitansiya №: {data['receipt_no']}")
    c.drawRightString(width - 15 * mm, y, f"Sana: {data['paid_at']}")

    y -= 12 * mm
    c.setFont(_font(bold=True), 11)
    c.drawString(15 * mm, y, "Talaba maʼlumotlari")
    c.setFont(_font(), 10)
    y -= 7 * mm
    c.drawString(15 * mm, y, f"F.I.Sh: {data['student_name']}")
    y -= 6 * mm
    c.drawString(15 * mm, y, f"JSHSHIR: {data['jshshir']}")
    y -= 6 * mm
    c.drawString(15 * mm, y, f"Guruh: {data['group_name']}")

    y -= 12 * mm
    c.setFont(_font(bold=True), 11)
    c.drawString(15 * mm, y, "Toʻlov maʼlumotlari")
    c.setFont(_font(), 10)
    y -= 7 * mm
    c.drawString(15 * mm, y, f"Fan: {data['subject_name']}")
    y -= 6 * mm
    c.setFont(_font(bold=True), 12)
    c.drawString(15 * mm, y, f"Toʻlov summasi: {format_money(data['amount'])}")
    c.setFont(_font(), 10)
    y -= 7 * mm
    c.drawString(15 * mm, y, f"Fan boʻyicha jami toʻlangan: {format_money(data['subject_total_paid'])}")
    y -= 6 * mm
    c.drawString(15 * mm, y, f"Qoldiq: {format_money(max(0.0, data['subject_due'] - data['subject_total_paid']))}")
    y -= 8 * mm
    c.drawString(15 * mm, y, f"Xodim izohi: {data.get('staff_note') or '-'}")

    y -= 20 * mm
    c.setFont(_font(), 10)
    c.drawString(15 * mm, y, "Imzo: ____________________")

    c.showPage()
    c.save()
    return buf.getvalue()


def generate_student_report_pdf(data: dict) -> bytes:
    """data: full_name, jshshir, group_name, direction, course,
    total_due, total_paid, total_debt, subjects (list of dict:
    subject_name, amount_due, amount_paid, status)
    """
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    y = height - 20 * mm
    c.setFont(_font(bold=True), 16)
    c.drawCentredString(width / 2, y, "TALABA FANLAR HISOBOTI")

    y -= 12 * mm
    c.setFont(_font(bold=True), 12)
    c.drawString(15 * mm, y, data["full_name"])
    y -= 7 * mm
    c.setFont(_font(), 10)
    c.drawString(15 * mm, y, f"JSHSHIR: {data['jshshir']}")
    y -= 6 * mm
    c.drawString(15 * mm, y, f"Guruh: {data.get('group_name') or '-'}  |  Kurs: {data.get('course') or '-'}")
    y -= 6 * mm
    c.drawString(15 * mm, y, f"Yoʻnalish: {data.get('direction') or '-'}")

    y -= 12 * mm
    c.setFont(_font(bold=True), 11)
    c.drawString(15 * mm, y, f"Jami qarz: {format_money(data['total_due'])}")
    y -= 7 * mm
    c.drawString(15 * mm, y, f"Jami toʻlangan: {format_money(data['total_paid'])}")
    y -= 7 * mm
    c.drawString(15 * mm, y, f"Qoldiq: {format_money(data['total_debt'])}")

    y -= 14 * mm
    c.setFont(_font(bold=True), 11)
    c.drawString(15 * mm, y, "Fan")
    c.drawString(100 * mm, y, "Belgilangan")
    c.drawString(135 * mm, y, "Toʻlangan")
    c.drawString(165 * mm, y, "Holat")
    y -= 3 * mm
    c.line(15 * mm, y, width - 15 * mm, y)

    c.setFont(_font(), 9)
    for sub in data.get("subjects", []):
        y -= 6 * mm
        if y < 20 * mm:
            c.showPage()
            y = height - 20 * mm
            c.setFont(_font(), 9)
        c.drawString(15 * mm, y, str(sub["subject_name"])[:45])
        c.drawString(100 * mm, y, format_money(sub["amount_due"]))
        c.drawString(135 * mm, y, format_money(sub["amount_paid"]))
        c.drawString(165 * mm, y, sub["status"])

    c.showPage()
    c.save()
    return buf.getvalue()


def generate_report_pdf(data: dict) -> bytes:
    """data: filter_desc, total_due, total_paid, total_debt, groups (list of dict)"""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    y = height - 20 * mm
    c.setFont(_font(bold=True), 16)
    c.drawCentredString(width / 2, y, "STATISTIK HISOBOT")

    y -= 10 * mm
    c.setFont(_font(), 10)
    c.drawString(15 * mm, y, f"Filtr: {data.get('filter_desc') or 'Hammasi'}")

    y -= 12 * mm
    c.setFont(_font(bold=True), 12)
    c.drawString(15 * mm, y, f"Jami qarz: {format_money(data['total_due'])}")
    y -= 7 * mm
    c.drawString(15 * mm, y, f"Jami toʻlangan: {format_money(data['total_paid'])}")
    y -= 7 * mm
    c.drawString(15 * mm, y, f"Qoldiq: {format_money(data['total_debt'])}")

    y -= 14 * mm
    c.setFont(_font(bold=True), 11)
    c.drawString(15 * mm, y, "Guruh")
    c.drawString(80 * mm, y, "Jami qarz")
    c.drawString(120 * mm, y, "Toʻlangan")
    c.drawString(160 * mm, y, "Qoldiq")
    y -= 3 * mm
    c.line(15 * mm, y, width - 15 * mm, y)

    c.setFont(_font(), 9)
    for row in data.get("groups", []):
        y -= 6 * mm
        if y < 20 * mm:
            c.showPage()
            y = height - 20 * mm
            c.setFont(_font(), 9)
        c.drawString(15 * mm, y, str(row["group_name"] or "-"))
        c.drawString(80 * mm, y, format_money(row["due"]))
        c.drawString(120 * mm, y, format_money(row["paid"]))
        c.drawString(160 * mm, y, format_money(row["debt"]))

    c.showPage()
    c.save()
    return buf.getvalue()
