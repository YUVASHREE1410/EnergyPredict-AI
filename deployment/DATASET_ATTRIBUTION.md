# UCI dataset attribution

The deployed hourly series is adapted from:

Hebrail, G. and Berard, A. (2006). *Individual Household Electric Power
Consumption*. UCI Machine Learning Repository.
https://doi.org/10.24432/C58K54

- Official dataset page: https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption
- Official download: https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip
- Dataset license: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)

## Changes made for this application

This deployment includes only a derived hourly consumption series, not the
original archive or minute-level source file. The preprocessing retains the
source date, time, and `Global_active_power` measurements; treats `?` readings
as missing; inserts missing minute timestamps; fills gaps using the previous
valid reading only; discards any leading readings before the first valid
measurement; and aggregates active power to hourly energy as
`sum(minute kW) / 60`, in kWh. This causal forward-fill replaces the earlier
two-sided time interpolation to avoid using future readings when filling a gap.

The UCI data covers one household in France from December 2006 to November
2010. The transformed series contains 34,589 hourly observations.
