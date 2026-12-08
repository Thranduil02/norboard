"""NorBoard: geographical (population + land) reweighting of US election returns."""
ALPHA_NORWAY = 1.8   # population-equivalents per km^2, Norwegian Constitution Art. 57 (literal reference)
# Default (decision 8 Dec 2026): the US alpha giving land Norway's 2025 share of total weight (9.50%); exact value
# 3.9218 from 2025 county estimates and 2026 Gazetteer land, fixed at 3.92 for reproducibility.
ALPHA_DEFAULT = 3.92
