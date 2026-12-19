"""Reconcile company identity and expiry against registration and ownership evidence."""
from engine import iso, cents, missing


def run(x):
    absent=missing(['registration','ownership'],x['files'])
    return dict(missing=absent),[bool(absent) and 'Incomplete packet',x['id']!=x['registry_id'] and 'Registry ID mismatch',x['name'].casefold()!=x['registry_name'].casefold() and 'Entity mismatch',iso(x['expiry'])<iso(x['asof']) and 'Expired evidence']
