"""Module 6 case 7: reproducible retention analysis on synthetic app events."""
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import sqrt
from random import Random
from statistics import NormalDist

SEED = 20261221
START = date(2025, 9, 1)
CUTOFF = date(2025, 10, 19)
HORIZONS = (1, 7, 30)

def simulate():
    rng = Random(SEED)
    events = []
    def emit(uid, t, name, platform):
        events.append((len(events) + 1, uid, t, name, platform))
    for week in range(6):
        for i in range(120):
            uid = f"demo-{week}-{i:03d}"
            first = START + timedelta(days=7 * week + i % 7)
            platform = "Android" if rng.random() < .65 else "iOS"
            emit(uid, first, "first_session", platform)
            opened = rng.random() < .80
            activated = opened and rng.random() < (.62 if platform == "iOS" else .56)
            if opened:
                emit(uid, first, "questionnaire_started", platform)
            if activated:
                emit(uid, first, "menu_created", platform)
                if rng.random() < .66:
                    emit(uid, first, "shopping_list_opened", platform)
            rates = (.55, .31, .16) if activated else (.35, .13, .07)
            for day, prob in zip(HORIZONS, rates, strict=True):
                t = first + timedelta(days=day)
                if t <= CUTOFF and rng.random() < prob:
                    emit(uid, t, "session_start", platform)
    events.append(events[0])
    return events

def prepare(events):
    dedup = {}
    for rec in events:
        event_id, _, t, _, _ = rec
        if t > CUTOFF:
            continue
        if event_id in dedup and dedup[event_id] != rec:
            raise ValueError("conflicting event id")
        dedup[event_id] = rec
    users = defaultdict(list)
    for _, uid, t, event, platform in dedup.values():
        users[uid].append((t, event, platform))
    population = []
    for rows in users.values():
        start, _, platform = min(row for row in rows if row[1] == "first_session")
        cohort = start - timedelta(days=start.weekday())
        d0 = {name for t, name, _ in rows if t == start}
        active_days = {(t-start).days for t, name, _ in rows if name == "session_start"}
        population.append((start, cohort, platform, d0, active_days))
    return population, len(dedup)

def retention(rows, day):
    eligible = [row for row in rows if row[0] + timedelta(days=day) <= CUTOFF]
    return {"returns": sum(day in row[4] for row in eligible), "n": len(eligible)}

def wilson(hits, n, z=1.95996398454):
    if not n:
        return None
    p = hits / n
    center = (p + z*z/(2*n)) / (1+z*z/n)
    radius = z * sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1+z*z/n)
    return [max(0,center-radius),min(1,center+radius)]

def d7_test(a,b):
    p,q = a["returns"]/a["n"], b["returns"]/b["n"]
    pooled=(a["returns"]+b["returns"])/(a["n"]+b["n"])
    se=sqrt(pooled*(1-pooled)*(1/a["n"]+1/b["n"]))
    return {"diff":p-q, "z": (p-q)/se, "p_value":2*NormalDist().cdf(-abs((p-q)/se))}

def analyze():
    events = simulate()
    pop, unique = prepare(events)
    cohorts = [{"week":cohort.isoformat(), **{f"D{d}":retention([r for r in pop if r[1]==cohort],d) for d in HORIZONS}}
               for cohort in sorted({r[1] for r in pop})]
    segments = {}
    for by, options, match in [
        ("activation", ("yes","no"), lambda r,v: ("menu_created" in r[3]) == (v=="yes")),
        ("platform", ("Android","iOS"), lambda r,v: r[2] == v),
    ]:
        segments[by]={}
        for key in options:
            seg=[r for r in pop if match(r,key)]
            segments[by][key]={"size":len(seg), **{f"D{d}":retention(seg,d) for d in HORIZONS}}
            metric=segments[by][key]["D7"]
            metric["wilson95"]=wilson(metric["returns"],metric["n"])
    funnel={name:sum(name in r[3] for r in pop) for name in ("first_session","questionnaire_started","menu_created","shopping_list_opened")}
    overall={f"D{d}":retention(pop,d) for d in HORIZONS}
    assert unique == len(events)-1 and len(pop)==720
    assert list(funnel.values()) == sorted(funnel.values(), reverse=True)
    assert all(coh[k]["returns"] <= coh[k]["n"] for coh in cohorts for k in ("D1","D7","D30"))
    assert cohorts[-1]["D30"]["n"] == 0 and cohorts[2]["D30"]["n"] < 120
    assert overall["D7"]["n"] == 720 and overall["D30"]["n"] < 720
    assert retention([(CUTOFF,CUTOFF,"iOS",set(),{1})],1)=={"returns":0,"n":0}
    assert retention([(START,START,"iOS",set(),{2})],1)=={"returns":0,"n":1}
    assert abs(sum(r["D7"]["returns"] for r in cohorts)-overall["D7"]["returns"]) == 0
    a,b=(segments["activation"][k]["D7"] for k in ("yes","no"))
    return {"seed":SEED,"cutoff":CUTOFF.isoformat(),"raw_events":len(events),"unique_events":unique,
            "funnel":funnel,"overall":overall,"cohorts":cohorts,"segments":segments,"d7_comparison":d7_test(a,b)}

if __name__=="__main__":
    print(json.dumps(analyze(),indent=2))
