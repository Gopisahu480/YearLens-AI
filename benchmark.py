"""Offline benchmark: actual evidence validation, no network or simulated latency."""
from time import perf_counter
from services.evidence import validate_evidence
from services.performance import SessionCache, fingerprint

records=[{'evidence_id':f'E{i:03d}','activity':'Synthetic activity'} for i in range(1,501)]
answer='\n'.join(f'Activity recorded [E{i:03d}]' for i in range(1,501))
N=200
start=perf_counter()
for _ in range(N): expected=validate_evidence(answer,records)
baseline=perf_counter()-start
cache=SessionCache()
start=perf_counter()
for _ in range(N):
    actual=cache.get((fingerprint(answer),fingerprint(records)),lambda:validate_evidence(answer,records))
optimized=perf_counter()-start
assert actual==expected
print(f'Workload: {N} repeated validations, 500 records, 500 citations')
print(f'Baseline: {baseline:.6f}s; cached: {optimized:.6f}s')
print(f'Speedup: {baseline/optimized:.2f}x; cache hits: {cache.hits}/{N}')
print('No live Gemini latency or token savings measured.')
