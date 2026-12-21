# 06 — Geography, Boundaries & Crosswalks

## Rules
- Record the **geography vintage** of every dataset (e.g., 2020 tracts vs 2010 tracts).
- Before comparing over time, put both periods on the same boundaries using crosswalks: Census relationship files, NHGIS geographic crosswalks (IPUMS), and population- or housing-weighted allocation.
- **ZIP codes ≠ ZCTAs:** ZIP codes are USPS delivery routes (sometimes not areas at all); ZCTAs are Census approximations. Use HUD-USPS ZIP crosswalk files to allocate to tracts/counties.
- Redistricting changes legislative districts each decade (and sometimes mid-decade by court order). Assign records with point-in-polygon on geocoded addresses, by the plan in effect at the time.
- City limits change through annexation. Use place boundaries as of the reference date.

## Geocoding cleaning
| Issue | Handling |
|---|---|
| PO boxes | Can't geocode to residence; flag |
| Low match scores / ZIP centroid matches | Flag precision level; exclude from small-area analysis or allocate |
| Rural routes | Lower precision |
| Institutional addresses (shelters, jails) | Group-quarter flags |
| Non-standard addresses | Standardize (USPS formats) before geocoding |
Report the geocoding match rate **by area and subgroup**. Low match rates often concentrate in rural and low-income areas.

## Small areas
- Small populations → unstable rates. Use multi-year pooling, spatial smoothing, or small-area estimation (`10`).
- Rates per 100,000 for tiny denominators are misleading. Suppress or caveat them.
