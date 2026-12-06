"""Independent checks against source data, partitions and saved predictions."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import argparse,csv,hashlib,io,json,math,re,zipfile
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score,f1_score,log_loss

ROOT=Path(__file__).resolve().parent


def read(out,name):return json.loads((out/name).read_text(encoding='utf-8'))
def close(a,b):assert np.isclose(a,b,rtol=1e-8,atol=1e-9),(a,b)


def notebook(number):
    out=ROOT/f'results/pr{number}'
    nb=read(ROOT,f'Practice_{number}.ipynb');run=read(out,'execution.json')
    assert run['status']=='passed' and run['errors']==0 and run['fresh_kernel'] and run['run_all']
    assert hashlib.sha256((ROOT/f'Practice_{number}.ipynb').read_bytes()).hexdigest()==run['notebook_sha256']
    code=[c for c in nb['cells'] if c['cell_type']=='code']
    assert [c['execution_count'] for c in code]==list(range(1,len(code)+1))
    assert not [o for c in code for o in c['outputs'] if o['output_type']=='error']
    if 'markdown_packaging' in run:
        import nbformat
        proof=run['markdown_packaging']
        normalized=nbformat.read(ROOT/f'Practice_{number}.ipynb',as_version=4)
        current=hashlib.sha256(json.dumps([c for c in normalized.cells if c.cell_type=='code'],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        assert current==proof['code_and_outputs_before_sha256']==proof['code_and_outputs_after_sha256']
        assert proof['new_execution']==False
    return out,run


def verify6():
    import prepare_literature
    out,run=notebook(6)
    nb=read(ROOT,'Practice_6.ipynb')
    source='\n'.join(''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code')
    assert 'import prepare_literature' not in source and '__file__' not in source
    assert 'REVIEW_BOUNDS=' in source and 'EXCLUSION_NOTES=' in source
    config=read(out,'model_config.json')
    split=pd.read_csv(out/'sentiment_split.csv').set_index('row_id')
    excluded=pd.read_csv(out/'excluded_empty_reviews.csv')
    assert len(excluded)==1 and len(split)==86435
    labels={}; total=0; reviewed=0
    with zipfile.ZipFile(ROOT/'data/sentiment_dataset.zip') as archive:
        names=[n for n in archive.namelist() if n.endswith('.csv')];assert len(names)==1
        with archive.open(names[0]) as raw:
            for row_id,row in enumerate(csv.DictReader(io.TextIOWrapper(raw,encoding='utf-8-sig',newline='')),1):
                total+=1
                if row['src']!='rureviews':continue
                reviewed+=1
                if not row['text'].strip():
                    assert row_id in set(excluded.row_id);continue
                tokens=re.findall(config['token_pattern'],row['text'].lower())
                group=hashlib.sha256(' '.join(tokens).encode()).hexdigest()
                bucket=int(hashlib.sha256((group+':42').encode()).hexdigest()[:8],16)%10000
                part='train' if bucket<7000 else 'valid' if bucket<8500 else 'test'
                actual=split.loc[row_id]
                assert actual.group_id==group and actual['split']==part and actual.label==int(row['label'])
                labels[row_id]=int(row['label'])
    assert total==290458 and reviewed==86436
    assert split.groupby('group_id')['split'].nunique().max()==1
    pred=pd.read_json(out/'sentiment_test_predictions.json')
    assert set(pred.row_id)==set(split.query("split == 'test'").index)
    assert pred.label.tolist()==[labels[i] for i in pred.row_id]
    metrics=read(out,'test_metrics.json')
    close(accuracy_score(pred.label,pred.prediction),metrics['accuracy'])
    close(f1_score(pred.label,pred.prediction,average='macro'),metrics['macro_f1'])
    close(f1_score(pred.label,pred.prediction,average='weighted'),metrics['weighted_f1'])
    close(log_loss(pred.label,np.array(pred.p.tolist()),labels=range(3)),metrics['log_loss'])
    comparison=pd.read_csv(out/'validation.csv').sort_values(['macro_f1','model'],ascending=[False,True])
    assert comparison.iloc[0].model==config['model']
    lit=read(out,'literature_config.json')
    works=pd.read_csv(out/'literature_split_works.csv')
    fragments=pd.read_csv(out/'literature_split_fragments.csv')
    assert works.work_group.is_unique and fragments.groupby('work_group')['split'].nunique().max()==1
    assert fragments.groupby(['author','split']).size().shape[0]==9
    assert fragments.query("split == 'train'").groupby('work_group').size().max()<=50
    for author,group in works.groupby('author'):
        assert len(group)>=6
        ordered=sorted(group.work_group,key=lambda x:(hashlib.sha256(x.encode()).hexdigest(),x))
        n=len(group)
        expected={w:'train' if i<math.floor(.6*n) else 'valid' if i<math.floor(.8*n) else 'test' for i,w in enumerate(ordered)}
        assert group['split'].tolist()==[expected[w] for w in group.work_group]
    review=pd.read_csv(ROOT/'literature_review.csv').set_index('path')
    texts={}; inventory=0
    for name,text,encoding,sha in prepare_literature.archive_items(ROOT/'data/Literature.zip'):
        inventory+=1
        if name not in review.index or review.loc[name,'include']!='yes':continue
        r=review.loc[name];assert sha==r.source_sha256
        body=text[int(r.body_start):int(r.body_end)]
        body=re.sub(r'(?m)^\s*(?:[IVXLCDM]+|\d+|Глава [^\n]+|Часть [^\n]+|Том [^\n]+)\s*$','',body)
        body=re.sub(r'\[\d+\]|\{\d+\}','',body)
        texts[r.work_group]=body
    assert inventory==373 and len(texts)==len(works)
    for row in works.itertuples():
        words=prepare_literature.WORD.findall(texts[row.work_group]);assert len(words)==row.words
        starts=list(range(0,len(words)-299,300));assert len(starts)==row.full_fragments
        if row.split=='train':starts=sorted(sorted(starts,key=lambda x:hashlib.sha256(f'{row.work_group}:{x}'.encode()).hexdigest())[:50])
        assert fragments.query('work_group == @row.work_group').start.tolist()==starts
    val=pd.read_csv(out/'literature_validation.csv').sort_values(['work_macro_f1','fragment_macro_f1','model'],ascending=[False,False,True])
    assert val.iloc[0].model==lit['best_model']
    for item in val.itertuples():
        f=pd.read_csv(out/f'literature_valid_{item.model}.csv')
        g=pd.read_csv(out/f'literature_valid_works_{item.model}.csv')
        close(f1_score(f.label,f.prediction,average='macro',labels=range(3)),item.fragment_macro_f1)
        close(f1_score(g.label,g.prediction,average='macro',labels=range(3)),item.work_macro_f1)
    p=pd.read_csv(out/'literature_test_predictions.csv')
    p=p.merge(fragments[['row_id','label','work_group','split']],on='row_id',suffixes=('','_source'),validate='1:1')
    assert (p.label==p.label_source).all() and (p.work_group==p.work_group_source).all() and (p['split']=='test').all()
    assert len(p)==len(fragments.query("split == 'test'"))
    g=p.groupby('work_group',as_index=False).agg(label=('label','first'),p0=('p0','mean'),p1=('p1','mean'),p2=('p2','mean'))
    g['prediction']=g[['p0','p1','p2']].to_numpy().argmax(axis=1)
    saved=pd.read_csv(out/'literature_test_works.csv').sort_values('work_group')
    assert np.array_equal(g.sort_values('work_group').prediction.to_numpy(),saved.prediction.to_numpy())
    for prefix,f in [('fragment',p),('work',g)]:
        close(accuracy_score(f.label,f.prediction),lit['test'][prefix+'_accuracy'])
        close(f1_score(f.label,f.prediction,average='macro',labels=range(3)),lit['test'][prefix+'_macro_f1'])
    # Recount Markov transitions directly in Python, independently of Spark NGram.
    counts=Counter();sentences=0
    pattern=r"[а-яёa-z0-9]+(?:[-’'][а-яёa-z0-9]+)*|[.,!?;:—-]|[()]{2,}"
    for work in lit['markov_train_works']:
        assert works.set_index('work_group').loc[work,'split']=='train'
        for sentence in re.split(r'(?<=[.!?])\s+|[\r\n]+',texts[work]):
            tokens=re.findall(pattern,sentence.lower())
            if not 3<=len(tokens)<=80:continue
            sentences+=1
            for order in [1,2]:
                seq=['<BOS>']*order+tokens+['<EOS>']
                for i in range(len(seq)-order):counts[(order,' '.join(seq[i:i+order]),seq[i+order])]+=1
    edges=read(out,'literature_markov_edges.json')
    assert counts==Counter({(r['order'],r['context'],r['next']):r['count'] for r in edges})
    assert sentences==lit['markov_sentences']
    return run,dict(source_csv_records=total,rureviews=reviewed,empty_excluded=1,
        sentiment_rows=len(split),sentiment_test_rows=len(pred),group_leakage=0,
        literature_txt_inventory=inventory,literature_works=len(works),literature_fragments=len(fragments),
        literature_test_fragments=len(p),literature_test_works=len(g),valid_models_recomputed=len(val),
        markov_transitions_recounted=len(edges),markov_sentences=sentences,notebook_self_contained=True)


def verify7():
    import torch
    from torch import nn
    from torch.utils.data import DataLoader,Dataset
    from torchvision import datasets,transforms
    out,run=notebook(7);summary=read(out,'summary.json');data=ROOT/'data/vision'
    train=datasets.CIFAR10(str(data),train=True,download=False)
    test=datasets.CIFAR10(str(data),train=False,download=False)
    split=pd.read_csv(out/'cifar_split.csv')
    rng=np.random.default_rng(42);expected=[]
    for label in [0,1,8]:
        indices=rng.permutation(np.flatnonzero(np.asarray(train.targets)==label))
        for part,ids in [('train',indices[:1500]),('valid',indices[1500:1800]),
                         ('test',rng.permutation(np.flatnonzero(np.asarray(test.targets)==label))[:300])]:
            expected.extend((part,int(i),label) for i in ids)
    assert set(expected)==set(split[['split','source_index','original_label']].itertuples(index=False,name=None))
    assert not set(split.query("split == 'train'").source_index)&set(split.query("split == 'valid'").source_index)
    for part,size in [('train',1500),('valid',300),('test',300)]:
        assert split.query('split == @part').groupby('label').size().tolist()==[size]*3
    pred=pd.read_csv(out/'cifar_test_predictions.csv')
    actual=split.query("split == 'test'").set_index('source_index').loc[pred.source_index]
    assert actual.label.tolist()==pred.label.tolist() and len(pred)==900
    close(accuracy_score(pred.label,pred.prediction),summary['cifar']['accuracy'])
    close(f1_score(pred.label,pred.prediction,average='macro'),summary['cifar']['macro_f1'])
    assert np.array_equal(pred[['p0','p1','p2']].to_numpy().argmax(axis=1),pred.prediction.to_numpy())
    for name in ['mnist','blood_linear','blood_cnn','cifar']:
        history=pd.read_csv(out/(name+'_history.csv'))
        assert history.epoch.tolist()==[1,2,3,4,5]
        assert np.isfinite(history.select_dtypes('number')).all().all()
    for name in ['mnist','blood_linear','blood_cnn']:
        f=pd.read_csv(out/f'{name}_test_predictions.csv')
        if name=='mnist':close(accuracy_score(f.label,f.prediction),summary['mnist_accuracy'])
        else:
            row=next(r for r in summary['blood'] if r['Модель']==('CNN' if name.endswith('cnn') else 'Линейная'))
            close(accuracy_score(f.label,f.prediction),row['Accuracy test'])
            close(f1_score(f.label,f.prediction,average='macro'),row['Macro-F1 test'])
    with np.load(data/'bloodmnist.npz') as raw:
        indices=pd.read_csv(out/'blood_train_indices.csv')
        assert indices.source_index.is_unique and np.array_equal(raw['train_labels'].ravel()[indices.source_index],indices.label)
        assert indices.groupby('label').size().tolist()==[600]*8
        assert pd.read_csv(out/'blood_cnn_test_predictions.csv').label.tolist()==raw['test_labels'].ravel().tolist()
    torch.set_num_threads(2)
    model=nn.Sequential(nn.Conv2d(3,16,3,padding=1,bias=False),nn.BatchNorm2d(16),nn.ReLU(),nn.MaxPool2d(2),
                        nn.Conv2d(16,32,3,padding=1,bias=False),nn.BatchNorm2d(32),nn.ReLU(),nn.MaxPool2d(2),
                        nn.Flatten(),nn.Linear(32*7*7,3))
    model.load_state_dict(torch.load(ROOT/'models/pr7/cifar_epoch5.pt',map_location='cpu',weights_only=True));model.eval()
    assert sum(p.numel() for p in model.parameters())==summary['cifar']['parameters']==9843
    transform=transforms.Compose([transforms.Resize((28,28),antialias=True),transforms.ToTensor(),transforms.Normalize((.5,)*3,(.5,)*3)])
    targets=pred.source_index.tolist();probabilities=[]
    with torch.no_grad():
        for start in range(0,len(targets),256):
            images=torch.stack([transform(test[i][0]) for i in targets[start:start+256]])
            probabilities.extend(model(images).softmax(1).numpy().tolist())
    assert np.allclose(probabilities,pred[['p0','p1','p2']].to_numpy(),atol=2e-6)
    assert summary['cifar']['eval_state_unchanged'] and summary['checkpoint_reload_equal']
    return run,dict(variant=1,classes=[0,1,8],cifar_split={'train':4500,'valid':900,'test':900},
                    test_source_labels_match=True,test_probabilities_recomputed=900,model_parameters=9843,
                    five_epoch_histories_checked=4,blood_train_per_class=600,metrics_recomputed=['MNIST','Blood Linear','Blood CNN','CIFAR CNN'])


def main():
    p=argparse.ArgumentParser();p.add_argument('number',type=int,choices=[6,7]);a=p.parse_args()
    run,checks=globals()[f'verify{a.number}']()
    result=dict(status='passed',verified_utc=datetime.now(timezone.utc).isoformat(),notebook_sha256=run['notebook_sha256'],checks=checks)
    (ROOT/f'results/pr{a.number}/verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
