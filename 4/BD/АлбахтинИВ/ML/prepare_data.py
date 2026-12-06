"""Copy supplied current inputs and check their published local hashes."""
from pathlib import Path
import argparse,hashlib,json,shutil
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--downloads',type=Path,help='Folder containing sentiment_dataset.zip and Literature.zip')
    p.add_argument('--calories',type=Path,help='Optional supplied calories.csv')
    a=p.parse_args();data=ROOT/'data';data.mkdir(exist_ok=True)
    if a.downloads:
        for name in ['sentiment_dataset.zip','Literature.zip']:shutil.copy2(a.downloads/name,data/name)
    if a.calories:shutil.copy2(a.calories,data/'calories.csv')
    manifest=json.loads((ROOT/'source_manifest.json').read_text(encoding='utf-8'))
    for name in ['calories.csv','sentiment_dataset.zip','Literature.zip']:
        path=data/name
        assert path.exists(),f'Missing input: {path}'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest[name]['sha256'],name
        print(name,'SHA256 OK')
    print('Vision datasets are downloaded and checked by torchvision in Practice_7.ipynb.')
if __name__=='__main__':main()
