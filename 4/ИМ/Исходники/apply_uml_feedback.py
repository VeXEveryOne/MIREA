"""Apply the 16.11.2026 IM corrections to an existing unified report.

Practice 8 has one use-case diagram; practice 9 retains its activity diagram
and all messages, with execution specifications added to the sequence figure.
"""
from pathlib import Path
import argparse

from docx import Document
from revise_report import replace_picture, font


def apply_uml_feedback(doc, figures):
    ps = list(doc.paragraphs)
    caption = next(p for p in ps if p.text.startswith('Рисунок 8.1'))
    picture = ps[ps.index(caption) - 1]
    replace_picture(doc, picture, figures / 'ПР8_Прецеденты.png', 26.49, 12.2)
    caption.text = 'Рисунок 8.1 – Варианты использования ИС подготовки карточек ООО «Юкомс»'
    for r in caption.runs:
        font(r)
    redundant = next((p for p in ps if p.text.startswith('Рисунок 8.2')), None)
    if redundant is not None:
        old_picture = ps[ps.index(redundant) - 1]
        assert old_picture._p.xpath('.//w:drawing')
        for p in [old_picture, redundant]:
            assert not p._p.xpath('./w:pPr/w:sectPr')
            p._p.getparent().remove(p._p)
    old_sentence = ('Диаграмма разделена на два согласованных представления одной системы: '
                    'подготовка данных и управление публикацией.')
    for p in doc.paragraphs:
        if old_sentence in p.text:
            p.text = p.text.replace(old_sentence,
                'Все десять прецедентов и шесть акторов представлены на одной диаграмме '
                'с единой границей системы.')
            for r in p.runs:
                font(r)
    ps = list(doc.paragraphs)
    seq_caption = next(p for p in ps if p.text.startswith('Рисунок 9.2'))
    replace_picture(doc, ps[ps.index(seq_caption) - 1],
                    figures / 'ПР9_Последовательность.png', 26.49, 10.5)
    seq_lead = next(p for p in ps if p.text.startswith('На рисунке 9.2'))
    seq_lead.text = ('На рисунке 9.2 показаны передача пакета (1–8) и запрос результата (9–12). '
                     'Прямоугольники на линиях жизни обозначают активации, пунктирные стрелки — ответы. '
                     'Интервал между 8 и 9 определяется регламентом, а не масштабом рисунка.')
    for r in seq_lead.runs:
        font(r)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['input', 'output', 'figures']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    doc = Document(args.input)
    apply_uml_feedback(doc, args.figures)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(args.output)
    print(args.output)


if __name__ == '__main__':
    main()
