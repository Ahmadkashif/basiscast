# Data sources and terms

The MIT licence covers the code only.

- **Source:** US Department of Agriculture, Agricultural Marketing Service, "Grain Basis", https://agtransport.usda.gov/d/v85y-3hep, weekly, 2007-01-05 to 2026-12-18.
- **How fetched:** 2026-12-31, one request to the site's documented data API for the whole table (28,594 rows), with a generic client name.
- **Terms:** the table's page names no licence. USDA's site policy says: "Most information presented on the USDA Web site is considered public domain information. Public domain information may be freely distributed or copied, but use of appropriate byline/photo/image credits is requested." It adds that "Some materials on the USDA Web site are protected by copyright, trademark, or patent" and that USDA "has made every attempt to identify and clearly label them". Read 2026-12-31 at https://www.usda.gov/policies-and-links
- **Where USDA got the prices:** the table's own `source` column names USDA Market News reports, U.S. Wheat Associates price reports and a GeoGrain subscription. The futures prices are from CME Group and the Minneapolis Grain Exchange. Because some of these are private companies, no price is passed on here.
- **In this repo:** no prices. `model.json` holds 12 small sets of fitted weights and `results.json` holds average misses by distance and market.
- The elevator in the demo and the prices in the tests are made up.

USDA does not endorse this project.
