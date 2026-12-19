"""Verify all public DVARA industry blueprints pass sample (DRAFT) and exception (REVIEW) cases."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'runner'))
from engine import CATALOG, execute, fixture

for name in CATALOG:
    ok = execute(dict(workflow=name, data=fixture(name, 'sample')))
    assert ok['route'] == 'DRAFT', f'{name} sample expected DRAFT, got {ok}'
    exc = execute(dict(workflow=name, data=fixture(name, 'exception')))
    assert exc['route'] == 'REVIEW', f'{name} exception expected REVIEW, got {exc}'
    assert exc['reasons'], f'{name} exception expected non-empty reasons'

print(f'All {len(CATALOG)} blueprints passed ({len(CATALOG) * 2} cases verified).')
