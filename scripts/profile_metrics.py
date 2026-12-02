import json, os, urllib.request, html, pathlib, datetime
USER = "imsanjiiv"
OUT = pathlib.Path("profile")
OUT.mkdir(exist_ok=True)
def api(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json", "User-Agent": "profile-metrics"})
    with urllib.request.urlopen(req, timeout=45) as response:
        result = json.load(response)
    if isinstance(result, dict) and result.get("errors"):
        raise RuntimeError(str(result["errors"]))
    return result
repos = []
for page in range(1, 101):
    batch = api(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
    repos.extend(r for r in batch if not r["private"])
    if len(batch) < 100:
        break
stars = sum(r["stargazers_count"] for r in repos)
forks = sum(r["forks_count"] for r in repos)
query = """query($login:String!) { user(login:$login) { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount color } } } } } }"""
calendar = api("https://api.github.com/graphql", {"query": query, "variables":{"login":USER}})["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
today = datetime.datetime.now(datetime.timezone.utc).date()
current = best = run = 0
for d in days:
    run = run + 1 if d["contributionCount"] else 0
    best = max(best, run)
for d in reversed(days):
    if d["date"] == today.isoformat() and not d["contributionCount"]:
        continue
    if not d["contributionCount"]:
        break
    current += 1
def write(name, title, body, height=190, width=700):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>{html.escape(title)}</title><rect width="{width}" height="{height}" rx="15" fill="#15233b"/><g font-family="Verdana,Arial,sans-serif"><text x="24" y="35" fill="#91caff" font-size="20" font-weight="bold">{html.escape(title)}</text>{body}</g></svg>'
    (OUT / name).write_text(svg, encoding="utf-8")
def metrics(items):
    return "".join(f'<text x="{24+i*166}" y="85" fill="#ffffff" font-size="28" font-weight="bold">{value}</text><text x="{24+i*166}" y="112" fill="#b7c6dd" font-size="12">{html.escape(label)}</text>' for i,(label,value) in enumerate(items))
write("stats.svg","GitHub at a glance",metrics([("Public repositories",len(repos)),("Stars received",stars),("Public forks",forks),("Year contributions",calendar["totalContributions"])]),145)
write("streak.svg","Contribution consistency",metrics([("Current streak",current),("Longest streak",best),("Active days",sum(d["contributionCount"]>0 for d in days))]),145)
langs={}
for r in repos:
    if r.get("fork"):
        continue
    data=api(r["languages_url"])
    for lang,count in data.items():
        langs[lang]=langs.get(lang,0)+count
total=sum(langs.values()) or 1
body=""
for i,(lang,count) in enumerate(sorted(langs.items(), key=lambda x:-x[1])[:6]):
    y=60+i*29
    body+=f'<text x="24" y="{y+13}" font-size="12" fill="#e7eef9">{html.escape(lang)}</text><rect x="175" y="{y}" width="440" height="13" rx="6" fill="#263956"/><rect x="175" y="{y}" width="{440*count/total:.1f}" height="13" rx="6" fill="#62aef5"/><text x="625" y="{y+12}" font-size="12" fill="#e7eef9">{count/total:.1%}</text>'
write("languages.svg","Languages in public non-fork repositories",body,245)
body=""
for i,w in enumerate(calendar["weeks"]):
    for d in w["contributionDays"]:
        row=(datetime.date.fromisoformat(d["date"]).weekday()+1)%7
        color=d["color"] if d["contributionCount"] else "#263956"
        if len(color)!=7 or not color.startswith("#"):
            color="#62aef5"
        body+=f'<rect x="{24+i*12}" y="{56+row*12}" width="10" height="10" rx="2" fill="{color}"/>'
write("activity.svg","Contributions over the last year",body,160)
write("milestones.svg","GitHub milestones",metrics([("Public repositories",len(repos)),("Stars earned",stars),("Forks received",forks)]),145)
