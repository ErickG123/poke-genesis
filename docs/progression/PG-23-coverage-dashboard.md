# PG-23 coverage dashboard

## Current measured scope

No journey exploration was performed in PG-23. `observed=0/unknown` remains the current coverage state. The existing PG-07 reference catalog is not substituted for observed coverage and is not passed into the progression scheduler.

| Dimension | Observed reviewed targets | Denominator | Fraction | Status |
|---|---:|---:|---:|---|
| Maps, routes, interiors | 0 | unknown | unknown | BLOCKED |
| Interactions, collection, inventory | 0 | unknown | unknown | BLOCKED |
| Recovery, healing, training | 0 | unknown | unknown | BLOCKED |
| Gyms, journey flags, progression | 0 | unknown | unknown | BLOCKED |

The CLI computes a fraction only if the caller provides an independently verified expected-scope file. Without it, denominator and fraction remain null. A caller-supplied scope is a recorded assumption, not a complete FireRed census.
