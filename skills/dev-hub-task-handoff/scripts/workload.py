from datetime import date
from decimal import Decimal
from evidence import require, text


def hours(value):
    require(type(value) in (int, float), 'INVALID_HOURS')
    result = Decimal(str(value))
    require(result.is_finite() and 0 <= result <= 24, 'INVALID_HOURS')
    return result


def validate(record, after):
    work = record['workload']
    day = date.fromisoformat(work['date'])
    require(day.isoformat() == work['date'], 'INVALID_DATE')
    require(work['basis'] in ('measured_active_time', 'activity_estimate'), 'INVALID_BASIS')
    require(text(work['ledger_ref']), 'MISSING_LEDGER')
    total = Decimal(0)
    for activity in work['activities']:
        value = hours(activity['hours'])
        require(value > 0 and text(activity['description']), 'INVALID_ACTIVITY')
        total += value
    require(0 < total <= 24, 'DAILY_LIMIT')
    if work['basis'] == 'activity_estimate':
        require(total % Decimal('0.5') == 0, 'ESTIMATE_STEP')
    delta = total - hours(work['registered_hours'])
    if after and record.get('reused'):
        require(delta == 0 and hours(work['real_workload']) == 0, 'UNRECONCILED_REUSE')
    else:
        require(delta > 0 and hours(work['real_workload']) == delta, 'WORKLOAD_DELTA')
    if after:
        result = record['readback']
        require(result['date'] == work['date'] and hours(result['registered_hours']) == total,
                'LEDGER_MISMATCH')
