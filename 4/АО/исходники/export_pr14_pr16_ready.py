"""Отдельные схемы выполнения практик из предоставленного каталога «Готовые».

ПР14 экспортируется из рабочей копии готовой модели с исправленными потоками
по условию задания. Для ПР15–16 используются полные штатные экспорты,
вложенные в исходные PDF. Исходные работы не изменяются.
"""
from pathlib import Path
import json
import subprocess
import shutil
import re
import xml.etree.ElementTree as ET
from build_ukoms_pr6_pr7 import uid
from pypdf import PdfReader
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE = Path(__file__).resolve().parents[1]
READY = BASE / 'Готовые'
CACHE = BASE.parents[1] / '.cache/ao_ready_pr14_pr16'

SPECS = {
    'ПР14': [
        ('Практика 14/ПР14_ПолозковаПА.pdf', 5,
         '01_Технологические_функции.png', 'Технологические функции и сервисы'),
        ('Практика 14/ПР14_ПолозковаПА.pdf', 2,
         '02_Репликация_БД.png', 'Задание: репликация базы данных'),
        ('Практика 14/ПР14_ПолозковаПА.pdf', 4,
         '03_Физические_элементы.png', 'Задание 2: физические элементы'),
    ],
    'ПР15-16': [
        ('Практика 15/15ПР.pdf', 2,
         '01_ПР15_Архитектура_закупок.png', 'ПР15. Поддержка закупочной деятельности'),
        ('Практика 16/16ПР_ПолозковаПА.pdf', 2,
         '02_ПР16_Архитектура_закупок.png', 'ПР16. Поддержка закупочной деятельности'),
    ],
}


