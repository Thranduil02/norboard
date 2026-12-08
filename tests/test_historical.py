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
