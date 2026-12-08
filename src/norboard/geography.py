"""County(-equivalent) x 120th-Congress district intersections from 2020 Census blocks.
pop = block POP20 summed, rescaled within county to Vintage 2025 POPESTIMATE2025; area = ALAND20 in km^2.
Connecticut blocks are mapped to 2022 planning regions with the CT block crosswalk."""
from __future__ import annotations
import glob, os
import pandas as pd

def county_pop_2025(path):
    pop = pd.read_csv(path, dtype=str, encoding='latin-1')
    pop = pop[pop.SUMLEV == '050']
    return pd.Series(pop.POPESTIMATE2025.astype(float).values, index=(pop.STATE + pop.COUNTY).values, name='P')

def county_land_2026(gaz_txt):
    g = pd.read_csv(gaz_txt, sep='|', dtype=str)
    g.columns = [c.strip() for c in g.columns]
    return pd.Series(g.ALAND.astype(float).values / 1e6, index=g.GEOID.values, name='A')

def block_assignment(cd_dir):
    nat = pd.read_csv(os.path.join(cd_dir, 'NationalCD120.txt'), dtype=str)[['GEOID', 'CDFP']]
    for f in sorted(glob.glob(os.path.join(cd_dir, 'CD120_[0-9][0-9].txt'))):
        st = os.path.basename(f)[6:8]
        s = pd.read_csv(f, dtype=str)[['GEOID', 'CDFP']]
        nat = pd.concat([nat[nat.GEOID.str[:2] != st], s])
    return nat.drop_duplicates('GEOID').rename(columns={'GEOID': 'GEOID20'})

def intersections(blocks_csv_gz, cd_dir, ct_crosswalk_csv, popest_csv):
    blk = pd.read_csv(blocks_csv_gz, dtype={'GEOID20': str})
    m = blk.merge(block_assignment(cd_dir), on='GEOID20', how='left', validate='one_to_one')
    if m.CDFP.isna().any():
        raise ValueError(f'{m.CDFP.isna().sum()} blocks without district assignment')
    m['fips'] = m.GEOID20.str[:5]
    cw = pd.read_csv(ct_crosswalk_csv, dtype=str, encoding='utf-8-sig')
    ct = m.fips.str[:2] == '09'
    m.loc[ct, 'fips'] = m.loc[ct, 'GEOID20'].map(dict(zip(cw.block_fips_2020, cw.ce_fips_2022)))
    unm = m[ct & m.fips.isna()]
    if unm.POP20.sum() or unm.ALAND20.sum():
        raise ValueError('unmapped CT blocks carry population or land')
    m = m.dropna(subset=['fips'])
    g = m.groupby(['fips', 'CDFP'], as_index=False)[['POP20', 'ALAND20']].sum()
    p25 = county_pop_2025(popest_csv)
    g['pop'] = g.POP20 * g.fips.map(p25) / g.groupby('fips').POP20.transform('sum')
    g['area'] = g.ALAND20 / 1e6
    return g
