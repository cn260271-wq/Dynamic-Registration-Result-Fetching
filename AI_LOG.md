# AI assistance log

## Group 3 showcase updates

- Updated the registration matric rule to accept any two letters followed by six numbers.
- Added a local demo-data loader for 100, 250, or 500 simulated runners with sample finish results.
- Added matric-number result lookup and duplicate-matric protection.
- Added a browser-side RAM-frame and LRU page-replacement teaching simulation, a reduced-frame peak-query control, page-fault graph, frame view, counters, and event log.
- Shaped the peak-query workload to scan distinct pages first and then repeat a five-page hot set, so the live run demonstrates both faults/evictions and LRU hits; frame hit counts and logs now update on hits too.
- Clarified the RAM counter as configured capacity (8/8, then 4/8 under stress), added occupied/free counts and LRU-eviction totals, and kept the graph and recent chaos evidence when RAM is restored. Loading new demo data resets to a clean run.
- Added a printable A3 architecture diagram and documented how to open the showcase page.
- Split the combined prototype into `screen1_public.html` and `screen2_telemetry.html`, separating public registration/list behavior from telemetry behavior.
- Added guards for screen-specific elements and kept both pages offline-ready. The public matric placeholder and sample records follow the two-letter/six-digit validation rule.
- Updated `README.md` with the dual-screen setup, demo sequence, independent in-memory state, and A3 diagram location.
- Ran a Node syntax and DOM-guard smoke check on both split pages, including public registration, demo loading, peak-query stress, and RAM restore.
- Confirmed and retained the public Registration List, added a 100-runner **Load sample runners** button that updates the public list and certificates without changing telemetry, and changed CSV export to include only currently visible filtered rows.
- Ran a Node DOM smoke check for the public page: sample seeding, grouping, search, gender/category filtering, matric format, and filtered CSV contents passed. Full browser console and viewport checks were not run.

The browser-side memory model is illustrative; it does not measure or control operating-system RAM. The standalone page keeps its data in memory and reload clears it. Changes were authored with AI assistance and should be reviewed by the team before release.
