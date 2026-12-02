"""Bounded parallel symbol reads and a process-local market-data request budget.

No persistence, credentials, retries or delivery. Ledger writes stay on the caller.
"""
from collections import deque
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from threading import Event, Lock, local
import time

MAX_WORKERS = 4
_CONTEXT = local()


class BatchStopped(Exception):
    def __init__(self, reason):
        self.reason = reason


def check_request():
    """Recheck batch cancellation/deadline immediately before a provider read."""
    guard = getattr(_CONTEXT, 'guard', None)
    if guard is not None: guard()


def mark_request_started():
    if hasattr(_CONTEXT,'guard'): _CONTEXT.request_started = True


class RequestBudget:
    def __init__(self, per_minute, *, clock=time.monotonic, sleep=time.sleep):
        self.limit = int(per_minute)
        if self.limit < 1: raise ValueError('A positive request budget is required.')
        self.clock, self.sleep = clock, sleep
        self.starts = deque()
        self.blocked_until = 0.
        self.lock = Lock()

    def acquire(self):
        while True:
            check_request()
            with self.lock:
                now = self.clock()
                while self.starts and self.starts[0] <= now-60: self.starts.popleft()
                delay = max(0., self.blocked_until-now)
                if len(self.starts) >= self.limit:
                    delay = max(delay,self.starts[0]+60-now)
                if delay <= 0:
                    self.starts.append(now)
                    return now
            self.sleep(min(delay, .1))  # Cancellation and preview expiry remain responsive.

    def observe(self, headers):
        """Conservatively respect low remaining quota/lower server-advertised limits."""
        try:
            values = [headers.get(key) for key in ('X-Ratelimit-Allowed','X-Ratelimit-Available','X-Ratelimit-Expiry')]
            if any(type(value) not in (str,int) for value in values): return
            allowed, available, expiry = map(int,values)
            expiry /= 1000
        except (AttributeError, TypeError, ValueError, OverflowError):
            return
        with self.lock:
            if allowed > 0: self.limit = min(self.limit,max(1,int(allowed*.75)))
            if available <= MAX_WORKERS:
                self.blocked_until = max(self.blocked_until,self.clock()+max(0.,min(65.,expiry-time.time())))


# 25% headroom below published per-token limits; shared by all reads in this process.
BUDGETS = {'production': RequestBudget(90), 'sandbox': RequestBudget(45)}


def request_slot(environment):
    BUDGETS[environment].acquire()


def collect_symbols(symbols, operation, failed, *, workers=MAX_WORKERS, guard=None):
    """At most four in flight; ordered output, no full-universe submission queue.

    A stop-batch error prevents new jobs/HTTP starts. Already running HTTP cannot
    be recalled; its verified result is retained. No automatic request retries.
    """
    if not 1 <= workers <= MAX_WORKERS: raise ValueError('Use one to four acquisition workers.')
    symbols = tuple(symbols)
    stopped, lock = Event(), Lock()
    reason = [None]
    results = {}
    def checked():
        if stopped.is_set(): raise BatchStopped(reason[0])
        if guard is not None: guard()
    def run(symbol):
        _CONTEXT.guard = checked
        _CONTEXT.request_started = False
        try:
            checked()
            return operation(symbol)
        except BatchStopped as error:
            return failed(symbol,error.reason,attempted=_CONTEXT.request_started)
        except Exception as error:
            if getattr(error,'stop_batch',False):
                with lock:
                    if not stopped.is_set(): reason[0]=error;stopped.set()
            return failed(symbol,error,attempted=True)
        finally:
            del _CONTEXT.guard
            del _CONTEXT.request_started
    index = 0
    with ThreadPoolExecutor(max_workers=workers,thread_name_prefix='sentinel-data') as pool:
        pending = {}
        while pending or (index < len(symbols) and not stopped.is_set()):
            while index < len(symbols) and len(pending) < workers and not stopped.is_set():
                symbol=symbols[index];index+=1
                pending[pool.submit(run,symbol)]=symbol
            if not pending: break
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for future in done:
                symbol=pending.pop(future);results[symbol]=future.result()
    for symbol in symbols[index:]: results[symbol]=failed(symbol,reason[0],attempted=False)
    return [results[symbol] for symbol in symbols]
