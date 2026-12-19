from services.performance import SessionCache, fingerprint, file_key
import pytest

def test_repeat_avoids_compute():
    c = SessionCache(); calls=[]
    def compute():
        calls.append(1); return 'answer'
    assert c.get('a',compute)==c.get('a',compute)=='answer'
    assert len(calls)==1 and c.hits==1

def test_isolation():
    a,b=SessionCache(),SessionCache()
    assert a.get('x',lambda:'private')=='private'
    assert b.get('x',lambda:'other')=='other'

def test_lru_bound():
    c=SessionCache(2)
    for k in range(3): c.get(k,lambda:k)
    assert list(c.items)==[1,2]

def test_failure_not_cached():
    c=SessionCache()
    assert c.get('x',lambda:None) is None
    assert c.get('x',lambda:'ok')=='ok'

def test_exception_not_cached():
    c=SessionCache()
    def fail(): raise ValueError('failed')
    with pytest.raises(ValueError): c.get('x',fail)
    assert not c.items

def test_changed_inputs():
    assert file_key([('a.csv',b'a')])!=file_key([('a.csv',b'b')])
    assert fingerprint(['prompt',[{'evidence_id':'E001'}]])!=fingerprint(['prompt',[]])
