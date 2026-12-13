"""Audit IDEF0 ports, branch continuity and parent/child ICOM correspondence.

Semantic explanations below record the human review; geometry and balancing
are recalculated from the current source, not read from an earlier protocol.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SUBJECT = Path(__file__).resolve().parents[1]
SOURCE = SUBJECT / 'Схемы/Курсовая/КР_IDEF0_Интерфейсы.json'
MODEL = SOURCE.with_name('КР_IDEF0.omni')
OUTPUT = Path(__file__).with_name('КР_проверка_IDEF0.json')
REASONS = {
    'request': 'Зарегистрированный запрос перерабатывается в задание; это вход, а не неизменяемое правило.',
    'catalog': 'Характеристики, цены и остатки перерабатываются при выборе и сопоставлении; это данные входа.',
    'task': 'A1 создаёт задание; A21 на его основе выбирает корпус. Выбранный корпус не приписан выходу A1.',
    'order': 'Порядок регистрации и формирования задаёт условия выполнения, а не обрабатываемый состав.',
    'model_rangeRules': 'Правила выбора, замены, сопоставления и версионирования ограничивают операции A2.',
    'compatibility': 'Неизменяемые правила определяют допустимость состава при проверке A3.',
    'contentRules': 'Правила цены, массы и контента задают расчёт и оформление A4.',
    'marketplace': 'Требования Ozon определяют готовность и допустимость отправки в A5.',
    'manager': 'Менеджер и ИС выполняют регистрацию запроса; не являются входными данными.',
    'model_rangeMechanism': 'Разработчик, ИС и сервисы поставщиков выполняют обработку; данные сервисов отдельно показаны входом catalog.',
    'technician': 'Разработчик и ИС выполняют проверку совместимости.',
    'designer': 'Менеджер рассчитывает показатели, дизайнер готовит контент; ИС поддерживает обе работы A4.',
    'exchange': 'Генеральный директор проверяет и утверждает; менеджер и ИС с API выполняют публикацию.',
    'version': 'Сохранённая версия состава является результатом A25/A2 и данными для проверки A3.',
    'checked': 'Успешная проверка A3 создаёт проверенный состав для A4 и внешнего получателя; это не утверждение ревизии директором.',
    'feedback': 'A3 формирует требования устранить конкретные несовместимости. Они управляют повторным выбором A2; это не возвращаемый на переработку протокол. В A2 охвачены корпус, позиции, сопоставления и предложения.',
    'revision': 'Результаты A4 объединены в подготовленную ревизию, которую A5 проверяет, утверждает и отправляет.',
    'content': 'Рассчитанные цена, масса и созданный контент являются самостоятельными результатами A4.',
    'published': 'Подтверждённая публикация является результатом A5; принятие задачи API не приравнено к публикации.',
    'outcome': 'Состояние попытки публикации и замечания — результат A5, отдельно от подтверждённой публикации.',
    'Основа модельного ряда': 'Выбранный корпус и исходные параметры A21 перерабатываются в позиции A22.',
    'Состав модельного ряда': 'Позиции A22 служат данными для сопоставления A23.',
    'matched': 'A23 передаёт состав вместе с сопоставлениями товаров; структура состава не теряется.',
    'selected_offers': 'A24 передаёт состав с выбранными предложениями для сохранения версии A25.',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def on_segment(p, a, b):
    return ((a[0] == b[0] == p[0] and min(a[1],b[1]) <= p[1] <= max(a[1],b[1]))
            or (a[1] == b[1] == p[1] and min(a[0],b[0]) <= p[0] <= max(a[0],b[0])))


def port(sheet, p):
    for n in sheet['nodes']:
        x,y,w,h = (n[k] for k in ('x','y','w','h'))
        if p[0] == x and y < p[1] < y+h: return n['id'], 'I', p[1]
        if p[0] == x+w and y < p[1] < y+h: return n['id'], 'O', p[1]
        if p[1] == y and x < p[0] < x+w: return n['id'], 'C', p[0]
        if p[1] == y+h and x < p[0] < x+w: return n['id'], 'M', p[0]
    return None


def audit():
    data = json.loads(SOURCE.read_text('utf-8'))
    native = json.loads(MODEL.read_text('utf-8'))
    elements = {e['id']:e for e in native['model']['elements']}
    layout = native['layout']
    errors, records, balances = [], [], []
    serial = 0
    counts = {}
    for s in data['sheets']:
        incoming, outgoing = {n['id']:set() for n in s['nodes']}, set()
        sid = s['node'].replace('-','minus')
        for e in s['edges']:
            pts = e['points']
            start, end = port(s,pts[0]), port(s,pts[-1])
            boundary = re.fullmatch(r'[ICOM]\d+',e['id']) is not None
            native_id = f'{sid}_edge_{serial}'
            serial += 1
            is_bus = e['id'].startswith('M1_bus')
            if e['label'] not in REASONS: errors.append(f"Не описан смысл: {s['node']} {e['id']}")
            if start:
                outgoing.add(start[0])
                if start[1]!='O' or pts[1][0]<=pts[0][0]: errors.append(f"Неверный выход: {s['node']} {e['id']}")
            if end:
                incoming[end[0]].add(end[1])
                semantic_role=('C' if e['label'] in {'order','model_rangeRules','compatibility','contentRules','marketplace','feedback'}
                               else 'M' if e['label'] in {'manager','model_rangeMechanism','technician','designer','exchange'} else 'I')
                if end[1]!=semantic_role: errors.append(f"Смысл не соответствует роли: {s['node']} {e['id']} {end[1]} вместо {semantic_role}")
                dx,dy = pts[-1][0]-pts[-2][0], pts[-1][1]-pts[-2][1]
                if not ((end[1]=='I' and dx>0 and dy==0) or (end[1]=='C' and dy>0 and dx==0) or (end[1]=='M' and dy<0 and dx==0)):
                    errors.append(f"Неверная сторона/направление: {s['node']} {e['id']}")
            for idx,p,attachment in [(0,pts[0],start),(-1,pts[-1],end)]:
                if attachment or (boundary and ((e['id'][0]=='O') == (idx==-1))): continue
                if not any(other is not e and other['label']==e['label'] and any(on_segment(p,a,b) for a,b in zip(other['points'],other['points'][1:])) for other in s['edges']):
                    errors.append(f"Оборванная ветвь: {s['node']} {e['id']} {idx}")
            for a,b in zip(pts,pts[1:]):
                if a[0]!=b[0] and a[1]!=b[1]: errors.append(f"Косой сегмент: {s['node']} {e['id']}")
                for n in s['nodes']:
                    x,y,w,h=(n[k] for k in ('x','y','w','h'))
                    hit=(a[0]==b[0] and x<a[0]<x+w and max(a[1],b[1])>y and min(a[1],b[1])<y+h) or (a[1]==b[1] and y<a[1]<y+h and max(a[0],b[0])>x and min(a[0],b[0])<x+w)
                    if hit: errors.append(f"Линия проходит через блок: {s['node']} {e['id']} {n['id']}")
            # Check the emitted editable file, not just the input JSON.
            link=elements[native_id]
            if link['properties']['kind'] != ('association' if is_bus else 'directed'): errors.append(f'Наконечник {native_id}')
            bends=layout['edges']['v_'+native_id]['bends']
            expected=pts[1:-1] if len(pts)>2 else [[(pts[0][0]+pts[1][0])/2,(pts[0][1]+pts[1][1])/2]]
            if [[p['x'],p['y']] for p in bends] != expected: errors.append(f'Маршрут модели {native_id}')
            for tail,p in [('_a',pts[0]),('_b',pts[-1])]:
                n=layout['nodes']['v_'+native_id+tail]
                if [n['x']+.5,n['y']+.5]!=p: errors.append(f'Порт модели {native_id+tail}')
            if boundary and elements[native_id+'_icom']['label']!=e['id']: errors.append(f'ICOM модели {native_id}')
            if e['lines']:
                actual=elements[native_id+'_label']['label'].split()
                if actual!=' '.join(e['lines']).split(): errors.append(f'Подпись модели {native_id}')
            records.append(dict(sheet=s['node'],id=e['id'],label=' '.join(e['lines']) if e['lines'] else e['label'],
                                source=start[:2] if start else ('граница' if boundary else 'ветвь'),
                                target=end[:2] if end else ('граница' if boundary else 'ветвь'),
                                meaning=REASONS[e['label']]))
        for n in s['nodes']:
            if 'C' not in incoming[n['id']] or n['id'] not in outgoing: errors.append(f"Нет управления/выхода: {s['node']} {n['id']}")
        counts[s['node']]=dict(functions=len(s['nodes']),segments=len(s['edges']))
    for parent_name, box_id, child_name in [('A-0','A0','A0'),('A0','A2','A2')]:
        parent=next(s for s in data['sheets'] if s['node']==parent_name)
        child=next(s for s in data['sheets'] if s['node']==child_name)
        for role in 'ICOM':
            ports=[]
            for e in parent['edges']:
                p=port(parent,e['points'][0 if role=='O' else -1])
                if p and p[:2]==(box_id,role): ports.append((p[2],e['label']))
            ordered=[label for pos,label in sorted(ports)]
            coded=[next((e['label'] for e in child['edges'] if e['id']==f'{role}{i}'),None) for i in range(1,len(ordered)+1)]
            if ordered!=coded or ordered!=child['boundary'][role]: errors.append(f'Баланс {parent_name}/{box_id} → {child_name}: {role}')
            actual_codes={e['id'] for e in child['edges'] if re.fullmatch(role+r'\d+',e['id'])}
            if actual_codes!={f'{role}{i}' for i in range(1,len(ordered)+1)}: errors.append(f'Лишний/утраченный ICOM: {child_name}/{role}')
            balances.append(dict(parent=parent_name,box=box_id,child=child_name,role=role,connections={f'{role}{i+1}':x for i,x in enumerate(ordered)},passed=ordered==coded))
    a0=next(s for s in data['sheets'] if s['node']=='A0')
    feedback=next(e for e in a0['edges'] if e['label']=='feedback')
    if port(a0,feedback['points'][0])[:2]!=('A3','O') or port(a0,feedback['points'][-1])[:2]!=('A2','C') or min(p[1] for p in feedback['points'])>=302:
        errors.append('Неверная обратная связь A3 → A2')
    a2=next(s for s in data['sheets'] if s['node']=='A2')
    targets={port(a2,e['points'][-1])[:2] for e in a2['edges'] if e['label']=='feedback'}
    if targets!={('A21','C'),('A22','C'),('A23','C'),('A24','C')}: errors.append('Неполная область исправления состава')
    return dict(checked_at=datetime.now(timezone(timedelta(hours=3))).isoformat(timespec='seconds'),
                scope='Смысл всех IDEF0-связей; геометрия портов; баланс A-0/A0/A2; соответствие редактируемому файлу',
                standards=[dict(title='Р 50.1.028-2001, 5.2, 7.4, 8.1–8.2, 9.13',url='https://base.garant.ru/190266/')],
                semantic_review='Смысл проверен по функциям и ролям курсовой; пояснения не являются автоматическим доказательством предметной корректности.',
                counts=counts,errors=errors,passed=not errors,balances=balances,arrows=records,
                files=[dict(path=str(p.relative_to(SUBJECT)),sha256=sha(p)) for p in (SOURCE,MODEL)])


if __name__=='__main__':
    result=audit()
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('counts','passed','errors')},ensure_ascii=False))
    raise SystemExit(0 if result['passed'] else 1)
