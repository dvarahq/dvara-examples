"""Dispatch allowlisted local agent blueprints. Results are drafts without external side effects."""
import hashlib
import json
import runpy
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads(Path(__file__).with_name('catalog.json').read_text())


def iso(value):
    return date.fromisoformat(value)


def cents(values):
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError('Expected nonnegative integer amounts')
    return sum(values)


def missing(required, received):
    if not required:
        raise ValueError('Empty requirement list')
    return sorted(set(required) - set(received))


def check(value, sample, key='input'):
    if type(value) is not type(sample):
        raise ValueError('Unexpected type for ' + key)
    if isinstance(value, dict):
        if set(value) != set(sample):
            raise ValueError('Check required and unexpected keys for ' + key)
        for k, v in sample.items():
            check(value[k], v, k)
    elif isinstance(value, list):
        for v in value:
            check(v, sample[0], key)
    elif isinstance(value, str):
        if not value.strip():
            raise ValueError('Blank ' + key)
        if len(sample) == 10 and sample[4:5] == '-' and sample[7:8] == '-':
            iso(value)
    elif type(value) is int and value < 0:
        raise ValueError('Negative ' + key)


def load(name):
    return ROOT / CATALOG[name]['path']


def fixture(name, mode='sample'):
    return json.loads((load(name) / (mode + '.json')).read_text())


def execute(packet):
    key = packet['workflow']
    data = packet['data']
    digest = hashlib.sha256(
        json.dumps(packet, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    try:
        check(data, fixture(key))
        run = runpy.run_path(str(load(key) / 'workflow.py'))['run']
        output, reasons = run(data)
        reasons = [x for x in reasons if x]
    except (KeyError, ValueError, ZeroDivisionError, IndexError, OverflowError) as exc:
        output, reasons = {}, ['Invalid input: ' + str(exc)]
    return dict(
        workflow=key,
        digest=digest,
        route='REVIEW' if reasons else 'DRAFT',
        reasons=reasons,
        output=output,
    )
