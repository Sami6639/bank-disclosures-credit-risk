import hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
rows=(base/'SHA256.txt').read_text().splitlines()
for line in rows:
    expected,name=line.split('  ',1)
    if hashlib.sha256((base/name).read_bytes()).hexdigest()!=expected:
        raise SystemExit('Checksum differs for '+name)
print('Files verified:',len(rows))
