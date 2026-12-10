import os, math
import numpy as np
import pandas as pd

RAW = "raw/"      # crime.csv and games.csv from the original project
OUT = "data/"     # tidy files the charts read
os.makedirs(OUT, exist_ok=True)

# ---------- load ----------
crime = pd.read_csv(RAW + "crime.csv", encoding="utf-8-sig",
                    usecols=["OFFENSE_CATEGORY_ID", "FIRST_OCCURRENCE_DATE", "GEO_LON", "GEO_LAT",
                             "NEIGHBORHOOD_ID"])
crime["dt"] = pd.to_datetime(crime.FIRST_OCCURRENCE_DATE, format="%m/%d/%Y %I:%M:%S %p")
crime = crime[(crime.dt.dt.year >= 2021) & (crime.dt.dt.year <= 2025)].dropna(subset=["GEO_LAT"])
crime = crime[crime.GEO_LAT.between(39.5, 40.0) & crime.GEO_LON.between(-105.2, -104.6)]
crime["date"] = crime.dt.dt.normalize()

games = pd.read_csv(RAW + "games.csv")
games["date"] = pd.to_datetime(games.date)
games["start"] = pd.to_datetime(games.datetime_local.str[:19])
games["sport"] = games.league.map({"NFL": "Football", "NBA": "Basketball", "NHL": "Hockey"})

VENUES = {"Empower Field at Mile High": (39.7439, -105.0201),
          "Ball Arena": (39.7487, -105.0077),
          "Coors Field": (39.7559, -104.9942)}
SPORT_VENUE = {"Football": "Empower Field at Mile High", "Hockey": "Ball Arena",
               "Basketball": "Ball Arena"}


def miles(lat, lon, venue):
    la, lo = np.radians(VENUES[venue])
    a, b = np.radians(lat), np.radians(lon)
    h = np.sin((a - la) / 2) ** 2 + np.cos(a) * np.cos(la) * np.sin((b - lo) / 2) ** 2
    return 3958.8 * 2 * np.arcsin(np.sqrt(h))


for v in ["Empower Field at Mile High", "Ball Arena"]:
    crime["mi_" + v] = miles(crime.GEO_LAT, crime.GEO_LON, v)

# ---------- matched comparison days ----------
# For each game: days with no home game for any of the three teams,
# same weekday, within 4 weeks. Controls for weekday and season.
all_days = pd.date_range("2021-01-01", "2025-12-31")
game_days = set(games.date)
non_game = pd.DatetimeIndex([d for d in all_days if d not in game_days])


def matched(day):
    m = non_game[(non_game.dayofweek == day.dayofweek) & (abs((non_game - day).days) <= 28)]
    return list(m)


games["matched"] = games.date.apply(matched)

# ---------- 1. per game: crimes within 1 mile vs matched days ----------
rows = []
for sport, venue in SPORT_VENUE.items():
    near = crime[crime["mi_" + venue] <= 1]
    daily = near.groupby("date").size().reindex(all_days, fill_value=0)
    for _, g in games[games.sport == sport].iterrows():
        rows.append(dict(sport=sport, opponent=g.opponent, date=g.date.strftime("%Y-%m-%d"),
                         year=g.year, game=daily[g.date], baseline=daily[g.matched].mean()))
per_game = pd.DataFrame(rows)
per_game["diff"] = per_game.game - per_game.baseline
per_game["games"] = per_game.groupby(["sport", "opponent"]).date.transform("size")
per_game.round(2).to_csv(OUT + "per_game.csv", index=False)

# ---------- 2. effect by sport with bootstrap 95% interval ----------
rng = np.random.default_rng(7)
eff = []
for sport, d in per_game.groupby("sport"):
    boots = rng.choice(d["diff"].values, (4000, len(d))).mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    eff.append(dict(sport=sport, venue=SPORT_VENUE[sport], games=len(d),
                    game_avg=d.game.mean(), base_avg=d.baseline.mean(), diff=d["diff"].mean(),
                    lo=lo, hi=hi, pct=100 * d["diff"].mean() / d.baseline.mean(),
                    share_higher=100 * (d["diff"] > 0).mean()))
pd.DataFrame(eff).round(2).to_csv(OUT + "effect_by_sport.csv", index=False)
(per_game.groupby(["sport", "year"]).agg(diff=("diff", "mean"), games=("diff", "size"))
 .reset_index().round(2).to_csv(OUT + "effect_by_year.csv", index=False))

