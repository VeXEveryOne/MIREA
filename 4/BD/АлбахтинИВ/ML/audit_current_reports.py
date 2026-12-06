"""Audit canonical PR6/7 formatting, TOC targets and execution bindings."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,re
from docx import Document
from docx.oxml.ns import qn
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parent
BD=ROOT.parents[1]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def plain(text):return re.sub(r'\s+','',text)
def effective(style,group,prop):
    while style is not None:
        value=getattr(getattr(style,group),prop)
        if value is not None:return value
        style=style.base_style


def audit(number,reviewed):
    docx=BD/f'ТИАБД_ПР{number}_АлбахтинИВ.docx';pdf=docx.with_suffix('.pdf')
    doc=Document(docx);texts=[p.extract_text() for p in PdfReader(pdf).pages]
    assert all(x in texts[0] for x in ['Приходько Н.А.','Албахтин И.В.','ИНБО-12-23','Кафедра прикладной математики','Москва 2026'])
    assert 'Содержание' in texts[1] and '1 Цель' in texts[2]
    all_text='\n'.join(texts)
    for old in ['ИНБО-01-17','Шендяпин','Воронцов','Содержание обновляется при открытии']:
        assert old not in all_text
    assert '06.12.2026' in all_text
    for section in doc.sections:
        assert abs(section.page_width.cm-21)<.02 and abs(section.page_height.cm-29.7)<.02
        for prop,want in [('left_margin',3),('right_margin',1.5),('top_margin',2),('bottom_margin',2)]:
            assert abs(getattr(section,prop).cm-want)<.02
    for name,size,align,first,line in [('Report Body',14,3,1.25,1.5),('Report Table',12,0,0,1),('Report Table Caption',12,0,0,1),('Report Figure Caption',14,1,0,1)]:
        style=doc.styles[name]
        assert effective(style,'font','name')=='Times New Roman'
        assert effective(style,'font','size').pt==size
        assert effective(style,'paragraph_format','alignment')==align
        assert abs(effective(style,'paragraph_format','first_line_indent').cm-first)<.02
        assert effective(style,'paragraph_format','line_spacing')==line
    assert effective(doc.styles['Report Table Caption'],'font','italic')
    assert not doc.element.xpath('.//a:srcRect')
    for fonts in doc.element.xpath('.//w:rFonts'):
        assert all(fonts.get(qn('w:'+k)) in [None,'Times New Roman'] for k in ['ascii','hAnsi','eastAsia','cs'])
    for shade in doc.element.xpath('.//w:tcPr/w:shd'):
        assert shade.get(qn('w:fill')) in [None,'auto','FFFFFF'] and shade.get(qn('w:val')) in [None,'nil','clear']
    figures=[p.text for p in doc.paragraphs if p.style.name=='Report Figure Caption']
    tables=[p.text for p in doc.paragraphs if p.style.name=='Report Table Caption']
    assert [int(re.match(r'Рисунок (\d+)',x)[1]) for x in figures]==list(range(1,len(figures)+1))
    assert [int(re.match(r'Таблица (\d+)',x)[1]) for x in tables]==list(range(1,len(tables)+1))
    assert all(len(t.strip())>10 and '\ufffd' not in t for t in texts)
    headings=[p.text for p in doc.paragraphs if p.style.name in ['Heading 1','Heading 2']]
    toc='\n'.join(plain(line) for line in texts[1].splitlines());targets={}
    for heading in headings:
        target=next(i+1 for i,t in enumerate(texts[2:],start=2) if plain(heading) in plain(t))
        match=re.search(re.escape(plain(heading))+r'\.+(\d+)\s*$',toc,re.M)
        assert match and int(match[1])==target,(number,heading,target,match[1] if match else None)
        targets[heading]=target
    run=json.loads((ROOT/f'results/pr{number}/execution.json').read_text(encoding='utf-8'))
    verification=json.loads((ROOT/f'results/pr{number}/verification.json').read_text(encoding='utf-8'))
    assert run['status']==verification['status']=='passed' and run['errors']==0
    assert digest(ROOT/f'Practice_{number}.ipynb')==run['notebook_sha256']==verification['notebook_sha256']
    questions=(BD/f'ТИАБД_ПР{number}_Ответы.md').read_text(encoding='utf-8').split('## II.')[0]
    qa=re.findall(r'(?m)^\d+\. \*\*(.*?)\*\*',questions)
    assert len(qa)=={6:18,7:7}[number]
    for question in qa:assert plain(question) in plain(all_text)
    export=json.loads((ROOT/f'results/pr{number}/notebook_export.json').read_text(encoding='utf-8'))
    assert export['pdf_sha256']==digest(ROOT/f'Practice_{number}.pdf')
    assert export['notebook_sha256']==run['notebook_sha256'] and export['code_and_outputs_preserved'] and export['toc_targets_verified']
    return dict(pages=len(texts),figures=len(figures),tables=len(tables),toc=targets,
        teacher='Приходько Н.А.',department='Кафедра прикладной математики',
        toc_targets_verified=True,all_pages_visually_reviewed=reviewed,docx_sha256=digest(docx),pdf_sha256=digest(pdf),
        notebook_code_cells=run['code_cells'],errors=0,notebook_sha256=run['notebook_sha256'],
        notebook_pdf_pages=export['pages'],notebook_pdf_sha256=export['pdf_sha256'],structure_status='passed')


def main():
    p=argparse.ArgumentParser();p.add_argument('--reviewed',action='store_true',help='Use only after every final page has been visually inspected')
    a=p.parse_args();record=json.loads((ROOT/'delivery.json').read_text(encoding='utf-8'))
    for number in [6,7]:record['reports'][str(number)]=audit(number,a.reviewed)
    reference=BD.parents[1]/'4/ИСУРО/ИСУРО_1_АлбахтинИВ.docx'
    assert digest(reference)=='53a4b8ccc73cf44599e8b7c7fb75045afec85dd7f4b0a079b19a0d4ccb5249b1'
    registry={}
    for directory in [ROOT,BD/'ml_labs']:
        for path in sorted(directory.rglob('*')):
            if not path.is_file() or any(x in ['data','models','work','__pycache__','split_manifest','markov_edges','literature_markov_edges'] for x in path.relative_to(directory).parts):continue
            if path.name=='delivery.json' or path.name.endswith('.crc'):continue
            registry[path.relative_to(BD).as_posix()]=dict(bytes=path.stat().st_size,sha256=digest(path))
    for pattern in ['ТИАБД_ПР[567]_АлбахтинИВ.*','ТИАБД_ПР[567]_Ответы.md','ТИАБД_Лекция_8_Ответы.md']:
        for path in BD.glob(pattern):registry[path.relative_to(BD).as_posix()]=dict(bytes=path.stat().st_size,sha256=digest(path))
    for path in [BD/'АлбахтинИВ/README.md',BD/'AGENTS.md',BD/'Материалы/ПР5-8_Проверка_соответствия.md',
                 *[BD/'АлбахтинИВ/Исходники'/name for name in ['build_ml_reports.py','build_pr5_report.py','build_pr6_report.py','build_pr7_report.py']]]:
        registry[path.relative_to(BD).as_posix()]=dict(bytes=path.stat().st_size,sha256=digest(path))
    record.update(verified_utc=datetime.now(timezone.utc).isoformat(),files=registry)
    (ROOT/'delivery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:record['reports'][k] for k in ['6','7']},ensure_ascii=False))


if __name__=='__main__':main()
