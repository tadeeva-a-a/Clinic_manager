from datetime import datetime
import xml.etree.ElementTree as ET

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def read_patients_xml(xml_path):
    """Читает пациентов из XML-файла приложения."""
    try:
        root = ET.parse(xml_path).getroot()
    except (ET.ParseError, OSError) as error:
        raise ValueError(f"Не удалось прочитать XML-файл: {error}") from error

    if root.tag != "patients":
        raise ValueError("Неверная структура XML: ожидался корневой элемент patients.")

    patients = []
    for item in root.findall("patient"):
        patients.append({
            "id": (item.findtext("id") or "").strip(),
            "full_name": (item.findtext("full_name") or "").strip(),
            "birth_date": (item.findtext("birth_date") or "").strip(),
            "diagnosis": (item.findtext("diagnosis") or "").strip(),
            "doctor_id": (item.findtext("doctor_id") or "").strip(),
        })

    if not patients:
        raise ValueError("В XML-файле нет записей о пациентах.")
    return patients


def _register_font():
    """Подключает шрифт, поддерживающий кириллицу."""
    font_candidates = [
        ("C:/Windows/Fonts/arial.ttf", "ClinicArial"),
        ("C:/Windows/Fonts/ARIAL.TTF", "ClinicArial"),
        ("C:/Windows/Fonts/calibri.ttf", "ClinicCalibri"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "ClinicDejaVu"),
    ]
    for path, name in font_candidates:
        try:
            pdfmetrics.registerFont(TTFont(name, path))
            return name
        except (OSError, IOError):
            pass
    raise RuntimeError(
        "Не найден шрифт с поддержкой кириллицы. Установите Arial или DejaVu Sans "
        "либо добавьте путь к файлу .ttf в reports.py."
    )


def generate_pdf_report(patients, output_path):
    """Формирует PDF-отчёт по списку пациентов."""
    if not patients:
        raise ValueError("Нет данных для формирования отчёта.")

    font = _register_font()
    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title="Отчёт по пациентам медицинского реестра",
    )

    base = getSampleStyleSheet()["Normal"]
    normal = ParagraphStyle(
        "ClinicNormal", parent=base, fontName=font, fontSize=9, leading=12
    )
    title = ParagraphStyle(
        "ClinicTitle", parent=base, fontName=font, fontSize=16, leading=20,
        alignment=TA_CENTER, textColor=colors.HexColor("#183153"), spaceAfter=8
    )
    header = ParagraphStyle(
        "ClinicHeader", parent=normal, textColor=colors.white,
        alignment=TA_CENTER, fontSize=8
    )
    cell = ParagraphStyle("ClinicCell", parent=normal, fontSize=8, leading=10)

    story = [
        Paragraph("Отчёт по пациентам медицинского реестра", title),
        Paragraph(
            f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            normal,
        ),
        Paragraph(f"Количество пациентов: {len(patients)}", normal),
        Spacer(1, 8 * mm),
    ]

    data = [[
        Paragraph("ID", header),
        Paragraph("ФИО пациента", header),
        Paragraph("Дата рождения", header),
        Paragraph("Диагноз", header),
        Paragraph("ID врача", header),
    ]]

    from xml.sax.saxutils import escape
    for patient in patients:
        values = [
            patient.get("id", ""),
            patient.get("full_name", ""),
            patient.get("birth_date", ""),
            patient.get("diagnosis", ""),
            patient.get("doctor_id", ""),
        ]
        data.append([
            Paragraph(escape(str(value or "—")), cell) for value in values
        ])

    table = Table(
        data,
        colWidths=[18 * mm, 75 * mm, 35 * mm, 85 * mm, 25 * mm],
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183153")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8C4D6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5FA")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    doc.build(story)
