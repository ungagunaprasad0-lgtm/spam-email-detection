"""Download the public corpus or normalize a user-supplied CSV."""
import argparse
import hashlib
import json
import tarfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd
from src.preprocessing import parse_email, preprocess

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://spamassassin.apache.org/old/publiccorpus/'
ARCHIVES = {
    '20030228_easy_ham.tar.bz2': 'ham',
    '20030228_hard_ham.tar.bz2': 'ham',
    '20030228_spam.tar.bz2': 'spam',
    '20050311_spam_2.tar.bz2': 'spam',
}


def clean_dataset(frame: pd.DataFrame) -> pd.DataFrame:
    if not {'text', 'label'}.issubset(frame.columns):
        raise ValueError('CSV must contain text and label columns.')
    data = frame[['text', 'label']].dropna().copy()
    data['label'] = data.label.astype(str).str.strip().str.lower().replace(
        {'legitimate': 'ham', '0': 'ham', '1': 'spam', '0.0': 'ham', '1.0': 'spam'})
    if not data.label.isin(['ham', 'spam']).all():
        raise ValueError('Labels must be ham/spam, legitimate/spam, or 0/1.')
    data['text'] = data.text.astype(str).str.strip()
    data['_normalized'] = data.text.map(preprocess)
    data = data[data._normalized.str.len() > 0]
    # Discard conflicting annotations, then deduplicate before the split.
    conflicts = data.groupby('_normalized').label.nunique()
    data = data[~data._normalized.isin(conflicts[conflicts > 1].index)]
    data = data.drop_duplicates('_normalized').drop(columns='_normalized')
    counts = data.label.value_counts()
    if set(counts.index) != {'ham', 'spam'} or counts.min() < 10:
        raise ValueError('At least 10 distinct usable emails per class are required.')
    return data.reset_index(drop=True)


def download_corpus():
    raw = ROOT / 'data/raw'
    raw.mkdir(parents=True, exist_ok=True)
    rows, sources = [], []
    for filename, label in ARCHIVES.items():
        path = raw / filename
        if not path.exists():
            print(f'Downloading {filename}...', flush=True)
            for attempt in range(3):
                try:
                    with urlopen(BASE_URL + filename, timeout=30) as response:
                        payload = response.read(30_000_001)
                    break
                except (URLError, TimeoutError, ConnectionError):
                    if attempt == 2:
                        raise
                    print('Download interrupted; retrying...', flush=True)
                    time.sleep(2)
            if len(payload) > 30_000_000:
                raise ValueError('Unexpected archive size.')
            temporary = path.with_suffix('.tmp')
            temporary.write_bytes(payload)
            temporary.replace(path)
        sources.append({'url': BASE_URL + filename,
                        'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        # Never extract archive members to the filesystem.
        with tarfile.open(path, 'r:bz2') as archive:
            for member in archive:
                if not member.isfile() or not member.name.rsplit('/', 1)[-1][:1].isdigit():
                    continue
                if member.size > 2_000_000:
                    continue
                with archive.extractfile(member) as stream:
                    rows.append({'text': parse_email(stream.read()), 'label': label})
    return pd.DataFrame(rows), sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, help='Import a local text,label CSV instead of downloading.')
    parser.add_argument('--output', type=Path, default=ROOT / 'data/processed/emails.csv')
    args = parser.parse_args()
    frame, sources = (pd.read_csv(args.csv), [{'file': args.csv.name}]) if args.csv else download_corpus()
    cleaned = clean_dataset(frame)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(args.output, index=False)
    manifest = {'sources': sources, 'input_rows': len(frame), 'clean_rows': len(cleaned),
                'class_counts': cleaned.label.value_counts().to_dict(),
                'sha256': hashlib.sha256(args.output.read_bytes()).hexdigest()}
    args.output.with_suffix('.manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
