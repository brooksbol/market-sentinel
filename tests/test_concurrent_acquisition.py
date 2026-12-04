"""Offline concurrency, cancellation, quota and numerical equivalence proofs."""
import json
import threading
import time
import unittest
from datetime import date,timedelta
from unittest.mock import patch

from market_sentinel import acquisition as a,scheduled_report as w,preclose as p,tradier
from market_sentinel.universe import ARISTOPAPER_SYMBOLS
from test_preclose import minutes,history,NOW,SLOT
import test_scheduled_report as support


def failed(symbol,error,*,attempted=True):
    return dict(symbol=symbol,status='failed',attempted=attempted)


class PoolTests(unittest.TestCase):
    def test_at_most_four_overlap_and_results_keep_input_order(self):
        lock=threading.Lock();active=peak=0;barrier=threading.Barrier(4)
        def operation(symbol):
            nonlocal active,peak
            with lock:active+=1;peak=max(peak,active)
            if symbol<4:barrier.wait(timeout=2)
            time.sleep(.002*(8-symbol))
            with lock:active-=1
            return dict(symbol=symbol,status='calculated')
        rows=a.collect_symbols(range(8),operation,failed)
        self.assertEqual(peak,4)
        self.assertEqual([row['symbol'] for row in rows],list(range(8)))

    def test_slow_first_symbol_does_not_stop_peers_from_advancing(self):
        released=threading.Event();peers=[]
        def operation(symbol):
            if symbol==0:
                if not released.wait(2):raise RuntimeError('Peers failed to advance')
            else:
                peers.append(symbol)
                if symbol==7:released.set()
            return dict(symbol=symbol,status='calculated')
        rows=a.collect_symbols(range(8),operation,failed)
        self.assertEqual(len(peers),7)
        self.assertTrue(all(row['status']=='calculated' for row in rows))

    def test_auth_stop_cancels_new_work_and_second_stage_of_other_jobs(self):
        barrier=threading.Barrier(4);stopping=threading.Event();second=[]
        def operation(symbol):
            barrier.wait(timeout=2)
            if symbol==0:
                stopping.set()
                raise tradier.TradierError('Safe auth failure',stop_batch=True)
            stopping.wait(2);time.sleep(.02)
            a.check_request();second.append(symbol)
            return dict(symbol=symbol,status='calculated')
        rows=a.collect_symbols(range(20),operation,failed)
        self.assertEqual(second,[])
        self.assertEqual(len(rows),20)
        self.assertTrue(all(not row['attempted'] for row in rows[4:]))

    def test_single_symbol_failure_does_not_stop_full_coverage(self):
        def operation(symbol):
            if symbol==3:raise TimeoutError('synthetic-secret')
            return dict(symbol=symbol,status='calculated')
        rows=a.collect_symbols(range(70),operation,failed)
        self.assertEqual(sum(row['status']=='calculated' for row in rows),69)
        self.assertEqual(len(rows),70)

    def test_guard_is_rechecked_after_wait_before_request(self):
        clock=[0.];calls=[]
        def guard():
            if clock[0]>=.3:raise RuntimeError('expired')
        budget=a.RequestBudget(1,clock=lambda:clock[0],sleep=lambda delay:clock.__setitem__(0,clock[0]+delay))
        def operation(symbol):budget.acquire();calls.append(symbol);return dict(symbol=symbol,status='calculated')
        rows=a.collect_symbols(range(2),operation,failed,workers=1,guard=guard)
        self.assertEqual(calls,[0]);self.assertEqual(rows[1]['status'],'failed')


