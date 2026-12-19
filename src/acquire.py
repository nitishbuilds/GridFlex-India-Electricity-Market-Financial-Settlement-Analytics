"""Cache public documents by content and keep the provenance separate."""

from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, logging, time
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

RAW = Path("data/raw")
META = Path("data/metadata/sources.json")
BASE = "https://www.cercind.gov.in/"
CEA = [
    "https://cea.nic.in/reports/dashboardView?headingId=107&lang=en&subHeadingId=1003&subSubHeadingId=10010&title=Power+Supply+Position+-+Energy",
    "https://cea.nic.in/reports/dashboardView?headingId=107&lang=en&source=archive&subHeadingId=1003&subSubHeadingId=10011&title=Power+Supply+Position+-+Peak",
]
# Retry transient HTTP errors, leaving certificate checks enabled.
session = requests.Session()
session.mount(
    "https://",
    HTTPAdapter(
        max_retries=Retry(
            total=2, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504]
        )
    ),
)
register = json.loads(META.read_text()) if META.exists() else {}


def fetch(key, url, refresh=False):
    """Store one public source version without overwriting earlier bytes."""
    RAW.mkdir(exist_ok=True, parents=True)
    prior = register.get(key, {})
    path = RAW / prior.get("sha256", "missing")
    # Reuse a verified local copy during replays.
    if (
        not refresh
        and prior.get("url") == url
        and path.is_file()
        and hashlib.sha256(path.read_bytes()).hexdigest() == path.name
    ):
        return path.read_bytes()
    time.sleep(1)
    logging.info("Reading %s", key)
    response = session.get(url, timeout=(10, 45))
    response.raise_for_status()
    body = response.content
    digest = hashlib.sha256(body).hexdigest()
    fmt = (
        "pdf"
        if b"%PDF" in body[:1024]
        else "xlsx" if body.startswith(b"PK") else "html"
    )
    # Reject redirects to error pages masquerading as financial documents.
    if url.lower().endswith((".pdf", ".xlsx", ".zip")) and fmt == "html":
        raise ValueError(url)
    if url.endswith(".zip"):
        fmt = "zip"
    (RAW / digest).write_bytes(body)
    if digest != prior.get("sha256") or url != prior.get("url"):
        register[key] = dict(
            url=url,
            sha256=digest,
            format=fmt,
            retrieved=datetime.now(timezone.utc).isoformat(),
            modified=response.headers.get("Last-Modified"),
            organization=key.split("_")[0],
            status="downloaded",
        )
        save()
    return body


def save():
    """Persist the registry atomically so a timeout cannot truncate it."""
    META.parent.mkdir(parents=True, exist_ok=True)
    temp = META.with_suffix(".tmp")
    temp.write_text(json.dumps(register, indent=2, sort_keys=True) + "\n")
    temp.replace(META)


def western(refresh=False):
    """Discover monthly reports from the authority and regulator indexes."""
    for index, label in enumerate(["energy", "peak"]):
        page = BeautifulSoup(fetch("CEA_" + label, CEA[index], refresh), "html.parser")
        for row in page.select("tr[data-date]"):
            period = row["data-date"]
            if period < "2025-01":
                continue
            link = row.select_one("a[href]")
            if link:
                url = urljoin(CEA[index], link["href"])
                fetch(
                    "CEA_" + label + "_" + period, url, refresh and "monthly-pdf" in url
                )
    for year in [2025, 2026]:
        page = BeautifulSoup(
            fetch(f"CERC_{year}", BASE + f"report_MM-{year}.html", refresh),
            "html.parser",
        )
        for link in page.select('a[href$=".xlsx"]'):
            # Derive the month from published report text instead of row position.
            import re

            name = re.search(r"Report\s+([a-zA-Z]{3})", link["href"], re.I)[1]
            month = datetime.strptime(name, "%b").month
            fetch(f"CERC_{year}-{month:02}", urljoin(BASE, link["href"]))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    western(True)


def statements():
    """Read selected weekly accounts from the reviewed, versioned inventory."""
    import pandas as pd

    for row in pd.read_csv("data/metadata/accounts.csv").itertuples():
        try:
            fetch(row.key, row.url)
            register[row.key].update(posted=row.posted, period=row.period)
            save()
        except (requests.RequestException, ValueError) as error:
            logging.error("%s %s", row.key, error)


def summaries(refresh=False):
    """Locate provisional comparisons in CEA executive summaries."""
    index = "https://cea.nic.in/reports/dashboardView?headingId=107&subHeadingId=1003&subSubHeadingId=10071&title=Executive%20Summary&lang=en"
    page = BeautifulSoup(fetch("CEA_summary", index, refresh), "html.parser")
    for tr in page.select("tr[data-date]"):
        month = tr["data-date"]
        if "2025-10" <= month <= "2026-10":
            fetch("CEA_summary_" + month, urljoin(index, tr.select_one("a")["href"]))
