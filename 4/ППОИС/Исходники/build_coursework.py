from __future__ import annotations

import re
from copy import deepcopy
from coursework_examples import EXAMPLE, add_detailed_example, add_compatibility, calculation, ru
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[3]
SUBJECT = ROOT / "4/ППОИС"
OUTPUT = SUBJECT / "КР_АлбахтинИВ.docx"
TITLE_SOURCE = ROOT / "4/ИСУРО/ИСУРО_1_АлбахтинИВ.docx"

FIGURE_NO = 0
TABLE_NO = 0


def get_style(doc, name, base="Normal"):
    try:
        return doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = doc.styles[base]
        return style


def set_font(style, size=14, bold=False, italic=False):
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn(f"w:{key}"), "Times New Roman")


def set_run_font(run, size=14, bold=None, italic=None, name="Times New Roman"):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rf = rpr.rFonts
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn(f"w:{key}"), name)


def configure_styles(doc):
    normal = doc.styles["Normal"]
    set_font(normal, 14)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.left_indent = Cm(0)
    normal.paragraph_format.right_indent = Cm(0)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.widow_control = True

    for name in ("Heading 1", "Heading 2", "Heading 3"):
        st = get_style(doc, name)
        st.base_style = normal
        set_font(st, 14, bold=True)
        st.paragraph_format.first_line_indent = Cm(0)
        st.paragraph_format.left_indent = Cm(0)
        st.paragraph_format.right_indent = Cm(0)
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.keep_together = True
    doc.styles["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Heading 2"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.styles["Heading 3"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    fig = get_style(doc, "ReportFigureCaption")
    set_font(fig, 14)
    fig.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fig.paragraph_format.first_line_indent = Cm(0)
    fig.paragraph_format.left_indent = Cm(0)
    fig.paragraph_format.right_indent = Cm(0)
    fig.paragraph_format.space_before = Pt(3)
    fig.paragraph_format.space_after = Pt(6)
    fig.paragraph_format.line_spacing = 1.0
    fig.paragraph_format.keep_together = True

    tab = get_style(doc, "ReportTableCaption")
    set_font(tab, 12, italic=True)
    tab.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    tab.paragraph_format.first_line_indent = Cm(0)
    tab.paragraph_format.left_indent = Cm(0)
    tab.paragraph_format.right_indent = Cm(0)
    tab.paragraph_format.space_before = Pt(6)
    tab.paragraph_format.space_after = Pt(3)
    tab.paragraph_format.line_spacing = 1.0
    tab.paragraph_format.keep_with_next = True

    toc = get_style(doc, "TOC Static")
    set_font(toc, 12)
    toc.paragraph_format.first_line_indent = Cm(0)
    toc.paragraph_format.left_indent = Cm(0)
    toc.paragraph_format.right_indent = Cm(0)
    toc.paragraph_format.space_before = Pt(0)
    toc.paragraph_format.space_after = Pt(3)
    toc.paragraph_format.line_spacing = 1.0

    code = get_style(doc, "SQL Code")
    set_font(code, 9)
    code.font.name = "Consolas"
    code.paragraph_format.first_line_indent = Cm(0)
    code.paragraph_format.left_indent = Cm(0.5)
    code.paragraph_format.right_indent = Cm(0)
    code.paragraph_format.space_before = Pt(0)
    code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.line_spacing = 1.0
    code.paragraph_format.keep_together = True


def replace_paragraph(paragraph, text, *, size=None, bold=None, align=None):
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
        if size is not None or bold is not None:
            set_run_font(paragraph.runs[0], size or 14, bold=bold)
    else:
        r = paragraph.add_run(text)
        set_run_font(r, size or 14, bold=bold)
    if align is not None:
        paragraph.alignment = align


def set_cell_text(cell, text, size=10, *, bold=None, align=None):
    p = cell.paragraphs[0]
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    if align is not None:
        p.alignment = align
    if p.runs:
        p.runs[0].text = text
        for run in p.runs[1:]:
            run.text = ""
        set_run_font(p.runs[0], size, bold=bold)
    else:
        r = p.add_run(text)
        set_run_font(r, size, bold=bold)
    for extra in cell.paragraphs[1:]:
        for run in extra.runs:
            run.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def remove_after_title_page(doc):
    body = doc.element.body
    kept = []
    found = False
    for child in list(body.iterchildren()):
        if child.tag == qn("w:sectPr"):
            continue
        if child.tag == qn("w:tbl"):
            kept.append(child)
            continue
        if child.tag == qn("w:p"):
            txt = "".join(node.text or "" for node in child.iter(qn("w:t"))).strip()
            kept.append(child)
            if txt.startswith("Москва"):
                found = True
                break
    if not found:
        raise RuntimeError("Could not find the end of the ISURO cover page")
    for child in list(body.iterchildren()):
        if child not in kept and child.tag != qn("w:sectPr"):
            body.remove(child)


def prepare_title(doc):
    remove_after_title_page(doc)
    for sec in doc.sections:
        sec.page_width = Cm(21)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(1.5)
    paragraphs = doc.paragraphs
    replace_paragraph(paragraphs[4], "", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    replace_paragraph(paragraphs[5], "КУРСОВАЯ РАБОТА", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    replace_paragraph(paragraphs[6], "по дисциплине «Проектирование предметно-ориентированных информационных систем»", size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    replace_paragraph(paragraphs[7], "Тема: «Проектирование информационной системы подготовки и актуализации карточек компьютерных систем на примере предприятия ООО „Юкомс“»", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    replace_paragraph(paragraphs[13], "Москва 2026 г.", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)

    table = doc.tables[1]
    set_cell_text(table.cell(0, 0), "Студент", 10)
    set_cell_text(table.cell(0, 1), "Албахтин Иван Витальевич, группа ИНБО-12-23", 10)
    set_cell_text(table.cell(0, 2), "(подпись)", 10, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_cell_text(table.cell(0, 4), "Руководитель", 10)
    set_cell_text(table.cell(1, 0), "доцент, к.т.н. Борзых Н.Ю.", 10)
    set_cell_text(table.cell(1, 1), "(подпись)", 10, align=WD_ALIGN_PARAGRAPH.CENTER)
    for cell in [c for row in table.rows for c in row.cells]:
        for p in cell.paragraphs:
            for run in p.runs:
                run.text = run.text.replace("ИНБО-01-17", "")

    # The body begins in the second section after the title page section break.
    if len(doc.sections) < 2:
        raise RuntimeError("The source cover page does not retain its body section")
    for sec in doc.sections:
        sec.page_width = Cm(21)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(1.5)
    body_sec = doc.sections[1]
    body_sec.footer.is_linked_to_previous = False
    body_sec.footer.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp = body_sec.footer.paragraphs[0]
    fp.paragraph_format.first_line_indent = Cm(0)
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    run = fp.add_run()
    set_run_font(run, 12)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    value = OxmlElement("w:t")
    value.text = "2"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, separate, value, end):
        run._r.append(el)
    sectpr = body_sec._sectPr
    pgnum = sectpr.find(qn("w:pgNumType"))
    if pgnum is None:
        pgnum = OxmlElement("w:pgNumType")
        sectpr.append(pgnum)
    pgnum.set(qn("w:start"), "2")


def add_para(doc, text, *, style="Normal", bold=False, italic=False, align=None, size=14, first_line=True):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    set_run_font(r, size, bold=bold, italic=italic)
    if align is not None:
        p.alignment = align
    if not first_line:
        p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.keep_together = True
    return p


def heading(doc, text, level=1, *, page_before=False):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.add_run(text)
    p.paragraph_format.page_break_before = page_before
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    return p


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, 12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    trpr = table.rows[0]._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    trpr.append(repeat)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], str(value), 12)
        trpr = table.rows[-1]._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    clear_table_shading(table)
    return table


def clear_table_shading(table):
    for cell in [c for row in table.rows for c in row.cells]:
        tcpr = cell._tc.get_or_add_tcPr()
        shd = tcpr.find(qn("w:shd"))
        if shd is not None:
            tcpr.remove(shd)


import json
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.oxml import parse_xml

TOPIC = 'Проектирование информационной системы формирования и актуализации карточек товаров компьютерных систем на примере ООО «Юкомс»'
CACHE = ROOT / '.cache/ppois-coursework-review'
SOURCES = {}
FIGURE_REGISTER = []
NATIVE = SUBJECT / 'Схемы/Курсовая'
OVERRIDES = {(2,1):'01_КР_IDEF0_A-0.png',(2,2):'02_КР_IDEF0_A0.png',(2,3):'03_КР_IDEF0_A2.png',
             (3,2):'04_КР_Анализ.png',(3,3):'05_КР_Последовательность_состава.png',(3,4):'06_КР_Последовательность_утверждения.png',
             (4,1):'07_КР_Классы.png',(4,2):'08_КР_Деятельность.png',(4,3):'09_КР_Состояния.png',
             (8,9):'11_КР_Подбор.png',(8,10):'12_КР_Расчёт.png',(3,5):'13_КР_Кооперация.png',
             (3,1):'14_КР_Варианты_использования.png',(5,1):'15_КР_Компоненты.png',(5,2):'16_КР_Развёртывание.png',
             (10,1):'17_КР_Функции.png',(10,2):'18_КР_Диалог_менеджера.png',(10,3):'19_КР_Диалог_дизайнера.png',
             (10,4):'20_КР_Диалог_разработчика.png',(10,5):'21_КР_Диалог_директора.png',(10,6):'22_КР_Структура_клиента.png',
             (7,1):'23_КР_Концептуальная_модель.png',
             **{(8,i):f'{23+i:02}_КР_Форма_{name}.png' for i,name in enumerate(['catalog','composition','revision','calculation','images','approval','publication','card'],1)}}
DB = json.loads((SUBJECT / 'База_данных/Результаты_проверки.json').read_text(encoding='utf-8'))


def source(n):
    if n not in SOURCES:
        SOURCES[n] = Document(SUBJECT / f'ППОИС_{n}_АлбахтинИВ.docx')
    return SOURCES[n]


def para(doc, text):
    p = add_para(doc, text)
    p.paragraph_format.keep_together = False
    return p


def head(doc, text, level=2, new=False, toc=True):
    p = heading(doc, text, level, page_before=new)
    if not toc:
        front = get_style(doc, 'Front Heading')
        set_font(front,14,bold=True)
        front.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
        front.paragraph_format.first_line_indent=Cm(0)
        front.paragraph_format.space_after=Pt(12)
        p.style=front
        node = OxmlElement('w:outlineLvl')
        node.set(qn('w:val'), '9')
        p._p.get_or_add_pPr().append(node)
    return p


def caption(doc, text, kind='figure'):
    p = doc.add_paragraph(style='ReportFigureCaption' if kind == 'figure' else 'ReportTableCaption')
    p.add_run(text)
    return p


def table(doc, title, headers, rows, widths=None):
    global TABLE_NO
    TABLE_NO += 1
    reference(doc,'таблица',str(TABLE_NO))
    caption(doc, f'Таблица {TABLE_NO} – {title}', 'table')
    t = add_table(doc, headers, rows, widths)
    for row_index,row in enumerate(t.rows):
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = row_index == 0 or (TABLE_NO <= 28 and len(t.rows)<=20 and row_index<len(t.rows)-1)
                p.paragraph_format.keep_together = False
    return TABLE_NO


def figure(doc, n, number, title=None, label=None, width=16.2, height=13.0):
    global FIGURE_NO
    src = source(n)
    cap_idx = next(i for i,p in enumerate(src.paragraphs) if re.match(rf'^Рисунок\s+{number}\s*[–—-]',p.text))
    picture = next(p for p in reversed(src.paragraphs[:cap_idx]) if p._p.findall('.//' + qn('w:drawing')))
    blob = None
    embed = picture._p.find('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip')
    blob = src.part.related_parts[embed.get(qn('r:embed'))].blob
    origin = f'ППОИС_{n}_АлбахтинИВ.docx: рисунок {number}'
    if (n,number) in OVERRIDES:
        asset=NATIVE / OVERRIDES[n,number]
        blob=asset.read_bytes()
        origin=asset.relative_to(SUBJECT).as_posix()
    if label is None:
        FIGURE_NO += 1
        label = str(FIGURE_NO)
    text = title or re.sub(r'^Рисунок\s+\d+\s*[–—-]\s*','',src.paragraphs[cap_idx].text)
    reference(doc,'рисунок',label)
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic = p.add_run().add_picture(BytesIO(blob))
    ratio = min(int(Cm(width))/pic.width, int(Cm(height))/pic.height)
    pic.width = int(pic.width*ratio)
    pic.height = int(pic.height*ratio)
    caption(doc, f'Рисунок {label} – {text}')
    import hashlib
    FIGURE_REGISTER.append(dict(label=label,title=text,origin=origin,sha256=hashlib.sha256(blob).hexdigest(),width_cm=pic.width/360000,height_cm=pic.height/360000))
    return label


def reference(doc, kind, number):
    pattern = (r'рисун(?:ок|к[а-я]*)' if kind=='рисунок' else r'таблиц[а-я]*') + r'\s+' + re.escape(number) + r'(?![\d.])'
    if any(re.search(pattern,p.text,re.I) for p in doc.paragraphs[-8:] if not p.text.startswith(('Рисунок ','Таблица '))):return
    last=doc.paragraphs[-1]
    if last.style.name=='Normal' and last.text.strip() and not last._p.xpath('.//w:drawing'):
        last.text=last.text.rstrip('. ')+f' ({kind} {number}).'
    else:para(doc, f'Результат приведён ниже ({kind} {number}).')


def native_figure(doc, filename, title, label, height=13):
    # Reuse the same image/caption contract and provenance register.
    src=source(2);old=OVERRIDES.get((2,1));OVERRIDES[2,1]=filename
    try:figure(doc,2,1,title=title,label=label,height=height)
    finally:OVERRIDES[2,1]=old


def equation(doc, source_index):
    p = deepcopy(source(8).paragraphs[source_index]._p)
    doc.element.body.insert(len(doc.element.body)-1,p)
    result = doc.paragraphs[-1]
    result.paragraph_format.keep_together = True
    result.paragraph_format.keep_with_next = False
    result.paragraph_format.first_line_indent = Cm(0)
    result.paragraph_format.space_before = Pt(6)
    result.paragraph_format.space_after = Pt(6)


def app(doc, number, title):
    head(doc, f'ПРИЛОЖЕНИЕ {number}\n{title}', 1, new=True)


def insert_assignment(doc):
    p=doc.add_paragraph('УТВЕРЖДАЮ\nЗаведующий кафедрой\n________________ / А.С. Зуев /\n«___» ____________ 2026 г.')
    p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent=Cm(0)
    p.paragraph_format.line_spacing=1
    for r in p.runs:set_run_font(r,12)
    head(doc,'ЗАДАНИЕ\nна выполнение курсовой работы',1,toc=False)
    p=doc.add_paragraph('по дисциплине «Проектирование предметно-ориентированных информационных систем»')
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0)
    for r in p.runs:set_run_font(r,12)
    t=doc.add_table(rows=0,cols=1);t.style='Table Grid'
    values=[
        'Студент: Албахтин Иван Витальевич. Группа: ИНБО-12-23.',
        f'Тема: {TOPIC}.',
        'Исходные данные: выбранный бизнес-процесс и организация; модели, данные и результаты практических работ № 1–10.',
        'Перечень вопросов и обязательного графического материала: описание объекта и предмета исследования; существующая и предлагаемая технологии подготовки карточек; требования и план проекта; структурные и объектные модели; классификация; модели и реализация БД; входные и результатные формы; дерево функций, диалоги четырёх ролей и структурная схема клиента.',
        'Срок представления к защите: до «___» ____________ 2026 г.',
        'Задание выдал: __________________ / Борзых Н.Ю. /\n«___» ____________ 2026 г.',
        'Задание получил: ________________ / Албахтин И.В. /\n«___» ____________ 2026 г.'
    ]
    for value in values:
        c=t.add_row().cells[0];set_cell_text(c,value,12)
        c.paragraphs[0].paragraph_format.space_before=Pt(5)
        c.paragraphs[0].paragraph_format.space_after=Pt(5)
    clear_table_shading(t)


def build():
    global FIGURE_NO, TABLE_NO
    FIGURE_NO = TABLE_NO = 0
    FIGURE_REGISTER.clear()
    doc = Document(TITLE_SOURCE)
    prepare_title(doc)
    configure_styles(doc)
    for p in doc.paragraphs:
        if p.text.startswith('Тема:'):
            replace_paragraph(p, f'Тема: {TOPIC}', size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
        if p.text.startswith('Москва'):
            p.paragraph_format.space_before=Pt(72)
    props=doc.core_properties
    props.title=TOPIC
    props.author='Албахтин Иван Витальевич'
    props.subject='Курсовая работа по ППОИС'
    # Keep the university cover, rebuild only its variable signature rows.
    old=doc.tables[1]
    t=doc.add_table(rows=2,cols=3)
    t.autofit=False
    for row,values in zip(t.rows,[['Студент группы ИНБО-12-23','Албахтин И.В.','____________\n(подпись)'],['Руководитель','доцент, к.т.н. Борзых Н.Ю.','____________\n(подпись)']]):
        for cell,value,w in zip(row.cells,values,[5.8,7.0,3.5]):
            cell.width=Cm(w)
            set_cell_text(cell,value,10)
    old._tbl.addprevious(t._tbl)
    old._tbl.getparent().remove(old._tbl)
    insert_assignment(doc)
    head(doc,'СОДЕРЖАНИЕ',1,new=True,toc=False)
    doc.add_paragraph('[[TOC]]')
    head(doc,'ВВЕДЕНИЕ',1,new=True)
    for text in [
        'Карточка компьютерной системы объединяет сведения о составе, характеристиках, цене, массе и изображениях товара. Изменение одного комплектующего способно затронуть несколько конфигураций и сделать подготовленное описание устаревшим. При раздельном ведении каталогов и карточек сотруднику приходится повторно переносить данные и проверять каждое предложение. Поэтому актуальна система, сохраняющая связь карточки с конкретным составом и результатами расчёта.',
        'Объект исследования — процесс формирования и актуализации карточек товаров компьютерных систем ООО «Юкомс». Предмет исследования — модели, данные и алгоритмы, обеспечивающие согласование состава, предложений поставщиков, расчётных показателей, изображений и состояния публикации. Официальный сайт компании подтверждает наличие компьютерных сборок и конфигуратора [3]. Внутренние роли и процедуры приняты как допущения учебного проекта; интервью и обследование внутренней инфраструктуры не проводились.',
        'Цель работы — спроектировать информационную систему формирования и актуализации карточек товаров компьютерных систем. Для достижения цели требуется исследовать деятельность и проблемы организации, сформировать требования, сравнить готовые решения, спланировать проект, построить структурные и объектные модели, разработать классификатор и модель данных, реализовать учебную базу, описать формы, расчёты и диалоги пользователей.',
        'Практически решаются задачи создания схемы PostgreSQL, заполнения синтетических данных и проверки запросов и ограничений. Результат должен обеспечивать идентификацию объектов, хранение версий, воспроизводимый расчёт цены и массы, разграничение задач четырёх ролей и раздельный учёт готовности ревизии и результата внешней попытки. Исполняемый обмен с Ozon относится к последующему внедрению.',
        'Первая глава содержит обследование и требования, вторая — проектирование и реализацию; приложения раскрывают подробные модели [1].'
    ]: para(doc,text)
    para(doc,'В работе применены структурный анализ IDEF0, объектное моделирование UML, иерархическая классификация и нормализация отношений. Модели сопоставляются по идентификаторам и общим понятиям: версия состава, предложение, ревизия и попытка. Расчёт проверяется контрольной подстановкой, структура хранения — запросами и ограничениями на синтетических данных. Оформление выполнено с учётом методических рекомендаций по нормоконтролю [2].')
    para(doc,'Критериями результата служат полнота обязательных моделей, отсутствие противоречий между ролями и формами, сохранение истории данных и воспроизводимость числовых показателей. Такой способ проверки позволяет отделить подтверждённые результаты учебной реализации от функций, требующих дальнейшего внедрения, и сформулировать обоснованные рекомендации по развитию системы.')

    head(doc,'1 ПРЕДПРОЕКТНОЕ ОБСЛЕДОВАНИЕ И АНАЛИЗ ПРЕДМЕТНОЙ ОБЛАСТИ',1,new=True)
    head(doc,'1.1 Анализ деятельности организации',2)
    for text in [
        'ООО «Юкомс» представлено публичным сайтом с компьютерными сборками, конфигуратором и средствами подбора комплектующих [3]. Организация имеет ИНН 9718176945 и ОГРН 1217700358820 [4]. По открытой карточке организации основной ОКВЭД — 95.11 «Ремонт компьютеров и периферийного компьютерного оборудования» [16]. Проект рассматривает конкретный процесс сопровождения товарных предложений в пределах деятельности компании, в соответствии с индивидуальной темой, скорректированной руководителем в СДО.',
        'Проектируемый процесс начинается с запроса на новую карточку либо с изменения существующей конфигурации. Менеджер определяет назначение и целевые характеристики. Разработчик подбирает состав, сопоставляет внутренние компоненты с точными товарами поставщиков и проверяет совместимость. Дизайнер готовит изображения. Генеральный директор проверяет комплектность ревизии и принимает решение об утверждении.',
        'Термин «разработчик» далее обозначает пользовательскую роль специалиста, формирующего состав компьютерной системы. Он не означает исполнителя программной разработки. Проектные роли аналитика, программиста и тестировщика используются только в календарном плане. Поставщики и Ozon находятся вне границы внутренних пользовательских ролей.',
        'Исходная технология моделируется как раздельное хранение модельного ряда, прайс-листов и карточек. Сотрудник выбирает компоненты, вручную переносит цены и характеристики, готовит изображение и повторяет проверку при каждом изменении. PC4Games и ITPartner используются как примеры источников предложений из практических работ; договорные отношения и фактическая интеграция с ними в работе не подтверждаются.',
        'Основная проблема заключается в отсутствии устойчивой связи между групповой характеристикой и точной моделью комплектующего. Например, требованию «плата AM5 с DDR5» могут соответствовать MSI PRO B650M-P и ASUS PRIME B650M-K, но это разные объекты каталога [18; 22]. Для расчёта фиксируется предложение определённой модели с поставщиком, ценой, остатком и временем наблюдения; одного наименования чипсета B650 недостаточно (таблица 1).'
    ]: para(doc,text)
    table(doc,'Проблемы исходной технологии',['Проблема','Причина и последствие'],[
        ('Разные уровни описания','Групповая характеристика карточки расходится с точной моделью поставщика; возможны ошибки цены и совместимости.'),
        ('Массовая замена вручную','Один компонент входит в несколько конфигураций; часть карточек может сохранить прежний состав.'),
        ('Устаревшие предложения','Цена и наличие меняются независимо от карточки; расчёт теряет актуальность.'),
        ('Повторный ввод','Состав, характеристики и изображения переносятся между отдельными операциями; возникают пропуски.'),
        ('Неясный внешний результат','Принятие задачи площадкой смешивается с публикацией; повторная отправка может создать дубли.')
    ],[4.2,12.3])
    para(doc,'Предлагаемая технология связывает конфигурацию, версию состава, предложение и ревизию карточки идентификаторами. Изменение состава или выбранного предложения требует новой версии состава и повторной проверки; исправление только описания или изображения оформляется новой ревизией на прежней версии. Затем выполняются расчёт, подготовка контента и утверждение. Внешняя отправка фиксируется отдельной попыткой. Связи позволяют найти затронутые карточки и сохранить основание прежних расчётов.')
    para(doc,'Граница проекта охватывает каталог, состав, расчёты, контент, согласование и учёт внешних результатов. Бухгалтерский учёт, складской учёт всего предприятия и обработка заказов покупателей не проектируются. Вывод обследования: центральным объектом управления должна стать ревизия карточки, связанная с неизменяемой использованной версией состава.')

    head(doc,'1.2 Формирование функциональных требований к ИС',2,new=True)
    para(doc,'Требования сформированы из проблем процесса и задач четырёх ролей. В таблице приведены группы требований с условиями, по которым можно проверить их выполнение. Требования описывают целевой проект; достигнутые результаты учебной реализации отдельно рассматриваются в подразделе 2.4.1.')
    table(doc,'Функциональные требования и критерии проверки',['Код','Требование','Проверяемый результат'],[
        ('FR1','Вести каталог и предложения','Компонент связан с группой; предложение хранит поставщика, цену, остаток и время.'),
        ('FR2','Формировать версии состава','Позиция задаёт группу либо точный компонент; количество положительно; использованная версия защищена.'),
        ('FR3','Проверять совместимость','При конфликте сокета, памяти или питания сохранение готового результата блокируется с пояснением.'),
        ('FR4','Рассчитывать показатели','Цена и масса воспроизводятся по выбранным предложениям и сохранённым параметрам.'),
        ('FR5','Создавать ревизию карточки','Содержание, состав, параметры и изображения относятся к одной ревизии.'),
        ('FR6','Утверждать готовность','Только руководитель утверждает ревизию после проверки обязательных данных.'),
        ('FR7','Учитывать публикацию','Отдельно сохраняются номер попытки, состояние и внешний идентификатор.'),
        ('FR8','Актуализировать карточки','Изменение компонента позволяет найти все затронутые ревизии по связям данных.'),
        ('FR9','Разделять доступ','Роль видит собственные задачи; отказ не приводит к потере подготовленных данных.')
    ],[1.2,5.4,9.9])
    para(doc,'Менеджер регистрирует карточку, выполняет расчёт и инициирует публикацию; разработчик управляет составом и проверкой совместимости; дизайнер назначает изображения и их порядок; генеральный директор проверяет данные и утверждает ревизию. Система автоматически контролирует обязательность полей, целостность ссылок и допустимость числовых значений.')
    para(doc,'Для расчёта предложение должно иметь достаточный остаток с учётом уже выбранного количества и наблюдение не старше 24 часов относительно момента расчёта. Наблюдения из будущего исключаются. При равной цене действует порядок по коду поставщика и ID предложения. Правило обеспечивает повторяемость выбора по позициям; оно не доказывает минимальную цену всей совместимой сборки.')
    para(doc,'Нефункциональные требования: централизованное хранение данных, единый интерфейс браузера, понятные сообщения об ошибках и возможность восстановления из резервной копии. Числовые показатели нагрузки и времени ответа должны уточняться перед внедрением по фактическому числу пользователей и карточек; в учебной базе производительность не измерялась.')
    table(doc,'Связь требований с проектными результатами',['Требование','Модель или артефакт','Способ подтверждения'],[
        ('FR1–FR2','Каталог, версии и позиции','Ключи и ограничения PostgreSQL, примеры данных.'),
        ('FR3–FR4','Алгоритмы и расчётные формы','Условия совместимости, шесть формул, контрольная подстановка.'),
        ('FR5–FR6','Жизненный цикл ревизии','Диаграмма состояний и диалог генерального директора.'),
        ('FR7','Попытка публикации','Модель отдельного внешнего состояния; фактический шлюз требует внедрения.'),
        ('FR8–FR9','Поиск влияния и роли','Запрос Q04, дерево функций и отдельные диалоги.')
    ],[2.4,6.0,8.1])
    para(doc,'Итог формирования требований — согласованные границы и условия приёмки. Каждая ключевая операция имеет владельца и наблюдаемый результат. Наиболее существенное правило: READY характеризует внутреннюю готовность ревизии, а внешняя публикация оценивается по состоянию конкретной попытки.')

    head(doc,'1.3 Обзор существующих разработок',2,new=True)
    para(doc,'Для сравнения выбраны МойСклад, 1С:Управление нашей фирмой и 1С-Битрикс:Управление сайтом. Они представляют товароучётную систему, учётную платформу малого предприятия и платформу интернет-магазина. Анализ использует официальные описания функций и цен, зафиксированные в практической работе 6 на 05.10.2026 [6–11]. Цены рассматриваются как исходные данные сравнения, а не как действующее коммерческое предложение.')
    table(doc,'Сравнение готовых решений',['Решение','Возможности','Соответствие проекту'],[
        ('МойСклад, Проф','Каталог, склад, закупки, продажи, цены, интеграции. Облачный доступ через браузер.','Подходит для учётных данных. Проверку аппаратной совместимости и связь ревизии с выбранным предложением следует проверять отдельным прототипом.'),
        ('1С:УНФ, комплект на 5 мест','Закупки, склад, цены, производство и планирование ресурсов. Локальное или серверное размещение.','Может служить учётной основой сборки. Предметные проверки состава и фиксация снимка карточки требуют настройки или расширения.'),
        ('1С-Битрикс, Бизнес','Веб-каталог, интернет-магазин, несколько типов цен, наборы и комплекты. Требует веб-сервера и БД.','Подходит для витрины. Модель точных компонентов и процесс согласования ревизии требуют дополнительной разработки.')
    ],[3.2,6.1,7.2])
    para(doc,'В исходном сравнении МойСклад стоил 4 100 руб. в месяц либо 3 280 руб. в месяц при оплате за год; годовой платёж равнялся 39 360 руб. Для 1С:УНФ указан стартовый платёж 55 900 руб., для редакции Бизнес 1С-Битрикс — 96 500 руб. Дополнительные опции, сопровождение, хостинг, внедрение и обмен данными в эти суммы не входят [6; 9; 11]. Подписку и разовую лицензию нельзя сравнивать без одинакового горизонта затрат.')
    para(doc,'Критериями выбора являются работа с каталогом, фиксация выбранных предложений, аппаратная совместимость, версионирование состава, согласование контента и контроль внешнего исхода. Публичное описание учётной системы само по себе не подтверждает покрытие всех этих критериев. Следовательно, готовый продукт нужно оценивать на сценарии «изменение компонента — новая версия — расчёт — утверждение — публикация».')
    para(doc,'Для учебного проекта выбрана отдельная предметная модель с PostgreSQL и клиентскими сервисами. При внедрении учётные операции могут быть переданы готовой системе, а специализированный модуль сохранит состав, расчётные правила и ревизии. Вывод обзора: самостоятельное проектирование оправдано необходимостью согласовать именно предметные проверки, а интеграцию с учётной платформой следует рассматривать после подтверждения требований прототипом.')

    head(doc,'2 ПРОЕКТИРОВАНИЕ ИНФОРМАЦИОННОЙ СИСТЕМЫ',1,new=True)
    head(doc,'2.1 Цели и содержание проекта',2)
    head(doc,'2.1.1 Цели и задачи проекта',3)
    para(doc,'Проект должен сократить число ручных переносов данных и сделать изменения карточки прослеживаемыми. Основной результат — согласованный набор моделей и проверенная схема хранения. Целевой процесс объединяет регистрацию карточки, подбор состава, выбор предложений, расчёт, работу с изображениями, утверждение и получение внешнего результата.')
    para(doc,'Задачи проекта: уточнить требования и ограничения; построить модели процессов и объектов; определить структуру данных; создать базу и контрольные запросы; спроектировать формы и сервисы; описать интеграцию и обработку отказов. Приёмка учебного результата производится по полноте моделей, воспроизводимости расчёта, целостности тестовых данных и соответствию интерфейсных задач ролям.')
    para(doc,'Инструменты выбраны по виду проектного результата. Диаграммы создаются в OmniNotation, структура и запросы реализуются средствами PostgreSQL. Нотации разделяют назначение моделей: процесс описывает преобразование данных, UML — ответственность объектов и поведение, а модель отношений — ключи и целостность хранения.')
    table(doc,'Методы и инструменты проектирования',['Задача','Средство','Обоснование выбора'],[
        ('Границы процесса','IDEF0','Позволяет различать входы, управление, выходы и механизмы.'),
        ('Структура и поведение','UML','Связывает роли, классы, действия и состояния в единой терминологии.'),
        ('Логическая модель','Crow’s Foot','Показывает ключи, обязательность и кратность отношений.'),
        ('Хранение данных','PostgreSQL','Поддерживает составные ключи, транзакции, точные числа и триггеры.'),
        ('Проверка операций','SQL-запросы и сценарии','Позволяют получить наблюдаемые результаты и проверить отказы.'),
        ('Пользовательские формы','Макеты SCHEME','Уточняют ввод, команды роли и результат до программной реализации.'),
        ('Обработка информации','Блок-схемы ГОСТ 19.701–90','Делают явными условия выбора, вычисления и завершения с ошибкой.'),
        ('Планирование','Диаграмма Ганта','Связывает длительности, зависимости и назначения исполнителей.')
    ],[4.0,4.0,8.5])
    head(doc,'2.1.2 Этапы реализации проекта',3,new=True)
    para(doc,'Принят итерационный подход. После уточнения требований создаются архитектура и база, затем клиентские формы и предметная логика, после чего интегрируются модули. Пользовательские роли интерфейса и исполнители проекта различаются: аналитик описывает требования, программисты реализуют сервисы и клиент, администратор отвечает за БД, тестировщик проверяет сценарии.')
    # Compact summary is derived from the same plan as the detailed Gantt.
    table(doc,'Этапы реализации проекта',['№','Этап','Трудоёмкость, чел.-дн.','Длительность, раб. дн.'],[
        ('1','Уточнение требований','7','5'),('2','Модели и архитектура','8','5'),('3','БД и миграции','10','6'),('4','Клиентские формы','9','7'),('5','Предметная логика','11','8'),('6','Интеграция модулей','10','4'),('7','Системное тестирование','9','6'),('8','Пилот и передача','6','3')
    ],[0.8,8.0,3.6,4.1])
    para(doc,'Суммарная трудоёмкость составляет 70 человеко-дней. Продолжительности этапов не складываются в срок проекта из-за параллельной работы. Разработка клиентских форм выполняется параллельно части работ по базе и предметной логике; интеграция начинается после готовности обеих ветвей.')
    head(doc,'2.1.3 Календарный план-график работ',3,new=True)
    para(doc,'План рассчитан на 37 рабочих дней: с 5 октября по 25 ноября 2026 года. Исключены субботы, воскресенья и 4 ноября. Критический путь проходит этапы 1–2–3–5–6–7–8. У этапа клиентских форм имеется запас семь рабочих дней до задержки интеграции. Диаграмма Ганта на рисунке 1 показывает 16 задач и назначенных исполнителей; это проектный план, а не журнал фактических трудозатрат.')
    figure(doc,6,1,height=10.4)
    para(doc,'Каждому исполнителю сопоставлены задачи и оценки. Один человеко-день соответствует восьми часам. Изменение длительности некритической ветви в пределах запаса не сдвигает окончание проекта. При задержке критической задачи необходимо пересчитать даты последующих этапов и согласовать ресурсы; простое увеличение числа исполнителей не устраняет технологические зависимости.')

    head(doc,'2.2 Характеристика предметной области',2,new=True)
    head(doc,'2.2.1 Структурный анализ',3)
    para(doc,'Контекстная диаграмма IDEF0 A-0 задаёт границу формирования и актуализации карточек. Запрос, характеристики компонентов и предложения поставщиков перерабатываются как входы. Порядок работы и правила выбора, совместимости, расчёта и оформления служат управлениями. Механизмы — исполнители, ИС и сервисы поставщиков и Ozon. Выходы — проверенный состав, цена, масса и контент, подтверждённая публикация и состояние попытки.')
    figure(doc,2,1,height=10)
    para(doc,'Декомпозиция A0 на рисунке 3 раскрывает регистрацию запроса, формирование модельного ряда, проверку совместимости, расчёт с подготовкой контента и публикацию. A1 передаёт задание на карточку в A2; корпус выбирает A21. A3 возвращает в A2 требования к корректировке состава как обратную связь по управлению. Они ограничивают повторный выбор; исправляемый состав остаётся входными данными функций. Проверенный состав передаётся в A4 для подготовки ревизии.')
    figure(doc,2,2,height=10)
    para(doc,'Детализация A2 в приложении 1 показывает выбор корпуса, заполнение состава, сопоставление товаров, выбор предложений и сохранение версии. Требования A3 управляют исправлением корпуса, позиций, сопоставлений и предложений; сохранённая версия вновь поступает в A3. ICOM-коды соответствуют порядку стрелок родительского A2. Групповая позиция становится расчётной после выбора конкретного предложения с определённой ценой и массой.')
    para(doc,'Вывод структурного анализа: внешнее получение данных и публикация должны быть отделены от внутренней подготовки. Принятая площадкой задача ещё не означает публикацию. Подготовленный результат сохраняется при сбое обмена, а дальнейшие действия определяются состоянием отдельной попытки.')
    head(doc,'2.2.2 Объектный анализ',3,new=True)
    para(doc,'Объектный анализ связывает задачи актёров с формами, управляющими объектами и сущностями. Диаграмма вариантов использования на рисунке 4 включает менеджера, разработчика, дизайнера, генерального директора и внешнюю систему Ozon. Каждая роль имеет ограниченный набор действий. Диаграмма классов анализа, две последовательности и кооперация приведены в приложении 1; номера сообщений соответствуют описаниям взаимодействий.')
    figure(doc,3,1,height=11.2)
    para(doc,'В модели анализа используются стереотипы boundary, control и entity. Пользователь обращается к граничной форме; форма передаёт запрос управляющему объекту; тот выполняет проверку и обращается к сущностям. Ассоциации между сущностями описывают структуру данных, а не прямые команды пользователя. Такое разделение позволяет изменять интерфейс без изменения правил хранения [13].')
    para(doc,'Модель проектирования на рисунке 5 уточняет 12 классов: формы состава, карточки и согласования; управление составом, подготовку карточки и проверку готовности; версию, позицию, карточку, ревизию, изображение и попытку публикации. Для сущностей заданы атрибуты, для управляющих объектов — операции. Идентификатор версии образуют configurationId и number; атрибуты со знаком / вычисляются из связанных данных. Одна ревизия использует одну версию состава, одна версия допускает несколько ревизий.')
    figure(doc,4,1,height=12.4)
    para(doc,'Диаграмма деятельности в приложении 1 распределяет работу между четырьмя ролями. Расчёт и изображения готовятся параллельно; утверждение требует обеих ветвей. Отказ директора возвращает процесс к подготовке состава: после исправления повторяются проверка, расчёт и подготовка новой ревизии. Завершение означает передачу на публикацию. Диаграмма состояний на рисунке 6 описывает одну сохранённую ревизию.')
    figure(doc,4,3,height=10.3)
    para(doc,'DRAFT — сохранённая ревизия до утверждения; READY — утверждённая; STALE — утратившая актуальность. Промежуточная проверка на диаграмме не является дополнительным значением SQL-поля state. Поля card_revision, кроме состояния, защищены от изменения даже в DRAFT. Правка этих полей создаёт новую ревизию; правка состава — также новую версию. Изображения и их порядок готовятся в DRAFT; запрет изменения после утверждения должен обеспечивать прикладной сервис. READY не равнозначно внешнему PUBLISHED.')
    para(doc,'Вывод объектного анализа: контроль операций сосредоточен в управляющих объектах, а предметные сущности сохраняют историю. Сценарий должен завершаться наблюдаемым результатом либо сообщением об отказе; частично выполненная проверка не должна переводить ревизию в готовое состояние.')
    head(doc,'2.2.3 Классификация и кодирование информации',3,new=True)
    para(doc,'Для типизации конфигураций применяется иерархический классификатор C1. Пять уровней последовательно определяют назначение, корпус, платформу, объём оперативной памяти и SSD. Значения одного признака образуют отдельные узлы под каждым родителем. Классификация описывает тип конфигурации; совместимость конкретных моделей проверяется отдельно.')
    table(doc,'Признаки классификатора C1',['Уровень','Признак','Значения и коды'],[
        ('1','Назначение','1 — офисная; 2 — игровая; 3 — рабочая станция'),('2','Корпус','1 — башенный; 2 — компактный'),('3','Платформа','1 — AM5; 2 — LGA1700'),('4','ОЗУ','1 — 16 ГБ; 2 — 32 ГБ'),('5','SSD','1 — 512 ГБ; 2 — 1 ТБ')
    ],[1.6,4.2,10.7])
    para(doc,'Число классов равно 3 × 2 × 2 × 2 × 2 = 48. Для класса используется последовательный код C1-A-B-C-D-E: литерал C1 задаёт версию классификатора, A–E — однозначные значения уровней. Код содержит 12 символов, включая пять дефисов. Полное дерево и пример ветви приведены в приложении 2.')
    figure(doc,9,8,height=4.2)
    para(doc,'Карточка UK-AM5-001 из макета имеет офисное назначение, башенный корпус, платформу AM5, ОЗУ 32 ГБ DDR5 и SSD 1 ТБ. Ей соответствует код C1-1-1-1-2-2. Код продавца идентифицирует товарную карточку, а код классификатора обозначает класс: несколько карточек могут относиться к одному классу. В SQL-наборе используются отдельные синтетические коды YK-PC-101 и YK-PC-102; их не следует смешивать с кодом экранного примера.')
    para(doc,'Классификатор позволяет фильтровать и сравнивать конфигурации. Изменение набора признаков или кодовых значений требует новой версии классификатора с новым префиксом; уже выданные коды C1 сохраняют прежнее значение.')

    head(doc,'2.3 Проектирование модели данных',2,new=False)
    para(doc,'Информационная модель разработана последовательно на концептуальном, логическом и физическом уровнях. Концептуальные связи приведены на рисунке П3.2; все атрибуты, типы, обязательность и ключи раскрыты в полном словаре приложения 3. Она содержит 12 таблиц, 71 поле и 13 внешних ключей. Самостоятельные объекты идентифицируются UUID, зависимые сущности используют составные ключи. Полная физическая модель и основные атрибуты приведены в приложении 3.')
    table(doc,'Сущности и назначение данных',['Сущности','Назначение'],[
        ('component_group, component','Группы и точные модели комплектующих, технические характеристики и масса.'),('supplier, offer','Поставщики и наблюдения цены, остатка и времени предложения.'),('configuration, model_range_version','Конфигурация и идентифицируемая номером версия состава.'),('model_range_slot','Позиция версии: группа либо точный компонент, предложение, количество.'),('card, card_revision','Товарная карточка и ревизия её содержания и параметров расчёта.'),('image, revision_image','Файл изображения и его порядок в конкретной ревизии.'),('publication_attempt','Отдельная попытка внешней публикации и результат обработки.')
    ],[6,10.5])
    para(doc,'Логическая модель в нотации Crow’s Foot представлена на рисунке 8. PK обозначает первичный ключ, FK — внешний, UQ — уникальный. Для составного ключа ограничение относится ко всей совокупности полей. Круг у связи означает необязательность, черта — единичность, «воронья лапка» — множественность.')
    figure(doc,7,15,height=20.0)
    para(doc,'Ключ версии — (configuration_id, version_no), позиции — тот же ключ с line_no. Ревизия идентифицируется парой (card_id, revision_no); ссылка на версию состава не является частью её идентификации. Попытка получает дополнительный attempt_no. Для revision_image ключ образуется идентификаторами ревизии и изображения, а ordinal задаёт порядок показа.')
    para(doc,'Первая нормальная форма обеспечивается атомарными полями: позиции и изображения вынесены в отдельные таблицы. Вторая нормальная форма выполняется, поскольку неключевые поля зависимых отношений определяются полным ключом. Для третьей нормальной формы данные поставщика хранятся в supplier, технические свойства компонента — в component, а предложение содержит только ссылку и наблюдаемые значения. Транзитивные зависимости не дублируются в ревизии.')
    para(doc,'Исторические значения различаются по смыслу. Масса и цена компонентов берутся из выбранного состава и предложений, а параметры наценки, комиссии, упаковки и момента расчёта сохраняются в ревизии. Такое разделение позволяет воспроизвести результат и объяснить, почему новая ревизия отличается от прежней.')
    para(doc,'Физическая модель использует uuid, integer, varchar, numeric и timestamptz. Денежные значения представлены точными десятичными типами, время хранится с часовым поясом. Ограничения CHECK проверяют одну строку; согласованность позиции и выбранного предложения проверяется триггером. Полная совместимость и готовность требуют прикладной проверки [12].')
    table(doc,'Функциональные зависимости и нормализация',['Отношение','Зависимость','Основание'],[
        ('supplier','id → code, name','Название поставщика хранится один раз, отдельно от предложений.'),
        ('component','id → group_id, sku, свойства','Свойства точной модели определяются её идентификатором.'),
        ('offer','id → component_id, supplier_id, цена, остаток, время','Одно наблюдение относится к определённым компоненту и поставщику.'),
        ('model_range_version','(configuration_id, version_no) → state, created_at','Номер версии уникален только внутри конфигурации.'),
        ('model_range_slot','(configuration_id, version_no, line_no) → выбранная позиция','Содержание позиции определяется полным ключом версии и номера строки.'),
        ('card_revision','(card_id, revision_no) → содержание и параметры','Расчёт и контент относятся к конкретной ревизии карточки.')
    ],[4.2,5.6,6.7])
    para(doc,'Функциональные зависимости выведены из правил идентификации предметной области. Случайное совпадение значений в тестовых строках не считается зависимостью. При изменении справочного наименования оно не должно требовать обновления всех предложений; при создании новой ревизии прежние параметры сохраняются. Это разделяет текущие справочные данные и исторические факты.')
    para(doc,'В таблице ниже перечислены все внешние ключи физической схемы. Они определяют направление проверки: дочерняя запись может ссылаться только на существующее значение ключа родительского отношения. Для зависимых объектов ссылка включает все части составного ключа.')
    fk_rows=[]
    for key in DB['key_catalog']:
        if key['contype']=='f':
            fk_rows.append((key['table_name']+' ('+', '.join(key['columns'])+')',key['parent_table']+' ('+', '.join(key['parent_columns'])+')'))
    table(doc,'Внешние ключи физической схемы',['Дочернее отношение и поля','Родительское отношение и поля'],fk_rows,[8.25,8.25])
    para(doc,'Вывод моделирования: составные ключи и внешние ссылки сохраняют принадлежность зависимых объектов, а нормализация устраняет повторное хранение справочных данных. Неизменяемость использованных данных дополняет ссылочную целостность: корректная ссылка должна сохранять прежний смысл после последующих изменений каталога.')

    head(doc,'2.4 Реализация этапов проектирования',2,new=True)
    head(doc,'2.4.1 Реализация базы данных ИС',3)
    para(doc,'Учебная база реализована в схеме ppois PostgreSQL. В сохранённом протоколе от 07.10.2026 зафиксированы выполнение DDL и DCL, заполнение 48 тестовых записей, шесть функциональных запросов и 22 проверки ограничений и прав [15]. Это датированный результат практической работы 7; новый промышленный запуск и внешняя отправка в рамках курсовой не выполнялись.')
    table(doc,'Примеры заполнения связанных таблиц',['Таблица','Ключ или код','Пример данных'],[
        ('component','CPU-7600','Процессор AM5; цена предложения SUP-A — 16 000 руб.'),('offer','UUID …0031','Компонент UUID …0011; SUP-A; остаток 10; наблюдение 05.10.2026 07:00 UTC.'),('model_range_slot','Версия 1, позиция 1','Конфигурация UUID …0100; группа …0001; offer …0031; количество 1.'),('card','YK-PC-101','ПК AM5 32 ГБ / 1 ТБ; карточка UUID …0200.'),('card_revision','Карточка …0200, ревизия 1','Версия состава 1; READY; наценка 0,20; комиссия 0,15.'),('publication_attempt','Попытка 1','ACCEPTED; demo-task-001. Это синтетическая запись, а не результат обращения к Ozon.')
    ],[3.7,3.4,9.4])
    para(doc,'Многоточием в таблице сокращён только общий нулевой префикс UUID для чтения. Полные идентификаторы и примеры заполнения всех 12 таблиц приведены в приложении 4. Для каждой позиции сохраняется ссылка на конкретное предложение; количество является положительным целым. Цена предложения строго положительна, остаток неотрицателен.')
    para(doc,'Первичные ключи запрещают повтор идентификаторов, внешние — ссылки на отсутствующие объекты. guard_model_range_slot проверяет группу либо точный компонент и защищает позиции версии, на которую ссылается ревизия. guard_revision_snapshot запрещает изменение полей card_revision, кроме state, включая DRAFT; guard_used_catalog защищает использованные предложения и компоненты. Эти триггеры не выполняют полную аппаратную проверку и не блокируют изменение revision_image: контроль изображений после утверждения относится к прикладному сервису (таблица 12).')
    table(doc,'Результаты функциональных запросов',['Запрос','Проверяемая задача','Результат протокола'],[
        ('Q01','Допустимые предложения','Отобраны доступные свежие предложения по позициям.'),('Q02','Стоимость и масса состава','Для двух версий: 51 000,00 руб. и 7,020 кг, шесть позиций.'),('Q03','Готовность и внешний результат','YK-PC-101: READY, 76 400 руб., 7,820 кг; попытка ACCEPTED.'),('Q04','Влияние изменения компонента','Найдены ревизии двух затронутых карточек.'),('Q05','Очередь сверки','Попытка demo-task-001 ожидает проверки внешнего результата.'),('Q06','Отсутствующее изображение','Выявлена карточка YK-PC-102.')
    ],[1.4,5.4,9.7])
    para(doc,'Все 22 проверки дали ожидаемый результат: отклонялись дубли, отрицательная цена, нулевое количество, нарушенные ссылки и недопустимое изменение использованных данных. Проверки прав выполнялись для отдельных технических ролей PostgreSQL. Положительный итог протокола подтверждает эти сценарии на выбранных данных; он не доказывает масштабируемость, резервное восстановление или корректность внешнего API.')
    head(doc,'2.4.2 Входная и результатная информация',3,new=True)
    para(doc,'Входная информация включает каталог точных моделей, предложения поставщиков, позиции состава, текст, изображения и параметры расчёта. Результат — замечания совместимости, себестоимость, цена, масса, карточка и состояние попытки. Восемь макетов адаптированы из практической работы 8 к подробному примеру UK-AM5-001; полный состав, выбор предложения и замена платы раскрыты в таблицах 29–31 приложения 5. Макеты относятся к последовательным этапам одного сценария.')
    para(doc,'Форма каталога на рисунке 9 позволяет разработчику выбрать группу и поставщика, просмотреть модели, цены и остатки, затем передать выбранное предложение в состав. Команда не утверждает карточку: после неё ещё требуются проверка совместимости и сохранение версии. Источники данных — component_group, component, supplier и offer.')
    figure(doc,8,1,height=10.5)
    example_calc=calculation()
    para(doc,f'Менеджер подготавливает содержание и параметры новой ревизии для выбранной версии состава. Дизайнер назначает изображения черновой ревизии; директор проверяет комплект и утверждает его. В примере используются AMD Ryzen 5 7600 BOX, MSI PRO B650M-P, Kingston ValueRAM KVR52U42BS8-16 и NV2 SNV2S/1000G, Zalman S2 и DeepCool PK650D [17–21]. Карточка на рисунке 10 показывает условный результат после закрытия проверок и утверждения: {ru(example_calc["price"])} руб. и 7,820 кг. Ценовые ориентиры и ограничения наличия приведены в таблице 29 [24–28].')
    figure(doc,8,8,height=17.0)
    para(doc,'Для расчёта t — момент обработки, n — число позиций, qᵢ — количество единиц позиции, pᵢ — цена одной выбранной единицы в рублях. Два модуля памяти по 16 ГБ учитываются как qᵢ = 2; комплект из двух модулей при единой цене комплекта учитывался бы одной единицей. Входные количества, цены и массы должны быть положительными; предложения проходят проверку остатка и времени. Стоимость Cкомп определяется формулой (1).')
    equation(doc,49)
    para(doc,'A и B — стоимость сборки и упаковки в рублях. Себестоимость C определяется формулой (2).')
    equation(doc,51)
    para(doc,'m — доля наценки, 0 ≤ m ≤ 1; c — доля комиссии, 0 ≤ c < 1; L — логистика в рублях. Цена до округления P₀ вычисляется по формуле (3).')
    equation(doc,53)
    para(doc,'d > 0 — шаг округления в рублях. Итоговая цена P округляется вверх; знак ⌈x⌉ обозначает наименьшее целое, не меньшее x.')
    equation(doc,55)
    para(doc,'wᵢ — масса единицы компонента, b — масса упаковки, W — масса товара с упаковкой; единица измерения — килограмм.')
    equation(doc,57)
    para(doc,'K — множество потребляющих питание позиций; Hᵢ — заданная расчётная нагрузка одной единицы в ваттах; HБП — мощность БП; β = 0,30 — запас. Упрощённое условие задаёт формула (6). В учебном наборе используются условные нагрузки; сумма паспортных TDP не равна пиковому потреблению. Для реальной сборки отдельно проверяют максимальные нагрузки, линии и разъёмы БП.')
    equation(doc,59)
    para(doc,f'Контрольный пример по таблице 29: Cкомп = {ru(example_calc["components"])}, A = 2 000, B = 500, m = 0,20, c = 0,15, L = 700, d = 100. Тогда C = {ru(example_calc["cost"])}; P₀ = ({ru(example_calc["cost"])} × 1,20 + 700) / 0,85 ≈ {ru(example_calc["raw"],2)}; P = {ru(example_calc["price"])} руб. Масса W = 7,020 + 0,800 = 7,820 кг. P₀ показана до двух знаков, но округляется из полного значения. Ставки и дополнительные расходы учебные. Исторические Q02–Q03 приложения 4 используют отдельный набор от 07.10.2026.')
    para(doc,'Позиции обрабатываются по номеру строки. U(o) — уже выбранное количество предложения o; доступный остаток равен остатку поставщика минус U(o). После выбора U(o) увеличивается на qᵢ. Внешнего резервирования нет. Подбор проверяет предложение, а затем проверка всей сборки выявляет несовместимости; отказ возвращает позицию и причину. Исправление возвращает процесс к подготовке состава, как в IDEF0 и деятельности. Алгоритмы приведены в приложении 6.')
    para(doc,'Совместимость проверяется для каждой позиции и всех зависимых пар. AM5 с B650/B850/X870 использует DDR5 [17]. В LGA1700 на B760/Z790 встречаются платы под DDR4 и под DDR5; тип выбирается по точной модели. Например, ASUS PRIME B760-PLUS D4 принимает DDR4, а PRIME B760-PLUS — DDR5. Поддержка процессором обоих стандартов не делает их взаимозаменяемыми в одной плате [22; 23].')
    para(doc,'Для CPU нужны сокет, список поддержки и BIOS; для памяти — тип, исполнение, ёмкость, число модулей и рабочий режим; для SSD — протокол, ключ, длина и доступные линии. Дополнительно проверяют плату и корпус, крепление и высоту кулера, видеокарту и её габариты, БП и разъёмы, вентиляторы и переднюю панель. Проверки с конкретными примерами раскрыты в таблице 32 приложения 6. Одного совпадения сокета, слова M.2 или мощности 650 Вт недостаточно.')
    para(doc,'Автоматическая учебная проверка охватывает обязательные роли, сокет, тип памяти и упрощённую мощность. В текущих 71 полях нет отдельных атрибутов BIOS, габаритов и всех разъёмов. Полные проверки требуют расширения справочника и правил либо подтверждения специалистом по документации. Неизвестное обязательное значение образует замечание, которое нужно закрыть до утверждения; результат базового алгоритма не выдаётся за полную проверку сборки.')
    head(doc,'2.4.3 Описание реализации клиентской части ИС',3,new=True)
    para(doc,'Клиентская часть проектируется как браузерное приложение с интерфейсом по роли. Дерево функций на рисунке 11 разделяет основные задачи и служебные действия: вход и выход, проверку прав, проверку ввода, справку и навигацию. Каждая команда относится к определённому сценарию и возвращает результат либо сообщение об отказе.')
    figure(doc,10,1,height=11.5)
    para(doc,'Менеджер выбирает создание ревизии, расчёт, сохранение либо публикацию. Разработчик выбирает просмотр предложений, формирование состава, проверку совместимости и сохранение версии. Дизайнер открывает карточку, выбирает изображение, назначает порядок и проверяет оформление. Генеральный директор просматривает карточку, проверяет цену и состав и утверждает ревизию. Для каждой роли отдельная диаграмма диалога приведена в приложении 7.')
    para(doc,'Отмена возвращает пользователя в меню без записи незавершённых изменений. Ошибка ввода оставляет его в текущей задаче с пояснением. Отказ в утверждении не делает ревизию готовой; отсутствие обязательного изображения или конфликт состава блокируют дальнейший переход. Выход завершает пользовательский сеанс.')
    para(doc,'Структурная схема на рисунке 12 связывает форму входа, проверку сеанса и прав, меню, представления ролей и обработчик команд. До перехода к задаче проверяются права; до обработки команды — ввод. Браузер собирает данные и показывает результат. Прикладной сервис с предметными правилами и доступом к БД расположен на сервере; этот внешний для браузера модуль показан для объяснения взаимодействия.')
    figure(doc,10,6,height=11.3)
    para(doc,'Операция публикации связывает утверждённую ревизию с новой попыткой. NEW, ACCEPTED, PUBLISHED, REJECTED, TEMP_ERROR и UNKNOWN — внутренние состояния проекта, а не утверждение о буквальных кодах Ozon API. ACCEPTED означает принятие задачи, PUBLISHED — подтверждённую публикацию. UNKNOWN требует сверки; повтор допустим при подтверждённом временном отказе без принятия операции. Ошибка данных ведёт к новой исправленной ревизии. Шлюз должен сопоставить реальные ответы API внутренним состояниям [5].')
    para(doc,'Четыре роли используют одну предметную модель и разные команды; сервисы выполняют предметные проверки. Реализация внешнего шлюза, интеграционные испытания и внедрение остаются следующим этапом проекта.')

    head(doc,'ЗАКЛЮЧЕНИЕ',1,new=True)
    for text in [
        'В работе спроектирована информационная система формирования и актуализации карточек товаров компьютерных систем на примере ООО «Юкомс». Исследованы проблемы раздельного ведения состава, предложений и контента, определены границы учебной модели и ответственность четырёх пользователей. Сформированы требования и сопоставлены три готовых решения.',
        'План проекта включает восемь этапов и 16 задач при оценке 70 человеко-дней и сроке 37 рабочих дней. Структурные модели определяют потоки и функции, объектные модели — классы и поведение ревизии, классификатор C1 — 48 типов конфигураций. Эти результаты согласованы через общие объекты: состав, предложение, ревизия и попытка публикации.',
        f'Разработана нормализованная модель из 12 таблиц и 71 поля с 13 внешними ключами. Учебная база заполнена 48 синтетическими записями. Датированный протокол практической работы подтверждает выполнение шести запросов и 22 проверок ограничений и прав. Исторические результаты SQL отделены от подробного примера с ценовыми источниками: его оценочная цена {ru(calculation()["price"])} руб. и условная масса 7,820 кг показывают применение тех же формул.',
        'Для клиента подготовлены восемь экранных форм, дерево функций, отдельные диалоги четырёх ролей и структурная схема. Сохранение версий и раздельный учёт готовности и публикации позволяют объяснить происхождение результата и действия при ошибке. По каждому этапу получен проверяемый проектный результат, поэтому поставленная цель достигнута в пределах учебного проектирования.',
        'Продолжение проекта включает уточнение требований с сотрудниками, реализацию шлюза и испытания на фактических данных. Сокращение ошибок и времени подготовки следует измерить на пилоте. Результат курсовой создаёт согласованную основу для этой работы.'
    ]: para(doc,text)
    add_sources(doc)
    main_end=len(doc.paragraphs)
    appendices(doc)
    finalize(doc)
    doc.save(OUTPUT)
    print(OUTPUT)
    (SUBJECT/'Исходники/КР_реестр_рисунков.json').write_text(json.dumps(FIGURE_REGISTER,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Main figures:',FIGURE_NO,'Tables:',TABLE_NO)


def add_sources(doc):
    head(doc,'СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ',1,new=True)
    items=[
        'Борзых, Н. Ю. Проектирование предметно-ориентированных информационных систем : методические указания по выполнению курсовой работы. — Москва : РТУ МИРЭА, 2024. — 17 с.',
        'Бергер, Е. Г. Нормоконтроль документации : методические рекомендации / Е. Г. Бергер, А. С. Зуев. — Москва : РТУ МИРЭА, 2020. — 29 с.',
        'ЮКОМС. Игровые компьютеры и рабочие станции [Электронный ресурс]. — URL: https://ucoms.ru/ (дата обращения: 11.12.2026).',
        'ЮКОМС. Договор оферты [Электронный ресурс]. — URL: https://ucoms.ru/legal/public-offer (дата обращения: 11.12.2026).',
        'Ozon. Seller API : документация [Электронный ресурс]. — URL: https://docs.ozon.ru/api/seller/ (дата обращения: 09.09.2026).',
        'МойСклад. Тарифы [Электронный ресурс]. — URL: https://www.moysklad.ru/subscription/ (дата обращения: 05.10.2026).',
        'МойСклад. Возможности [Электронный ресурс]. — URL: https://www.moysklad.ru/vozmozhnosti/ (дата обращения: 05.10.2026).',
        '1С. Управление нашей фирмой : возможности [Электронный ресурс]. — URL: https://v8.1c.ru/small.biz/vozmozhnosti-1sunf/ (дата обращения: 05.10.2026).',
        '1С. Управление нашей фирмой : стоимость [Электронный ресурс]. — URL: https://v8.1c.ru/small.biz/cena-1s-upravlenie-nashey-firmoy/ (дата обращения: 05.10.2026).',
        '1С-Битрикс. Управление сайтом : редакция Бизнес [Электронный ресурс]. — URL: https://www.1c-bitrix.ru/products/cms/business/index_m.php (дата обращения: 05.10.2026).',
        '1С-Битрикс. Купить Управление сайтом [Электронный ресурс]. — URL: https://www.1c-bitrix.ru/buy/products/cms.php (дата обращения: 05.10.2026).',
        'PostgreSQL Global Development Group. PostgreSQL 18 Documentation : Constraints [Электронный ресурс]. — URL: https://www.postgresql.org/docs/18/ddl-constraints.html (дата обращения: 05.10.2026).',
        'Object Management Group. Unified Modeling Language. Version 2.5.1. — 2017 [Электронный ресурс]. — URL: https://www.omg.org/spec/UML/2.5.1/ (дата обращения: 10.12.2026).',
        'ГОСТ 19.701–90. Схемы алгоритмов, программ, данных и систем. Условные обозначения и правила выполнения. — Москва : Издательство стандартов, 1991.',
        'Албахтин, И. В. Практические работы № 1–10 по дисциплине «Проектирование предметно-ориентированных информационных систем» : отчёты, модели, SQL и протокол проверки БД. — Москва, 2026.',
        'Saby Profile. Юкомс, ООО : сведения и виды деятельности [Электронный ресурс]. — URL: https://saby.ru/profile/9718176945-771801001 (дата обращения: 10.12.2026).',
    ]
    items.extend(x['title']+' [Электронный ресурс]. — URL: '+' ; '.join(x['urls'])+' (дата обращения: 12.12.2026).' for x in EXAMPLE['sources'])
    for i,text in enumerate(items,1):
        p=para(doc,f'{i}. {text}')
        p.paragraph_format.first_line_indent=Cm(-0.75)
        p.paragraph_format.left_indent=Cm(0.75)
        p.paragraph_format.line_spacing=1.5
        p.paragraph_format.space_after=Pt(5)
        p.paragraph_format.keep_together=True
        p.alignment=WD_ALIGN_PARAGRAPH.LEFT


def appendices(doc):
    app(doc,1,'Детализация структурных и объектных моделей')
    para(doc,'Детализация A2 раскрывает формирование модельного ряда и сопоставление товаров. Диаграмма деятельности ниже показывает распределение задач и возврат на доработку. Обе модели дополняют анализ подраздела 2.2.')
    figure(doc,2,3,label='П1.1',height=10)
    figure(doc,4,2,title='Диаграмма деятельности подготовки и передачи карточки на публикацию',label='П1.2',height=21)
    for num,title in [(2,'Диаграмма классов анализа'),(3,'Сохранение версии состава'),(4,'Утверждение ревизии карточки'),(5,'Кооперация объектов при утверждении')]:
        doc.add_page_break()
        para(doc,'Модель показывает взаимодействие формы, управляющего объекта и предметных сущностей. Условный фрагмент opt выполняет сохранение или утверждение только после положительной проверки; вне него форма возвращает результат или замечания.' if num in [3,4] else 'Модель дополняет диаграмму вариантов использования. Связи сущностей описывают данные; сообщения сценария проходят через граничный и управляющий объекты.')
        figure(doc,3,num,title=title,label=f'П1.{num+1}',height=15)
    # Keep the message tables tied to the exact editable interaction used above.
    interaction_model=json.loads((NATIVE/'КР_UML_анализ.omni').read_text('utf-8'))['model']['elements']
    by_id={e['id']:e for e in interaction_model}
    for sid,title in [('range','Сохранение версии состава'),('approval','Утверждение ревизии карточки')]:
        rows=[]
        for i in range(1,10):
            message=by_id[f'{sid}_m{i}'];props=message['properties']
            participants=[]
            for occurrence in [props['send'],props['receive']]:
                lane=by_id[by_id[occurrence]['properties']['lifeline']]
                participants.append(by_id[lane['properties']['classifier']]['label'])
            label=('[проверка пройдена] ' if i in (6,7) else '')+message['label']
            rows.append([participants[0],'Ответ' if props['sort']=='reply' else 'Вызов',label,participants[1]])
        table(doc,'Сообщения сценария «'+title+'»',['Отправитель','Тип','Сообщение','Получатель'],rows,[4,2.4,6.1,4])
    for num,title in [(1,'Диаграмма компонентов'),(2,'Диаграмма развёртывания')]:
        doc.add_page_break();para(doc,'Клиент обращается к прикладным сервисам; сервер выполняет предметные проверки, работает с PostgreSQL и внешним шлюзом. Это проектируемая структура, фактическое промышленное развёртывание не заявляется.')
        figure(doc,5,num,title=title,label=f'П1.{num+6}',height=16)
    doc.add_page_break();para(doc,'Функциональная структура показывает ответственность четырёх ролей в учебном процессе, а не утверждённое штатное расписание организации.')
    native_figure(doc,'10_КР_Роли.png','Функциональная структура участников процесса','П1.9',8)
    app(doc,2,'Дерево классификации')
    para(doc,'Обзор дерева C1 связывает назначение и корпус. Шесть детальных ветвей показывают все 48 классов: каждая ветвь содержит восемь сочетаний платформы, ОЗУ и SSD. Значения признаков и структура кода соответствуют подразделу 2.2.3.')
    figure(doc,9,1,label='П2.1',height=9)
    doc.add_page_break()
    figure(doc,9,2,label='П2.2',height=12)
    for num in range(3,8):
        doc.add_page_break();para(doc,f'Ветвь {num-1} из шести раскрывает самостоятельные классы; одинаковый набор кодов младших уровней под разными родителями обозначает разные полные коды.')
        figure(doc,9,num,label=f'П2.{num}',height=17)
    app(doc,3,'Физическая модель и атрибуты данных')
    para(doc,'Физическая модель содержит все 12 таблиц, поля, типы и ограничения обязательности. NN обозначает NOT NULL. Концептуальная модель ниже показывает предметные связи; полный словарь содержит все 71 поле без пропусков.')
    figure(doc,7,16,label='П3.1',height=19.0)
    doc.add_page_break()
    figure(doc,7,1,label='П3.2',height=17)
    doc.add_page_break()
    rows=[]
    for c in DB['columns']:
        typ={'int4':'integer','bool':'boolean','bpchar':'char'}.get(c['udt_name'],c['udt_name'])
        if typ in ['varchar','char']:typ+=f"({c['character_maximum_length']})"
        if typ=='numeric':typ+=f"({c['numeric_precision']},{c['numeric_scale']})"
        flags=[]
        for k in DB['key_catalog']:
            if k['table_name']==c['table_name'] and c['column_name'] in k['columns']:
                flags.append({'p':'PK','u':'UQ','f':'FK'}[k['contype']]+(' → '+k['parent_table'] if k['contype']=='f' else ''))
        rows.append((c['table_name']+'.'+c['column_name'],typ,'Нет' if c['is_nullable']=='NO' else 'Да','; '.join(flags) or '—'))
    table(doc,'Полный словарь атрибутов физической модели',['Таблица и поле','Тип','NULL','Ключ'],rows,[6.8,3.0,1.6,5.1])
    para(doc,'Полный словарь соответствует schema.sql и модели ПР7. Самостоятельные объекты имеют UUID; составные ключи зависимых объектов включают ключ владельца. Для revision_image дополнительной частью ключа служит image_id, а ordinal — отдельный уникальный порядок показа. NULL применяется к необязательным ссылкам и ещё не полученным внешним данным (таблица 16).')
    from build_report_7 import CHECKS
    table(doc,'Ограничения допустимых значений',['Таблица','Условие'],[(c['table_name'],CHECKS[c['conname']]) for c in DB['constraints'] if c['contype']=='c'],[4.8,11.7])
    app(doc,4,'Примеры заполнения таблиц и проверки БД')
    para(doc,'Ниже приведена одна фактическая синтетическая запись каждой таблицы из сохранённого протокола ПР7. UUID записаны полностью. Эти записи предназначены для проверки модели и не являются данными поставщиков или подтверждением публикации в Ozon.')
    for name in ['component_group','supplier','component','configuration','card','offer','model_range_version','model_range_slot','card_revision','image','revision_image','publication_attempt']:
        row=DB['fixtures'][name][0]
        table(doc,f'Пример записи {name}',['Поле','Значение'],[(k,'NULL' if v is None else str(v)) for k,v in row.items()],[6.0,10.5])
    para(doc,'Набор содержит 48 записей. Сохранённые результаты запросов: Q02 — стоимость компонентов 51 000 руб. и масса 7,020 кг; Q03 — цена карточки 76 400 руб. и масса 7,820 кг; Q06 — карточка YK-PC-102 без обязательного изображения. Все 22 проверки ограничений и технических прав дали ожидаемый результат.')
    app(doc,5,'Входные и результатные экранные формы')
    add_detailed_example(doc,para,table)
    descriptions={2:'Разработчик задаёт позиции состава и количество, выбирает предложение, проверяет совместимость и сохраняет новую версию.',3:'Менеджер задаёт код продавца, заголовок, описание, версию состава и параметры цены и массы.',4:'Результат расчёта показывает стоимость компонентов, себестоимость, цену до округления, итоговую цену и массу.',5:'Дизайнер назначает изображение и порядок в DRAFT. Проверка файла предшествует сохранению связи; после утверждения изменение контента оформляется новой ревизией.',6:'Генеральный директор проверяет состав, содержание, цену и изображения. Утверждение разрешено после обязательных проверок.',7:'Менеджер просматривает попытки публикации и внешние состояния. ACCEPTED требует последующей сверки результата.'}
    for num in range(2,8):
        if num>2:doc.add_page_break()
        para(doc,descriptions[num])
        figure(doc,8,num,label=f'П5.{num-1}',height=18.0)
    app(doc,6,'Алгоритмы обработки информации')
    para(doc,'Алгоритм подбора проверяет остаток и свежесть, выбирает предложение либо возвращает причину отказа. Алгоритм расчёта проверяет входные значения и совместимость, вычисляет показатели и возвращает результат форме. Обозначения блок-схем соответствуют ГОСТ 19.701–90 [14].')
    figure(doc,8,9,label='П6.1',height=16.0)
    doc.add_page_break()
    para(doc,'При ошибке входных данных вычисление завершается сообщением. При успешной проверке сохраняются параметры и основание расчёта; результат не означает автоматическое утверждение ревизии.')
    figure(doc,8,10,label='П6.2',height=19.5)
    add_compatibility(doc,para,table)
    app(doc,7,'Сценарии диалога пользовательских ролей')
    names=['менеджер маркетплейса','дизайнер','разработчик','генеральный директор']
    for i,name in enumerate(names):
        if i:doc.add_page_break()
        para(doc,f'Отдельный сценарий роли «{name}» показывает выбор задачи, действия, результат и отказ. Возврат открывает меню роли; ошибка сохраняет контекст текущей задачи; выход завершает сеанс.')
        figure(doc,10,i+2,label=f'П7.{i+1}',height=19)


def finalize(doc):
    # Course-specific chapter sizes come from the normal-control reference.
    for name,size in [('Heading 1',16),('Heading 2',14),('Heading 3',14)]:
        set_font(doc.styles[name],size,bold=True)
        outline=doc.styles[name].element.get_or_add_pPr().find(qn('w:outlineLvl'))
        if outline is None:
            outline=OxmlElement('w:outlineLvl');doc.styles[name].element.get_or_add_pPr().append(outline)
        outline.set(qn('w:val'),str(int(name[-1])-1))
        doc.styles[name].paragraph_format.space_before=Pt(12)
        doc.styles[name].paragraph_format.space_after=Pt(12)
    # Avoid a heading on a separate page when the first paragraph follows it.
    for p in doc.paragraphs:
        if p.style.name.startswith('Heading'):
            p.paragraph_format.keep_with_next=True
            p.paragraph_format.keep_together=True
    for t in doc.tables:clear_table_shading(t)
    settings=doc.settings.element
    field=OxmlElement('w:updateFields');field.set(qn('w:val'),'true');settings.append(field)


if __name__ == '__main__':
    build()
