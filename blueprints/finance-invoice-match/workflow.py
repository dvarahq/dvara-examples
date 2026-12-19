"""Reconcile invoiced units, purchase price and receipt quantity before preparing a posting draft."""
from engine import iso, cents, missing


def run(x):
    amount=x['units']*x['unit_price']
    return dict(expected_total=amount,variance=x['total']-amount),[
        len({x['po'],x['invoice_po'],x['receipt_po']})!=1 and 'PO mismatch',
        not 0<x['units']<=min(x['received'],x['ordered']) and 'Quantity exception',
        amount!=x['total'] and 'Price variance',x['duplicate'] and 'Duplicate invoice']
