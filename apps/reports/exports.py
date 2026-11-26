"""Esporta relatóriu ba CSV, Excel (.xlsx) no PDF."""
import csv
import io
from datetime import datetime
from decimal import Decimal
from xml.sax.saxutils import escape

from django.http import HttpResponse

from .services import period_transactions

TYPE_LABEL = {'income': 'Rendimentu', 'expense': 'Gastu'}


def safe_text(value):
    """Proteje husi 'formula injection' iha Excel/CSV (=, +, -, @ iha komesu)."""
    text = '' if value is None else str(value)
    if text[:1] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


def filename(start, end, ext):
    return f'relatoriu_{start:%Y-%m-%d}_{end:%Y-%m-%d}.{ext}'


# ───────────────────────── CSV ─────────────────────────

def export_csv(user, start, end):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename(start, end, "csv")}"'
    response.write('﻿')  # BOM — atu Excel lee UTF-8 (á, é, ú) loos
    writer = csv.writer(response)
    writer.writerow(['Data', 'Tipu', 'Kategoria', 'Nota', 'Montante (USD)'])
    for t in period_transactions(user, start, end):
        writer.writerow([
            t.date.isoformat(), TYPE_LABEL[t.type], safe_text(t.category.name),
            safe_text(t.note), f'{t.amount:.2f}',
        ])
    return response


# ───────────────────────── EXCEL ─────────────────────────

