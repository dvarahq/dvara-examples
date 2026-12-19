"""Assemble a payer submission checklist and route incomplete or urgent referrals to staff."""
from engine import iso, cents, missing


def run(x):
    absent=missing(x['required'],x['attached'])
    return dict(missing=absent,queue='urgent desk' if x['urgent'] else 'authorization staff'),[x['urgent'] and 'Immediate staff handoff',bool(absent) and 'Missing attachment',x['service']!=x['order_service'] and 'Service conflict']
