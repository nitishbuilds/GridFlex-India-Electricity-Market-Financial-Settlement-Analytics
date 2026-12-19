"""Stage new publication references for review. Never modify the frozen financial release."""

from pathlib import Path
import json, hashlib, time
from datetime import datetime, timezone
from bs4 import BeautifulSoup
import requests
from src.acquire import CEA, BASE


def check():
    """Audit annual indexes independently so a regional timeout cannot mask CEA changes."""
    sources = {
        "WRPC26": "https://www.wrpc.gov.in/menu/DSM_342",
        "WRPC25": "https://www.wrpc.gov.in/menu/DSMUI%20Account%20_1105",
        "CEA_energy": CEA[0],
        "CEA_peak": CEA[1],
        "CERC_2026": BASE + "report_MM-2026.html",
        "SRPC": "https://srpc.gov.in/en/recent-uploads/",
    }
    report = {}
    for label, url in sources.items():
        try:
            time.sleep(1)
            r = requests.get(url, timeout=(12, 30))
            r.raise_for_status()
            page = BeautifulSoup(r.content, "html.parser")
            # Hash canonical links rather than volatile counters or tracking cookies.
            links = sorted(
                {
                    x["href"]
                    for x in page.select("a[href]")
                    if any(
                        ext in x["href"].lower()
                        for ext in [
                            ".pdf",
                            ".zip",
                            ".xlsx",
                            "download-pdf",
                            "monthly-pdf",
                        ]
                    )
                }
            )
            # CEA regenerates download tokens. Compare stable report IDs and periods instead.
            if label.startswith("CEA"):
                links = sorted(
                    (r["data-date"], r.get("data-report-id", ""))
                    for r in page.select("tr[data-date]")
                )
            if not links:
                raise ValueError("unrecognized layout")
            report[label] = dict(
                count=len(links),
                fingerprint=hashlib.sha256(json.dumps(links).encode()).hexdigest(),
                latest_month=max(
                    [row["data-date"] for row in page.select("tr[data-date]")] + [""]
                ),
            )
        except (requests.RequestException, ValueError) as error:
            report[label] = {"unavailable": type(error).__name__}
            print("::warning::" + label + " unavailable")
        print(label, report[label], flush=True)
    payload = {"checked": datetime.now(timezone.utc).isoformat(), "sources": report}
    Path("data/raw").mkdir(exist_ok=True, parents=True)
    Path("data/raw/availability.json").write_text(json.dumps(payload, indent=2))
    if all("unavailable" in x for x in report.values()):
        raise RuntimeError("No indexes available")


if __name__ == "__main__":
    check()
