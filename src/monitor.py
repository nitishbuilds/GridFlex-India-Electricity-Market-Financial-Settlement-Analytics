"""Optional India Energy Atlas national monitor, independent of financial snapshots."""

from datetime import datetime, timezone, timedelta
import json, os, math
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

ENDPOINT = "https://api.energymap.in/developer/v1/grid/demand/latest"
IST = ZoneInfo("Asia/Kolkata")


def poll(folder=Path("data/raw/monitor"), get=requests.get):
    """Use one call per invocation. Preserve previously validated observations on failure."""
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "readings.json"
    rows = json.loads(path.read_text()) if path.exists() else {}
    key = os.getenv("ATLAS_API_KEY")
    now = datetime.now(timezone.utc)
    status = "missing key"
    if key:
        try:
            # Never log credentials, headers or unvalidated response content.
            response = get(ENDPOINT, headers={"X-API-Key": key}, timeout=20)
            response.raise_for_status()
            payload = response.json()
            measured = datetime.fromisoformat(payload["as_of"])
            value = float(payload["national"]["demand_mw"])
            now = datetime.now(timezone.utc)
            if (
                not measured.tzinfo
                or measured > now
                or not math.isfinite(value)
                or value <= 0
            ):
                raise ValueError("invalid observation")
            stamp = measured.astimezone(IST).isoformat()
            rows.setdefault(stamp, dict(demand_mw=value, retrieved=now.isoformat()))
            # Retain at most seven days of quarter-hour observations.
            rows = dict(sorted(rows.items())[-672:])
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows))
            tmp.replace(path)
            status = "received"
        except (requests.RequestException, TypeError, ValueError, KeyError) as error:
            status = type(error).__name__
    result = {
        "status": status,
        "checked": now.isoformat(),
        "fresh": False,
        "source": "India Energy Atlas / national",
    }
    if rows:
        stamp = max(rows)
        t = datetime.fromisoformat(stamp)
        previous = (t - timedelta(minutes=15)).isoformat()
        mw = rows[stamp]["demand_mw"]
        prior = rows.get(previous, {}).get("demand_mw")
        result.update(
            measured=stamp,
            last_stored=rows[stamp]["retrieved"],
            demand_mw=mw,
            previous_mw=prior,
            change=mw / prior - 1 if prior else None,
            observed_peak_mw=max(
                v["demand_mw"] for k, v in rows.items() if k[:10] == stamp[:10]
            ),
            fresh=status == "received" and now - t < timedelta(minutes=40),
        )
    (folder / "status.json").write_text(json.dumps(result))
    return result


if __name__ == "__main__":
    print(poll())
