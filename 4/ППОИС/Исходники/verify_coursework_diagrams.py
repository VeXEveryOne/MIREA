"""Reproducible cross-model checks plus the record of diagram semantic review.

SQL metadata is the saved, hash-checked protocol. This does not claim a new
database run. Native syntax diagnostics are recorded by the companion .mts.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re

SUBJECT=Path(__file__).resolve().parents[1]
ROOT=SUBJECT.parents[1]
OUTPUT=Path(__file__).with_name('КР_проверка_смысла_диаграмм.json')
REVIEWS={
 'План-график':'Сверены 8 этапов, 16 вложенных задач, календарь, зависимости, исполнители и 70 человеко-дней. Семь дней запаса клиентской ветви не объявлены отдельной резервной задачей.',
 'IDEF0':'Проверка всех сторон подключения и ICOM-баланса сохранена в КР_проверка_IDEF0.json; изменения этого аудита не затрагивают IDEF0.',
 'UML Use Case':'Восемь целей внутри границы системы; четыре пользовательские роли и внешний Ozon снаружи. Дизайнер назначает порядок изображений, утверждение остаётся у директора.',
 'UML Class':'Сверены типы, видимость, операции, композиции и кратности. DRAFT допускает пустую версию; неразрешённые значения и внешний ID могут отсутствовать. Результат управляющей операции включает замечания; вычисляемые цена и масса соответствуют SQL-представлению.',
 'UML State Machine в редактируемых примитивах':'Одна сохранённая ревизия: начальный переход без события; DRAFT ожидает проверки; условия успеха/отказа альтернативны; READY отделено от публикации. Изменение создаёт новый объект, прежний становится STALE. Названия и entry/do/exit разделены.',
 'Дерево функций':'15 основных задач четырёх ролей и 4 служебные функции. Это иерархия функций, а не поток управления и не организационный штат.',
 'Структурная схема':'Вход проходит проверку сеанса и прав перед меню. Ввод проверяется перед обработкой команды; результат возвращается представлению. Прикладной сервис отделён от клиента; схема не объявлена UML Activity.',
 'UML Activity':'Ответственность задана дорожками; две альтернативы решения подписаны; параллельные расчёт и изображения объединяются join AND. Оба отказа возвращаются перед подготовкой состава. Публикация в этой модели заканчивается передачей ревизии.',
 'UML Class / BCE':'12 классов: 3 boundary, 3 control, 6 entity. Использование формы/контроллера/сущности показано зависимостями, предметные данные — ассоциациями с согласованными кратностями; ложные связи один-к-одному удалены.',
 'UML Sequence':'Цель команды соответствует сохранению/утверждению. Вызовы и ответы идут между соответствующими линиями жизни; ответы сопоставлены вызовам. Изменение и его ответ входят в opt с условием положительной проверки; вне opt возвращается результат либо замечания. Возврат самовызова может быть неявным.',
 'UML Communication':'Сохранены 9 сообщений. Условны и утверждение, и ответ на него; вложенность вызовов выражена через call и локальную последовательность. Каналы связывают фактических участников; сообщение не проходит напрямую от актёра к entity.',
 'UML Component':'Семь компонентов, зависимости направлены от использующего к используемому. Состав сохраняется через доступ к данным; каталог и контент также связаны с хранением. Это модель компонентов, не диаграмма физического размещения.',
 'UML Deployment':'Узлы, среды исполнения и артефакты различены и вложены по location. Клиент связан с приложением, приложение — с БД и Ozon; резервируются отдельно БД и изображения приложения. Протоколы и порты согласованы, фактическое промышленное развёртывание не заявляется.',
 'Функциональная структура ролей':'Четыре роли соответствуют функциям процесса: менеджер, разработчик, дизайнер, директор. Схема отражает ответственность и не выдаёт учебное допущение за штат компании.',
 'ER Chen':'12 сущностей и 13 связей согласованы с SQL. Слабые сущности имеют составную идентификацию; необязательные ссылки позиции имеют минимум 0. Названия состава ревизии, точной модели и выбора предложения уточнены без обращения смысла связи.',
 'ГОСТ 19.701-90 / алгоритм':'Начало/конец, данные, операции и решения имеют разные символы; альтернативы Да/Нет подписаны. Цикл изменяет индекс и сходится перед решением. Подбор учитывает суммарно выбранный остаток и актуальность; расчёт проверяет параметры и совместимость до формул.',
 'Структура классификационного кода':'Пять признаков имеют независимые позиции после версии C1. Все 48 кодов уникальны и проходят обратное декодирование; код класса не подменяет идентификатор карточки.',
 'ER Crow’s Foot':'Проверены все 71 поле и 13 связей: PK/FK/UQ, составные ключи, обязательность и кратности. Сплошная/пунктирная линия соответствует идентифицирующей/неидентифицирующей зависимости.',
 'Физическая модель / Crow’s Foot':'Физические типы, длины, точность, NN и ключи согласованы с SQL-каталогом; все 12 таблиц, 71 поле и 13 FK сохранены. Схема не подменяет таблицу CHECK и прикладную проверку аппаратной совместимости.',
 'Макет интерфейса':'Видна роль и её команды; данные и показатели сверены с примером карточки и формулами. DRAFT, READY и результат внешней попытки различены; ACCEPTED не объявлено подтверждённой публикацией. Это проектный макет, не свидетельство работы внешнего API.',
 'Иерархическая классификация':'Сверены уровни назначение → корпус → платформа → ОЗУ → SSD, 6 ветвей по 8 листьев, всего 48 классов. Обзор и детализации согласованы; связи обозначают иерархию, а не ход выполнения программы.',
 'Сценарий диалога':'Все задачи роли имеют действия, результат и отказ. Доступ к меню обусловлен успешным входом и проверкой роли; ошибка ввода остаётся в задаче, результат возвращает в меню, выход завершает сеанс. Схема не выдаётся за UML State Machine.',
}


def read(name): return json.loads((SUBJECT/name).read_text('utf-8'))
def elements(doc): return {e['id']:e for e in doc['model']['elements']}
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    # figure, editable model, sheet, PNG, notation/review family
    native='Схемы/Курсовая/'
    rows=[]
    def add(fig,model,sheet,png,family):rows.append(dict(figure=fig,model=model,sheet=sheet,png=png,family=family))
    add('1','Схемы/ПР6_Гант.omni','calendar','Схемы/01_ПР6_Гант_этапы_задачи.png','План-график')
    for fig,sid,number in [('2','Aminus0',1),('3','A0',2),('П1.1','A2',3)]:
        add(fig,native+'КР_IDEF0.omni',sid,native+['01_КР_IDEF0_A-0.png','02_КР_IDEF0_A0.png','03_КР_IDEF0_A2.png'][number-1],'IDEF0')
    for fig,model,sid,png,family in [
        ('4','КР_UML_анализ','use','14_КР_Варианты_использования','UML Use Case'),
        ('5','КР_UML_проектирование','classes','07_КР_Классы','UML Class'),
        ('6','КР_Состояния','states','09_КР_Состояния','UML State Machine в редактируемых примитивах'),
        ('11','КР_Клиент','functions','17_КР_Функции','Дерево функций'),
        ('12','КР_Клиент','structure','22_КР_Структура_клиента','Структурная схема'),
        ('П1.2','КР_UML_проектирование','activity','08_КР_Деятельность','UML Activity'),
        ('П1.3','КР_UML_анализ','analysis','04_КР_Анализ','UML Class / BCE'),
        ('П1.4','КР_UML_анализ','seq_range','05_КР_Последовательность_состава','UML Sequence'),
        ('П1.5','КР_UML_анализ','seq_approval','06_КР_Последовательность_утверждения','UML Sequence'),
        ('П1.6','КР_Кооперация','comm','13_КР_Кооперация','UML Communication'),
        ('П1.7','КР_Компоненты','components','15_КР_Компоненты','UML Component'),
        ('П1.8','КР_Развёртывание','deployment','16_КР_Развёртывание','UML Deployment'),
        ('П1.9','КР_Роли','roles','10_КР_Роли','Функциональная структура ролей'),
        ('П3.2','КР_Концептуальная_модель','conceptual_overview','23_КР_Концептуальная_модель','ER Chen'),
        ('П6.1','КР_Алгоритмы','selection','11_КР_Подбор','ГОСТ 19.701-90 / алгоритм'),
        ('П6.2','КР_Алгоритмы','calculation','12_КР_Расчёт','ГОСТ 19.701-90 / алгоритм'),
    ]:add(fig,native+model+'.omni',sid,native+png+'.png',family)
    for i,role,title in [(1,'manager','менеджера'),(2,'designer','дизайнера'),(3,'developer','разработчика'),(4,'director','директора')]:
        add(f'П7.{i}',native+'КР_Клиент.omni','dialog_'+role,native+f'{17+i:02}_КР_Диалог_{title}.png','Сценарий диалога')
    add('7','Схемы/ПР9_Классификация.omni','coding_print','Схемы/08_ПР9_Структура_кода.png','Структура классификационного кода')
    add('8','Схемы/ПР7_Полные_модели.omni','logical','Схемы/01_ПР7_Логическая_полная.png','ER Crow’s Foot')
    add('П3.1','Схемы/ПР7_Полные_модели.omni','physical','Схемы/02_ПР7_Физическая_полная.png','Физическая модель / Crow’s Foot')
    for fig,sid,number,name in [('9','catalog',1,'catalog'),('10','card',8,'card'),('П5.1','composition',2,'composition'),('П5.2','revision',3,'revision'),('П5.3','calculation',4,'calculation'),('П5.4','images',5,'images'),('П5.5','approval',6,'approval'),('П5.6','publication',7,'publication')]:
        add(fig,native+'КР_Экранные_формы.omni',sid,native+f'{23+number:02}_КР_Форма_{name}.png','Макет интерфейса')
    add('П2.1','Схемы/ПР9_Классификация.omni','overview','Схемы/01_ПР9_Дерево_обзор.png','Иерархическая классификация')
    for i,(purpose,case) in enumerate([(1,1),(1,2),(2,1),(2,2),(3,1),(3,2)],2):
        add(f'П2.{i}','Схемы/ПР9_Классификация.omni',f'class_{purpose}_{case}',f'Схемы/{i:02}_ПР9_Дерево_{purpose}_{case}.png','Иерархическая классификация')
    return rows


def audit():
    checks={}
    def check(name,value,detail=None):checks[name]=dict(passed=bool(value),detail=detail)
    rows=inventory();registry={r['label']:r for r in read('Исходники/КР_реестр_рисунков.json')}
    docs={name:read(name) for name in {r['model'] for r in rows}}
    check('coverage_42_figures_39_other_than_idef0',len(rows)==len(registry)==42 and {r['figure'] for r in rows}==set(registry) and sum(r['family']=='IDEF0' for r in rows)==3)
    check('editable_sheet_and_exact_embedded_export',all((SUBJECT/r['png']).exists() and any(e['kind']=='diagram' and e['id']==r['sheet'] for e in docs[r['model']]['model']['elements']) and sha(SUBJECT/r['png'])==registry[r['figure']]['sha256'] for r in rows))
    native='Схемы/Курсовая/'
    analysis=elements(docs[native+'КР_UML_анализ.omni']);design=elements(docs[native+'КР_UML_проектирование.omni'])
    check('bce_and_use_cases',Counter(e['properties'].get('role') for e in analysis.values() if e['kind']=='class')=={'boundary':3,'control':3,'entity':6} and len([e for e in analysis.values() if e['kind']=='usecase'])==8 and len([e for e in analysis.values() if e['kind']=='subject'])==8 and 'порядок изображений' in analysis['UC08']['label'])
    ends=lambda es,owner:{e['properties']['classifier']:(e['properties']['lower'],e['properties']['upper']) for e in es.values() if e['kind']=='end' and e['properties']['owner']==owner}
    expected={'Version_Slot':{'Version':('1','1'),'Slot':('0','*')},'Card_Revision':{'Card':('1','1'),'Revision':('0','*')},'Revision_Version':{'Revision':('0','*'),'Version':('1','1')},'Revision_Image':{'Revision':('0','*'),'Image':('0','*')},'Revision_Attempt':{'Revision':('1','1'),'Attempt':('0','*')}}
    check('domain_multiplicities_and_usage',all(ends(analysis,'a_'+name)==value and ends(design,'r_'+name)==value for name,value in expected.items()) and all(analysis['a_'+a+'_'+b]['kind']=='dependency' for a,b in [('FormRange','ControlRange'),('ControlRange','Version'),('FormCard','ControlCard'),('ControlCard','Revision'),('FormApproval','ControlApproval'),('ControlApproval','Revision')]))
    check('state_types_and_optional_task_id',design['Version_a3']['properties']['classifier']=='VersionState' and design['Attempt_a2']['properties']['classifier']=='AttemptState' and design['Attempt_a1']['properties']['lower']=='0' and {e['label'] for e in design.values() if e['properties'].get('owner')=='VersionState'}=={'DRAFT','CHECKED','FROZEN'} and {e['label'] for e in design.values() if e['properties'].get('owner')=='AttemptState'}=={'NEW','ACCEPTED','PUBLISHED','REJECTED','TEMP_ERROR','UNKNOWN'})
    check('controller_results_include_validation_findings',all(design[id]['properties']['classifier']=='CheckResult' for id in ('ControlRange_op1_return','ControlApproval_op1_return')))
    for sid in ('range','approval'):
        reply_ok=[]
        for i in [4,7,8,9]:
            reply=analysis[f'{sid}_m{i}']['properties'];call=analysis[reply['replyTo']]['properties']
            participant=lambda occurrence:analysis[occurrence]['properties']['lifeline']
            reply_ok.append(participant(reply['send'])==participant(call['receive']) and participant(reply['receive'])==participant(call['send']))
        conditional=all(analysis[f'{sid}_m{i}_{tail}']['properties']['owner']==sid+'_opt_operand' for i in (6,7) for tail in ('send','receive'))
        check('sequence_'+sid,all(reply_ok) and conditional and analysis[sid+'_opt_operand']['properties']['guard']=='проверка пройдена')
    comm=elements(docs[native+'КР_Кооперация.omni'])
    check('communication_conditional_reply_and_nested_calls',comm['approval_m6']['properties']['guard']==comm['approval_m7']['properties']['guard']=='проверка пройдена' and comm['approval_m2']['properties'].get('call')=='approval_m1' and all(comm[f'approval_m{i}']['properties'].get('call')=='approval_m2' for i in range(3,8)))
    flows=[e for e in design.values() if e['kind']=='controlFlow'];inc=Counter(e['properties']['to'] for e in flows);out=Counter(e['properties']['from'] for e in flows)
    check('activity_control_tokens',design['f15']['properties']['to']=='merge_compose' and 'merge_prepare' not in design and inc['fork']==1 and out['fork']==2 and inc['join']==2 and out['join']==1 and all(inc[e['id']]==1 and {f['properties'].get('guard') for f in flows if f['properties']['from']==e['id']}=={'да','нет'} for e in design.values() if e['kind']=='decision'))
    states=elements(docs[native+'КР_Состояния.omni']);schema=(SUBJECT/'База_данных/schema.sql').read_text('utf-8')
    check('state_machine_snapshot_semantics',not states['t1']['label'] and 'редакт' not in states['draft_action0']['label'] and 'показать снимок' in states['draft_action0']['label'] and states['t5']['properties']['from']=='ready' and states['t5']['properties']['to']=='stale' and 'REVISION_IMMUTABLE' in schema)
    alg=elements(docs[native+'КР_Алгоритмы.omni']);fs=[e for e in alg.values() if e['kind']=='flow']
    alg_layout=read('Схемы/Курсовая/КР_Алгоритмы.omni')['layout']
    # Two semantic paths share one geometric incoming stem at the loop:
    # initialization and the return merge above it, per GOST 19.701-90 4.2.3.
    check('flowchart_choices_and_loop_merge',all(sum(f['properties']['to']==e['id'] for f in fs)==(2 if e['id']=='selection_loop' else 1) and {f['label'] for f in fs if f['properties']['from']==e['id']}=={'Да','Нет'} for e in alg.values() if e['kind']=='decision') and alg_layout['edges']['v_selection_edge_423']['bends'][-1]=={'x':275,'y':545} and alg_layout['edges']['v_selection_edge_423']['to']['side']=='top' and 'selection_merge' not in alg and 'U(' in alg['selection_filter']['label'] and 'U += q' in alg['selection_next']['label'])
    check('flowchart_entry_and_exit_sides',all(e.get('to',{}).get('side') in {'top','left'} and e.get('from',{}).get('side') in {'bottom','right'} for e in alg_layout['edges'].values()))
    comp=elements(docs[native+'КР_Компоненты.omni']);dep=elements(docs[native+'КР_Развёртывание.omni'])
    check('components_persistence_and_deployment',comp['dep_range_data']['properties']=={'from':'range','to':'data'} and dep['app_backup']['properties']['to']==dep['db_backup']['properties']['to']=='backup' and all(any(e['kind']=='deployment' and e['properties']['artifact']==a for e in dep.values()) for a in ('client_files','server_files','sql_schema','backup_file')))
    client=elements(docs[native+'КР_Клиент.omni']);links=[e['properties'] for e in client.values() if e['kind']=='link']
    role_model=read('Исходники/practice10_model.json')
    check('client_tasks_and_navigation',sum(e['kind']=='block' and e['id'].startswith('function_') for e in client.values())==sum(len(r['tasks']) for r in role_model['roles'])==15 and any(e['from']=='session' and e['to']=='navigation' for e in links) and not any(e['from']=='auth' and e['to']=='navigation' for e in links) and all('Ошибка ввода' in client[f'dialog_{r}_navigation_note']['label'] for r in ('manager','designer','developer','director')))
    db=read('База_данных/Результаты_проверки.json');erd=elements(docs[native+'КР_Концептуальная_модель.omni']);fks=[f for f in db['key_catalog'] if f['contype']=='f'];columns={(c['table_name'],c['column_name']):c for c in db['columns']}
    erd_errors=[]
    for f in fks:
        p=erd['relation__'+f['conname']]['properties'];mandatory=all(columns[f['table_name'],c]['is_nullable']=='NO' for c in f['columns'])
        if (p['from'],p['to'],p['fromMin'],p['fromMax'],p['toMin'],p['toMax'])!=(f['parent_table'],f['table_name'],'1' if mandatory else '0','1','0','many'):erd_errors.append(f['conname'])
    check('erd_13_cardinalities_and_71_fields',not erd_errors and len([e for e in erd.values() if e['kind']=='attribute'])==len(columns)==71 and len(fks)==13,erd_errors)
    print_proof=read('Схемы/ПР7_Полные_модели_проверка.json')
    check('logical_physical_native_consistency',sha(SUBJECT/'Схемы/ПР7_Полные_модели.omni')==print_proof['models']['presentation'] and all(len(s['relations'])==13 and s['fieldCount']==71 and s['entityCount']==12 for s in print_proof['sheets']) and all(sha(SUBJECT/'База_данных'/name)==value for name,value in db['source_sha256'].items()))
    spec=importlib.util.spec_from_file_location('coursework_classifier',SUBJECT/'Классификация/classifier.py');classifier=importlib.util.module_from_spec(spec);spec.loader.exec_module(classifier)
    tree=docs['Схемы/ПР9_Классификация.omni'];leaf_labels={x for e in tree['model']['elements'] for x in re.findall(r'C1(?:-[123]){5}(?![-\d])',e['label'])}
    check('classifier_full_tree_48_classes',set(classifier.all_codes())==leaf_labels and len(leaf_labels)==48)
    def tree_ok(doc,sid):
        es=elements(doc);ls=[es[e['properties']['element']]['properties'] for e in es.values() if e['kind']=='view' and e['properties']['diagram']==sid and es[e['properties']['element']]['kind']=='link']
        ns={p[k] for p in ls for k in ('from','to')};indeg=Counter(p['to'] for p in ls);roots=ns-set(indeg)
        if len(roots)!=1 or any(n!=1 for n in indeg.values()):return False
        reached=set(roots)
        while True:
            enlarged=reached|{p['to'] for p in ls if p['from'] in reached}
            if enlarged==reached:return reached==ns and len(ls)==len(ns)-1
            reached=enlarged
    check('classification_function_and_role_trees',all(tree_ok(tree,sid) for sid in ['overview']+[f'class_{p}_{c}' for p in (1,2,3) for c in (1,2)]) and tree_ok(docs[native+'КР_Клиент.omni'],'functions') and tree_ok(docs[native+'КР_Роли.omni'],'roles'))
    plan=read('Планирование/План_разработки.json');days=[];day=date.fromisoformat(plan['start'])
    while len(days)<plan['duration_workdays']:
        if day.weekday()<5 and day!=date(2026,11,4):days.append(day.isoformat())
        day+=timedelta(days=1)
    tasks=[s for t in plan['tasks'] for s in t['subtasks']];task_index={t['code']:t for t in tasks}
    from fractions import Fraction
    usage=defaultdict(Fraction)
    for t in tasks:
        for role,effort in t['effort'].items():
            for d in range(t['start_day'],t['end_day']+1):usage[role,d]+=Fraction(effort,t['duration'])
    check('gantt_calendar_capacity_and_dependencies',len(tasks)==16 and days[-1]==plan['finish'] and sum(sum(t['effort'].values()) for t in tasks)==70 and max(usage.values())<=1 and all(t['start_date']==days[t['start_day']] and t['end_date']==days[t['end_day']] and t['duration']==t['end_day']-t['start_day']+1 and all(t['start_day']>task_index[a]['end_day'] for a in t['after']) for t in tasks),{'max_role_day_utilization':float(max(usage.values()))})
    screens=docs[native+'КР_Экранные_формы.omni'];screen_es=elements(screens)
    labels=lambda sid:' '.join(screen_es[e['properties']['element']]['label'] for e in screen_es.values() if e['kind']=='view' and e['properties']['diagram']==sid)
    check('eight_role_forms_and_publication_outcome',len([e for e in screen_es.values() if e['kind']=='diagram'])==8 and all(role in labels(sid) for sid,role in [('catalog','Разработчик'),('composition','Разработчик'),('revision','Менеджер'),('calculation','Менеджер'),('images','Дизайнер'),('approval','Генеральный директор'),('publication','Менеджер'),('card','Менеджер')]) and 'ACCEPTED' in labels('publication') and 'ожидает подтверждения' in labels('publication'))
    syntax_path=SUBJECT/'Исходники/КР_проверка_синтаксиса_моделей.json'
    syntax=json.loads(syntax_path.read_text('utf-8')) if syntax_path.exists() else None
    check('native_syntax_and_geometry_receipt_current',syntax is not None and syntax['passed'] and {r['file'] for r in syntax['models']}==set(docs) and all(sha(SUBJECT/r['file'])==r['sha256'] for r in syntax['models']) if syntax else False)
    for r in rows:
        r.update(title=registry[r['figure']]['title'],semantic_review=REVIEWS[r['family']],editable_model_sha256=sha(SUBJECT/r['model']),embedded_png_sha256=registry[r['figure']]['sha256'])
    return dict(checked_at=datetime.now(timezone(timedelta(hours=3))).isoformat(timespec='seconds'),
        scope='Все 42 рисунка; 39 вне ранее проверенной IDEF0: смысл, нотация, согласованность, редактируемость и включение в отчёт',
        standards=[{'title':'OMG UML 2.5.1','url':'https://www.omg.org/spec/UML/2.5.1/'},{'title':'ГОСТ 19.701-90, 3.2.2.4 и 4','url':'https://meganorm.ru/Data2/1/4294848/4294848992.htm'}],
        checks=checks,failures=[k for k,v in checks.items() if not v['passed']],figures=rows,
        interpretation='Формальные проверки поддерживают предметный просмотр; они не доказывают смысл модели автоматически. Деревья, структура и макеты не объявлены диаграммами UML.',
        database_verification='Сверка с сохранённым SQL-протоколом и текущими хэшами; новый SQL-прогон не заявляется.')


if __name__=='__main__':
    result=audit();OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':len(result['checks']),'failures':result['failures'],'figures':len(result['figures'])},ensure_ascii=False))
    raise SystemExit(1 if result['failures'] else 0)