# ---------- 3. hour by hour around the start time ----------
rows = []
for sport, venue in SPORT_VENUE.items():
    t = np.sort(crime.loc[crime["mi_" + venue] <= 1, "dt"].values.astype("datetime64[m]"))

    def count(t0, t1):
        return np.searchsorted(t, np.datetime64(t1)) - np.searchsorted(t, np.datetime64(t0))

    for _, g in games[games.sport == sport].iterrows():
        k = g.start.floor("h")
        for h in range(-6, 7):
            t0, t1 = k + pd.Timedelta(hours=h), k + pd.Timedelta(hours=h + 1)
            base = np.mean([count(t0 - (g.date - m), t1 - (g.date - m)) for m in g.matched])
            rows.append(dict(sport=sport, h=h, game=count(t0, t1), base=base))
hours = pd.DataFrame(rows).groupby(["sport", "h"])[["game", "base"]].mean().reset_index()
hours["diff"] = hours.game - hours.base
hours.round(3).to_csv(OUT + "hours_from_start.csv", index=False)

# ---------- 4. offense groups ----------
GROUP = {"auto-theft": "Vehicle theft and break-ins",
         "theft-from-motor-vehicle": "Vehicle theft and break-ins",
         "other-crimes-against-persons": "Assault", "aggravated-assault": "Assault",
         "larceny": "Other theft", "robbery": "Other theft",
         "public-disorder": "Public disorder and mischief", "drug-alcohol": "Drugs and alcohol",
         "burglary": "Burglary"}
crime["grp"] = crime.OFFENSE_CATEGORY_ID.map(GROUP).fillna("Other offenses")


def day_sets(sport):
    gd = set(games.loc[games.sport == sport, "date"])
    md = set()
    for m in games.loc[games.sport == sport, "matched"]:
        md |= set(m)
    return gd, md


rows = []
for sport, venue in SPORT_VENUE.items():
    gd, md = day_sets(sport)
    near = crime[crime["mi_" + venue] <= 1]
    a = near[near.date.isin(gd)].groupby("grp").size() / len(gd)
    b = near[near.date.isin(md)].groupby("grp").size() / len(md)
    t = pd.DataFrame({"game": a, "base": b}).fillna(0).rename_axis("grp").reset_index()
    t["sport"] = sport
    rows.append(t)
groups = pd.concat(rows)
groups["diff"] = groups.game - groups.base
groups.round(3).to_csv(OUT + "offense_groups.csv", index=False)

# ---------- 5. difference grid for the map (miles from Ball Arena) ----------
lat0, lon0 = VENUES["Ball Arena"]
to_x = lambda lon: (lon - lon0) * 69.17 * math.cos(math.radians(lat0))
to_y = lambda lat: (lat - lat0) * 69.0
crime["x"], crime["y"] = to_x(crime.GEO_LON), to_y(crime.GEO_LAT)
X0, X1, Y0, Y1, S = -2.25, 2.0, -1.75, 2.0, 0.25
box = crime[crime.x.between(X0, X1, inclusive="left") & crime.y.between(Y0, Y1, inclusive="left")].copy()
box["cx"] = (np.floor((box.x - X0) / S) * S + X0).round(3)
box["cy"] = (np.floor((box.y - Y0) / S) * S + Y0).round(3)
cells = pd.MultiIndex.from_product([np.round(np.arange(X0, X1 - 1e-9, S), 3),
                                    np.round(np.arange(Y0, Y1 - 1e-9, S), 3)], names=["cx", "cy"])
rows = []
for sport in SPORT_VENUE:
    gd, md = day_sets(sport)
    a = box[box.date.isin(gd)].groupby(["cx", "cy"]).size().reindex(cells, fill_value=0) / len(gd)
    b = box[box.date.isin(md)].groupby(["cx", "cy"]).size().reindex(cells, fill_value=0) / len(md)
    t = pd.DataFrame({"game": a, "base": b}).reset_index()
    t["sport"] = sport
    rows.append(t)
grid = pd.concat(rows)
grid["diff"] = grid.game - grid.base
grid["cx2"], grid["cy2"] = grid.cx + S, grid.cy + S
grid[(grid.game > 0) | (grid.base > 0)].round(3).to_csv(OUT + "map_difference_grid.csv", index=False)

venues = pd.DataFrame([("Empower Field at Mile High", "Broncos"),
                       ("Ball Arena", "Nuggets and Avalanche"),
                       ("Coors Field", "Rockies (not in our data)")], columns=["venue", "teams"])
venues["x"] = venues.venue.map(lambda v: to_x(VENUES[v][1]))
venues["y"] = venues.venue.map(lambda v: to_y(VENUES[v][0]))
venues.round(3).to_csv(OUT + "venues.csv", index=False)
print("Saved tidy files to", OUT)
