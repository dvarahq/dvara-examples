"""Dispatch allowlisted DVARA agent blueprints.

Supports two modes:
1. Offline deterministic verification (default): validates strict input schema,
   runs deterministic routing rules, and computes a SHA-256 packet digest.
2. Live DVARA AI Gateway mode (when DVARA_BASE_URL + DVARA_API_KEY are set):
   also sends a governed /chat/completions call through the DVARA Open Source
   AI Gateway (with configured pii.action: REDACT and HMAC-signed audit trail).
"""
import hashlib
import json
import os
import runpy
import urllib.error
import urllib.request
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


def call_dvara_gateway(workflow, route, reasons, data, base_url, api_key, model='mock/test-model'):
    """Send one governed completion through the DVARA Open Source AI Gateway."""
    endpoint = base_url.rstrip('/') + '/chat/completions'
    prompt = (
        f"Workflow={workflow} Route={route} Reasons={reasons} "
        f"Payload={json.dumps(data, sort_keys=True)}"
    )
    body = json.dumps({
        'model': model,
        'messages': [{'role': 'user', 'content': prompt}],
        'temperature': 0.2,
    }).encode('utf-8')
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode('utf-8'))
    choice = (payload.get('choices') or [{}])[0]
    message = (choice.get('message') or {}).get('content', '')
    return {
        'endpoint': endpoint,
        'model': payload.get('model', model),
        'response_id': payload.get('id', ''),
        'governed_reply': message,
    }


def execute(packet, gateway_url=None, api_key=None, model=None):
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

    route = 'REVIEW' if reasons else 'DRAFT'
    result = dict(
        workflow=key,
        digest=digest,
        route=route,
        reasons=reasons,
        output=output,
    )

    resolved_url = gateway_url or os.environ.get('DVARA_BASE_URL', '').strip()
    resolved_key = api_key or os.environ.get('DVARA_API_KEY', '').strip()
    resolved_model = model or os.environ.get('DVARA_MODEL', 'mock/test-model').strip()
    if resolved_url and resolved_key:
        result['dvara_gateway'] = call_dvara_gateway(
            key, route, reasons, data, resolved_url, resolved_key, resolved_model
        )
    return result
