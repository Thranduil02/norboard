import numpy as np
import pandas as pd

from norboard import long_series as LS


def _write(tmp, name, text):
    p = tmp / name
    p.write_text(text)
    return p


def test_read_cencounts_headers_with_and_without_fips(tmp_path):
    _write(tmp_path, 'aa190090.txt', """ FIPS 1990 1980 1970 1960
01000 10 9 8 7 State
01001 6 5 4 --- A County
              1950 1940 1930 1920
01001 --- --- --- --- A County
""")
    d = LS.read_cencounts(str(tmp_path))
    assert set(d.year) == {1990, 1980, 1970, 1960, 1950, 1940, 1930, 1920}
    a = d[d.fips == '01001'].set_index('year').P
    assert a[1990] == 6 and np.isnan(a[1960])
    assert '01000' not in set(d.fips)


def test_interpolate_geometric_and_new_county():
    cen = pd.DataFrame({'fips': ['01001', '01001', '01003', '01003'], 'year': [1960, 1970, 1960, 1970],
                        'P': [100.0, 400.0, np.nan, 50.0]})
    P, new = LS.interpolate(cen, 1965)
    assert abs(P['01001'] - 200.0) < 1e-9          # geometric midpoint
    assert P['01003'] == 50.0 and new == {'01003'}  # created between censuses: later census, flagged


def test_margins_mixture_identity_and_set_check():
    r = pd.DataFrame({'fips': ['01001', '01003'], 'R': [60.0, 30.0], 'D': [40.0, 70.0], 'T': [100.0, 100.0]})
    P = pd.Series({'01001': 100.0, '01003': 300.0})
    A = pd.Series({'01001': 50.0, '01003': 10.0})
    m = LS.margins(r, P, A, '01')
    assert abs(m['S_P'] - (100 * 20 + 300 * -40) / 400) < 1e-12
    assert abs(m['S_A'] - (50 * 20 + 10 * -40) / 60) < 1e-12
    A2 = pd.Series({'01001': 50.0, '01003': 10.0, '01005': 5.0})   # 2020 county with no returns: excluded
    assert 'excluded' in LS.margins(r, P, A2, '01')


def test_critical_alpha_formula():
    SP, SA, P, A = -2.0, 10.0, 1000.0, 100.0
    a = (P / A) * (-SP / SA)
    lam = a * A / (P + a * A)
    assert abs((1 - lam) * SP + lam * SA) < 1e-12
