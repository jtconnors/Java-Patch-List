#!/usr/bin/env python3
"""Collect Oracle LTS releases and their OpenJDK JIRA issue totals."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


RELEASES = "https://ops.java/releases.json"
TRACKER = "https://bugs.openjdk.org"
EXCLUDED_RELEASES = {"8u511b32", "8u511b33"}
JQL = (
    "project = JDK AND issuetype in standardIssueTypes() "
    "AND resolution in (Fixed, Delivered) "
    "AND fixVersion in ({label}) ORDER BY fixVersion ASC"
)


def get_json(url):
    request = Request(url, headers={"Accept": "application/json"})
    for attempt in range(5):
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise
            retry_after = error.headers.get("Retry-After", "")
            delay = int(retry_after) if retry_after.isdecimal() else 3 * 2**attempt
        except (URLError, TimeoutError):
            if attempt == 4:
                raise
            delay = 2**attempt
        time.sleep(delay)


def count_issues(label):
    if not re.fullmatch(r"[0-9][0-9A-Za-z.\-]*", label):
        raise ValueError(f"Invalid JIRA fixVersion: {label!r}")
    jql = JQL.format(label=label)
    tracker_url = f"{TRACKER}/issues/?{urlencode({'jql': jql})}"
    params = urlencode({"jql": jql, "maxResults": 0, "fields": "key"})
    try:
        result = get_json(f"{TRACKER}/rest/api/2/search?{params}")
    except HTTPError as error:
        if error.code == 400:
            messages = json.load(error).get("errorMessages", [])
            if any(f"value '{label}' does not exist for the field 'fixVersion'" in m for m in messages):
                return None, tracker_url, jql
        raise RuntimeError(f"JIRA query failed for {label}: {error}") from error
    total = result["total"]
    if type(total) is not int or total < 0:
        raise ValueError(f"Invalid JIRA total for {label}: {total!r}")
    return total, tracker_url, jql


def collect(cutoff):
    feed = get_json(RELEASES)
    rows = feed["data"]["releases"]
    delivered = [r for r in rows if r["status"] == "DELIVERED" and date.fromisoformat(r["ga"]) <= cutoff]
    families = {r["family"] for r in delivered if r.get("lts") and r["family"] >= 8}
    releases = [
        r for r in delivered
        if r["family"] in families and r.get("releaseNotes") and r["version"] not in EXCLUDED_RELEASES
    ]
    releases.sort(key=lambda r: (r["ga"], r["family"], r["order"], r["version"]))
    versions = [r["version"] for r in releases]
    if len(versions) != len(set(versions)) or (cutoff >= date(2014, 3, 18) and "8" not in versions):
        raise ValueError("Release catalog has duplicate versions or is missing JDK 8 GA")
    if not releases:
        raise ValueError("No Oracle LTS releases found through the requested date")

    labels = sorted({r.get("jbsVersion", r["version"]) for r in releases})
    with ThreadPoolExecutor(max_workers=2) as executor:
        totals = dict(zip(labels, executor.map(count_issues, labels)))

    data = []
    for release in releases:
        version = release["version"]
        label = release.get("jbsVersion", version)
        total, tracker_url, jql = totals[label]
        shared = label in versions and label != version
        status = f"Shared {label} total: {total:,}" if shared and total is not None else ""
        if total is None:
            status = "No JIRA fixVersion"
        data.append({
            "version": version,
            "date": release["ga"],
            "family": release["family"],
            "type": "GA" if version == str(release["family"]) else release["type"],
            "patches": None if shared else total,
            "fixVersion": label,
            "status": status,
            "tracker": tracker_url,
            "releaseNotes": release["releaseNotes"],
            "jql": jql,
        })
    return {"through": cutoff.isoformat(), "catalogDate": feed["generated"], "releases": data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=date.fromisoformat, default=date.today(), metavar="YYYY-MM-DD")
    args = parser.parse_args()
    if args.through > date.today():
        parser.error("--through must be today or earlier")
    try:
        print(json.dumps(collect(args.through), indent=2))
    except (ValueError, KeyError, RuntimeError, OSError) as error:
        print(f"Workbook data collection failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
