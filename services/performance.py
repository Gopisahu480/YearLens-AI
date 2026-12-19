"""Bounded session-local memoization; never share personal data across users."""
from collections import OrderedDict
from hashlib import sha256
import json
from time import perf_counter


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()


class SessionCache:
    def __init__(self, capacity=32):
        self.capacity = capacity
        self.items = OrderedDict()
        self.hits = self.misses = 0
        self.compute_seconds = 0.0

    def get(self, key, compute, cache_if=lambda value: value is not None):
        if key in self.items:
            self.hits += 1
            self.items.move_to_end(key)
            return self.items[key]
        self.misses += 1
        start = perf_counter()
        try:
            value = compute()
        finally:
            self.compute_seconds += perf_counter() - start
        if cache_if(value):
            self.items[key] = value
            while len(self.items) > self.capacity:
                self.items.popitem(last=False)
        return value


def file_key(files):
    return tuple((name, sha256(content).hexdigest()) for name, content in files)


def monthly_summary(df):
    import pandas as pd
    if 'date' not in df.columns:
        return pd.DataFrame()
    chart = df.copy()
    chart['month'] = pd.to_datetime(chart['date'], errors='coerce', utc=True).dt.strftime('%Y-%m')
    for col in ('hours', 'stress'):
        if col in chart:
            chart[col] = pd.to_numeric(chart[col], errors='coerce')
    groups = chart.groupby('month')
    result = groups.size().rename('Activities').to_frame()
    if 'hours' in chart:
        result['Workload hours'] = groups['hours'].sum(min_count=1)
    if 'stress' in chart:
        result['Mean reported stress'] = groups['stress'].mean()
    return result
