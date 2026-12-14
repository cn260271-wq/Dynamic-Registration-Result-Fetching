GROUP 3 - Dynamic Registration & Result Fetching
Course: Operating Systems — Group 3 Project

## Group Details

| Name | Matric Number |
|------|---------------|
| [SARVENDRA REDDY A/L JAYA KUMAR] | [CN260280] |
| [LAVANIIYASHIREE S BANNERI SELVAN] | [CN260491] |
| [COURTENEY JILL BOBBY] | [CN260271] |
| [FLORENCE A/P PALANIAPPAN] | [CN260061] |
| [MUHAMMAD WAHSHI BIN SHAMSUL] | [CN260138] |

# Community Run race desk

This project contains two separate implementations: a Flask race desk backed by SQLite, and a standalone dual-screen HTML showcase for Group 3. The Flask app persists its registrations; the two showcase pages use independent, in-memory sample data.

## System Overview

The Flask application in `app.py` supports event-day registration, bib assignment, runner search, finish-time updates, certificates, and CSV export. SQLite stores the runner records between restarts. Its demand-paging demonstration uses an in-memory LRU cache to model a limited set of RAM frames during profile lookups.

The Group 3 showcase uses `screen1_public.html` for public registration and `screen2_telemetry.html` for the evaluator's demo-data and OS telemetry view. The screens are separate local pages; their browser memory is not shared. Screen 2 groups ten runner records into a simulated page and illustrates page hits, page faults, LRU replacement, and reduced frame capacity during the chaos test.

## Run locally

Python 3.10 or newer is recommended.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in a browser on the same computer after starting `app.py`. This is a localhost-only address for your local Flask run, not a public website. The database file `community_run.db` is created beside `app.py` on first run.

## Features

- Register runners and assign sequential bib numbers starting at 101.
- Search by runner name or bib and filter by race category.
- Record or update finish times and open a print-ready finisher certificate.
- Export the roster and results as CSV.
- Inspect simulated RAM frames, page faults, hits, and hit rate; change frame capacity and reset the simulator.

## Group 3 dual-screen showcase

The two showcase views are standalone HTML files. Open each directly from disk in a browser; they use no server, external resources, or internet connection.

- `screen1_public.html` is the public race-day view. It contains participant registration, matric validation (two letters followed by six numbers), the grouped registration list, search and gender/run-category filters, CSV export, and printable participation certificates. Click **Load sample runners** to seed 100 local examples with finish results. CSV export follows the current search and filters.
- `screen2_telemetry.html` is the evaluator view. Load 100, 250, or 500 simulated runners, look up a result by matric number, and run the reduced-RAM test. The dashboard shows RAM frame capacity and occupancy, page hits and faults, fault rate, LRU evictions, a recent fault graph, and the event log.

For the live demonstration, open Screen 1 and Screen 2 on separate displays. Screen 1's **Load sample runners** button seeds 100 public-view examples. On Screen 2, select a demo size and click **Load Demo Data**, then click **Halve RAM + Run Peak Queries**, and finally **Restore RAM**. Each page runs locally and keeps its own in-memory data; reloading a page clears that page's data.

Open `architecture_diagram.html` and choose **Print A3 Landscape** for the one-page Group 3 OS-mapped architecture diagram. A copy is also in `docs/architecture_diagram.html`.

`community_run_registration.html` remains the original combined prototype. The Flask app described above is a separate SQLite-backed race desk.

## AI Assistance Log

Project changes made with AI assistance are recorded in [`AI_LOG.md`](AI_LOG.md).

## Memory-management concept and scope

The Flask app keeps persistent runner records in SQLite and uses an in-memory `OrderedDict` as its paging demonstration. The standalone Screen 2 uses generated browser data and groups records into pages of ten. In both cases, a miss loads a page into the simulator's limited frames; when those frames are full, LRU selects the page least recently used.

These are teaching models implemented in application code. They do not control or measure the computer's actual RAM, use hardware MMU segmentation, service real CPU page-fault interrupts, or perform disk swap and dirty-page write-back. The showcase pages do not implement QR check-in or a modulo-10 bib check digit.

For a real public event, run behind a production WSGI server and add appropriate authentication, backups, and deployment configuration.
