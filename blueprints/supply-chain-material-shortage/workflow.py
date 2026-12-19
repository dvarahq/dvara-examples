def run(data):
    if not data['units'] or not data['components']:
        raise ValueError('Supply a positive build quantity and a bill of materials')
    materials = {}
    reasons = []
    for row in data['components']:
        part = row['part']
        if part in materials or not row['per_unit']:
            raise ValueError('Use unique components with positive quantities')
        available = row['on_hand'] - row['reserved']
        if available < 0:
            raise ValueError('Reservations exceed stock for ' + part)
        required = data['units'] * row['per_unit']
        short = max(0, required - available)
        materials[part] = dict(required=required, available=available, short=short)
        if short:
            reasons.append(f'{part} short by {short} units')
    return dict(order=data['order'], materials=materials), reasons
