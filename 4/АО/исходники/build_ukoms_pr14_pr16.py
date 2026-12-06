"""ПР14 и ПР15–16: учебные задания и развитие архитектуры Юкомс.

ПР14 продолжает ПР11–12, ПР15–16 продолжает ПР14. Предыдущие концепты и
представления сохраняются; новые учебные примеры явно отделены от Юкомс.
Все новые отношения подписаны и проверяются по матрице установленной Archi.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import xml.etree.ElementTree as ET

from build_ukoms_pr6_pr7 import BASE, XSI, uid, add_concepts, add_relations, add_view, write

REPO = BASE.parents[1]
PR14 = BASE / 'Юкомс_ПР14_АлбахтинИВ.archimate'
PR16 = BASE / 'Юкомс_ПР15-16_АлбахтинИВ.archimate'
NS = f'{{{XSI}}}type'


class Extension:
    def __init__(self, root):
        self.root = root
        self.folders = {f.get('type'): f for f in root.findall('folder')}
        self.links = {}
        self.new_views = []

    def concepts(self, specs, source):
        for key, typ, name in specs:
            folder = 'other' if typ == 'Junction' else 'technology'
            add_concepts(self.folders[folder], [(key, typ, name)])
            el = self.folders[folder].findall('element')[-1]
            ET.SubElement(el, 'documentation').text = source

    def relations(self, specs):
        for key, typ, src, dst, label, *access in specs:
            add_relations(self.folders['relations'], [(key, typ, src, dst)])
            el = self.folders['relations'].findall('element')[-1]
            el.set('name', label)
            if access:
                el.set('accessType', str(access[0]))
            self.links[key] = (typ, src, dst)

    def view(self, key, name, layout, links, doc, routes=None):
        add_view(self.folders['diagrams'], key, name, layout, links, self.links, routes)
        el = self.folders['diagrams'].findall('element')[-1]
        for c in el.iter('sourceConnection'):
            c.set('textPosition', '1')
        ET.SubElement(el, 'documentation').text = doc
        self.new_views.append({'id': el.get('id'), 'name': name,
                               'elements': len(layout), 'relations': len(links)})


def reference14(e):
    e.concepts([
        ('r14_event','TechnologyEvent','Обновление базы данных'),
        ('r14_process','TechnologyProcess','Репликация удалённых данных'),
        ('r14_service','TechnologyService','Репликация обновления базы данных'),
        ('r14_function','TechnologyFunction','Репликация базы данных'),
        ('r14_admin','TechnologyFunction','Администрирование репликации'),
        ('r14_local','TechnologyFunction','Обработка локальных обновлений'),
        ('r14_remote','TechnologyFunction','Обработка удалённых обновлений'),
        ('r14_status','TechnologyFunction','Отслеживание состояния репликации'),
    ], 'Учебное задание ПР14, слайд 11. Потоки идут ОТ администрирования к трём другим функциям, как указано в задании.')
    rels = [
        ('r14_start','TriggeringRelationship','r14_event','r14_process','Запускает'),
        ('r14_serve','ServingRelationship','r14_service','r14_process','Обслуживает'),
        ('r14_realize','RealizationRelationship','r14_function','r14_service','Реализует'),
        *[(f'r14_part_{s}','CompositionRelationship','r14_function',f'r14_{s}','Состоит из') for s in ['admin','local','remote','status']],
        ('r14_to_local','FlowRelationship','r14_admin','r14_local','Параметры локальной обработки'),
        ('r14_to_remote','FlowRelationship','r14_admin','r14_remote','Параметры удалённой обработки'),
        ('r14_to_status','FlowRelationship','r14_admin','r14_status','Параметры контроля состояния'),
    ]
    e.relations(rels)
    e.view('pr14_reference','04 — ПР14 — Задание по описанию',[
        ('r14_event',80,30,290,80),('r14_process',540,30,320,80),
        ('r14_service',540,240,320,80),('r14_function',540,450,320,80),
        ('r14_admin',40,700,300,80),('r14_local',500,700,300,80),
        ('r14_remote',960,700,300,80),('r14_status',1420,700,300,80),
    ],[r[0] for r in rels],
    'Практика 14.pdf, слайд 11. Выполнены все три пункта задания: событие и процесс; сервис и декомпозиция функции; три исходящих информационных потока администрирования.',
    {'r14_to_local':[(190,880),(650,880)],
     'r14_to_remote':[(190,980),(1110,980)],
     'r14_to_status':[(190,1080),(1570,1080)]})


def infrastructure14(e):
    e.concepts([
        ('u14_appnode','Node','Узел исполнения приложений ЮКОМС'),
        ('u14_dbnode','Node','Основной узел БД карточек'),
        ('u14_runtime','SystemSoftware','Среда исполнения приложений'),
        ('u14_dbms','SystemSoftware','СУБД карточек товаров'),
        ('u14_runtime_fn','TechnologyFunction','Исполнение сервисов карточек'),
        ('u14_data_fn','TechnologyFunction','Управление данными карточек'),
        ('u14_runtime_service','TechnologyService','Сервис исполнения приложений'),
        ('u14_data_service','TechnologyService','Сервис доступа к данным карточек'),
        ('u14_bundle','Artifact','ukoms-cards.zip'),
        ('u14_gateway_bundle','Artifact','ozon-gateway.zip'),
        ('u14_cards','Artifact','cards — таблица БД'),
        ('u14_components','Artifact','components — таблица БД'),
    ], 'ПР14, учебная проектная конфигурация Юкомс. Узлы и пакеты предложены для размещения существующих компонентов ПР10–12; это не утверждение о фактически установленном оборудовании. Артефакты cards и components — физические таблицы БД, не SQL-скрипты.')
    rels = [
        ('u14_app_runtime','CompositionRelationship','u14_appnode','u14_runtime','Состоит из'),
        ('u14_db_software','CompositionRelationship','u14_dbnode','u14_dbms','Состоит из'),
        ('u14_app_fn','AssignmentRelationship','u14_appnode','u14_runtime_fn','Выполняет'),
        ('u14_db_fn','AssignmentRelationship','u14_dbnode','u14_data_fn','Выполняет'),
        ('u14_runtime_realize','RealizationRelationship','u14_runtime_fn','u14_runtime_service','Реализует'),
        ('u14_data_realize','RealizationRelationship','u14_data_fn','u14_data_service','Реализует'),
        ('u14_runtime_card','ServingRelationship','u14_runtime_service','card_system','Обслуживает'),
        ('u14_runtime_gateway','ServingRelationship','u14_runtime_service','ozon_gateway','Обслуживает'),
        ('u14_data_card','ServingRelationship','u14_data_service','card_system','Обслуживает'),
        ('u14_host_bundle','AssignmentRelationship','u14_appnode','u14_bundle','Размещает пакет'),
        ('u14_host_gateway','AssignmentRelationship','u14_appnode','u14_gateway_bundle','Размещает пакет'),
        ('u14_host_cards','AssignmentRelationship','u14_dbnode','u14_cards','Размещает таблицу'),
        ('u14_host_components','AssignmentRelationship','u14_dbnode','u14_components','Размещает таблицу'),
        ('u14_bundle_card','RealizationRelationship','u14_bundle','card_system','Реализует компонент'),
        ('u14_bundle_gateway','RealizationRelationship','u14_gateway_bundle','ozon_gateway','Реализует компонент'),
        ('u14_cards_data','RealizationRelationship','u14_cards','card_record','Реализует объект данных'),
        ('u14_components_data','RealizationRelationship','u14_components','components_record','Реализует объект данных'),
        ('u14_access_cards','AccessRelationship','u14_data_fn','u14_cards','Читает и записывает',3),
        ('u14_access_components','AccessRelationship','u14_data_fn','u14_components','Читает и записывает',3),
    ]
    e.relations(rels)
    e.view('pr14_deployment','05 — ПР14 — Сервисы и артефакты ЮКОМС',[
        ('card_system',100,20,330,80),('ozon_gateway',650,20,330,80),
        ('u14_runtime_service',100,230,330,80),('u14_data_service',1120,230,330,80),
        ('u14_runtime_fn',100,440,330,80),('u14_data_fn',1120,440,330,80),
        ('u14_appnode',100,650,330,80),('u14_dbnode',1120,650,330,80),
        ('u14_runtime',100,870,330,80),('u14_dbms',1120,870,330,80),
        ('u14_bundle',100,1090,330,80),('u14_gateway_bundle',650,1090,330,80),
        ('u14_cards',1120,1090,330,80),('u14_components',1620,1090,330,80),
        ('card_record',1120,1340,330,80),('components_record',1620,1340,330,80),
    ],[r[0] for r in rels],
    'Технологический слой поддерживает существующие компоненты ЮКОМС и шлюза Ozon. Артефакты реализуют компоненты и объекты данных. Access явно имеет Read/Write; пакеты и таблицы размещены на узлах. СУБД и среда исполнения показаны отдельно от узлов.',
    {'u14_runtime_gateway':[(810,270),(810,150)],
     'u14_data_card':[(1500,270),(1500,150),(265,150)],
     'u14_host_bundle':[(40,690),(40,1050),(265,1050)],
     'u14_host_gateway':[(530,690),(530,1130)],
     'u14_host_cards':[(1050,690),(1050,1050),(1285,1050)],
     'u14_host_components':[(1990,690),(1990,1130)],
     'u14_bundle_card':[(10,1130),(10,60)],
     'u14_bundle_gateway':[(1000,1130),(1000,60)],
     'u14_access_cards':[(1550,480),(1550,1000),(1285,1000)],
     'u14_access_components':[(2050,480),(2050,1000),(1785,1000)]})


def replication14(e):
    e.concepts([
        ('u14_replica_node','Node','Резервный узел БД карточек'),
        ('u14_collaboration','TechnologyCollaboration','Контур репликации карточек'),
        ('u14_interaction','TechnologyInteraction','Согласование изменений узлами БД'),
        ('u14_changed','TechnologyEvent','Данные карточек обновлены'),
        ('u14_replicate','TechnologyProcess','Реплицировать данные карточек'),
        ('u14_rep_service','TechnologyService','Сервис репликации карточек'),
        ('u14_rep_function','TechnologyFunction','Репликация БД карточек'),
        ('u14_rep_admin','TechnologyFunction','Администрирование репликации карточек'),
        ('u14_rep_local','TechnologyFunction','Обработка локальных изменений'),
        ('u14_rep_remote','TechnologyFunction','Применение изменений на резервном узле'),
        ('u14_rep_status','TechnologyFunction','Контроль состояния репликации'),
        ('u14_rep_config','Artifact','replication.yml'),
        ('u14_replica','Artifact','cards_replica — таблица резервной БД'),
        ('u14_rep_log','Artifact','replication-status.log'),
    ], 'ПР14, развитие индивидуальной модели Юкомс. Репликация стартует после фиксации изменения карточек в основной БД. Резервный узел принимает изменения; журнал и настройки являются артефактами. Репликация повышает доступность, но не заменяет резервное копирование.')
    rels = [
        ('u14_collab_primary','AggregationRelationship','u14_collaboration','u14_dbnode','Объединяет'),
        ('u14_collab_replica','AggregationRelationship','u14_collaboration','u14_replica_node','Объединяет'),
        ('u14_collab_work','AssignmentRelationship','u14_collaboration','u14_interaction','Выполняет совместно'),
        ('u14_interaction_service','RealizationRelationship','u14_interaction','u14_rep_service','Реализует'),
        ('u14_changed_start','TriggeringRelationship','u14_changed','u14_replicate','Запускает'),
        ('u14_rep_serve','ServingRelationship','u14_rep_service','u14_replicate','Обслуживает'),
        ('u14_rep_realize','RealizationRelationship','u14_rep_function','u14_rep_service','Реализует'),
        ('u14_primary_runs','AssignmentRelationship','u14_dbnode','u14_rep_function','Выполняет'),
        *[(f'u14_rep_part_{k}','CompositionRelationship','u14_rep_function',f'u14_rep_{k}','Состоит из') for k in ['admin','local','remote','status']],
        ('u14_admin_local','FlowRelationship','u14_rep_admin','u14_rep_local','Параметры локальной обработки'),
        ('u14_admin_remote','FlowRelationship','u14_rep_admin','u14_rep_remote','Правила применения изменений'),
        ('u14_admin_status','FlowRelationship','u14_rep_admin','u14_rep_status','Параметры контроля'),
        ('u14_local_read','AccessRelationship','u14_rep_local','u14_cards','Читает изменения',1),
        ('u14_remote_write','AccessRelationship','u14_rep_remote','u14_replica','Записывает изменения',0),
        ('u14_admin_config','AccessRelationship','u14_rep_admin','u14_rep_config','Читает и записывает',3),
        ('u14_status_log','AccessRelationship','u14_rep_status','u14_rep_log','Записывает журнал',0),
        ('u14_replica_host','AssignmentRelationship','u14_replica_node','u14_replica','Размещает реплику'),
    ]
    e.relations(rels)
    e.view('pr14_replication','06 — ПР14 — Репликация данных ЮКОМС',[
        ('u14_dbnode',30,20,310,80),('u14_collaboration',620,20,330,80),('u14_replica_node',1340,20,330,80),
        ('u14_interaction',620,220,330,80),
        ('u14_changed',30,430,310,80),('u14_replicate',470,430,330,80),('u14_rep_service',970,430,330,80),
        ('u14_rep_function',620,660,330,80),
        ('u14_rep_admin',30,900,310,90),('u14_rep_local',490,900,310,90),
        ('u14_rep_remote',970,900,310,90),('u14_rep_status',1450,900,310,90),
        ('u14_rep_config',30,1590,310,80),('u14_cards',490,1590,310,80),
        ('u14_replica',970,1590,310,80),('u14_rep_log',1450,1590,310,80),
    ],[r[0] for r in rels],
    'Индивидуальный вариант ПР14. Коллаборация двух узлов выполняет технологическое взаимодействие. Функция репликации декомпозирована; все три потока исходят из администрирования. Артефакты настройки, основной таблицы, реплики и журнала связаны явными режимами Access.',
    {'u14_primary_runs':[(380,60),(380,700)],
     'u14_replica_host':[(1890,60),(1890,1730),(1125,1730)],
     'u14_admin_local':[(185,1070),(645,1070)],
     'u14_admin_remote':[(185,1160),(1125,1160)],
     'u14_admin_status':[(185,1250),(1605,1250)]})


def reference16(e):
    e.concepts([
        ('r16_factory','Facility','Производственный центр — завод'),
        ('r16_national','Facility','Национальный центр дистрибуции'),
        ('r16_local','Facility','Местная оптовая база'),
        ('r16_assembly','Equipment','Сборочная линия'),
        ('r16_board','Material','Собранная печатная плата'),
        ('r16_antenna','Material','Внутренняя антенна'),
        ('r16_case','Material','Пластиковый корпус'),
        ('r16_product','Material','Автомобильное устройство'),
        ('r16_global_net','DistributionNetwork','Международная доставка'),
        ('r16_local_net','DistributionNetwork','Локальная доставка'),
        ('r16_path','Path','Интермодальная перевозка'),
        ('r16_and','Junction',''),
    ], 'Учебная схема с последнего слайда Практика 15-16.pdf. Сети совместно реализуют логический путь через AND-соединитель. Направление Access определяется чтением или записью; сооружения хранят готовое устройство.')
    rels = [
        ('r16_install','AssignmentRelationship','r16_factory','r16_assembly','Размещает оборудование'),
        *[(f'r16_read_{k}','AccessRelationship','r16_assembly',f'r16_{k}','Использует',1) for k in ['board','antenna','case']],
        ('r16_make','AccessRelationship','r16_assembly','r16_product','Создаёт изделие',0),
        ('r16_national_store','AccessRelationship','r16_national','r16_product','Хранит изделие',1),
        ('r16_local_store','AccessRelationship','r16_local','r16_product','Хранит изделие',1),
        ('r16_connect1','AssociationRelationship','r16_factory','r16_global_net','Соединяет'),
        ('r16_connect2','AssociationRelationship','r16_global_net','r16_national','Соединяет'),
        ('r16_connect3','AssociationRelationship','r16_national','r16_local_net','Соединяет'),
        ('r16_connect4','AssociationRelationship','r16_local_net','r16_local','Соединяет'),
        ('r16_realize1','RealizationRelationship','r16_global_net','r16_and','Реализует'),
        ('r16_realize2','RealizationRelationship','r16_local_net','r16_and','Реализует'),
        ('r16_realize_path','RealizationRelationship','r16_and','r16_path','Совместно реализуют путь'),
    ]
    e.relations(rels)
    e.view('pr16_reference','07 — ПР15–16 — Физические элементы по образцу',[
        ('r16_path',1200,20,310,80),('r16_and',1345,240,20,20),
        ('r16_factory',500,440,310,90),('r16_global_net',1000,440,310,90),
        ('r16_national',1600,440,310,90),('r16_local_net',2200,440,310,90),
        ('r16_board',20,680,300,80),('r16_antenna',20,900,300,80),('r16_case',20,1120,300,80),
        ('r16_assembly',500,900,310,90),('r16_product',1500,900,310,90),('r16_local',2200,900,310,90),
    ],[r[0] for r in rels],
    'Учебный пример со слайда 11. Показаны все четыре физических типа: Equipment, Facility, Distribution Network и Material; логический путь Path реализован двумя сетями через AND. Все линии снабжены подписями.',
    {'r16_realize2':[(2355,250)],
     'r16_national_store':[(1755,760),(1655,760)]})


def physical16(e):
    e.concepts([
        ('u16_workshop','Facility','Сборочный участок ЮКОМС'),
        ('u16_warehouse','Facility','Склад готовых ПК ЮКОМС'),
        ('u16_ozon_warehouse','Facility','Склад приёмки Ozon'),
        ('u16_assembly','Equipment','Сборочный стенд ПК'),
        ('u16_testbench','Equipment','Испытательный стенд ПК'),
        ('u16_packbench','Equipment','Упаковочный стол'),
        ('u16_inside','DistributionNetwork','Внутренняя транспортная сеть ЮКОМС'),
        ('u16_delivery','DistributionNetwork','Транспортная сеть доставки в Ozon'),
        ('u16_path','Path','Маршрут поставки ПК на склад Ozon'),
        ('u16_set','Material','Комплект комплектующих ПК'),
        ('u16_board','Material','Материнская плата и процессор'),
        ('u16_storage','Material','Память и накопители'),
        ('u16_case','Material','Корпус и блок питания'),
        ('u16_pc','Material','Собранный ПК'),
        ('u16_packed','Material','Упакованный ПК'),
        ('u16_build','TechnologyProcess','Собрать ПК'),
        ('u16_test','TechnologyProcess','Проверить работоспособность ПК'),
        ('u16_pack','TechnologyProcess','Упаковать ПК'),
    ], 'ПР15–16, учебное расширение Юкомс: сборка, проверка, упаковка и поставка ПК по схеме поставки со склада продавца на склад Ozon. Названия сооружений и оборудования — проектные роли объектов; фактические адреса и владение инфраструктурой не предполагаются. Используются технологические процессы, поскольку отдельного физического типа поведения в ArchiMate нет.')
    rels = [
        ('u16_place_assembly','AssignmentRelationship','u16_workshop','u16_assembly','Размещает оборудование'),
        ('u16_place_test','AssignmentRelationship','u16_workshop','u16_testbench','Размещает оборудование'),
        ('u16_place_pack','AssignmentRelationship','u16_warehouse','u16_packbench','Размещает оборудование'),
        ('u16_runs_assembly','AssignmentRelationship','u16_assembly','u16_build','Выполняет'),
        ('u16_runs_test','AssignmentRelationship','u16_testbench','u16_test','Выполняет'),
        ('u16_runs_pack','AssignmentRelationship','u16_packbench','u16_pack','Выполняет'),
        ('u16_build_test','TriggeringRelationship','u16_build','u16_test','Запускает'),
        ('u16_test_pack','TriggeringRelationship','u16_test','u16_pack','После успешной проверки'),
        *[(f'u16_set_{k}','CompositionRelationship','u16_set',f'u16_{k}','Состоит из') for k in ['board','storage','case']],
        ('u16_build_read','AccessRelationship','u16_build','u16_set','Использует комплектующие',1),
        ('u16_build_write','AccessRelationship','u16_build','u16_pc','Создаёт ПК',0),
        ('u16_test_rw','AccessRelationship','u16_test','u16_pc','Использует и испытывает',3),
        ('u16_pack_read','AccessRelationship','u16_pack','u16_pc','Использует ПК',1),
        ('u16_pack_write','AccessRelationship','u16_pack','u16_packed','Создаёт упаковку ПК',0),
        ('u16_own_store','AccessRelationship','u16_warehouse','u16_packed','Хранит готовые ПК',1),
        ('u16_ozon_store','AccessRelationship','u16_ozon_warehouse','u16_packed','Принимает и хранит ПК',1),
        ('u16_topology1','AssociationRelationship','u16_workshop','u16_inside','Соединяет'),
        ('u16_topology2','AssociationRelationship','u16_inside','u16_warehouse','Соединяет'),
        ('u16_topology3','AssociationRelationship','u16_warehouse','u16_delivery','Соединяет'),
        ('u16_topology4','AssociationRelationship','u16_delivery','u16_ozon_warehouse','Соединяет'),
        ('u16_inside_path','RealizationRelationship','u16_inside','u16_path','Реализует участок пути'),
        ('u16_delivery_path','RealizationRelationship','u16_delivery','u16_path','Реализует участок пути'),
        ('u16_production_place','ServingRelationship','u16_workshop','production','Предоставляет площадку'),
        ('u16_info_describes','AssociationRelationship','components','u16_set','Описывает состав'),
    ]
    e.relations(rels)
    e.view('pr16_ukoms','08 — ПР15–16 — Сборка и поставка ПК ЮКОМС',[
        ('production',30,20,300,80),('u16_path',950,20,350,80),
        ('u16_workshop',30,250,300,90),('u16_inside',500,250,300,90),
        ('u16_warehouse',1030,250,300,90),('u16_delivery',1540,250,300,90),
        ('u16_ozon_warehouse',2070,250,300,90),
        ('u16_assembly',30,510,300,80),('u16_testbench',500,510,300,80),('u16_packbench',1030,510,300,80),
        ('u16_build',30,760,300,80),('u16_test',500,760,300,80),('u16_pack',1030,760,300,80),
        ('u16_set',30,1040,300,80),('u16_pc',610,1040,300,80),('u16_packed',1540,1040,300,80),
        ('u16_board',30,1320,300,80),('u16_storage',500,1320,300,80),('u16_case',970,1320,300,80),
        ('components',30,1560,300,80),
    ],[r[0] for r in rels],
    'Индивидуальный вариант ПР15–16: основной успешный сценарий сборки и поставки ПК на склад Ozon. Три технологических процесса назначены оборудованию; материальные входы и выходы заданы Access. Сети реализуют участки логического маршрута. Связи с существующими производственным участком и сведениями о комплектующих сохраняют преемственность с бизнес-слоем.',
    {'u16_place_test':[(180,420),(650,420)],
     'u16_inside_path':[(650,160),(1125,160)],
     'u16_delivery_path':[(1690,130),(1125,130)],
     'u16_build_write':[(430,800),(430,980),(760,980)],
     'u16_pack_read':[(1180,940),(930,940),(930,1080)],
     'u16_pack_write':[(1390,800),(1690,800)],
     'u16_own_store':[(1390,295),(1390,670),(1930,670),(1930,1080)],
     'u16_ozon_store':[(2220,1080)],
     'u16_set_case':[(180,1210),(1120,1210)],
     'u16_info_describes':[(10,1600),(10,1080)]})


def validate(root, new_ids):
    paths=list((REPO/'.cache/ao_labels/archi/Archi/plugins').glob('com.archimatetool.model_*/model/relationships.xml'))
    if not paths:raise FileNotFoundError('Archi 3.2 relationship matrix is required for verification')
    matrix=ET.parse(paths[0]).getroot()
    allowed={(s.get('concept'),t.get('concept')):t.get('relations','') for s in matrix for t in s}
    codes={'CompositionRelationship':'c','AggregationRelationship':'g','AssignmentRelationship':'i',
           'RealizationRelationship':'r','ServingRelationship':'v','AccessRelationship':'a',
           'TriggeringRelationship':'t','FlowRelationship':'f','AssociationRelationship':'o'}
    els=root.findall('.//element');byid={x.get('id'):x for x in els}
    assert len(byid)==len(els),'Duplicate semantic IDs'
    errors=[]
    for r in els:
        typ=r.get(NS,'').split(':')[-1]
        if typ not in codes or r.get('id') not in new_ids:continue
        src,dst=byid[r.get('source')],byid[r.get('target')]
        st,dt=src.get(NS).split(':')[-1],dst.get(NS).split(':')[-1]
        if codes[typ] not in allowed.get((st,dt),''):errors.append((r.get('name'),st,typ,dt))
        assert r.get('name'),'Unlabelled new relationship'
        if typ=='AccessRelationship':assert r.get('accessType') in ['0','1','3']
    assert not errors,errors
    allids=[x.get('id') for x in root.iter() if x.get('id')]
    assert len(set(allids))==len(allids),'Duplicate visual IDs'
    for view in root.findall('./folder[@type="diagrams"]/element'):
        nodes={n.get('id'):n for n in view.iter('child')}
        for c in view.iter('sourceConnection'):
            assert c.get('source') in nodes and c.get('target') in nodes
            assert c.get('archimateRelationship') in byid
    return {'new_relations_checked':len(new_ids),'matrix_version':matrix.get('version')}


def main():
    root=ET.parse(BASE/'Юкомс_ПР11_АлбахтинИВ.archimate').getroot()
    baseline=deepcopy(root)
    root.set('id',uid('model','pr14'));root.set('name','ООО «Юкомс» — ПР14: технологическое поведение и артефакты — Албахтин И.В.')
    e=Extension(root);reference14(e);infrastructure14(e);replication14(e)
    ids14={uid('relation',k) for k in e.links}
    qa14=validate(root,ids14)
    # Previously completed concepts, relationships and views must remain intact.
    current={x.get('id'):ET.tostring(x) for x in root.findall('.//element')}
    for x in baseline.findall('.//element'):assert current[x.get('id')]==ET.tostring(x)
    write(root,PR14)
    views14=e.new_views[:]
    root16=deepcopy(root);root16.set('id',uid('model','pr15-16'))
    root16.set('name','ООО «Юкомс» — ПР15–16: физическая архитектура — Албахтин И.В.')
    p=Extension(root16);reference16(p);physical16(p)
    qa16=validate(root16,ids14|{uid('relation',k) for k in p.links})
    write(root16,PR16)
    cache=REPO/'.cache/ao_pr14_16';cache.mkdir(parents=True,exist_ok=True)
    manifest={'pr14':{'model':str(PR14),'views':views14,'qa':qa14},
              'pr16':{'model':str(PR16),'views':p.new_views,'qa':qa16}}
    (cache/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(manifest,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
