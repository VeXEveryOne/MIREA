"""Inventory the supplied archive and apply the reviewed, versioned body bounds."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parent
AUTHORS = {'Chekhov': 'Чехов', 'Gogol': 'Гоголь', 'Turgenev': 'Тургенев'}
WORD = re.compile(r"[А-Яа-яЁёA-Za-z0-9]+(?:[-’'][А-Яа-яЁёA-Za-z0-9]+)*")


def archive_items(path):
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            name = info.filename
            if not info.flag_bits & 0x800:
                try:
                    name = name.encode('cp437').decode('utf-8')
                except UnicodeError:
                    pass
            if not name.endswith('.txt'):
                continue
            raw = archive.read(info)
            try:
                text, encoding = raw.decode('utf-8-sig'), 'utf-8-sig'
            except UnicodeDecodeError:
                text, encoding = raw.decode('cp1251'), 'cp1251'
            yield name, text, encoding, hashlib.sha256(raw).hexdigest()


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--archive', type=Path, default=ROOT/'data'/'Literature.zip')
    args = p.parse_args(argv)
    out = ROOT/'work'/'pr6'
    out.mkdir(parents=True, exist_ok=True)
    review_path = ROOT/'literature_review.csv'
    with review_path.open(encoding='utf-8', newline='') as stream:
        review = {r['path']: r for r in csv.DictReader(stream)}
    inventory, works = [], []
    for name, text, encoding, sha in archive_items(args.archive):
        inventory.append(dict(path=name, bytes_sha256=sha, encoding=encoding, chars=len(text)))
        if name not in review:
            continue
        r = review[name]
        assert sha == r['source_sha256'], name
        if r['include'] != 'yes':
            continue
        start, end = int(r['body_start']), int(r['body_end'])
        assert text[start:start+len(r['start_anchor'])] == r['start_anchor'], name
        assert 0 <= start < end <= len(text)
        body = text[start:end]
        # Standalone chapter numerals are structural, not author features.
        body = re.sub(r'(?m)^\s*(?:[IVXLCDM]+|\d+|Глава [^\n]+|Часть [^\n]+|Том [^\n]+)\s*$', '', body)
        body = re.sub(r'\[\d+\]|\{\d+\}', '', body)
        words = WORD.findall(body)
        assert len(words) >= 300
        works.append(dict(path=name, author=r['author'], work_group=r['work_group'], text=body,
                          words=len(words), cleaned_sha256=hashlib.sha256(body.encode()).hexdigest()))
    assert len(inventory) == 373
    hashes = [w['cleaned_sha256'] for w in works]
    assert len(hashes) == len(set(hashes)), 'Exact cleaned duplicates require grouping'
    # A collection containing a standalone story must not cross splits. Probe
    # distributed 12-word passages in the shorter work against the longer one.
    normalized = {w['work_group']: ' '.join(x.lower() for x in WORD.findall(w['text'])) for w in works}
    overlaps = []
    for i, a in enumerate(works):
        for b in works[i+1:]:
            if a['author'] != b['author']:
                continue
            first, second = sorted([a,b], key=lambda w:w['words'])
            words = normalized[first['work_group']].split()
            positions = sorted({int(k*(len(words)-12)/19) for k in range(20)})
            hits = sum((' '.join(words[p:p+12]) in normalized[second['work_group']]) for p in positions)
            if hits >= .8*len(positions):
                overlaps.append(dict(shorter=first['work_group'], longer=second['work_group'], matches=hits, probes=len(positions)))
    assert not overlaps, f'Overlapping works require manual grouping: {overlaps}'
    for author in AUTHORS.values():
        assert len({w['work_group'] for w in works if w['author'] == author}) >= 6
    (out/'literature_works.jsonl').write_text(''.join(json.dumps(w, ensure_ascii=False)+'\n' for w in works), encoding='utf-8')
    target = ROOT/'results'/'pr6'
    target.mkdir(parents=True, exist_ok=True)
    with (target/'literature_inventory.csv').open('w', encoding='utf-8', newline='') as stream:
        writer=csv.DictWriter(stream, fieldnames=inventory[0].keys()); writer.writeheader(); writer.writerows(inventory)
    (target/'literature_overlap_audit.json').write_text(json.dumps(dict(
        exact_cleaned_duplicates=0, containment_pairs=overlaps, probe_words=12,
        probes_per_pair=20, containment_threshold=.8,
        limitation='Probe-based containment screen; reviewed collection exclusions are recorded separately.'),indent=2)+'\n',encoding='utf-8')
    print('TXT:', len(inventory), 'Selected independent works:', len(works))


if __name__ == '__main__':
    main()