class BudgetTests(unittest.TestCase):
    def test_production_and_sandbox_rolling_request_caps(self):
        for rpm in (90,45):
            clock=[0.];starts=[]
            gate=a.RequestBudget(rpm,clock=lambda:clock[0],sleep=lambda delay:clock.__setitem__(0,clock[0]+delay))
            for _ in range(140):gate.acquire();starts.append(clock[0])
            self.assertTrue(all(starts[i]-starts[i-rpm]>=60-1e-9 for i in range(rpm,len(starts))))
            self.assertLessEqual(sum(0<=x<60-1e-9 for x in starts),rpm)

    def test_parallel_workers_share_one_request_start_budget(self):
        clock=[0.];lock=threading.Lock()
        def sleep(delay):
            with lock:clock[0]+=delay
        gate=a.RequestBudget(90,clock=lambda:clock[0],sleep=sleep)
        def operation(symbol):return dict(symbol=symbol,start=gate.acquire())
        rows=a.collect_symbols(range(140),operation,failed)
        starts=sorted(row['start'] for row in rows)
        self.assertTrue(all(starts[i]-starts[i-90]>=60-1e-9 for i in range(90,len(starts))))
        self.assertGreaterEqual(starts[-1],60.)

    def test_provider_low_remaining_headers_defer_requests(self):
        clock=[0.]
        gate=a.RequestBudget(90,clock=lambda:clock[0],sleep=lambda delay:clock.__setitem__(0,clock[0]+delay))
        with patch.object(a.time,'time',return_value=1000):
            gate.observe({'X-Ratelimit-Allowed':'120','X-Ratelimit-Available':'1','X-Ratelimit-Expiry':'1005000'})
        gate.acquire();self.assertGreaterEqual(clock[0],5.)
        gate.observe({'X-Ratelimit-Allowed':None})

    def test_lower_advertised_limit_reduces_the_local_budget(self):
        clock=[0.]
        gate=a.RequestBudget(90,clock=lambda:clock[0],sleep=lambda delay:clock.__setitem__(0,clock[0]+delay))
        gate.observe({'X-Ratelimit-Allowed':'40','X-Ratelimit-Available':'39','X-Ratelimit-Expiry':'1005000'})
        self.assertEqual(gate.limit,30)
        starts=[gate.acquire() for _ in range(31)]
        self.assertEqual(starts[29],0.);self.assertGreaterEqual(starts[30],60.)

    def test_http_guard_runs_after_rate_wait_and_before_open(self):
        cancelled=[False]
        def gate(env):cancelled[0]=True
        def guard():
            if cancelled[0]:raise RuntimeError('expired')
        def operation(symbol):return tradier._get_json('synthetic','production','calendar',{})
        with patch.object(tradier,'request_slot',side_effect=gate),patch.object(tradier,'build_opener') as build:
            rows=a.collect_symbols(['one'],operation,failed,guard=guard)
        build.return_value.open.assert_not_called()
        self.assertEqual(rows[0]['status'],'failed')


class IntegrationTests(unittest.TestCase):
    def test_daily_parallel_equals_serial_and_retained_successes_are_not_requested(self):
        def fetch(token,**kw):return history(token,**kw)
        with patch.object(w,'fetch_history',side_effect=fetch):
            serial=w.acquire_screening('synthetic',date(2026,10,30),support.sessions(),workers=1)
            parallel=w.acquire_screening('synthetic',date(2026,10,30),support.sessions(),workers=4)
        for report in (serial,parallel):
            report.pop('evidence_timestamp')
            for row in report['results']:row.pop('evidence_timestamp')
        self.assertEqual(serial,parallel)
        with patch.object(w,'fetch_history') as get:
            cached=w.acquire_screening('synthetic',date(2026,10,30),support.sessions(),previous=parallel)
        get.assert_not_called();self.assertEqual(cached['results'],parallel['results'])

    def test_preclose_parallel_equals_serial_values_order_and_crossings(self):
        with patch.object(p,'fetch_history',side_effect=history),patch.object(p,'_get_json',return_value=minutes()):
            serial=p.acquire('synthetic',SLOT,support.sessions(),lambda:NOW,workers=1)
            parallel=p.acquire('synthetic',SLOT,support.sessions(),lambda:NOW,workers=4)
        self.assertEqual(serial,parallel)
        self.assertEqual(p.message(serial,SLOT),p.message(parallel,SLOT))

    def test_deadline_prevents_any_later_minute_requests(self):
        clock=[NOW];lock=threading.Lock()
        def fetch(token,**kw):
            with lock:clock[0]=NOW.replace(hour=16,minute=0)
            return history(token,**kw)
        with patch.object(p,'fetch_history',side_effect=fetch),patch.object(p,'_get_json') as get:
            report=p.acquire('synthetic',SLOT,support.sessions(),lambda:clock[0])
        get.assert_not_called();self.assertEqual(report['summary']['usable_latest_symbols'],0)