def prepare_pr14():
    original = READY / 'Практика 14/ПР14_ПолозковаПА.archimate'
    root = ET.parse(original).getroot()
    ns = '{http://www.w3.org/2001/XMLSchema-instance}type'
    root.set('id', uid('model', 'ready_pr14_corrected'))
    root.set('name', 'ПР14 - выполнение по готовому образцу')
    ET.SubElement(root, 'documentation').text = (
        'Основа: Готовые/Практика 14/ПР14_ПолозковаПА.archimate. '
        'В рабочей копии исправлены опечатки и три Flow: от администрирования '
        'к другим функциям, согласно Практика 14.pdf, слайд 11. '
        'Состав и вложенность готовых представлений сохранены.')
    flows = {}
    byid = {el.get('id'): el for el in root.findall('.//element')}
    for el in byid.values():
        if el.get('name'):
            name = el.get('name').replace('фунцкия', 'функция').replace('объявлений', 'обновлений').replace('антена', 'антенна')
            if name.startswith('Локальная доставка'):
                name = name.replace('Распределительный центр', 'Распределительная сеть')
            name = re.sub(r'\s*\([^)]*\)$', '', name)
            el.set('name', name)
        if el.get(ns) == 'archimate:FlowRelationship':
            old_source, old_target = el.get('source'), el.get('target')
            el.set('source', old_target)
            el.set('target', old_source)
            target_name = byid[old_source].get('name')
            label = ('Параметры локальной обработки' if 'локальных' in target_name else
                     'Параметры удалённой обработки' if 'удалённых' in target_name else
                     'Параметры контроля состояния')
            el.set('name', label)
            flows[el.get('id')] = label
    assert len(flows) == 3
    for view in root.findall('./folder[@type="diagrams"]/element'):
        nodes = {n.get('id'): n for n in view.iter('child')}
        parents = {c: p for p in view.iter() for c in p}
        for connection in list(view.iter('sourceConnection')):
            relation_id = connection.get('archimateRelationship')
            if relation_id not in flows:
                continue
            old_source, old_target = connection.get('source'), connection.get('target')
            parents[connection].remove(connection)
            connection.set('source', old_target)
            connection.set('target', old_source)
            for feature in list(connection.findall('feature')):
                if feature.get('name') == 'labelExpression':
                    connection.remove(feature)
            for bendpoint in list(connection.findall('bendpoint')):
                connection.remove(bendpoint)
            words = flows[relation_id].split()
            ET.SubElement(connection, 'feature', name='labelExpression', value='\n'.join(words))
            connection.set('textPosition', '1')
            nodes[old_target].append(connection)
        for node in nodes.values():
            node.attrib.pop('targetConnections', None)
        incoming = {key: [] for key in nodes}
        for connection in view.iter('sourceConnection'):
            incoming[connection.get('target')].append(connection.get('id'))
        for key, ids in incoming.items():
            if ids:
                nodes[key].set('targetConnections', ' '.join(ids))
    model = BASE / 'ПР14_Выполнение_практики.archimate'
    ET.register_namespace('xsi', 'http://www.w3.org/2001/XMLSchema-instance')
    ET.register_namespace('archimate', 'http://www.archimatetool.com/archimate')
    ET.indent(root)
    ET.ElementTree(root).write(model, encoding='utf-8', xml_declaration=True)
    archi = BASE.parents[1] / '.cache/ao_labels/archi/Archi/Archi.exe'
    cmd = [str(archi), '-application', 'com.archimatetool.commandline.app', '-consoleLog', '-nosplash',
           '-data', str(CACHE / 'workspace'), '--loadModel', str(model),
           '--html.createReport', str(CACHE / 'native')]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    (CACHE / 'native_export.log').write_text(result.stdout + result.stderr, encoding='utf8')
    if result.returncode or 'Report generated!' not in result.stdout:
        raise RuntimeError(result.stdout + result.stderr)
    images = []
    for view in root.findall('./folder[@type="diagrams"]/element'):
        matches = list((CACHE / 'native').glob('id-*/images/' + view.get('id') + '.png'))
        assert len(matches) == 1
        images.append(matches[0])
    return images


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    pdfmetrics.registerFont(TTFont('AO', 'C:/Windows/Fonts/times.ttf'))
    pdfmetrics.registerFont(TTFont('AO-B', 'C:/Windows/Fonts/timesbd.ttf'))
    native_pr14 = prepare_pr14()
    manifest = {}
    for practice, specs in SPECS.items():
        target = BASE / f'{practice} - Выполнение практики.pdf'
        illustrations = BASE / 'иллюстрации' / ('Выполнение_' + practice)
        illustrations.mkdir(parents=True, exist_ok=True)
        output = canvas.Canvas(str(target))
        output.setTitle(practice + ' - выполнение практики по готовым материалам')
        output.setSubject('Учебные примеры из каталога Готовые. Исходные диаграммы сохранены полностью.')
        records = []
        for index, (relative, page_index, file_name, title) in enumerate(specs, 1):
            source = READY / relative
            page = PdfReader(source).pages[page_index]
            image = illustrations / file_name
            if practice == 'ПР14':
                shutil.copyfile(native_pr14[index - 1], image)
            else:
                diagram = max(page.images, key=lambda x: x.image.width * x.image.height)
                image.write_bytes(diagram.data)
            with Image.open(image) as im:
                iw, ih = im.size
            scale = 1 if practice == 'ПР14' else .65
            margin, heading, footer = 24, 56, 32
            w, h = iw * scale + 2 * margin, ih * scale + 2 * margin + heading + footer
            output.setPageSize((w, h))
            output.setFont('AO-B', 17)
            output.drawString(margin, h - margin - 17, practice + ' - выполнение практики')
            output.setFont('AO', 12)
            output.drawString(margin, h - margin - 36, title)
            output.drawImage(str(image), margin, margin + footer, width=iw * scale, height=ih * scale)
            output.setFont('AO', 10)
            output.drawString(margin, margin + 12, f'Источник: Готовые/{relative}, страница {page_index + 1}.')
            detail = ('По готовой модели: сокращены имена; исправлены опечатки и три Flow согласно заданию.'
                      if practice == 'ПР14' else
                      'Схема из готовой работы; содержимое и обозначения сохранены без изменений.')
            output.drawString(margin, margin, detail)
            output.drawRightString(w - margin, margin, f'{index} / {len(specs)}')
            output.showPage()
            records.append({'source': str(source), 'page': page_index + 1,
                            'image': str(image), 'image_size': [iw, ih]})
        output.save()
        assert len(PdfReader(target).pages) == len(specs)
        manifest[practice] = {'pdf': str(target), 'pages': records}
        print(target, 'PAGES', len(specs))
    (CACHE / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
