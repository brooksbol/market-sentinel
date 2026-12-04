"""Offline CLI universe selection; no operator runtime files or provider access."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from market_sentinel import tradier_report as cli,tradier
from market_sentinel.universe import ARISTOPAPER_SYMBOLS,SYMBOLS
from test_tradier import fixture,END,START


class CLIUniverseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.addCleanup(patch.stopall)
        patch.object(cli,'RUNTIME',self.root).start()
        self.token=patch.object(cli,'load_token',return_value='synthetic-token').start()
        self.rows=fixture();self.rows['history']['day'][-1]['date']=str(END)
        self.fetch=patch.object(cli,'fetch_history',side_effect=lambda token,**kw:tradier.normalize_history(self.rows,**kw)).start()
        self.args=['--environment','production','--start',str(START),'--end',str(END),'--completed-through',str(END)]

    def run_cli(self,*extra,fetch=True):
        out=io.StringIO()
        with redirect_stdout(out):code=cli.main(self.args+list(extra)+(['--fetch'] if fetch else []))
        return code,json.loads(out.getvalue()) if fetch else out.getvalue()

    def test_active_flag_selects_all_70_and_identifies_membership_and_coverage(self):
        marker=self.root/'aristopaper-hourly';marker.touch();before=marker.read_bytes()
        code,result=self.run_cli()
        self.assertEqual(code,0)
        self.assertEqual(result['universe'],dict(requested='active',selected='aristopaper',symbols=list(ARISTOPAPER_SYMBOLS)))
        self.assertCountEqual([c.kwargs['symbol'] for c in self.fetch.call_args_list],list(ARISTOPAPER_SYMBOLS))
        self.assertEqual(result['summary']['configured_symbols'],70)
        self.assertEqual(result['summary']['usable_latest_symbols'],70)
        self.assertEqual(result['summary']['universe'],'aristopaper')
        self.assertEqual(len(result['results']),70)
        self.assertEqual(marker.read_bytes(),before)
        self.assertEqual(list(self.root.iterdir()),[marker])

    def test_active_without_flag_selects_original_19_without_creating_state(self):
        code,result=self.run_cli()
        self.assertEqual(code,0)
        self.assertEqual(result['universe']['selected'],'original')
        self.assertEqual(result['summary']['configured_symbols'],19)
        self.assertEqual(result['universe']['symbols'],list(SYMBOLS))
        self.assertEqual(list(self.root.iterdir()),[])

    def test_explicit_original_overrides_active_flag(self):
        (self.root/'aristopaper-hourly').touch()
        code,result=self.run_cli('--universe','original')
        self.assertEqual(code,0)
        self.assertEqual(self.fetch.call_count,19)
        self.assertEqual(result['universe']['requested'],'original')
        self.assertEqual(result['universe']['symbols'],list(SYMBOLS))

    def test_explicit_aristopaper_selects_70_without_enabling_trial(self):
        code,result=self.run_cli('--universe','aristopaper')
        self.assertEqual(code,0)
        self.assertEqual(self.fetch.call_count,70)
        self.assertEqual(result['universe']['requested'],'aristopaper')
        self.assertFalse((self.root/'aristopaper-hourly').exists())

    def test_dry_run_names_active_universe_without_credentials_or_requests(self):
        (self.root/'aristopaper-hourly').touch()
        code,out=self.run_cli(fetch=False)
        self.assertEqual(code,2)
        self.assertIn('aristopaper (70 symbols',out)
        self.assertIn('No data fetched',out)
        self.token.assert_not_called();self.fetch.assert_not_called()

    def test_failure_of_one_symbol_retains_other_69_and_sanitized_coverage(self):
        def fetch(token,**kw):
            if kw['symbol']=='BF.B':raise tradier.TradierError('Use one uppercase equity symbol.')
            return tradier.normalize_history(self.rows,**kw)
        self.fetch.side_effect=fetch
        code,result=self.run_cli('--universe','aristopaper')
        self.assertEqual(code,1)
        self.assertEqual(self.fetch.call_count,70)
        self.assertEqual(result['summary']['usable_latest_symbols'],69)
        self.assertEqual(result['summary']['status'],'incomplete')
        bad=next(row for row in result['results'] if row['symbol']=='BF.B')
        self.assertNotIn('latest',bad)
        self.assertEqual(len(result['results']),70)

    def test_access_or_quota_stop_retains_all_selected_rows_without_extra_requests(self):
        self.fetch.side_effect=tradier.TradierError('Tradier rate limit reached.',stop_batch=True)
        code,result=self.run_cli('--universe','aristopaper')
        self.assertEqual(code,1);self.assertEqual(self.fetch.call_count,1)
        self.assertEqual(len(result['results']),70)
        self.assertEqual(sum(row['status'].startswith('not attempted') for row in result['results']),69)
        self.assertEqual(result['summary']['usable_latest_symbols'],0)

    def test_marker_directory_is_not_an_enabled_trial(self):
        (self.root/'aristopaper-hourly').mkdir()
        _,result=self.run_cli()
        self.assertEqual(result['summary']['configured_symbols'],19)