def export_xlsx(user, start, end, data):
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, PieChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    ink = '111827'
    head_fill = PatternFill('solid', fgColor='1F2937')
    head_font = Font(bold=True, color='FFFFFF')
    thin = Side(style='thin', color='D0D5DD')
    border = Border(top=thin, bottom=thin, left=thin, right=thin)
    money = '#,##0.00'

    def header(ws, row, labels):
        for i, label in enumerate(labels, 1):
            c = ws.cell(row=row, column=i, value=label)
            c.fill, c.font, c.border = head_fill, head_font, border
            c.alignment = Alignment(horizontal='center', vertical='center')

    def widths(ws, values):
        for i, w in enumerate(values, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

    wb = Workbook()

    # ── Sheet 2: Transaksaun (kria uluk atu formula iha Rezumu bele refere)
    tx = wb.active
    tx.title = 'Transaksaun'
    header(tx, 1, ['Data', 'Tipu', 'Kategoria', 'Nota', 'Montante (USD)'])
    r = 1
    for t in period_transactions(user, start, end):
        r += 1
        tx.cell(row=r, column=1, value=t.date).number_format = 'DD/MM/YYYY'
        tx.cell(row=r, column=2, value=TYPE_LABEL[t.type])
        tx.cell(row=r, column=3, value=safe_text(t.category.name))
        tx.cell(row=r, column=4, value=safe_text(t.note))
        c = tx.cell(row=r, column=5, value=float(t.amount))
        c.number_format = money
        c.font = Font(color='16804A' if t.type == 'income' else 'C43232', bold=True)
    last_tx = max(r, 2)
    tx.freeze_panes = 'A2'
    tx.auto_filter.ref = f'A1:E{last_tx}'
    widths(tx, [14, 14, 24, 42, 18])

    # ── Sheet 1: Rezumu
    ws = wb.create_sheet('Rezumu', 0)
    ws['A1'] = 'Relatóriu Finanseiru'
    ws['A1'].font = Font(size=18, bold=True, color=ink)
    ws['A2'] = f'Periodu: {data["label"]}'
    ws['A3'] = f'Utilizadór: {user.get_username()}   ·   Kria iha: {datetime.now():%d/%m/%Y %H:%M}'
    ws['A2'].font = Font(bold=True)
    ws['A3'].font = Font(color='667085')

    rng = f'Transaksaun!$E$2:$E${last_tx}'
    typ = f'Transaksaun!$B$2:$B${last_tx}'
    header(ws, 5, ['Indikadór', 'Valór'])
    rows = [
        ('Total Rendimentu', f'=SUMIFS({rng},{typ},"Rendimentu")', money),
        ('Total Gastu', f'=SUMIFS({rng},{typ},"Gastu")', money),
        ('Saldu (Rendimentu - Gastu)', '=B6-B7', money),
        ('Númeru transaksaun', f'=COUNTA({typ})', '0'),
        ('Média gastu kada loron', f'=B7/{max(1, data["days"])}', money),
        ('Rasiu poupa (saldu / rendimentu)', '=IF(B6=0,"-",B8/B6)', '0.0%'),
    ]
    for i, (label, formula, fmt) in enumerate(rows, 6):
        a, b = ws.cell(row=i, column=1, value=label), ws.cell(row=i, column=2, value=formula)
        a.border = b.border = border
        b.number_format = fmt
        b.font = Font(bold=True)
        b.alignment = Alignment(horizontal='right')
    ws['B8'].font = Font(bold=True, color='175CD3')
    widths(ws, [38, 20, 16, 16])

    # Gastu tuir kategoria + gráfiku pie
    ws['A14'] = 'Gastu tuir kategoria'
    ws['A14'].font = Font(size=13, bold=True)
    header(ws, 15, ['Kategoria', 'Montante (USD)', '% husi gastu', 'Transaksaun'])
    cr = 15
    for c in data['expense_cats']:
        cr += 1
        ws.cell(row=cr, column=1, value=safe_text(c['name'])).border = border
        m = ws.cell(row=cr, column=2, value=float(c['amount'])); m.number_format = money; m.border = border
        p = ws.cell(row=cr, column=3, value=c['pct'] / 100); p.number_format = '0.0%'; p.border = border
        n = ws.cell(row=cr, column=4, value=c['count']); n.border = border
    if data['expense_cats']:
        pie = PieChart()
        pie.title = 'Gastu tuir kategoria'
        pie.add_data(Reference(ws, min_col=2, min_row=15, max_row=cr), titles_from_data=True)
        pie.set_categories(Reference(ws, min_col=1, min_row=16, max_row=cr))
        pie.height, pie.width = 8.5, 13
        ws.add_chart(pie, 'F5')

    # Rendimentu tuir kategoria
    ir = cr + 3
    ws.cell(row=ir - 1, column=1, value='Rendimentu tuir kategoria').font = Font(size=13, bold=True)
    header(ws, ir, ['Kategoria', 'Montante (USD)', '% husi rendimentu', 'Transaksaun'])
    for c in data['income_cats']:
        ir += 1
        ws.cell(row=ir, column=1, value=safe_text(c['name'])).border = border
        m = ws.cell(row=ir, column=2, value=float(c['amount'])); m.number_format = money; m.border = border
        p = ws.cell(row=ir, column=3, value=c['pct'] / 100); p.number_format = '0.0%'; p.border = border
        ws.cell(row=ir, column=4, value=c['count']).border = border

    # ── Sheet 3: Tendénsia (gráfiku bar)
    tr = wb.create_sheet('Tendénsia')
    header(tr, 1, ['Periodu', 'Rendimentu', 'Gastu'])
    for i, s in enumerate(data['series'], 2):
        tr.cell(row=i, column=1, value=s['full'])
        for col, key in ((2, 'income'), (3, 'expense')):
            c = tr.cell(row=i, column=col, value=s[key]); c.number_format = money
    widths(tr, [22, 16, 16])
    if data['series']:
        bar = BarChart()
        bar.type, bar.title = 'col', 'Rendimentu vs Gastu'
        bar.add_data(Reference(tr, min_col=2, max_col=3, min_row=1, max_row=len(data['series']) + 1), titles_from_data=True)
        bar.set_categories(Reference(tr, min_col=1, min_row=2, max_row=len(data['series']) + 1))
        bar.height, bar.width = 9, 20
        tr.add_chart(bar, 'E2')

    # ── Sheet 4: Orsamentu (se iha)
    if data['budget']:
        bd = wb.create_sheet('Orsamentu')
        header(bd, 1, ['Kategoria', 'Limite', 'Gastu', 'Limit Kompras', '% uza', 'Status'])
        status = {'ok': 'Seguru', 'warning': 'Besik limite', 'danger': 'Liu limite'}
        for i, r_ in enumerate(data['budget']['rows'], 2):
            bd.cell(row=i, column=1, value=safe_text(r_['budget'].category.name))
            for col, val in ((2, r_['limit']), (3, r_['spent']), (4, r_['remaining'])):
                bd.cell(row=i, column=col, value=float(val)).number_format = money
            bd.cell(row=i, column=5, value=r_['pct'] / 100).number_format = '0%'
            bd.cell(row=i, column=6, value=status[r_['status']])
        widths(bd, [26, 14, 14, 14, 10, 16])

    # ── Sheet 5: Poupa osan
    sv = wb.create_sheet('Poupa Osan')
    header(sv, 1, ['Meta', 'Alvu', 'Osan hamutuk', 'Falta', '% atinji', 'Data limite'])
    for i, r_ in enumerate(data['savings']['rows'], 2):
        sv.cell(row=i, column=1, value=safe_text(r_['goal'].name))
        for col, val in ((2, r_['target']), (3, r_['saved']), (4, r_['remaining'])):
            sv.cell(row=i, column=col, value=float(val)).number_format = money
        sv.cell(row=i, column=5, value=r_['pct'] / 100).number_format = '0%'
        c = sv.cell(row=i, column=6, value=r_['goal'].deadline)
        c.number_format = 'DD/MM/YYYY'
    widths(sv, [28, 14, 16, 14, 10, 14])

    buf = io.BytesIO()
    wb.save(buf)
    response = HttpResponse(
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename(start, end, "xlsx")}"'
    return response


# ───────────────────────── PDF ─────────────────────────

def _usd(value):
    return f'$ {Decimal(value):,.2f}'


def export_pdf(user, start, end, data):
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics.charts.piecharts import Pie
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    PALETTE = ['#2f9e44', '#1c7ed6', '#d6336c', '#f08c00', '#7048e8', '#0c8599', '#868e96']
    INK, MUTED, LINE = colors.HexColor('#111827'), colors.HexColor('#667085'), colors.HexColor('#E4E7EC')
    GREEN, RED, BLUE = colors.HexColor('#16804A'), colors.HexColor('#C43232'), colors.HexColor('#175CD3')

    base = getSampleStyleSheet()
    s_title = ParagraphStyle('t', parent=base['Title'], fontName='Helvetica-Bold', fontSize=20, textColor=INK, alignment=0, spaceAfter=2)
    s_sub = ParagraphStyle('s', parent=base['Normal'], fontSize=9.5, textColor=MUTED, spaceAfter=10)
    s_h = ParagraphStyle('h', parent=base['Heading2'], fontName='Helvetica-Bold', fontSize=12.5, textColor=INK, spaceBefore=14, spaceAfter=6)
    s_cell = ParagraphStyle('c', parent=base['Normal'], fontSize=8.5, leading=10.5, textColor=INK)
    s_cell_r = ParagraphStyle('cr', parent=s_cell, alignment=2)
    s_note = ParagraphStyle('n', parent=base['Normal'], fontSize=8, textColor=MUTED)

    def P(text, style=s_cell):
        return Paragraph(escape(str(text)), style)

    def table(rows, col_widths, header=True, align_right_from=1, zebra=True):
        t = Table(rows, colWidths=col_widths, repeatRows=1 if header else 0)
        style = [
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LINEBELOW', (0, 0), (-1, -1), 0.4, LINE),
            ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('ALIGN', (align_right_from, 0), (-1, -1), 'RIGHT'),
        ]
        if header:
            style += [('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F2937')),
                      ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                      ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold')]
        if zebra:
            style.append(('ROWBACKGROUNDS', (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor('#F6F7F9')]))
        t.setStyle(TableStyle(style))
        return t

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title=f'Relatoriu {data["label"]}', author='Gastu no Poupa Osan')
    W = doc.width
    story = []

    story += [Paragraph('Relatóriu Finanseiru', s_title),
              Paragraph(escape(f'Periodu: {data["label"]}  |  Utilizadór: {user.get_username()}  |  Kria iha {datetime.now():%d/%m/%Y %H:%M}'), s_sub)]

    # Kartaun rezumu
    def box(label, value, color):
        return [Paragraph(f'<font size=8 color="#667085">{escape(label)}</font>', s_cell),
                Paragraph(f'<font size=15 color="{color}"><b>{escape(value)}</b></font>', s_cell)]
    cards = Table([[box('RENDIMENTU', _usd(data['income']), '#16804A'),
                    box('GASTU', _usd(data['expense']), '#C43232'),
                    box('SALDU', _usd(data['balance']), '#175CD3' if data['balance'] >= 0 else '#C43232')]],
                  colWidths=[W / 3] * 3)
    cards.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 0.6, LINE), ('INNERGRID', (0, 0), (-1, -1), 0.6, LINE),
                               ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FAFAFB')),
                               ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                               ('LEFTPADDING', (0, 0), (-1, -1), 10)]))
    story.append(cards)
    story.append(Spacer(1, 6))
    rate = f'{data["savings_rate"]:.1f}%' if data['savings_rate'] is not None else '-'
    story.append(table([
        [P('Númeru transaksaun'), P(data['count'], s_cell_r), P('Média gastu kada loron'), P(_usd(data['avg_daily_expense']), s_cell_r)],
        [P('Rasiu poupa (saldu / rendimentu)'), P(rate, s_cell_r), P('Durasaun periodu'), P(f'{data["days"]} loron', s_cell_r)],
    ], [W * .32, W * .18, W * .32, W * .18], header=False, align_right_from=99))

    cmp_ = data['compare']
    if cmp_['has_data'] and (cmp_['income_pct'] is not None or cmp_['expense_pct'] is not None):
        parts = []
        if cmp_['expense_pct'] is not None:
            word = "sa'e" if cmp_['expense_pct'] >= 0 else 'tun'
            parts.append('gastu ' + word + ' ' + format(abs(cmp_['expense_pct']), '.0f') + '%')
        if cmp_['income_pct'] is not None:
            word = "sa'e" if cmp_['income_pct'] >= 0 else 'tun'
            parts.append('rendimentu ' + word + ' ' + format(abs(cmp_['income_pct']), '.0f') + '%')
        story += [Spacer(1, 4), Paragraph(escape(f'Kompara ho periodu molok ({cmp_["label"]}): ' + ', '.join(parts) + '.'), s_note)]

    # Gastu tuir kategoria: pie + tabela
    if data['expense_cats']:
        story.append(Paragraph('Gastu tuir kategoria', s_h))
        cats = data['chart']['cats']
        d = Drawing(W, 150)
        pie = Pie()
        pie.x, pie.y, pie.width, pie.height = 10, 10, 130, 130
        pie.data = [c['amount'] for c in cats]
        pie.labels = None
        pie.sideLabels = 0
        pie.slices.strokeColor, pie.slices.strokeWidth = colors.white, 1
        for i in range(len(cats)):
            pie.slices[i].fillColor = colors.HexColor(PALETTE[i % len(PALETTE)])
        d.add(pie)
        y = 135
        for i, c in enumerate(cats):
            d.add(Rect(170, y - 2, 8, 8, fillColor=colors.HexColor(PALETTE[i % len(PALETTE)]), strokeColor=None))
            d.add(String(184, y, f'{c["name"][:28]}  -  {c["pct"]:.1f}%  ({_usd(c["amount"])})', fontSize=8.5, fontName='Helvetica', fillColor=INK))
            y -= 16
        story.append(d)
        rows = [['Kategoria', 'Transaksaun', '%', 'Montante']] + [
            [P(c['name']), c['count'], f'{c["pct"]:.1f}%', _usd(c['amount'])] for c in data['expense_cats']]
        story.append(table(rows, [W * .42, W * .17, W * .14, W * .27]))

    if data['income_cats']:
        rows = [['Kategoria', 'Transaksaun', '%', 'Montante']] + [
            [P(c['name']), c['count'], f'{c["pct"]:.1f}%', _usd(c['amount'])] for c in data['income_cats']]
        story.append(KeepTogether([Paragraph('Rendimentu tuir kategoria', s_h),
                                   table(rows, [W * .42, W * .17, W * .14, W * .27])]))

    # Tendénsia
    series = data['series']
    if series and len(series) <= 40 and (data['income'] or data['expense']):
        d = Drawing(W, 170)
        bc = VerticalBarChart()
        bc.x, bc.y, bc.width, bc.height = 36, 28, W - 50, 128
        bc.data = [[s['income'] for s in series], [s['expense'] for s in series]]
        bc.categoryAxis.categoryNames = [s['label'] for s in series]
        bc.categoryAxis.labels.fontSize = 6.5 if len(series) > 12 else 8
        if len(series) > 12:
            bc.categoryAxis.labels.angle, bc.categoryAxis.labels.dy, bc.categoryAxis.labels.boxAnchor = 45, -8, 'e'
        bc.valueAxis.labels.fontSize = 7.5
        bc.valueAxis.labels.fontName = bc.categoryAxis.labels.fontName = 'Helvetica'
        bc.valueAxis.valueMin = 0
        bc.bars[0].fillColor, bc.bars[1].fillColor = GREEN, RED
        bc.bars.strokeColor = None
        bc.groupSpacing, bc.barSpacing = 4, 0.5
        d.add(bc)
        d.add(Rect(40, 160, 8, 8, fillColor=GREEN, strokeColor=None)); d.add(String(52, 161, 'Rendimentu', fontSize=8, fontName='Helvetica'))
        d.add(Rect(120, 160, 8, 8, fillColor=RED, strokeColor=None)); d.add(String(132, 161, 'Gastu', fontSize=8, fontName='Helvetica'))
        story.append(KeepTogether([Paragraph('Tendénsia rendimentu no gastu', s_h), d]))

    if data['top_expenses']:
        rows = [['Data', 'Kategoria', 'Nota', 'Montante']] + [
            [f'{t.date:%d/%m/%Y}', P(t.category.name), P(t.note or '-'), _usd(t.amount)] for t in data['top_expenses']]
        story.append(KeepTogether([Paragraph('Gastu boot 5 liu', s_h),
                                   table(rows, [W * .14, W * .26, W * .38, W * .22], align_right_from=3)]))

    if data['budget']:
        b = data['budget']
        story.append(KeepTogether([
            Paragraph('Orsamentu vs gastu', s_h),
            table([['Kategoria', 'Limite', 'Gastu', 'Limit Kompras', '% uza']] + [
                [P(r['budget'].category.name), _usd(r['limit']), _usd(r['spent']),
                 _usd(r['remaining']), f'{r["pct"]}%'] for r in b['rows']],
                [W * .30, W * .18, W * .18, W * .20, W * .14]),
        ]))

    sv = data['savings']
    if sv['rows']:
        story.append(KeepTogether([
            Paragraph('Meta poupa osan', s_h),
            Paragraph(escape(f'Osan hamutuk: {_usd(sv["total_saved"])} husi {_usd(sv["total_target"])}. '
                             f'Movimentu iha periodu ne\'e: {_usd(sv["period_net"])} '
                             f'(tau {_usd(sv["period_in"])}, foti {_usd(sv["period_out"])}).'), s_note),
            Spacer(1, 4),
            table([['Meta', 'Alvu', 'Hamutuk', 'Falta', '%']] + [
                [P(r['goal'].name), _usd(r['target']), _usd(r['saved']), _usd(r['remaining']), f'{r["pct"]}%']
                for r in sv['rows']], [W * .32, W * .17, W * .17, W * .20, W * .14]),
        ]))

    # Lista transaksaun
    txs = list(period_transactions(user, start, end))
    if txs:
        LIMIT = 400
        story.append(Paragraph(f'Lista transaksaun ({len(txs)})', s_h))
        rows = [['Data', 'Tipu', 'Kategoria', 'Nota', 'Montante']]
        for t in txs[:LIMIT]:
            sign = '+' if t.type == 'income' else '-'
            rows.append([f'{t.date:%d/%m/%Y}', TYPE_LABEL[t.type], P(t.category.name), P(t.note or ''),
                         f'{sign} {_usd(t.amount)}'])
        story.append(table(rows, [W * .12, W * .14, W * .22, W * .32, W * .20], align_right_from=4))
        if len(txs) > LIMIT:
            story.append(Paragraph(escape(f'Hatudu {LIMIT} husi {len(txs)} transaksaun. Uza Excel/CSV atu hetan lista kompletu.'), s_note))

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(doc.leftMargin, 9 * mm, 'Gastu no Poupa Osan')
        canvas.drawRightString(A4[0] - doc.rightMargin, 9 * mm, f'Pájina {doc_.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    response = HttpResponse(buf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename(start, end, "pdf")}"'
    return response
