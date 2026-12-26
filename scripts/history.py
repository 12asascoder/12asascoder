#!/usr/bin/env python3
"""Saves a year of GitHub contributions to assets/history.json (needs GITHUB_TOKEN)."""
import json
import os
import sys
import urllib.request
from pathlib import Path

USER = "12asascoder"
QUERY = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
    headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"},
)
reply = json.load(urllib.request.urlopen(request, timeout=30))
if "errors" in reply:
    sys.exit(f"GitHub API error: {reply['errors']}")
weeks = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
days = [[d["date"], d["contributionCount"]] for w in weeks for d in w["contributionDays"]]
Path(__file__).resolve().parent.parent.joinpath("assets", "history.json").write_text(json.dumps(days) + "\n")
print(f"{len(days)} days, {sum(c for _, c in days)} contributions")
