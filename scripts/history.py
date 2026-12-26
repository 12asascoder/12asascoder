#!/usr/bin/env python3
"""Saves a year of contributions and public repo languages to assets/ (needs GITHUB_TOKEN)."""
import json
import os
import sys
import urllib.request
from pathlib import Path

USER = "12asascoder"
QUERY = """query($u:String!,$after:String){user(login:$u){
  contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}
  repositories(first:100,after:$after,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    totalCount pageInfo{hasNextPage endCursor}
    nodes{languages(first:10){edges{size node{name}}}}}}}"""
SKIP = {"Jupyter Notebook", "Makefile"}  # saved notebook output and generated build files, not code I wrote



def query(after):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": USER, "after": after}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"},
    )
    reply = json.load(urllib.request.urlopen(request, timeout=30))
    if "errors" in reply:
        sys.exit(f"GitHub API error: {reply['errors']}")
    return reply["data"]["user"]


user, after, sizes = query(None), None, {}
weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
repos = user["repositories"]
count = repos["totalCount"]
while True:
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in SKIP:
                sizes[name] = sizes.get(name, 0) + edge["size"]
    if not repos["pageInfo"]["hasNextPage"]:
        break
    repos = query(repos["pageInfo"]["endCursor"])["repositories"]

assets = Path(__file__).resolve().parent.parent / "assets"
days = [[d["date"], d["contributionCount"]] for w in weeks for d in w["contributionDays"]]
(assets / "history.json").write_text(json.dumps(days) + "\n")
top = dict(sorted(sizes.items(), key=lambda kv: -kv[1]))
(assets / "stats.json").write_text(json.dumps({"repos": count, "languages": top}) + "\n")
print(f"{len(days)} days, {sum(c for _, c in days)} contributions, {count} public repos")
