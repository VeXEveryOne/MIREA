"""Reports 5-7 from executed notebooks and independently verified exports."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
import hashlib,json,re,sys
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from build_pr3_report import PR3Report,add_toc

PACK=Path(__file__).resolve().parents[1];BD=PACK.parent;LAB=PACK/'ML'
TOPICS={5:'Машинное обучение в анализе данных\nс использованием Spark MLlib',6:'Обработка текста в PySpark',7:'PyTorch: от тензоров к CNN'}
def n(x,d=0):return f'{x:,.{d}f}'.replace(',',' ').replace('.',',')
def load(k,name='summary.json'):return json.loads((LAB/f'results/pr{k}'/name).read_text(encoding='utf-8'))
class MLReport(PR3Report):
    def __init__(self,k):super().__init__(k,TOPICS[k]);self.number=k
    def save(self):
        add_toc(self.doc)
        for f in self.doc.element.xpath('.//w:rFonts'):
            for key in list(f.attrib):
                if 'Theme' in key:del f.attrib[key]
            for kind in ['ascii','hAnsi','eastAsia','cs']:f.set(qn('w:'+kind),'Times New Roman')
        self.doc.core_properties.title=f'Практическая работа {self.number} '+TOPICS[self.number].replace('\n',' ')
        self.doc.core_properties.author='Албахтин И.В.'
        path=BD/f'ТИАБД_ПР{self.number}_АлбахтинИВ.docx';self.doc.save(path);print(path)
    def plot(self,name,caption,width=16.5):self.figure(LAB/f'results/pr{self.number}'/name,caption,width)

def run_record(d,k):
    run=load(k,'execution.json');v=load(k,'verification.json')
    assert run['status']==v['status']=='passed' and run['errors']==0
    assert run['notebook_sha256']==v['notebook_sha256']==hashlib.sha256((LAB/f'Practice_{k}.ipynb').read_bytes()).hexdigest()
    end=datetime.fromisoformat(run['completed_utc']).astimezone(timezone(timedelta(hours=3)))
    completed=end.strftime('%d.%m.%Y') if k==6 else end.strftime('%d.%m.%Y %H:%M:%S')+' МСК'
    d.p(f'Полный Run All из нового ядра завершён {completed}: {run["code_cells"]} кодовых ячеек подряд, ошибок 0, время {n(run["seconds"],2)} с. Файл execution.json содержит последовательность счётчиков и SHA256 выполненного блокнота; verification.json фиксирует отдельную проверку исходных строк, разбиений и выгруженных метрик.')

def sources(d,k,more):
    heading=d.h('Источники')
    if k==7:heading.paragraph_format.page_break_before=True
    for text in [f'1. Практическая работа №{k}. Предоставленная методичка, ml_labs/assignment.',*more]:
        if isinstance(text,tuple):
            label,url=text;p=d.p('');link=OxmlElement('w:hyperlink');link.set(qn('r:id'),d.doc.part.relate_to(url,RT.HYPERLINK,is_external=True))
            run=OxmlElement('w:r');pr=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts')
            for kind in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+kind),'Times New Roman')
            size=OxmlElement('w:sz');size.set(qn('w:val'),'28');color=OxmlElement('w:color');color.set(qn('w:val'),'000000')
            pr.extend([fonts,size,color]);run.append(pr);node=OxmlElement('w:t');node.text=label;run.append(node);link.append(run);p._p.append(link)
        else:d.p(text)

def build5():
    from build_pr5_report import build
    build()


def build6():
    from build_pr6_report import build
    build()


def build7():
    from build_pr7_report import build
    build()


if __name__ == '__main__':
    reference=BD.parents[1]/'4/ИСУРО/ИСУРО_1_АлбахтинИВ.docx'
    assert hashlib.sha256(reference.read_bytes()).hexdigest()=='53a4b8ccc73cf44599e8b7c7fb75045afec85dd7f4b0a079b19a0d4ccb5249b1'
    for k in ([int(x) for x in sys.argv[1:]] or [5,6,7]):
        globals()[f'build{k}']()
