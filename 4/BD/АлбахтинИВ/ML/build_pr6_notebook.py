"""Build PR6 from the supplied method's 24 complete demo blocks and independent cells."""
from pathlib import Path
import re,csv,hashlib
import textwrap
import zipfile
import xml.etree.ElementTree as ET
import nbformat as nbf

ROOT=Path(__file__).resolve().parent
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}


def md(s):
    return nbf.v4.new_markdown_cell(textwrap.dedent(s).strip())


def code(s):
    return nbf.v4.new_code_cell(textwrap.dedent(s).strip())


def demo_blocks():
    path=ROOT.parents[1]/'ml_labs'/'assignment'/'Практика №6.docx'
    with zipfile.ZipFile(path) as archive:
        tree=ET.fromstring(archive.read('word/document.xml'))
        styles=ET.fromstring(archive.read('word/styles.xml'))
    names={s.attrib['{'+NS['w']+'}styleId']:s.find('w:name',NS).attrib['{'+NS['w']+'}val']
           for s in styles.findall('w:style',NS) if s.find('w:name',NS) is not None}
    heading=''; blocks=[]
    for p in tree.findall('w:body/w:p',NS):
        text=''.join(('\n' if t.tag.endswith('}br') else '\t' if t.tag.endswith('}tab') else t.text or '')
                     for t in p.iter() if t.tag in ['{'+NS['w']+'}t','{'+NS['w']+'}br','{'+NS['w']+'}tab'])
        style=p.find('w:pPr/w:pStyle',NS)
        name=names.get(style.attrib.get('{'+NS['w']+'}val'),'') if style is not None else ''
        if name=='Code':blocks.append((heading,text.replace('\u00a0',' ')))
        elif name.startswith('Heading') or 'Практический блок' in text:heading=text
    assert len(blocks)==28,len(blocks)
    return blocks[:24]


