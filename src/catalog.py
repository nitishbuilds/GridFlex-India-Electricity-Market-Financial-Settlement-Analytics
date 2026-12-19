"""Inventory the public SRPC weekly accounts, including partial restatements."""

import time, re
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup
from src.acquire import session, RAW


def catalog():
    """Walk the public Commercials selector and capture dates shown on the file links."""
    records = []
    for category in [433, 369, 157]:
        for page in range(1, 20):
            path = RAW / f"{category}_{page}.html"
            if not path.exists():
                # Use the same read-only query as the Commercials form.
                time.sleep(1)
                r = session.post(
                    "https://srpc.gov.in/wp-admin/admin-ajax.php",
                    data=dict(
                        action="load_commercials_by_category",
                        category_id=category,
                        paged=page,
                        commercial_id="",
                    ),
                    headers={"Referer": "https://srpc.gov.in/en/commercials/"},
                    timeout=45,
                )
                r.raise_for_status()
                if b"data-post-id" not in r.content:
                    raise ValueError(r.text[:100])
                path.write_bytes(r.content)
            soup = BeautifulSoup(path.read_bytes(), "html.parser")
            for row in soup.select("tr[data-post-id]"):
                cols = row.select("td")
                for a in cols[1].select("a[download]"):
                    # File dates indicate posting, not necessarily signature.
                    posted = re.search(r"Date: (\d+-\d+-\d+)", str(cols[1]))
                    archive = cols[-1].select_one("a[download]")
                    records.append(
                        [
                            cols[0].get_text(strip=True),
                            a["href"],
                            posted[1] if posted else None,
                            archive["href"] if archive else None,
                        ]
                    )
            pd.DataFrame(
                records, columns=["period", "url", "posted", "archive"]
            ).to_csv(RAW / "inventory.csv", index=False)
            print(category, page, len(records), flush=True)
            if page >= max(
                [int(a["data-page"]) for a in soup.select("[data-page]")] + [1]
            ):
                break


if __name__ == "__main__":
    catalog()
