import json
import sys
from pathlib import Path
from engine import CATALOG, execute, fixture

key = sys.argv[1]
path = sys.argv[2] if len(sys.argv) > 2 else ''

for name in CATALOG if key == 'all' else [key]:
    if name not in CATALOG:
        raise SystemExit(f'Unknown blueprint: {name}')
    data = json.loads(Path(path).read_text()) if path else fixture(name)
    print(json.dumps(execute(dict(workflow=name, data=data)), indent=2))
