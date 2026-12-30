"""Subscription decision logic, no server needed: product mapping, the
RevenueCat event → state decisions, and the REST subscriber mapping.
(The API behaviour is covered by tests/test_payments.py.)"""
import time

import pytest

import subscription_routes as sr

NOW = 1_800_000_000.0
PAID = {'plan_id': 'premium', 'paid_source': 'revenuecat', 'current_period_end': NOW + 1000}


def ev(etype, **kw):
    base = {'type': etype, 'product_id': 'premium_yearly', 'entitlement_ids': ['premium'],
            'period_type': 'NORMAL', 'expiration_at_ms': (NOW + 3600) * 1000,
            'purchased_at_ms': NOW * 1000, 'store': 'APP_STORE'}
    base.update(kw)
    return base


@pytest.mark.parametrize('pid,expect', [
    ('premium_monthly', ('premium', 'monthly')),
    ('premium_yearly', ('premium', 'yearly')),
    ('premium_yearly:annual-base', ('premium', 'yearly')),
    ('premium_weekly', None), ('', None), (None, None),
])
def test_product_info(pid, expect):
    info = sr.product_info(pid)
    assert (info and (info['plan_id'], info['billing_period'])) == (expect or None)


def test_entitlement_ranking():
    assert sr.plan_for_entitlements(['basic', 'premium']) == 'premium'
    assert sr.plan_for_entitlements(['pro']) == 'pro'
    assert sr.plan_for_entitlements(['unknown']) is None
    assert sr.plan_for_entitlements(None) is None


def test_offered_plans_and_prices():
    offered = [p for p in sr.SUBSCRIPTION_PLANS.values() if p.get('offered')]
    assert [p['id'] for p in offered] == ['free', 'premium']
    assert sr.SUBSCRIPTION_PLANS['pro']['legacy'] is True
    prices = {p['product_id']: p for p in sr.SUBSCRIPTION_PLANS['premium']['prices']}
    assert prices['premium_monthly']['price'] == 599
    assert prices['premium_yearly']['price'] == 3999 and prices['premium_yearly']['trial_days'] == 7


def test_trial_purchase_decision():
    upd, res = sr.rc_event_update(ev('INITIAL_PURCHASE', period_type='TRIAL'), {}, now=NOW)
    assert res == 'granted' and upd['is_trial'] and upd['status'] == 'trialing'
    assert upd['billing_period'] == 'yearly' and upd['store'] == 'app_store'
    assert upd['current_period_end'] == NOW + 3600


def test_unknown_product_and_expired_grants():
    assert sr.rc_event_update(ev('INITIAL_PURCHASE', product_id='x', entitlement_ids=[]), {}, now=NOW) == (None, 'unknown_product')
    assert sr.rc_event_update(ev('RENEWAL', expiration_at_ms=(NOW - 1) * 1000), {}, now=NOW) == (None, 'already_expired')
    assert sr.rc_event_update(ev('RENEWAL', expiration_at_ms=None), {}, now=NOW) == (None, 'already_expired')


def test_cancellation_variants():
    upd, res = sr.rc_event_update(ev('CANCELLATION', cancel_reason='UNSUBSCRIBE'), PAID, now=NOW)
    assert res == 'cancel_at_period_end' and upd['cancel_at_period_end'] is True and 'plan_id' not in upd
    upd, res = sr.rc_event_update(ev('CANCELLATION', cancel_reason='CUSTOMER_SUPPORT'), PAID, now=NOW)
    assert res == 'revoked' and upd['status'] == 'refunded' and upd['paid_source'] is None
    upd, res = sr.rc_event_update(ev('CANCELLATION', cancel_reason='UNKNOWN',
                                     expiration_at_ms=(NOW - 5) * 1000), PAID, now=NOW)
    assert res == 'revoked'
    assert sr.rc_event_update(ev('CANCELLATION'), {**PAID, 'paid_source': 'stripe'}, now=NOW)[1] == 'not_revenuecat'


def test_billing_issue_and_access_end():
    upd, res = sr.rc_event_update(ev('BILLING_ISSUE', grace_period_expiration_at_ms=(NOW + 9000) * 1000), PAID, now=NOW)
    assert res == 'billing_issue' and upd['status'] == 'grace_period'
    assert sr.access_end({**PAID, **upd}) == NOW + 9000
    assert sr.access_end({}) is None


def test_product_change_records_pending_period():
    upd, res = sr.rc_event_update(ev('PRODUCT_CHANGE', product_id='premium_monthly',
                                     new_product_id='premium_yearly'), PAID, now=NOW)
    assert res == 'product_change_pending' and upd['pending_billing_period'] == 'yearly'
    # Missed purchase: PRODUCT_CHANGE grants, keeping the pending change.
    upd, res = sr.rc_event_update(ev('PRODUCT_CHANGE', product_id='premium_monthly',
                                     new_product_id='premium_yearly'), {}, now=NOW)
    assert res == 'granted' and upd['billing_period'] == 'monthly' and upd['pending_billing_period'] == 'yearly'


def test_informational_events_change_nothing():
    for t in ('NON_RENEWING_PURCHASE', 'SUBSCRIBER_ALIAS', 'EXPERIMENT_ENROLLMENT', 'WHATEVER'):
        assert sr.rc_event_update(ev(t), PAID, now=NOW) == (None, 'ignored')


def test_auth_comparison_is_exact(monkeypatch):
    monkeypatch.setattr(sr, 'REVENUECAT_WEBHOOK_AUTH', 'secret-value')
    assert sr._auth_ok('secret-value')
    for bad in (None, '', 'secret-valu', 'secret-value ', 'Bearer secret-value', 'sécret'):
        assert not sr._auth_ok(bad)


def _iso(ts):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts))


def test_state_from_subscriber_active_trial():
    now = time.time()
    sub = {'entitlements': {'premium': {'expires_date': _iso(now + 3600), 'product_identifier': 'premium_yearly',
                                        'purchase_date': _iso(now - 60), 'grace_period_expires_date': None}},
           'subscriptions': {'premium_yearly': {'period_type': 'trial', 'store': 'app_store', 'is_sandbox': True,
                                                'unsubscribe_detected_at': _iso(now - 10)}}}
    upd = sr.state_from_subscriber(sub, now=now)
    assert upd['plan_id'] == 'premium' and upd['is_trial'] and upd['billing_period'] == 'yearly'
    assert upd['cancel_at_period_end'] is True and upd['rc_environment'] == 'SANDBOX'


def test_state_from_subscriber_expired_or_grace():
    now = time.time()
    expired = {'entitlements': {'premium': {'expires_date': _iso(now - 60), 'product_identifier': 'premium_monthly'}}}
    assert sr.state_from_subscriber(expired, now=now) is None
    grace = {'entitlements': {'premium': {'expires_date': _iso(now - 60), 'grace_period_expires_date': _iso(now + 600),
                                          'product_identifier': 'premium_monthly'}},
             'subscriptions': {'premium_monthly': {'billing_issues_detected_at': _iso(now - 100)}}}
    upd = sr.state_from_subscriber(grace, now=now)
    assert upd['status'] == 'grace_period' and upd['billing_issue'] is True
    assert sr.state_from_subscriber({}, now=now) is None
