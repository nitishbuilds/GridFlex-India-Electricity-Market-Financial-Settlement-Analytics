"""Refresh the newest complete weekly control totals without restating the reviewed release."""

import json, time
from pathlib import Path
from urllib.parse import urljoin
import fitz
from bs4 import BeautifulSoup
from src.acquire import session, RAW
from src.prepare import headers, SOUTH
from datetime import datetime, timezone
import re


def stage():
    """Extract the latest visible ordinary SRPC statement and compare five buyers to the day ledger."""
    index = "https://srpc.gov.in/en/recent-uploads/"
    response = session.get(index, timeout=35)
    response.raise_for_status()
    links = BeautifulSoup(response.content, "html.parser").select("a[download]")
    # Ignore revision bundles, unrelated ancillary charges and external links.
    url = next(
        urljoin(index, a["href"])
        for a in links
        if re.search(r"/dsm\d[^/]*\.pdf$", a["href"], re.I)
        and urljoin(index, a["href"]).startswith("https://srpc.gov.in/")
    )
    time.sleep(2)
    doc = session.get(url, timeout=60)
    doc.raise_for_status()
    with fitz.open(stream=doc.content, filetype="pdf") as f:
        text = " ".join(" ".join(p.get_text() for p in f).split())
    values = list(headers(text))
    if (
        len(values) != 5
        or set(x[1] for x in values) != set(SOUTH)
        or len(set(x[0] for x in values)) != 1
    ):
        raise ValueError("Unrecognized summary")
    errors = []
    for week, state, net in values:
        matches = re.findall(
            state.upper() + r" (\d{4}-\d\d-\d\d)" + r" (-?[\d,.]+)" * 6, text
        )
        if len(matches) != 7 or len(set(m[0] for m in matches)) != 7:
            raise ValueError("Missing or duplicate days")
        amount = -sum(float(n.replace(",", "")) for row in matches for n in row[-3:])
        errors.append(round(abs(amount - net), 2))
    if max(errors) > 1.605:
        raise ValueError("Outside display rounding")
    # Persist only the aggregate result and provenance in the short-lived workflow artifact.
    result = dict(
        url=url,
        checked=datetime.now(timezone.utc).isoformat(),
        week=values[0][0],
        buyers=len(values),
        max_residual_inr=max(errors),
        original_net_inr=sum(x[2] for x in values),
    )
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / "weekly_review.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    stage()
