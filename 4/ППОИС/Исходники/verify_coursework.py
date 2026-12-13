"""Focused structural checks; run after exporting the final DOCX in Word.

Visual review is a separate manual gate and is recorded only with --visual-reviewed.
The saved database protocol is compared with source hashes, not executed again.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[3]
SUBJECT = ROOT / "4/ППОИС"
REPORT = SUBJECT / "КР_АлбахтинИВ.docx"
PDF = REPORT.with_suffix(".pdf")
DEFENSE = SUBJECT / "Материалы_для_защиты"
PROTOCOL = SUBJECT / "База_данных/Результаты_проверки.json"
OUTPUT = Path(__file__).with_name("КР_проверка_требований.json")
TOPIC = "Проектирование информационной системы формирования и актуализации карточек товаров компьютерных систем на примере ООО «Юкомс»"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(text):
    return "".join(c for c in text.casefold() if c.isalnum())


def inherited(style, attr, owner="font"):
    while style is not None:
        value = getattr(getattr(style, owner), attr)
        if value is not None:
            return value
        style = style.base_style
    return None


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--visual-reviewed", action="store_true", help="Record the separately completed review of every report, memo and slide page")
    options = args.parse_args()
    doc = Document(REPORT)
    pdf = PdfReader(PDF)
    texts = [p.extract_text() or "" for p in pdf.pages]
    joined = "\n".join(texts)
    checks = {}

    def check(key, passed, details=None):
        checks[key] = {"passed": bool(passed), "details": details}

    check("pdf_export_not_older_than_docx", PDF.stat().st_mtime + 2 >= REPORT.stat().st_mtime,
          {"docx_modified": datetime.fromtimestamp(REPORT.stat().st_mtime, timezone(timedelta(hours=3))).isoformat(timespec="seconds"),
           "pdf_modified": datetime.fromtimestamp(PDF.stat().st_mtime, timezone(timedelta(hours=3))).isoformat(timespec="seconds")})
    check("approved_individual_topic", compact(TOPIC) in compact(texts[0]))
    appendix_page = next(i + 1 for i, t in enumerate(texts[4:], 4) if "ПРИЛОЖЕНИЕ 1" in t)
    check("volume", 35 <= appendix_page-1 <= 40,
          {"total_pages": len(pdf.pages), "pages_before_appendices": appendix_page - 1, "appendix_pages": len(pdf.pages) - appendix_page + 1})
    check("no_blank_pages", all(len(compact(t)) > 60 for t in texts))
    normal = next(s for s in doc.styles if s.name == "Normal")
    check("body_style", inherited(normal, "name") == "Times New Roman" and inherited(normal, "size").pt == 14 and inherited(normal, "line_spacing", "paragraph_format") == 1.5)
    check("a4_and_margins", all(
        abs(s.page_width.mm - 210) < .1 and abs(s.page_height.mm - 297) < .1 and
        abs(s.left_margin.mm - 30) < .1 and abs(s.right_margin.mm - 15) < .1 and
        abs(s.top_margin.mm - 20) < .1 and abs(s.bottom_margin.mm - 20) < .1
        for s in doc.sections))

    headings = []
    for p in doc.paragraphs:
        levels = p.style.element.xpath("./w:pPr/w:outlineLvl/@w:val")
        if levels and int(levels[0]) < 3:
            headings.append(p)
    required = ["1.1", "1.2", "1.3", "2.1", "2.1.1", "2.1.2", "2.1.3", "2.2", "2.2.1", "2.2.2", "2.2.3", "2.3", "2.4", "2.4.1", "2.4.2", "2.4.3"]
    check("required_sections", all(any(p.text.startswith(n + " ") for p in headings) for n in required))
    check("heading_sizes", all(inherited(p.style, "size").pt == [16, 14, 14][int(p.style.element.xpath("./w:pPr/w:outlineLvl/@w:val")[0])] for p in headings))

    instructions = [n.text or "" for n in doc.element.iter(qn("w:instrText"))]
    check("automatic_toc", sum(bool(re.search(r"\bTOC\b", i)) for i in instructions) == 1 and "[[TOC]]" not in joined)
    toc = []
    for p in doc.paragraphs:
        if p.style.name.startswith("toc "):
            title, page = p.text.rsplit("\t", 1)
            number = int(page)
            toc.append({"heading": title, "page": number, "matched": compact(title) in compact(texts[number-1])})
    check("toc_page_numbers", bool(toc) and all(t["matched"] for t in toc), toc)
    check("page_fields", any(re.search(r"\bPAGE\b", n.text or "") for sec in doc.sections for n in sec.footer._element.iter(qn("w:instrText"))))

    figs = [p for p in doc.paragraphs if p.text.startswith("Рисунок ")]
    tabs = [p for p in doc.paragraphs if p.text.startswith("Таблица ")]
    check("figure_count_and_numbers", len(figs) == 42 and [int(re.match(r"Рисунок (\d+)", p.text)[1]) for p in figs if re.match(r"Рисунок \d+", p.text)] == list(range(1,13)))
    check("figure_objects", all(p._p.getprevious() is not None and bool(p._p.getprevious().xpath(".//w:drawing")) for p in figs))
    check("table_count_and_numbers", len(tabs) == 32 and [int(re.match(r"Таблица (\d+)", p.text)[1]) for p in tabs] == list(range(1,33)))
    check("table_objects", all(p._p.getnext() is not None and p._p.getnext().tag == qn("w:tbl") for p in tabs))
    check("table_caption_style", all(inherited(p.style,"size").pt == 12 and inherited(p.style,"italic") for p in tabs))
    check("figure_caption_style", all(inherited(p.style,"size").pt == 14 and not inherited(p.style,"italic") for p in figs))
    check("no_table_fills", all(s.get(qn("w:fill"),"auto").upper() in ("AUTO", "FFFFFF") for t in doc.tables for s in t._tbl.xpath(".//w:shd")))
    check("native_equations", len(doc.element.xpath(".//m:oMath")) == 6)
    check("bibliography_count", all(re.search(rf"(?m)^\s*{n}\. ", joined) for n in range(1,17+len(__import__("coursework_examples").EXAMPLE["sources"]))))
    check("no_unresolved_word_fields", all(s not in joined for s in ("Ошибка!", "Error! Reference source not found", "[[TOC]]")))

    db = json.loads(PROTOCOL.read_text("utf-8"))
    current_hashes = {name: sha256(PROTOCOL.parent/name) for name in db["source_sha256"]}
    check("sql_hashes_match_saved_protocol", current_hashes == db["source_sha256"], current_hashes)
    check("database_recorded_counts", len(db["counts"]) == 12 and sum(db["counts"].values()) == 48 and len(db["columns"]) == 71,
          {"tables": len(db["counts"]), "fields": len(db["columns"]), "rows": sum(db["counts"].values()), "executed_at": db["executed_at"], "new_execution": False})
    registry=json.loads((SUBJECT/'Исходники/КР_реестр_рисунков.json').read_text('utf-8'))
    image_hashes=[]
    for p in figs:
        embed=p._p.getprevious().find('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip')
        image_hashes.append(hashlib.sha256(doc.part.related_parts[embed.get(qn('r:embed'))].blob).hexdigest())
    check('embedded_images_match_register',len(registry)==42 and image_hashes==[r['sha256'] for r in registry])
    prose='\n'.join(p.text for p in doc.paragraphs if not p.text.startswith(('Рисунок ','Таблица ')) and not p.style.name.startswith('toc '))
    check('all_figure_references',all(re.search(r'рисун(?:ок|к[а-я]*)\s+'+re.escape(r['label'])+r'(?![\d.])',prose,re.I) for r in registry))
    check('all_table_references',all(re.search(r'таблиц[а-я]*\s+'+str(i)+r'(?!\d)',prose,re.I) for i in range(1,33)))
    dictionaries=[t for t in doc.tables if t.rows[0].cells[0].text=='Таблица и поле' and len(t.rows[0].cells)==4]
    check('full_attribute_dictionary',len(dictionaries)==1 and {r.cells[0].text for r in dictionaries[0].rows[1:]}=={c['table_name']+'.'+c['column_name'] for c in db['columns']})
    modeldir=SUBJECT/'Схемы/Курсовая'
    design=json.loads((modeldir/'КР_UML_проектирование.omni').read_text('utf-8'))
    ends=[e for e in design['model']['elements'] if e['kind']=='end' and e['properties']['owner']=='r_Revision_Version']
    check('revision_version_cardinality',{e['properties']['classifier']:(e['properties']['lower'],e['properties']['upper']) for e in ends}=={'Version':('1','1'),'Revision':('0','*')})
    states=json.loads((modeldir/'КР_Состояния.omni').read_text('utf-8'))['model']['elements']
    check('initial_transition_has_no_trigger',next(e['label'] for e in states if e['id']=='t1')=='')
    analysis=json.loads((modeldir/'КР_UML_анализ.omni').read_text('utf-8'))['model']['elements']
    check('conditional_sequence_writes',all(any(e['id']==sid+'_opt' and e['properties']['operator']=='opt' for e in analysis) and all(next(e for e in analysis if e['id']==sid+'_m'+str(i)+'_send')['properties']['owner']==sid+'_opt_operand' for i in [6,7]) for sid in ['range','approval']))
    # Recompute the fixture, independent of copied report numbers.
    from decimal import Decimal as D, ROUND_CEILING
    comps={c['id']:c for c in db['fixtures']['component']};offers={o['id']:o for o in db['fixtures']['offer']}
    slots=[s for s in db['fixtures']['model_range_slot'] if s['version_no']==1]
    cost=sum(D(str(s['quantity']))*D(offers[s['offer_id']]['unit_price_rub']) for s in slots)
    mass=sum(D(str(s['quantity']))*D(comps[offers[s['offer_id']]['component_id']]['mass_kg']) for s in slots)
    price=(((cost+D(2500))*D('1.2')+D(700))/D('.85')/D(100)).to_integral_value(rounding=ROUND_CEILING)*D(100)
    watts=sum(D(str(s['quantity']))*D(str(comps[offers[s['offer_id']]['component_id']]['power_w'] or 0)) for s in slots if comps[offers[s['offer_id']]['component_id']]['sku']!='PSU-650')*D('1.3')
    check('independent_calculation',cost==51000 and mass==D('7.020') and price==76400 and mass+D('.8')==D('7.820') and watts==D('159.9'),{'component_cost':str(cost),'component_mass':str(mass),'price':str(price),'power_with_margin':str(watts)})
    import importlib.util
    spec=importlib.util.spec_from_file_location('coursework_classifier',SUBJECT/'Классификация/classifier.py');classifier=importlib.util.module_from_spec(spec);spec.loader.exec_module(classifier)
    codes=classifier.all_codes();leaves=json.loads((SUBJECT/'Схемы/ПР9_Экспорт_проверка.json').read_text('utf-8'))['leaves']
    check('classifier_full_48_classes',len(codes)==len(set(codes))==48 and set(codes)==set(leaves) and all(classifier.encode({k:v['code'] for k,v in classifier.decode(code).items()})==code for code in codes))
    plan=json.loads((SUBJECT/'Планирование/План_разработки.json').read_text('utf-8'))
    check('schedule_and_effort',plan['duration_workdays']==37 and plan['effort_person_days']==70 and plan['critical_path']==[1,2,3,5,6,7,8] and sum(len(t['subtasks']) for t in plan['tasks'])==16 and all(t['start_day']>next(x['end_day'] for x in plan['tasks'] if x['id']==dep) for t in plan['tasks'] for dep in t['after']))
    role_members={e['properties']['element'] for e in design['model']['elements'] if e['kind']=='partitionMember'}
    check('activity_control_flow',{'register','compose','calc','images','create','review','publish'} <= role_members and len([e for e in design['model']['elements'] if e['kind']=='controlFlow' and e['properties']['from']=='fork'])==2 and len([e for e in design['model']['elements'] if e['kind']=='controlFlow' and e['properties']['to']=='join'])==2)
    check('all_12_fixture_tables_present',all(any(p.text.startswith('Таблица ') and p.text.endswith('Пример записи '+t) for p in doc.paragraphs) for t in db['counts']))
    from build_report_7 import CHECKS
    constraints_table=[t for t in doc.tables if len(t.rows[0].cells)==2 and t.rows[0].cells[0].text=='Таблица' and t.rows[0].cells[1].text=='Условие']
    check('full_check_constraint_coverage',len(constraints_table)==1 and [(r.cells[0].text,r.cells[1].text) for r in constraints_table[0].rows[1:]]==[(c['table_name'],CHECKS[c['conname']]) for c in db['constraints'] if c['contype']=='c'])
    idef=json.loads((modeldir/'КР_IDEF0.omni').read_text('utf-8'));layout=idef['layout']['nodes'];icom=json.loads((modeldir/'КР_IDEF0_Интерфейсы.json').read_text('utf-8'))
    collisions=[]
    for e in idef['model']['elements']:
        if e['kind']=='label' and e['id'].endswith('_label'):
            v=next(v for v in idef['model']['elements'] if v['kind']=='view' and v['properties']['element']==e['id']);r=layout[v['id']]
            sheet=next(s for s in icom['sheets'] if s['node'].replace('-','minus')==v['properties']['diagram'])
            for b in sheet['nodes']:
                if r['x']<b['x']+b['w']+4 and r['x']+r['width']>b['x']-4 and r['y']<b['y']+b['h']+4 and r['y']+r['height']>b['y']-4:collisions.append(e['id'])
    check('idef_arrow_captions_clear_functions',not collisions,collisions)
    from verify_coursework_idef0 import audit as audit_idef0
    idef_audit=audit_idef0()
    check('idef0_ports_balancing_and_native_model',idef_audit['passed'],idef_audit['errors'])
    from verify_coursework_diagrams import audit as audit_diagrams
    diagram_audit=audit_diagrams()
    check('all_diagram_semantics_and_editable_exports',not diagram_audit['failures'],diagram_audit['failures'])
    from verify_coursework_text import audit as audit_text
    text_audit=audit_text()
    check('text_tables_equations_and_detailed_example',not text_audit['failures'],text_audit['failures'])
    deck = DEFENSE / "КР_АлбахтинИВ_презентация.pptx"
    with ZipFile(deck) as z:
        slides = [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml",n)]
        notes = [n for n in z.namelist() if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml",n)]
    check("defense_materials", len(slides) == 8 and len(notes) == 8 and len(PdfReader(deck.with_suffix(".pdf")).pages) == 8 and len(PdfReader(DEFENSE / "КР_АлбахтинИВ_памятка.pdf").pages) == 5)
    failures = [k for k,v in checks.items() if not v["passed"]]
    files = [REPORT,PDF,deck,deck.with_suffix(".pdf"),DEFENSE / "КР_АлбахтинИВ_памятка.docx",DEFENSE / "КР_АлбахтинИВ_памятка.pdf"]
    result = {
        "checked_at": datetime.now(timezone(timedelta(hours=3))).isoformat(timespec="seconds"),
        "topic": TOPIC,
        "requirements_sources": {
            "course": "https://online-edu.mirea.ru/course/view.php?id=10412",
            "approved_topic": "https://online-edu.mirea.ru/mod/choicecoursework/view.php?id=948335",
            "methods_folder": "https://online-edu.mirea.ru/mod/folder/view.php?id=494178",
            "norm_control": "https://online-edu.mirea.ru/mod/resource/view.php?id=421086",
            "assignment_sample": "https://online-edu.mirea.ru/mod/resource/view.php?id=804501",
            "archival_upload_instructions_2022": "https://online-edu.mirea.ru/mod/resource/view.php?id=422039",
            "intermediate_submission": "https://online-edu.mirea.ru/mod/assign/view.php?id=995545",
            "final_submission": "https://online-edu.mirea.ru/mod/assign/view.php?id=407714",
            "local_copies": "4/ППОИС/Методические_материалы/Курсовая/",
            "user_format_guide": "Оформление_отчётов.md"
        },
        "checks": checks,
        "failures": failures,
        "visual_review": {"recorded_by_operator": options.visual_reviewed, "report_pages": len(pdf.pages) if options.visual_reviewed else None, "presentation_slides": 8 if options.visual_reviewed else None, "memo_pages": 5 if options.visual_reviewed else None, "rendering": "Microsoft Word and PowerPoint PDF exports; Poppler page images", "cache": ".cache/ppois-coursework-review/"},
        "remaining_human_actions": ["Вписать согласованные даты на задании", "Подписать титульный лист и задание установленным руководителем способом; при необходимости заменить первые листы PDF сканами", "Получить согласование и допуск руководителя", "Отправить файл в СДО; автоматическая отправка не выполнялась"],
        "intermediate_deadline_as_seen_2026_12_11": "2026-12-12 23:59 по СДО",
        "deliverables": [{"path": f.relative_to(ROOT).as_posix(), "sha256": sha256(f), "bytes": f.stat().st_size} for f in files]
    }
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"checks":len(checks),"failures":failures,"toc_entries":len(toc),"figures":len(figs),"tables":len(tabs),"output":str(OUTPUT)},ensure_ascii=False))
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
