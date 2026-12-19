# Rebuild guide

For viewing only, follow the [Windows guide](../powerbi/POWERBI_SETUP.md). For development, start at the extracted repository root. The offline snapshot needs no account after package installation. Python 3.12 on Linux uses pgserver's local PostgreSQL 16.2 binaries. On other platforms provide a PostgreSQL 16 or newer database via DATABASE_URL with permission to create temporary tables. Run as a regular user. No persistent user tables are created or dropped.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_analysis.py --reports
python -m src.powerbi
python -m pytest -q
```

The default entry point executes SQL, integrity checks, statistical analysis and CSV exports. The reports option builds the workbook, vector PDFs and PNGs. It also updates the marked results in the README and Windows guide. Preserve those marker pairs. To refresh just the written evidence, run `python -m src.release`. The report fonts prefer Noto Sans and Noto Serif and fall back to the bundled DejaVu fonts. Layout can vary with font versions. Binary file metadata can change between builds.

Run `python -m src.powerbi` separately to regenerate the report definitions, theme, embedded imports and measures. Use a separate copy if you have made native edits, since generation replaces managed files. The release date comes from the source register. CSV mode alone does not change that date.

The input schema, row counts, approved dates and example controls describe this specific release. They deliberately stop publication on a different cohort. Revisit captions and fixed coverage assertions before changing scope. Open the executed notebook directly on GitHub or in a Jupyter client using the same Python environment. For full PBIR validation, clone [Microsoft json-schemas](https://github.com/microsoft/json-schemas) separately at 9466033818aa238128c918ea1082d5421a2d92d8 and pass its repository root to `python tests/schemas.py ../json-schemas`.

For the separate theme and formatting check, download Microsoft’s [theme schema 2.160](https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.160.json) and run `python tests/schemas.py ../json-schemas ../reportThemeSchema-2.160.json`. The check maps literal formatting properties to the relevant native visual type. Dynamic expressions require Desktop execution.

## Source replay and updating

- `python run_analysis.py --replay` reads cached originals or requests missing files and verifies the release hashes before extraction. Public documents can move or be regenerated. A changed document must be reviewed separately. When downloads are interrupted, place the permitted original at data/raw/ followed by its recorded SHA-256 filename without extension. Re-run to verify. No need for raw files to use the snapshot.
- For discovery in a **separate working copy**, `python -m src.acquire` reads authority indexes and the monthly market series. `python -m src.catalog` reads paginated SRPC Commercials entries to data/raw/inventory.csv. The selected accounts file includes the 13 April archive fallback. The summaries and statements functions in src/acquire.py support incremental cache population. Compare new publications to the inventory, identify targeted entities and recheck signs, dates and units before extending the frozen cohort. Remove the ignored numeric catalog page cache in the separate copy before a new crawl.
- `python -m src.refresh` checks six indexes. `python -m src.stage` downloads the newest listed ordinary SRPC weekly report and reconciles five buyers. The workflow runs at 04:23 UTC daily, reprocesses the released analytical extracts, runs tests, and keeps index fingerprints plus staged weekly controls as GitHub artifacts for 14 days. Source outages appear as warnings. A failed weekly reconciliation stops that stage. No automatic trading, posting or alteration of the reviewed dataset. GitHub schedules are best effort.
- `python -m src.monitor` uses an optional environment variable ATLAS_API_KEY. It writes national measurements with source and retrieval timestamps to ignored local storage. The free tier was documented at 100 calls daily and 3 per minute. A 20-minute cadence would use 72 calls, with prior-interval gaps possible. The next invocation serves as retry. Retain the last valid point on transport failure, mark it stale, and never fabricate gaps. No live schedule or published Power BI connection is active. No secrets belong in the repository. The example environment file documents names only.
- **Power BI** uses [PBIP](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [PBIR](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) and [TMDL](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset). Keep GridFlex.pbip beside both item folders and use a short local path. Open in current Windows Desktop and refresh. With DataRoot blank the M partitions decompress the released CSVs. For a local extract refresh, set DataRoot in Power Query to the absolute path of the extracted data directory, using forward slashes and no trailing slash. Refresh manually. Check INR 1,462.99 crore and 2.00% WAPE unfiltered. Native interaction, theme, DAX execution and render checks remain pending. Details appear in filterable tables. Dedicated drill-through and waterfall visuals are outside this release.

## Continuation

If WRPC becomes accessible, capture the two annual indexes and the April and May 2026 control weeks first. Verify the beneficiary and state settlement boundaries independently, then map each adjustment and direction and reconcile every weekly leg before expanding. Do not apply the SRPC parser or assign its rates to Western Region entities. Keep payment evidence separate from statements. Retain source access decisions and comparability checks in the next release.