def main():
    cells=[md('''
        # Практическая работа №6 — обработка текста в PySpark
        Албахтин И.В., группа ИНБО-12-23. Преподаватель: Приходько Н.А.
        Дата выполнения: 06.12.2026.

        Выполнены учебный эксперимент RuReviews и самостоятельная часть Literature:
        классификация авторства, анализ признаков и марковская генерация.
        Использованы предоставленные методичка, самостоятельный шаблон и оба архива.
        Словарь и IDF обучаются на train; выбор модели производится на valid.
    '''),md('## RuReviews — подготовка и аудит данных'),code('''
        from pathlib import Path
        import zipfile
        data_dir=Path.cwd()/'data'
        data_dir.mkdir(exist_ok=True)
        csv_path=data_dir/'sentiment_dataset.csv'
        if not csv_path.exists():
            with zipfile.ZipFile(data_dir/'sentiment_dataset.zip') as archive:
                names=[n for n in archive.namelist() if n.endswith('.csv')]
                assert len(names)==1
                with archive.open(names[0]) as src,csv_path.open('wb') as dst:
                    import shutil
                    shutil.copyfileobj(src,dst)
        from IPython.display import display,Image as DisplayImage,Markdown
        figure_records=[]
        def show_plot(key):
            fig=plt.gcf()
            title='; '.join(a.get_title() for a in fig.axes if a.get_title()) or key
            for ax in fig.axes:ax.set_title('')
            path=OUT/f'{key}_{len(figure_records)+1:02d}.png'
            fig.tight_layout();fig.savefig(path,dpi=160,bbox_inches='tight')
            display(DisplayImage(filename=str(path)))
            display(Markdown(f'<p class="figure-caption">Рисунок {len(figure_records)+1} – {title}</p>'))
            figure_records.append(dict(file=path.name,caption=title))
            plt.close(fig)
    ''')]
    main_sections={6:'## RuReviews — разведочный анализ train',9:'## BoW, TF–IDF, биграммы и HashingTF',
                   12:'## RuReviews — обучение и выбор модели',16:'## RuReviews — итоговый test и интерпретация',
                   20:'## RuReviews — цепи Маркова'}
    for i,(heading,source) in enumerate(demo_blocks()):
        if i in main_sections:cells.append(md(main_sections[i]))
        cells.append(md('### '+heading))
        source=source.replace('ROOT / "practice7_data"','ROOT / "work" / "pr6"')
        source=source.replace('ROOT / "practice7_results"','ROOT / "results" / "pr6"')
        source=source.replace('ROOT / "sentiment_dataset.csv"','ROOT / "data" / "sentiment_dataset.csv"')
        source=source.replace('WORK.mkdir(exist_ok=True)','WORK.mkdir(parents=True, exist_ok=True)')
        source=source.replace('.master("local[2]")','.master("local[4]")')
        source=source.replace('"spark.driver.memory", "2g"','"spark.driver.memory", "4g"')
        source=source.replace('.config("spark.sql.shuffle.partitions", "8")','.config("spark.sql.shuffle.partitions", "8")\n    .config("spark.ui.showConsoleProgress", "false")')
        source=source.replace('"P7_"','"P6_"')
        source=source.replace('MODEL_PATH = OUT / "sentiment_pipeline"','MODEL_PATH = ROOT / "models" / "pr6" / "sentiment_pipeline"')
        if i==2:
            source=source.replace('assert bad_text == 0, "Пустые тексты требуют отдельного решения"', '''empty_condition=F.col('text').isNull() | (F.length(F.regexp_replace('text',r'(?U)\\s+',''))==0)
raw.filter(empty_condition).select('row_id','label').toPandas().to_csv(OUT/'excluded_empty_reviews.csv',index=False)
raw=raw.filter(~empty_condition)
print('Пустые тексты исключены до разбиения:',bad_text)''')
        source=re.sub(r'^\s*fig\.savefig\(OUT / "[^"]+", dpi=180\)\s*$', '', source,flags=re.M)
        source=source.replace('plt.show()',f"show_plot('rureviews_{i:02d}')")
        if i==4:
            source+='\nsplit_df.select("row_id","group_id","label","split").toPandas().to_csv(OUT/"sentiment_split.csv",index=False)\n'
        if i==10:
            source+='\nassert np.allclose(toy_idf.idf.toArray(),np.log(4/(1+(toy_dense>0).sum(axis=0))))\n'
        if i==16:
            source+='''
test_baseline_metrics,_,_=multiclass_metrics(test.withColumn('prediction',F.lit(majority)))
(OUT/'test_baseline.json').write_text(json.dumps(test_baseline_metrics,indent=2),encoding='utf-8')
test_predictions.select('row_id','label','prediction',vector_to_array('probability').alias('p')).toPandas().to_json(OUT/'sentiment_test_predictions.json',orient='records',force_ascii=False)
'''
        if i==17:
            source=source.replace('print(errors.to_string(index=False))','print(errors.assign(text=errors.text.str.slice(0,240)).to_string(index=False))')
        if i==19:
            source+='\nassert all(x.prediction==y.prediction and np.allclose(x.probability.toArray(),y.probability.toArray()) for x,y in zip(a,b))\n'
        compile(source,f'demo_{i}','exec')
        cells.append(code(source))
    parts=re.split(r'^# %%([^\n]*)\n',(ROOT/'pr6_literature.py').read_text(encoding='utf-8'),flags=re.M)
    for i in range(1,len(parts),2):
        marker,source=parts[i],parts[i+1].strip()
        if '[markdown]' in marker:
            # The first line is already a heading; subsequent comment lines are prose.
            text='\n'.join(line[2:] if line.startswith('# ') and not line.startswith('##') else line for line in source.splitlines())
            cells.append(md(text))
        else:
            if source.startswith('import prepare_literature'):
                # Embed both preparation logic and reviewed bounds: the delivered
                # notebook runs with the two archives, without local .py/.csv files.
                with (ROOT/'literature_review.csv').open(encoding='utf-8',newline='') as stream:
                    reviewed=list(csv.DictReader(stream))
                bounds='\n'.join('    '+repr((r['path'],int(r['body_start']),int(r['body_end']),r['include']))+',' for r in reviewed)
                exclusions={r['path']:r['review_note'] for r in reviewed if r['include']!='yes'}
                helper=(ROOT/'prepare_literature.py').read_text(encoding='utf-8')
                helper=helper.split("if __name__ == '__main__':")[0]
                helper=helper.replace('ROOT = Path(__file__).resolve().parent','ROOT = Path.cwd()')
                helper=helper.replace("review_path = ROOT/'literature_review.csv'", "review_path = out/'literature_review.csv'")
                helper=helper.replace('def main(argv=None):','def prepare_literature_main(argv=None):')
                archive_hash=hashlib.sha256((ROOT/'data/Literature.zip').read_bytes()).hexdigest()
                embedded=(helper+'\nimport types\nprepare_literature=types.SimpleNamespace(main=prepare_literature_main,WORD=WORD)\n'
                    +f'REVIEW_BOUNDS=[\n{bounds}\n]\nEXCLUSION_NOTES={exclusions!r}\n'
                    +f"assert hashlib.sha256((ROOT/'data/Literature.zip').read_bytes()).hexdigest()=={archive_hash!r}\n"
                    +'''review_bounds={name:(start,end,include) for name,start,end,include in REVIEW_BOUNDS}
portable_review=[]
for name,text,encoding,sha in archive_items(ROOT/'data/Literature.zip'):
    if name not in review_bounds:continue
    start,end,include=review_bounds[name]
    author=AUTHORS[name.split('/')[1]]
    portable_review.append(dict(path=name,author=author,work_group=author+':'+Path(name).stem,
        include=include,body_start=start,body_end=end,start_anchor=text[start:start+65],source_sha256=sha,
        review_note=EXCLUSION_NOTES.get(name,'Границы проверены по началу и концу; удалены заголовки, примечания и конечная дата')))
with (WORK/'literature_review.csv').open('w',encoding='utf-8',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=portable_review[0].keys());writer.writeheader();writer.writerows(portable_review)
''')
                notes=(ROOT/'literature_error_notes.csv').read_text(encoding='utf-8')
                embedded+=f"(WORK/'literature_error_notes.csv').write_text({notes!r},encoding='utf-8')\n"
                source=source.replace('import prepare_literature',embedded,1)
            source=source.replace("ROOT / 'literature_review.csv'","WORK / 'literature_review.csv'")
            source=source.replace("ROOT/'literature_error_notes.csv'","WORK/'literature_error_notes.csv'")
            compile(source,'literature','exec');cells.append(code(source))
    notebook=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'language_info':{'name':'python'}})
    with (ROOT/'Practice_6.ipynb').open('w',encoding='utf-8',newline='\n') as stream:
        nbf.write(notebook,stream)
    print('Built',len(cells),'cells;',sum(c.cell_type=='code' for c in cells),'code cells')


if __name__=='__main__':main()
