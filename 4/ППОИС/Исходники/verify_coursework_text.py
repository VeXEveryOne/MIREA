"""Cross-check report prose, tables, equations and the detailed hardware example.

The section-by-section semantic review is recorded separately from these
reproducible checks; neither is presented as a proof of arbitrary natural text.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from docx import Document
from docx.table import Table
from pypdf import PdfReader
from coursework_examples import EXAMPLE, COMPATIBILITY, calculation, ru

SUBJECT=Path(__file__).resolve().parents[1]
OUTPUT=Path(__file__).with_name('КР_проверка_текста.json')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def audit():
    doc=Document(SUBJECT/'КР_АлбахтинИВ.docx')
    paragraphs=[p.text for p in doc.paragraphs if p.text.strip() and not p.style.name.startswith('toc ')]
    prose='\n'.join(paragraphs)
    # Word may normalize the cover/signature/assignment into top-level tables.
    # Match the numbered report tables by their actual adjacent caption.
    tables=[Table(p._p.getnext(),doc._body) for p in doc.paragraphs if re.match(r'^Таблица \d+ – ',p.text)]
    table_text=['\n'.join(c.text for row in t.rows for c in row.cells) for t in tables]
    checks={}
    def check(key,value,detail=None):checks[key]={'passed':bool(value),'details':detail}
    check('detailed_models_match_example',all(p['name'] in table_text[28] and p['brand'] in p['name'] for p in EXAMPLE['parts']))
    check('slot_exact_or_group_not_both',all(bool(p['slot_group_id'])!=bool(p['requested_component_id']) for p in EXAMPLE['parts']) and EXAMPLE['parts'][1]['requested_component_id']==EXAMPLE['parts'][1]['component_id'])
    check('module_and_bundle_units',EXAMPLE['parts'][2]['quantity']==2 and D(EXAMPLE['parts'][2]['unit_price_rub'])>0 and 'два отдельных модуля' in prose and 'не два комплекта' in prose and sum(p['role']=='CPU' for p in EXAMPLE['parts'])==1 and not any(p['role'] in {'COOLER','GPU'} for p in EXAMPLE['parts']) and 'Wraith Stealth входит в BOX-позицию' in prose)
    sys.path.insert(0,str(SUBJECT/'Прототип'))
    from domain import Component,Offer,Slot,PricingPolicy,resolve,calculate
    now=datetime.fromisoformat(EXAMPLE['calculated_at'])
    components=[Component(p['component_id'],p['component_group_id'],p['sku'],p['role'],D(p['mass_kg']),p.get('socket'),p.get('memory_type'),p.get('power_w')) for p in EXAMPLE['parts']]
    offers=[Offer(p['offer_id'],p['component_id'],EXAMPLE['supplier'],D(p['unit_price_rub']),10,now-timedelta(hours=1)) for p in EXAMPLE['parts']]
    slots=[Slot(p['line_no'],p['quantity'],p['slot_group_id'],p['requested_component_id']) for p in EXAMPLE['parts']]
    resolved=resolve(slots,components,offers,now)
    values=calculate(resolved,PricingPolicy(**{k:D(v) for k,v in EXAMPLE['policy'].items()}))
    own=calculation()
    check('formulas_match_domain_and_bom',values['component_cost_rub']==own['components'] and values['cost_rub']==own['cost'] and values['price_rub']==own['price'] and values['component_mass_kg']==own['mass']==D('7.020') and values['mass_kg']==own['total_mass']==D('7.820'),{k:str(v) for k,v in values.items()})
    board=components[1]
    variants=[Offer(o['offer_id'],board.id if o['model']==EXAMPLE['parts'][1]['name'] else 'different-model',o['supplier'],D(o['price']),o['stock'],datetime.fromisoformat(o['observed_at'])) for o in EXAMPLE['board_offers']]
    selected=resolve([slots[1]],[board],variants,now)[0].offer.id
    check('offer_filter_matches_case_table',selected==EXAMPLE['board_offers'][0]['offer_id'] and all(o['model'] in table_text[29] and o['decision'] in table_text[29] for o in EXAMPLE['board_offers']),{'selected':'B-01','time':now.isoformat()})
    replacement=[dict(p) for p in EXAMPLE['parts']];replacement[1]['unit_price_rub']=EXAMPLE['replacement']['price'];new=calculation(replacement)
    check('replacement_trace_recalculated',new['components']==own['components']-D(EXAMPLE['parts'][1]['unit_price_rub'])+D(EXAMPLE['replacement']['price']) and new['cost']==new['components']+D(EXAMPLE['policy']['assembly_rub'])+D(EXAMPLE['policy']['packaging_rub']) and new['total_mass']==D('7.820') and ru(new['price']) in table_text[30] and 'DRAFT → READY' in table_text[30] and 'READY → STALE' in table_text[30],{k:str(v) for k,v in new.items()})
    screens=json.loads((SUBJECT/'Схемы/Курсовая/КР_Экранные_формы.omni').read_text('utf-8'))
    es={e['id']:e for e in screens['model']['elements']}
    def labels(sid):
        return '\n'.join(es[e['properties']['element']]['label'] for e in es.values() if e['kind']=='view' and e['properties']['diagram']==sid)
    check('price_sources_and_availability_explicit',all(p['price_basis']['url'].startswith('https://') and p['price_basis']['checked_on']=='2026-12-12' and p['price_basis']['status'] in table_text[28] and ru(p['unit_price_rub']) in table_text[28] for p in EXAMPLE['parts']) and 'нельзя выдавать за готовый заказ' in prose and 'не подтверждает наличие товаров' in prose)
    check('all_current_form_prices_match',all(ru(own[k],2)+' руб.' in labels('calculation') for k in ['components','cost','raw','price']) and ru(own['price'],2)+' руб.' in labels('card') and ru(own['price'])+' / '+ru(own['cost'])+' руб.' in labels('approval') and all(ru(p['unit_price_rub']) in labels('catalog') for p in EXAMPLE['parts']) and all(ru(own[k]) in prose for k in ['components','cost','price']) and all(ru(new[k]) in table_text[30] for k in ['components','cost','price']))
    check('eight_updated_forms_use_exact_models',all(all(p['screen_name'] in labels(sid) for p in EXAMPLE['parts']) for sid in ['catalog','composition','card']) and 'Цена ед., руб.' in labels('catalog') and '2 модуля' not in labels('catalog') and '× 2 = 32 ГБ' in labels('card'))
    check('forms_are_consecutive_workflow_states','DRAFT' in labels('images') and 'Требует контроля' in labels('approval') and 'после завершения проверок' in labels('card') and 'ACCEPTED' in labels('publication') and 'ожидает подтверждения' in labels('publication') and 'последовательным этапам' in prose)
    check('compatibility_rule_coverage',len(COMPATIBILITY)==10 and all(a in table_text[31] and b in table_text[31] and c in table_text[31] for a,b,c in COMPATIBILITY) and all(t in table_text[31] for t in ['B650/B850/X870','B760/Z790','PRIME B760-PLUS D4','DDR4','DDR5','BIOS','NVMe','microATX','156 мм','140 мм','180 мм','i5-13400F','5 В ARGB','12 В RGB']))
    schema=(SUBJECT/'База_данных/schema.sql').read_text('utf-8')
    check('implementation_limits_are_explicit','кроме state' in prose and 'не блокируют изменение revision_image' in prose and 'прикладной сервис' in prose and 'в текущих 71 полях' in prose.lower() and 'не выдаётся за полную проверку' in prose and 'сама вставка строки model_range_version этого не делает' in prose and 'BEFORE UPDATE ON ppois.card_revision' in schema)
    check('version_and_revision_changes_distinguished','исправление только описания или изображения' in prose and 'новой ревизией на прежней версии' in prose and 'Изменение состава, точного компонента либо выбранного предложения требует новой версии' in prose)
    check('historical_and_project_examples_separated','Исторический SQL-набор YK-PC-101/102' in prose and 'не изменён' in prose and '07.10.2026' in prose and 'условные учебные данные' in prose and 'Последняя цена отсутствующего товара' in prose and 'не является доступным предложением' in prose)
    db=json.loads((SUBJECT/'База_данных/Результаты_проверки.json').read_text('utf-8'))
    names=['component_group','supplier','component','configuration','card','offer','model_range_version','model_range_slot','card_revision','image','revision_image','publication_attempt']
    matched=[]
    for i,name in enumerate(names,16):
        actual=[(r.cells[0].text,r.cells[1].text) for r in tables[i].rows[1:]]
        expected=[(k,'NULL' if v is None else str(v)) for k,v in db['fixtures'][name][0].items()]
        matched.append(actual==expected)
    check('all_12_historical_record_tables_unchanged',all(matched) and all(sha(SUBJECT/'База_данных'/n)==v for n,v in db['source_sha256'].items()))
    check('sources_and_numbered_objects',len(tables)==32 and len(doc.element.xpath('.//m:oMath'))==6 and len([p for p in paragraphs if p.startswith('Рисунок ')])==42 and all(any(p.startswith(str(n)+'. ') for p in paragraphs) for n in range(1,17+len(EXAMPLE["sources"]))))
    failures=[k for k,v in checks.items() if not v['passed']]
    sections=[
      ('Введение, 1.1–1.3','Цель, границы проекта, четыре роли, точные модели и предложения; сравнение решений явно датировано.'),
      ('2.1','Восемь этапов, 16 задач, 37 рабочих и 70 человеко-дней согласованы с планом и диаграммой Ганта.'),
      ('2.2.1','Входы, управления, механизмы, результаты и обратная связь соответствуют проверенной IDEF0.'),
      ('2.2.2','BCE, кратности, две последовательности, условные ответы, деятельность, состояния и область SQL-защиты согласованы.'),
      ('2.2.3','48 классов, пять признаков, код C1-1-1-1-2-2 и отдельный SKU карточки; версия классификатора не смешана с версией состава.'),
      ('2.3–2.4.1','12 таблиц, 71 поле, 13 FK; полные ключи, виды ограничений и исторический SQL-протокол; изображения и полная аппаратная совместимость не объявлены обеспеченными триггерами.'),
      ('2.4.2','Все шесть формул, переменные и единицы, цена за модуль, BOX-комплект и встроенная графика; полный пример и ограничения мощности.'),
      ('2.4.3 и заключение','Разделены браузер/сервер, внутренние коды состояний/ответ API, READY/публикация; выводы не заявляют промышленное внедрение.'),
      ('Приложения 1–3','Подписи, сообщения, классификационные ветви, ключи и 71 атрибут сопоставлены с моделями.'),
      ('Приложения 4–5','Все 12 строк исторических примеров сохранены; новый состав, предложения и замена платы имеют собственные данные и расчёт, восемь макетов показывают разные этапы.'),
      ('Приложения 6–7','Алгоритмы, матрица каждой пары совместимости и диалоги соответствуют описанным входам, результатам и отказам.')
    ]
    report=SUBJECT/'КР_АлбахтинИВ.docx';pdf=report.with_suffix('.pdf')
    return dict(checked_at=datetime.now(timezone(timedelta(hours=3))).isoformat(timespec='seconds'),scope='Весь текст пояснительной записки, 32 таблицы, 42 подписи рисунков и 6 формул',checks=checks,failures=failures,semantic_review=[dict(section=a,review=b) for a,b in sections],reviewed_non_toc_paragraphs=len(paragraphs),interpretation='Формальные сверки дополняют прочтение всех разделов; произвольная семантическая непротиворечивость не объявляется автоматически доказанной.',database_new_execution=False,artifacts=[dict(path='4/ППОИС/'+f.name,sha256=sha(f)) for f in [report,pdf]],source_sha256={f.name:sha(f) for f in [Path(__file__),Path(__file__).with_name('coursework_example.json'),Path(__file__).with_name('coursework_examples.py')]})

if __name__=='__main__':
    result=audit();OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':len(result['checks']),'failures':result['failures']},ensure_ascii=False))
    raise SystemExit(bool(result['failures']))
