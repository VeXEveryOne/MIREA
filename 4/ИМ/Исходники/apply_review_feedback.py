"""Apply the 30.11.2026 IM review to the current report or a complete rebuild."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP, ROUND_FLOOR
import argparse
import json
from docx import Document
from docx.oxml.ns import qn
from revise_report import font, table_format, replace_picture, money, body_format

D = Decimal
CENT = D('.01')


def rounded(v):
    return v.quantize(CENT, rounding=ROUND_HALF_UP)


def table_after(doc, prefix):
    caption = next(p for p in doc.paragraphs if p.text.startswith(prefix))
    node = caption._p.getnext()
    while node is not None and node.tag != qn('w:tbl'):
        node = node.getnext()
    return next(t for t in doc.tables if t._tbl is node)


def set_text(p, text):
    p.text = text
    for r in p.runs:
        font(r, 12 if p._p.getparent().tag == qn('w:tc') else 14)


def apply_review_feedback(doc, figures, models):
    # Read the existing, cents-reconciled payroll; never add contributions twice.
    wage_table = table_after(doc, 'Таблица 12.1')
    payroll = D(wage_table.rows[-1].cells[3].text.replace(' ', '').replace(',', '.'))
    other = rounded(payroll * D('.20'))
    materials, depreciation, reserve, labour = D(24000), D(4000), D(60000), D(512000)
    base = labour + materials + depreciation + other
    budget = base + reserve
    excess = budget - D(600000)
    payback, gross_payback = budget / D(25000), budget / D(35000)
    tco, tco_base = budget + D(360000), base + D(360000)
    f = lambda v: money(rounded(v))

    # Update every summary and cross-practice reference before detailed formulas.
    replacements = {
        '592 000': f(budget), '532 000': f(base), '952 000': f(tco),
        '892 000': f(tco_base), '23,68': f(payback), '16,91': f(gross_payback),
        '592 тыс. руб.': '678,65 тыс. руб.',
    }
    all_paragraphs = list(doc.paragraphs) + [p for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs]
    for p in all_paragraphs:
        updated = p.text
        for old, new in replacements.items():
            updated = updated.replace(old, new)
        if updated != p.text:
            set_text(p, updated)

    # Revise the detailed economic elements, keeping the original table layout.
    t = table_after(doc, 'Таблица 12.3')
    details = [
        ['Материальные затраты', 'Два сменных носителя копий: 2 × 8 000 = 16 000 руб.; тестовые периферийные устройства и кабели — 6 000 руб.; расходные материалы и печать инструкций — 2 000 руб.', f(materials)],
        ['Амортизация', 'Доля имеющегося оборудования: 120 000 / 36 мес. × 1,2 эквивалентного месяца использования. Новые материалы повторно не амортизируются.', f(depreciation)],
        ['Прочие расходы', f'20% начисленной оплаты труда: {f(payroll)} × 0,20 = {f(other)} руб. Тестовая среда, связь, консультации и организационные расходы; материалы и эксплуатация после приёмки сюда не включены.', f(other)],
        ['Всего вне затрат на труд', f'{f(materials)} + {f(depreciation)} + {f(other)}', f(materials + depreciation + other)],
    ]
    for row, values in zip(t.rows[1:], details):
        for cell, value in zip(row.cells, values):
            cell.text = value
    table_format(t, [3.2, 9.1, 3.2])

    t = table_after(doc, 'Таблица 12.4')
    wages = [D(r.cells[1].text.replace(' ', '').replace(',', '.')) for r in t.rows[1:-1]]
    exact = [v * D('.20') * 100 for v in wages]
    cents = [int(v.to_integral_value(rounding=ROUND_FLOOR)) for v in exact]
    remainder = int(other * 100) - sum(cents)
    for i in sorted(range(len(exact)), key=lambda i: (-(exact[i] - cents[i]), i))[:remainder]:
        cents[i] += 1
    for row, c in zip(t.rows[1:-1], cents):
        code = row.cells[0].text
        row.cells[3].text = f(D(6000) if code == '4.1' else D(18000) if code == '4.2' else D(0))
        row.cells[5].text = f(D(c) / 100)
        values = [D(cell.text.replace(' ', '').replace(',', '.')) for cell in row.cells[1:6]]
        row.cells[6].text = f(sum(values))
    for col in range(1, 7):
        t.rows[-1].cells[col].text = f(sum(D(r.cells[col].text.replace(' ', '').replace(',', '.')) for r in t.rows[1:-1]))
    assert D(t.rows[-1].cells[6].text.replace(' ', '').replace(',', '.')) == base
    table_format(t, [1.6, 4.0, 4.0, 3.2, 4.0, 4.0, 5.69])

    t = table_after(doc, 'Таблица 12.6')
    for row, net in zip(t.rows[1:], [D(4000), D(25000), D(51250)]):
        row.cells[-1].text = f(budget / net)
    table_format(t, [3.2, 3.2, 3, 3, 3.1])

    for t in doc.tables:
        for row in t.rows:
            if row.cells[0].text == 'Финансовое':
                row.cells[1].text = 'Исходный ориентир — 600 тыс. руб.'
                row.cells[2].text = f'Уточнённая смета с резервом — {f(budget)} руб.; превышение — {f(excess)} руб. Требуется согласовать бюджет либо сократить объём.'
                table_format(t, [3.2, 4.7, 7.6])
            if row.cells[0].text == 'X-03':
                row.cells[1].text = 'Ограничение проекта: 12 недель, 432 чел.-ч; пересмотр бюджета.'
                row.cells[2].text = f'Исходный ориентир 600 тыс. руб. превышен на {f(excess)} руб. Уточнённый лимит {f(budget)} руб. требует согласования либо сокращения объёма.'
                # Preserve the established widths of the requirements table.
                table_format(t, [c.width.cm for c in t.columns])

    for p in doc.paragraphs:
        text = p.text
        new = None
        if text.startswith('Ставки условные, применены только для планирования.'):
            new = f'Ставки условные, применены только для планирования. Уточнённая оценка: 512 000 + 24 000 + 4 000 + {f(other)} + 60 000 = {f(budget)} руб. Исходный ориентир 600 000 руб. превышен на {f(excess)} руб.; до запуска требуется согласовать увеличение бюджета либо сократить объём. Резерв расходуется по решению руководителя после оценки причины отклонения.'
        elif text.startswith('Оборудование предполагается имеющимся:'):
            new = 'Основные рабочие компьютеры и сервер предполагаются имеющимися; их покупная стоимость повторно не включается. Новые носители и тестовые принадлежности отражены в материалах. Цены материалов — учебные плановые оценки, требующие уточнения при закупке. Прочие расходы приняты в размере 20% ФОТ в пределах заданного диапазона 15–40%: они покрывают тестовую среду, связь, консультации и организационные расходы в период реализации. Отдельные суммы за эти услуги поверх 20% не добавляются. Эксплуатация после приёмки учитывается отдельно.'
        elif text.startswith('Базовая стоимость реализации составляет'):
            new = f'Базовая стоимость реализации составляет {f(base)} руб. Резерв на неопределённость — 60 000 руб., или {f(reserve / base * 100)}% базовой стоимости. Расчётный лимит: {f(base)} + 60 000 = {f(budget)} руб. Превышение исходного ориентира 600 000 руб. составляет {f(excess)} руб. Увеличение лимита или сокращение состава первой поставки необходимо согласовать до запуска. Резерв не является уже понесённым расходом.'
        elif text.startswith('Годовые расходы эксплуатации составляют'):
            new = f'Годовые расходы эксплуатации составляют 120 000 руб. Для горизонта «реализация плюс три полных года эксплуатации» TCO = {f(budget)} + 36 × 10 000 = {f(tco)} руб. Без использования резерва TCO составляет {f(tco_base)} руб. Расходы на вывод из эксплуатации не заданы; их включение увеличит оценку. Инфляция и дисконтирование в учебной модели не учитываются.'
        elif text.startswith('С учётом эксплуатации чистый расчётный эффект'):
            new = f'С учётом эксплуатации чистый расчётный эффект = 35 000 − 10 000 = 25 000 руб./мес., или 300 000 руб./год. Простой срок окупаемости расчётного лимита: {f(budget)} / 25 000 = {f(payback)} месяца эксплуатации. Отношение {f(budget)} / 35 000 = {f(gross_payback)} месяца в практике 5 не учитывает эксплуатацию и не является уточнённым сроком окупаемости.'
        elif text.startswith('За первый полный год эксплуатации условная чистая отдача'):
            new = f'За первый полный год эксплуатации условная чистая отдача относительно первоначального лимита: (300 000 − {f(budget)}) / {f(budget)} × 100% = {f((D(300000) - budget) / budget * 100)}%. За три года: (900 000 − {f(budget)}) / {f(budget)} × 100% = {f((D(900000) - budget) / budget * 100)}%. Это простые недисконтированные показатели; при отсчёте от начала проекта к сроку окупаемости добавляется период реализации.'
        elif text.startswith('При экономии 30 минут на операцию эксплуатация покрывается'):
            threshold = (D(10000) + budget / 24) / D(350)
            new = f'При экономии 30 минут на операцию эксплуатация покрывается при объёме более 10 000 / (0,5 × 700) = 28,57 операции в месяц, то есть от 29 операций. Для возврата {f(budget)} руб. за 24 месяца нужно не менее (10 000 + {f(budget)} / 24) / 350 = {f(threshold)} операции, то есть 110 операций в месяц. При меньшей монетизации времени срок увеличивается; без денежного эффекта финансовая окупаемость не подтверждается.'
        elif text.startswith('Использована ИСР практики 3 без изменения общего объёма:'):
            new = 'Использована ИСР практики 3: 10 пакетов и 432 чел.-ч. Учебный календарный план задан на 28.09–18.12.2026: 12 пятидневных недель, 60 рабочих дней. Суббота и воскресенье исключены; праздничные исключения в этой модели не заданы. Даты служат плановой привязкой, а не подтверждением фактического выполнения. Один человеко-день равен восьми часам; частичная занятость и перекрытие пакетов учитываются отдельно.'
        elif text.startswith('На рисунке 11.1 показаны'):
            new = 'На рисунке 11.1 указаны даты начала и окончания каждого пакета и недельные интервалы 28.09–18.12.2026. Сохранены 60 рабочих дней, зависимости FS/SS и перекрытие пакетов 3.1–3.3. Тёмными полосами отмечены критические работы; FS — начало после завершения предшественника, SS с лагом — начало после его старта и заданной задержки.'
        elif text.startswith('На рисунке 9.1 показаны'):
            new = 'На рисунке 9.1 выделена зона «Наша ИС подготовки карточек» с утолщённой границей. Менеджер и внешний Ozon находятся в отдельных зонах ответственности. Неготовая карточка возвращается на доработку. При отсутствии окончательного результата сохраняются ожидание и срок нового опроса той же операции; повторная публикация не запускается.'
        elif text.startswith('На рисунке 9.2 показаны'):
            new = 'На рисунке 9.2 рамкой выделены части нашей ИС: ui, svc и repo. Менеджер и Ozon находятся снаружи. Сообщения 1–8 — передача пакета, 9–12 — запрос результата. Прямоугольники обозначают активации, пунктир — ответы; масштаб времени не задан.'
        elif text.startswith('На рисунке 10.1 показаны'):
            new = 'На рисунке 10.1 все шесть внутренних компонентов заключены в рамку нашей ИС: веб-интерфейс, прикладные сервисы, импорт, контроль доступа и аудит, репозиторий и адаптер Ozon. Сама платформа Ozon показана за границей ИС и связана с адаптером через API. Подписи зависимостей раскрывают назначение обращений.'
        elif text.startswith('На рисунке 10.2 показаны'):
            new = 'На рисунке 10.2 рамкой выделен контур нашей ИС и её инфраструктуры: интерфейс в браузере, сервер приложения, PostgreSQL и отдельное хранилище копий. Внешний узел Ozon находится за рамкой. Сплошные линии обозначают каналы; соответствие артефактов логическим компонентам раскрыто в таблицах 10.2 и 10.3.'
        if new is not None:
            set_text(p, new)

    # Read the same native calendar calculation used by the plotted Gantt.
    calendar = json.loads((models / 'Календарный_план.json').read_text(encoding='utf-8'))
    schedule = {t['wbs']: t for t in calendar['tasks']}
    date_ru = lambda s: '.'.join(reversed(s.split('-')))
    t = table_after(doc, 'Таблица 11.1')
    t.rows[0].cells[2].text = 'Даты начала и окончания'
    for row in t.rows[1:]:
        a = schedule[row.cells[0].text]
        row.cells[2].text = date_ru(a['startDate']) + '–' + date_ru(a['finishDate'])
    table_format(t, [1.3, 4.5, 3.0, 2.0, 3.2, 4.0, 8.49])

    figures_to_replace = {
        '8.1': ('ПР8_Прецеденты', 26.49, 12.2),
        '9.1': ('ПР9_Деятельность', 15.5, 19.0),
        '9.2': ('ПР9_Последовательность', 26.49, 10.0),
        '10.1': ('ПР10_Компоненты', 26.49, 11.4),
        '10.2': ('ПР10_Развёртывание', 26.49, 11.4),
        '11.1': ('ПР11_Гант', 26.49, 11.4),
        '6.1, б': ('ПР6_FURPS_Качества', 26.49, 11.4),
    }
    ps = list(doc.paragraphs)
    for number, (name, width, height) in figures_to_replace.items():
        caption = next(p for p in ps if p.text.startswith('Рисунок ' + number + ' '))
        picture = next(p for p in reversed(ps[:ps.index(caption)]) if p._p.xpath('.//w:drawing'))
        replace_picture(doc, picture, figures / (name + '.png'), width, height)

    return {'payroll': str(payroll), 'other_rate': '0.20', 'other': str(other),
            'materials': str(materials), 'base': str(base), 'reserve': str(reserve),
            'budget': str(budget), 'excess_over_600000': str(excess),
            'payback_months': str(rounded(payback)), 'tco_3_years': str(tco),
            'calendar_start': '2026-09-28', 'calendar_finish': '2026-12-18'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['input', 'output', 'figures', 'models', 'working']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    doc = Document(args.input)
    from lxml import etree
    title = [etree.tostring(n) for n in list(doc.element.body)[:39]]
    result = apply_review_feedback(doc, args.figures, args.models)
    assert title == [etree.tostring(n) for n in list(doc.element.body)[:39]]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.working.mkdir(parents=True, exist_ok=True)
    doc.save(args.output)
    (args.working / 'review_feedback.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
