"""70-symbol daily formatting and scheduler routing; entirely offline."""
import copy
import unittest
from datetime import date
from unittest.mock import patch

from market_sentinel import daily_report as d, scheduled_report as w
from market_sentinel.universe import ARISTOPAPER_SYMBOLS
from test_daily_report import screening
from test_scheduled_report import sessions
import test_preclose as preview


def full_screening():
    template = screening()['results'][0]
    rows = []
    for index, symbol in enumerate(ARISTOPAPER_SYMBOLS):
        row = copy.deepcopy(template)
        row['symbol'] = symbol
        row['latest'].update(k=index*1.5, crossed_below_20=index==0)
        rows.append(row)
    return w.screening_result(date(2026,10,30), rows)


class CompactDailyTests(unittest.TestCase):
    def test_all_seventy_once_one_per_line_with_full_precision_order(self):
        report=full_screening()
        original=copy.deepcopy(report)
        body=w.notification_body(report,dict(kind='opening',observation='2026-11-02',session='2026-10-30'))
        rows=[line.split() for line in body.splitlines() if line.split()[0] in ARISTOPAPER_SYMBOLS]
        self.assertEqual([row[0] for row in rows],list(ARISTOPAPER_SYMBOLS))
        self.assertTrue(all(len(row)==2 for row in rows))
        self.assertIn('70/70',body)
        self.assertIn('Cross↓:1',body)
        self.assertLessEqual(len(body),1024)
        self.assertEqual(report,original)

    def test_partial_all_missing_and_extreme_scores_fit_even_recovery_and_test(self):
        for mode in ('partial','missing','extreme'):
            report=full_screening()
            if mode=='extreme':
                for row in report['results']: row['latest'].update(k=-1.234e250)
            else:
                for i in range(70 if mode=='missing' else 20):
                    report['results'][i]=dict(symbol=ARISTOPAPER_SYMBOLS[i],status='failed')
            report=w.screening_result(date(2026,10,30),report['results'])
            body='TEST\n'+w.notification_body(report,dict(kind='closing',observation='2026-11-02',session='2026-10-30'),recovery=True)
            self.assertLessEqual(len(body),1024)
            rows=[line for line in body.splitlines() if line.split()[0] in ARISTOPAPER_SYMBOLS]
            self.assertEqual(len(rows),70)
            self.assertEqual(len(set(line.split()[0] for line in rows)),70)

    def test_history_accepts_seventy_without_legacy_coverage_warning(self):
        import tempfile,json
        from pathlib import Path
        from market_sentinel import report_history as viewer
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'2026-11-02-opening.json').write_text(json.dumps(full_screening()))
            (root/'state.json').write_text(json.dumps(dict(deliveries={})))
            html=viewer.detail_page(root,'2026-11-02-opening')
        self.assertNotIn('Incomplete or inconsistent symbol coverage',html)
        self.assertIn('WST',html)

    def test_invalid_duplicate_and_stale_data_rejected(self):
        for mode in ('duplicate','stale'):
            report=full_screening()
            if mode=='duplicate':report['results'][0]['symbol']=report['results'][1]['symbol']
            else:report['results'][0]['stale_relative_to_cutoff']=True
            with self.assertRaises(d.ReportError):d.format_daily_report(report,compact=True)

    def test_acquisition_covers_seventy_and_recovery_fetches_only_missing(self):
        report=full_screening()
        report['results'][-1]=dict(symbol=ARISTOPAPER_SYMBOLS[-1],status='failed')
        with patch.object(w,'fetch_history',side_effect=w.TradierError('synthetic network failure')) as fetch:
            result=w.acquire_screening('synthetic',date(2026,10,30),sessions(),previous=report,symbols=ARISTOPAPER_SYMBOLS)
        self.assertEqual(fetch.call_count,1)
        self.assertEqual(fetch.call_args.kwargs['symbol'],ARISTOPAPER_SYMBOLS[-1])
        self.assertEqual(result['summary']['configured_symbols'],70)
        self.assertEqual(result['summary']['usable_latest_symbols'],69)


class DailyWorkerRoutingTests(unittest.TestCase):
    setUp=preview.WorkerTests.setUp
    saved=preview.WorkerTests.saved

    def test_enabled_new_daily_uses_seventy_and_keeps_accepted_legacy_slot(self):
        (self.root/'aristopaper-hourly').touch()
        before=copy.deepcopy(self.saved()['deliveries']['2026-11-02:opening'])
        at=preview.NOW.replace(hour=16,minute=1)
        report=full_screening()
        report['summary']['completed_session']='2026-11-02'
        for row in report['results']:
            row.update(last_session='2026-11-02',completed_through='2026-11-02')
        with patch.object(w,'acquire_screening',return_value=report) as acquire:
            w.run_once(self.root,at)
        self.assertEqual(acquire.call_args.kwargs['symbols'],ARISTOPAPER_SYMBOLS)
        self.assertEqual(self.saved()['deliveries']['2026-11-02:opening'],before)
        self.assertEqual(self.saved()['deliveries']['2026-11-02:closing']['available_symbols'],70)
        self.assertLessEqual(len(self.send.call_args.args[3]),1024)
