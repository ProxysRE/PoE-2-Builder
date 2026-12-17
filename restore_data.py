"""Reassemble versioned datasets and verify all contents before writing locally."""
from pathlib import Path
import argparse, hashlib, io, json, zipfile
ROOT = Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()
def restore(force=False):
    m=json.loads((ROOT/'data/manifest.json').read_text())
    for pack in m['packs']:
        chunks=[]
        for part in pack['parts']:
            block=(ROOT/part['path']).read_bytes()
            if len(block)!=part['size'] or sha(block)!=part['sha256']:
                raise ValueError(f"Corrupt data fragment: {part['path']}")
            chunks.append(block)
        raw=b''.join(chunks)
        if len(raw)!=pack['size'] or sha(raw)!=pack['sha256']:
            raise ValueError(f"Corrupt pack: {pack['name']}")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            expected={f['name']:f['sha256'] for f in pack['files']}
            if set(z.namelist()) != set(expected):
                raise ValueError('Archive differs from manifest')
            verified=[]
            for name,digest in expected.items():
                target=(ROOT/name).resolve()
                if not target.is_relative_to(ROOT):
                    raise ValueError('Unsafe archive path')
                block=z.read(name)
                if sha(block)!=digest:
                    raise ValueError(f'Checksum mismatch: {name}')
                if target.exists() and sha(target.read_bytes())!=digest and not force:
                    raise FileExistsError(f'Local content differs: {name}; use --force to restore original checkpoint')
                verified.append((target,block))
            for target,block in verified:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(block)
        print(f"Restored {pack['name']}: {len(expected)} validated files")
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--force',action='store_true',help='Replace modified materialized datasets with checkpoint')
    restore(p.parse_args().force)
