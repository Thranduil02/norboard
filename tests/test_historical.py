import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from norboard.historical import harmonise

def test_cluster_merged_when_county_missing_from_returns():
    m, used = harmonise({'08001', '08013', '08059', '08123'}, {'08001', '08013', '08059', '08123'},
                        {'08001', '08013', '08014', '08059', '08123'})
    assert used == ['08_BROOMFIELD'] and m['08014'] == '08_BROOMFIELD'

def test_cluster_not_merged_when_consistent():
    s = {'08001', '08013', '08014', '08059', '08123'}
    assert harmonise(s, s, s) == ({}, [])

def test_abolished_city_merged_into_parent():
    m, used = harmonise({'51005', '51560'}, {'51005', '51560'}, {'51005'})
    assert m == {'51005': '51_ALLEGHANY', '51560': '51_ALLEGHANY'}

from norboard.historical import incomplete_units
import numpy as np

def test_incomplete_unit_detected():
    V = np.array([500., 30., 9.]); ref = np.array([520., 31., 400.])   # low turnout is fine; missing votes are not
    assert incomplete_units(V, ref).tolist() == [False, False, True]
    assert incomplete_units([5.], [np.nan]).tolist() == [False]


def test_candidate_spellings_merged():
    import importlib.util, os
    import pandas as pd
    spec = importlib.util.spec_from_file_location('rh', os.path.join(os.path.dirname(__file__), '..', 'scripts',
                                                                      'run_historical.py'))
    rh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rh)
    g = pd.DataFrame({'candidate': ['Moran, Jerry', 'Jerry Moran', 'Robert D. Garrard', 'Robert Garrard',
                                    'All other candidates'], 'votes': [10.0, 5.0, 3.0, 1.0, 2.0]})
    out, n = rh.canonical_names(g)
    assert n == 2
    assert set(out.candidate) == {'Moran, Jerry', 'Robert D. Garrard', 'All other candidates'}
    assert out.groupby('candidate').votes.sum()['Moran, Jerry'] == 15.0
