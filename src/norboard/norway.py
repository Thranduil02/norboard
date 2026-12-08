"""Norway's apportionment of Storting seats between constituencies (Constitution Art. 57): distribution figure
F = inhabitants + 1.8 x area (km^2, incl. fresh water), seats allocated by highest F/(2s+1), i.e. divisors 1, 3, 5, ..."""
from __future__ import annotations

def apportion(pop, area, seats=169, alpha=1.8, minimum=0):
    F = {k: pop[k] + alpha * area[k] for k in pop}
    s = {k: minimum for k in pop}
    for _ in range(seats - minimum * len(pop)):
        k = max(F, key=lambda k: (F[k] / (2 * s[k] + 1), F[k]))
        s[k] += 1
    return s

# KDD, "Mandatfordeling 2024, med virkning for stortingsvalget i 2025" (23 May 2024): (inhabitants 1.1.2024, km^2, seats)
ALLOCATION_2025 = {
    'Østfold': (312152, 4004, 9), 'Akershus': (728803, 5895, 20), 'Oslo': (717710, 454, 20),
    'Hedmark': (202048, 27398, 7), 'Oppland': (174256, 24675, 6), 'Buskerud': (269819, 14694, 8),
    'Vestfold': (256432, 2168, 7), 'Telemark': (177093, 15298, 6), 'Aust-Agder': (122968, 9155, 4),
    'Vest-Agder': (196882, 7278, 6), 'Rogaland': (499417, 9377, 14), 'Hordaland': (541875, 15438, 16),
    'Sogn og Fjordane': (109424, 18433, 4), 'Møre og Romsdal': (270624, 14356, 8), 'Sør-Trøndelag': (347516, 20258, 10),
    'Nord-Trøndelag': (135440, 21945, 5), 'Nordland': (243081, 38155, 9), 'Troms': (169610, 26189, 6),
    'Finnmark': (75053, 48638, 4),
}
