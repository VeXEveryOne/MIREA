"""Native Archi images and one diagram per PDF page for ПР14 and ПР15–16.

Run build_ukoms_pr14_pr16.py first. Set --archi when Archi is installed elsewhere.
Only the newly added views are published; existing views remain in the models.
"""
from pathlib import Path
import argparse
import csv
import json
import shutil
import subprocess
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE=Path(__file__).resolve().parents[1]
REPO=BASE.parents[1]
CACHE=REPO/'.cache/ao_pr14_16'

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--archi',type=Path,default=REPO/'.cache/ao_labels/archi/Archi/Archi.exe')
    a=ap.parse_args()
    if not a.archi.is_file():raise FileNotFoundError('Specify Archi with --archi')
    manifest=json.loads((CACHE/'manifest.json').read_text(encoding='utf8'))
    pdfmetrics.registerFont(TTFont('AO','C:/Windows/Fonts/times.ttf'))
    pdfmetrics.registerFont(TTFont('AO-B','C:/Windows/Fonts/timesbd.ttf'))
    filenames={
        'pr14':['01_Задание_Репликация_БД.png','02_Юкомс_Сервисы_и_артефакты.png','03_Юкомс_Репликация_данных.png'],
        'pr16':['01_Физические_элементы_по_образцу.png','02_Юкомс_Сборка_и_поставка_ПК.png'],
    }
    exported={}
    for key,record in manifest.items():
        task_cache=CACHE/key;task_cache.mkdir(parents=True,exist_ok=True)
        cmd=[str(a.archi),'-application','com.archimatetool.commandline.app','-consoleLog','-nosplash',
             '-data',str(task_cache/'workspace'),'--loadModel',record['model'],
             '--html.createReport',str(task_cache/'html'),'--csv.export',str(task_cache/'csv')]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=180,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        (task_cache/'native_export.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf8')
        if r.returncode or 'Report generated!' not in r.stdout:raise RuntimeError(r.stdout+r.stderr)
        task_name='ПР14' if key=='pr14' else 'ПР15-16'
        illustrations=BASE/'иллюстрации'/task_name;illustrations.mkdir(parents=True,exist_ok=True)
        pdf=BASE/f'{task_name} - Персональный вариант.pdf'
        doc=canvas.Canvas(str(pdf))
        doc.setTitle(f'{task_name} — учебное задание и архитектура Юкомс — Албахтин И.В.')
        doc.setAuthor('Албахтин И.В., ИНБО-12-23')
        doc.setSubject('ArchiMate 3.2, технологический и физический слои, все новые связи подписаны')
        images=[]
        for i,(view,file_name) in enumerate(zip(record['views'],filenames[key]),1):
            matches=list((task_cache/'html').glob(f'id-*/images/{view["id"]}.png'))
            if len(matches)!=1:raise RuntimeError(f'Missing native view {view["id"]}')
            image=illustrations/file_name;shutil.copyfile(matches[0],image);images.append(str(image))
            with Image.open(image) as im:iw,ih=im.size
            scale=.75;margin=24;head=64;foot=22
            w,h=iw*scale+2*margin,ih*scale+2*margin+head+foot
            doc.setPageSize((w,h))
            doc.setFont('AO-B',18);doc.drawString(margin,h-margin-18,view['name'])
            doc.setFont('AO',12)
            doc.drawString(margin,h-margin-40,f'Албахтин И.В., ИНБО-12-23. {view["elements"]} элементов, {view["relations"]} подписанных отношений. Выполнено 07.12.2026.')
            doc.drawImage(str(image),margin,margin+foot,width=iw*scale,height=ih*scale)
            doc.setFont('AO',11)
            source='Практика 14.pdf, слайд 11' if key=='pr14' else 'Практика 15-16.pdf, слайд 11'
            text=f'Учебный пример: {source}.' if i==1 else 'Индивидуальный вариант Юкомс. Учебная проектная конфигурация.'
            doc.drawString(margin,margin,text)
            doc.drawRightString(w-margin,margin,f'{i} / {len(record["views"])}')
            doc.showPage()
        doc.save()
        exported[key]={'pdf':str(pdf),'pages':len(record['views']),'images':images}
        print(f'{task_name}: native Archi OK; {len(images)} views -> {pdf}')
    (CACHE/'exports.json').write_text(json.dumps(exported,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
