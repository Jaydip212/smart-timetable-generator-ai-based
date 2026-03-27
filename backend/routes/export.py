from flask import Blueprint, send_file, jsonify, make_response
from models import db, Timetable, TimetableEntry, TimeSlot
import io
import os

export_bp = Blueprint('export', __name__)

DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


def get_timetable_data(timetable_id):
    timetable = Timetable.query.get_or_404(timetable_id)
    entries = TimetableEntry.query.filter_by(timetable_id=timetable_id).all()
    slots = TimeSlot.query.order_by(TimeSlot.slot_index).all()
    return timetable, entries, slots


@export_bp.route('/api/export/pdf/<int:timetable_id>', methods=['GET'])
def export_pdf(timetable_id):
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER

        timetable, entries, slots = get_timetable_data(timetable_id)
        teaching_slots = [s for s in slots if not s.is_break]

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4),
                                leftMargin=1*cm, rightMargin=1*cm,
                                topMargin=1*cm, bottomMargin=1*cm)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title', parent=styles['Title'],
                                     fontSize=18, textColor=colors.HexColor('#6C63FF'),
                                     spaceAfter=6)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
                                        fontSize=10, textColor=colors.grey, alignment=TA_CENTER)

        # Build entry map: {day: {slot_index: entry}}
        entry_map = {}
        for e in entries:
            if e.day_of_week not in entry_map:
                entry_map[e.day_of_week] = {}
            entry_map[e.day_of_week][e.slot_index] = e

        # Determine days used
        days_used = sorted(set(e.day_of_week for e in entries if e.day_of_week),
                           key=lambda d: DAYS.index(d) if d in DAYS else 99)

        # Build table header
        header = ['Time'] + days_used
        table_data = [header]

        for slot in teaching_slots:
            row = [Paragraph(slot.label, styles['Normal'])]
            for day in days_used:
                cell_entry = entry_map.get(day, {}).get(slot.slot_index)
                if cell_entry and cell_entry.subject:
                    cell_text = f"<b>{cell_entry.subject.name}</b>\n{cell_entry.teacher.name if cell_entry.teacher else '-'}\n{cell_entry.room or '-'}"
                else:
                    cell_text = '-'
                row.append(Paragraph(cell_text, styles['Normal']))
            table_data.append(row)

        # Style the table
        col_width = 3.5 * cm
        col_widths = [3 * cm] + [col_width] * len(days_used)

        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6C63FF')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F7FF')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DDDDDD')),
            ('ROWHEIGHT', (0, 0), (-1, -1), 1.2 * cm),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))

        elements = [
            Paragraph(f"Timetable: {timetable.name}", title_style),
            Paragraph(f"{timetable.class_name} | {timetable.semester} | {timetable.academic_year}", subtitle_style),
            Spacer(1, 0.3 * cm),
            table
        ]

        doc.build(elements)
        buffer.seek(0)

        response = make_response(buffer.read())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=timetable_{timetable_id}.pdf'
        return response

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@export_bp.route('/api/export/excel/<int:timetable_id>', methods=['GET'])
def export_excel(timetable_id):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import (Font, PatternFill, Alignment, Border, Side,
                                      GradientFill)
        from openpyxl.utils import get_column_letter

        timetable, entries, slots = get_timetable_data(timetable_id)
        teaching_slots = [s for s in slots if not s.is_break]

        wb = Workbook()
        ws = wb.active
        ws.title = "Timetable"

        # Build entry map
        entry_map = {}
        for e in entries:
            if e.day_of_week not in entry_map:
                entry_map[e.day_of_week] = {}
            entry_map[e.day_of_week][e.slot_index] = e

        days_used = sorted(set(e.day_of_week for e in entries if e.day_of_week),
                           key=lambda d: DAYS.index(d) if d in DAYS else 99)

        # Styles
        header_fill = PatternFill(start_color='6C63FF', end_color='6C63FF', fill_type='solid')
        alt_fill = PatternFill(start_color='F0EEFF', end_color='F0EEFF', fill_type='solid')
        white_fill = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF', size=11)
        border = Border(
            left=Side(style='thin', color='DDDDDD'),
            right=Side(style='thin', color='DDDDDD'),
            top=Side(style='thin', color='DDDDDD'),
            bottom=Side(style='thin', color='DDDDDD')
        )
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)

        # Title row
        ws.merge_cells(f'A1:{get_column_letter(1 + len(days_used))}1')
        title_cell = ws['A1']
        title_cell.value = f"Timetable: {timetable.name} | {timetable.class_name} | {timetable.semester}"
        title_cell.font = Font(bold=True, size=14, color='6C63FF')
        title_cell.alignment = center_align
        ws.row_dimensions[1].height = 30

        # Header row
        ws['A2'] = 'Time'
        ws['A2'].fill = header_fill
        ws['A2'].font = header_font
        ws['A2'].alignment = center_align
        ws['A2'].border = border

        for col_idx, day in enumerate(days_used, start=2):
            cell = ws.cell(row=2, column=col_idx, value=day)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align
            cell.border = border

        # Data rows
        for row_idx, slot in enumerate(teaching_slots, start=3):
            fill = alt_fill if row_idx % 2 == 0 else white_fill

            time_cell = ws.cell(row=row_idx, column=1, value=slot.label)
            time_cell.font = Font(bold=True, size=9)
            time_cell.alignment = center_align
            time_cell.fill = fill
            time_cell.border = border
            ws.row_dimensions[row_idx].height = 55

            for col_idx, day in enumerate(days_used, start=2):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell_entry = entry_map.get(day, {}).get(slot.slot_index)
                if cell_entry and cell_entry.subject:
                    cell.value = (
                        f"{cell_entry.subject.name}\n"
                        f"{cell_entry.teacher.name if cell_entry.teacher else '-'}\n"
                        f"Room: {cell_entry.room or '-'}"
                    )
                    cell.fill = PatternFill(start_color='E8E5FF', end_color='E8E5FF', fill_type='solid')
                    cell.font = Font(size=9)
                else:
                    cell.value = '-'
                    cell.fill = fill
                    cell.font = Font(size=9, color='999999')
                cell.alignment = center_align
                cell.border = border

        # Column widths
        ws.column_dimensions['A'].width = 15
        for col_idx in range(2, 2 + len(days_used)):
            ws.column_dimensions[get_column_letter(col_idx)].width = 22

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = make_response(buffer.read())
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        response.headers['Content-Disposition'] = f'attachment; filename=timetable_{timetable_id}.xlsx'
        return response

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
