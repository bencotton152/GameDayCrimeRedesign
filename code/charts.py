import altair as alt
import pandas as pd

DATA = "data/"

# ---------- style ----------
ORANGE = "#C4541A"   # game day / more crime than usual
BLUE = "#2F6690"     # matched non-game day / less crime than usual
GRAY = "#8C8C8C"
INK = "#1F1F1F"
MUTED = "#5E5E5E"
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif"
SPORTS = ["Football", "Hockey", "Basketball"]

# ---------- data ----------
effect = pd.read_csv(DATA + "effect_by_sport.csv")
by_year = pd.read_csv(DATA + "effect_by_year.csv")
hours = pd.read_csv(DATA + "hours_from_start.csv")
groups = pd.read_csv(DATA + "offense_groups.csv")
grid = pd.read_csv(DATA + "map_difference_grid.csv")
venues = pd.read_csv(DATA + "venues.csv")
per_game = pd.read_csv(DATA + "per_game.csv")
per_game = per_game[per_game.games >= 2]

effect["label"] = effect.apply(
    lambda r: f"{r['diff']:+.1f} a day ({r['pct']:+.0f}%)", axis=1)

# one control drives every chart
sport_pick = alt.param(
    name="sport_pick", value="Football",
    bind=alt.binding_radio(options=SPORTS, name="Show home games for: "))
is_pick = "datum.sport == sport_pick"


def title(text, subtitle):
    return alt.TitleParams(text, subtitle=subtitle, anchor="start",
                           font=SERIF, fontSize=16, fontWeight="normal",
                           subtitleFont=SANS, subtitleFontSize=12,
                           subtitleColor=MUTED, offset=10)


# ---------- 1. effect by sport ----------
base1 = alt.Chart(effect).encode(
    y=alt.Y("sport:N", sort=SPORTS, title=None,
            axis=alt.Axis(labelFont=SANS, labelFontSize=13, labelColor=INK,
                          ticks=False, domain=False, labelPadding=8)))
zero1 = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK, strokeWidth=1).encode(x="x:Q")
ci = base1.mark_rule(strokeWidth=3).encode(
    x=alt.X("lo:Q", title="Extra crimes within 1 mile of the venue, per game day",
            scale=alt.Scale(domain=[-6, 8])),
    x2="hi:Q",
    color=alt.condition(is_pick, alt.value(ORANGE), alt.value("#B5B5B5")))
yr = alt.Chart(by_year).mark_tick(thickness=1.5, size=12, opacity=0.6).encode(
    x="diff:Q", y=alt.Y("sport:N", sort=SPORTS),
    color=alt.value(GRAY),
    tooltip=[alt.Tooltip("sport:N", title="Sport"), alt.Tooltip("year:O", title="Season year"),
             alt.Tooltip("diff:Q", title="Extra crimes per game day", format="+.1f"),
             alt.Tooltip("games:Q", title="Games")])
dot = base1.mark_circle(size=110, opacity=1).encode(
    x="diff:Q",
    color=alt.condition(is_pick, alt.value(ORANGE), alt.value("#7A7A7A")),
    tooltip=[alt.Tooltip("sport:N", title="Sport"), alt.Tooltip("games:Q", title="Home games"),
             alt.Tooltip("game_avg:Q", title="Avg on game days", format=".1f"),
             alt.Tooltip("base_avg:Q", title="Avg on matched days", format=".1f"),
             alt.Tooltip("diff:Q", title="Difference", format="+.1f"),
             alt.Tooltip("lo:Q", title="95% interval low", format="+.1f"),
             alt.Tooltip("hi:Q", title="95% interval high", format="+.1f")])
lab = base1.mark_text(align="left", dx=10, dy=-11, font=SANS, fontSize=12, color=INK).encode(
    x="hi:Q", text="label:N")
effect_chart = alt.layer(zero1, yr, ci, dot, lab).properties(
    width=400, height=170,
    title=title("Only football changes the count",
                ["Dot = average difference from matched days, line = 95% interval,",
                 "ticks = each year 2021-2025. Hockey and basketball sit on zero."]),
    description="Dot plot. Football game days average 3.3 more crimes within 1 mile of "
                "Empower Field than matched non-game days (95% interval 1.8 to 4.8). "
                "Hockey (+0.3) and basketball (+0.1) are not different from zero.")

# ---------- 2. hours around start time ----------
hours_long = hours.melt(id_vars=["sport", "h"], value_vars=["game", "base"],
                        var_name="day", value_name="crimes")
hours_long["day"] = hours_long.day.map({"game": "Game day", "base": "Matched non-game day"})
lines = alt.Chart(hours_long).mark_line(strokeWidth=2.5, point=True).encode(
    x=alt.X("h:Q", title="Hours from start time",
            scale=alt.Scale(domain=[-6, 6]), axis=alt.Axis(values=list(range(-6, 7, 2)))),
    y=alt.Y("crimes:Q", title="Crimes per hour within 1 mile"),
    color=alt.Color("day:N", scale=alt.Scale(domain=["Game day", "Matched non-game day"],
                                             range=[ORANGE, BLUE]),
                    legend=None),
    strokeDash=alt.StrokeDash("day:N", scale=alt.Scale(domain=["Game day", "Matched non-game day"],
                                                       range=[[1, 0], [5, 3]]), legend=None),
    tooltip=[alt.Tooltip("day:N", title="Day"), alt.Tooltip("h:Q", title="Hours from start"),
             alt.Tooltip("crimes:Q", title="Crimes per hour", format=".2f")]
).transform_filter(is_pick)
start = alt.Chart(pd.DataFrame({"h": [0], "t": ["Start time"]}))
start_rule = start.mark_rule(color=GRAY, strokeDash=[2, 2]).encode(x="h:Q")
start_lab = start.mark_text(align="left", dx=4, y=6, font=SANS, fontSize=11, color=MUTED).encode(
    x="h:Q", text="t:N")
hour_notes = pd.DataFrame({
    "sport": SPORTS,
    "h": [-5.8, -5.8, -5.8],
    "text": ["The gap opens 2 hours before kickoff\nand is widest 3-4 hours after, as fans leave.",
             "The two lines track each other all evening.",
             "The two lines track each other all evening."]})
hour_note = alt.Chart(hour_notes).mark_text(align="left", baseline="top", font=SANS, lineBreak="\n",
                                             fontSize=12, fontWeight="bold", color=INK,
                                             x=0, y=214).encode(
    text="text:N").transform_filter(is_pick)
hour_chart = alt.layer(lines, start_rule, start_lab, hour_note).properties(
    width=400, height=170,
    title=title("When it happens",
                ["Crimes per hour within 1 mile. Solid orange = game day,",
                 "dashed blue = same clock hours on matched non-game days."]),
    description="Line chart of crimes per hour from 6 hours before to 6 hours after the start "
                "of the game. For football the game-day line rises above the matched-day line "
                "from 2 hours before kickoff and peaks 3 to 4 hours after. For hockey and "
                "basketball the lines overlap.")

# ---------- 3. difference map ----------
import math
ring_rows = []
for s, v in [("Football", "Empower Field at Mile High"), ("Hockey", "Ball Arena"),
             ("Basketball", "Ball Arena")]:
    vx, vy = venues.loc[venues.venue == v, ["x", "y"]].iloc[0]
    for i in range(73):
        a = 2 * math.pi * i / 72
        ring_rows.append({"sport": s, "i": i, "x": vx + math.cos(a), "y": vy + math.sin(a)})
rings = pd.DataFrame(ring_rows)
hoods = pd.DataFrame([
    ("Five Points", 1.25, 0.55), ("Capitol Hill", 1.5, -0.95), ("Downtown", 0.85, -0.15),
    ("Union Station", 0.12, 0.62), ("Highland", -0.2, 0.95), ("Sun Valley", -0.85, -1.15),
    ("Lincoln Park", 0.45, -1.2), ("West Colfax", -1.55, -0.45), ("Jefferson Park", -1.05, 0.3),
    ("Sunnyside", 0.0, 1.7)], columns=["name", "x", "y"])

XS = alt.Scale(domain=[-2.25, 2.0], nice=False)
YS = alt.Scale(domain=[-1.75, 2.0], nice=False)
cells = alt.Chart(grid).mark_rect(stroke="white", strokeWidth=0.5).encode(
    x=alt.X("cx:Q", scale=XS, axis=None), x2="cx2:Q",
    y=alt.Y("cy:Q", scale=YS, axis=None), y2="cy2:Q",
    color=alt.Color("diff:Q",
                    scale=alt.Scale(domain=[-0.5, 0, 0.5], range=[BLUE, "#F4F1EC", ORANGE],
                                    clamp=True),
                    legend=alt.Legend(title="Crimes per day vs. matched days",
                                      orient="bottom", direction="horizontal", offset=40,
                                      gradientLength=220, values=[-0.5, -0.25, 0, 0.25, 0.5],
                                      labelExpr="datum.value == 0.5 ? '+0.5 or more' : "
                                                "datum.value == -0.5 ? '-0.5 or less' : "
                                                "format(datum.value, '+')")),
    tooltip=[alt.Tooltip("game:Q", title="Avg per game day", format=".2f"),
             alt.Tooltip("base:Q", title="Avg per matched day", format=".2f"),
             alt.Tooltip("diff:Q", title="Difference", format="+.2f")]
).transform_filter(is_pick)
ring = alt.Chart(rings).mark_line(color=INK, strokeWidth=1, strokeDash=[4, 3]).encode(
    x=alt.X("x:Q", scale=XS), y=alt.Y("y:Q", scale=YS), order="i:Q").transform_filter(is_pick)
hood_text = alt.Chart(hoods).mark_text(font=SANS, fontSize=11, color=MUTED, fontStyle="italic").encode(
    x=alt.X("x:Q", scale=XS), y=alt.Y("y:Q", scale=YS), text="name:N")
ven_pts = alt.Chart(venues).mark_point(shape="diamond", size=90, filled=True, color=INK,
                                       stroke="white", strokeWidth=1).encode(
    x=alt.X("x:Q", scale=XS), y=alt.Y("y:Q", scale=YS),
    tooltip=[alt.Tooltip("venue:N", title="Venue"), alt.Tooltip("teams:N", title="Teams")])
venues["short"] = venues.venue.map({"Empower Field at Mile High": "Empower Field",
                                    "Ball Arena": "Ball Arena",
                                    "Coors Field": "Coors Field (Rockies not in data)"})
ven_lab = alt.Chart(venues).mark_text(font=SANS, fontSize=11.5, fontWeight="bold", color=INK,
                                      align="left", dx=7, dy=-7).encode(
    x=alt.X("x:Q", scale=XS), y=alt.Y("y:Q", scale=YS), text="short:N")
map_notes = pd.DataFrame({
    "sport": SPORTS, "x": [-2.15, -2.15, -2.15], "y": [-1.5, -1.5, -1.5],
    "text": ["The stadium's own cell: +1.9 crimes a day, more than half the total.",
             "No cell changes by more than 0.2 crimes a day.",
             "No cell changes by more than 0.2 crimes a day."]})
map_note = alt.Chart(map_notes).mark_text(align="left", baseline="top", font=SANS, fontSize=12,
                                          color=INK, fontWeight="bold", x=0, y=396).encode(
    text="text:N").transform_filter(is_pick)
map_chart = alt.layer(cells, ring, hood_text, ven_pts, ven_lab, map_note).properties(
    width=440, height=388,
    title=title("Where it happens",
                ["Quarter-mile cells, game days minus matched days. Dashed ring = 1 mile",
                 "around the venue. One shared color scale for every sport."]),
    description="Grid map of downtown Denver. Each quarter-mile cell is colored by how many "
                "more or fewer crimes it averages on game days than on matched days. For "
                "football one cell at Empower Field is strongly orange (+1.9 a day); the rest "
                "of the map is close to neutral. Hockey and basketball maps are neutral.")

# ---------- 4. offense groups ----------
group_chart_base = alt.Chart(groups).transform_filter(is_pick)
bars = group_chart_base.mark_bar(height=14).encode(
    y=alt.Y("grp:N", sort=alt.EncodingSortField("diff", order="descending"), title=None,
            axis=alt.Axis(labelFontSize=12, labelColor=INK, ticks=False, domain=False)),
    x=alt.X("diff:Q", title="Extra crimes per game day", scale=alt.Scale(domain=[-0.5, 1.2])),
    color=alt.condition("datum.diff >= 0", alt.value(ORANGE), alt.value(BLUE)),
    tooltip=[alt.Tooltip("grp:N", title="Offense group"),
             alt.Tooltip("game:Q", title="Avg per game day", format=".2f"),
             alt.Tooltip("base:Q", title="Avg per matched day", format=".2f"),
             alt.Tooltip("diff:Q", title="Difference", format="+.2f")])
bar_lab = group_chart_base.mark_text(align="left", dx=4, font=SANS, fontSize=11, color=MUTED).encode(
    y=alt.Y("grp:N", sort=alt.EncodingSortField("diff", order="descending")),
    x=alt.X("diff:Q"), text=alt.Text("diff:Q", format="+.2f"))
zero4 = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK).encode(x="x:Q")
group_chart = alt.layer(bars, bar_lab, zero4).properties(
    width=270, height=190,
    title=title("What kind of crime",
                ["Within 1 mile of the venue. For football: stolen cars,",
                 "car break-ins and simple assaults lead the increase."]),
    description="Bar chart of the change in each offense group on game days. For football, "
                "vehicle theft and break-ins (+0.9 a day), other offenses (+0.8) and assault "
                "(+0.7) increase most. Hockey and basketball changes are all small.")

# ---------- 5. visiting teams ----------
hover = alt.selection_point(name="team_hover", on="mouseover", fields=["opponent"],
                            empty=False, clear="mouseout")
pg_base = alt.Chart(per_game).transform_filter(is_pick)
yo = alt.Y("opponent:N", title=None,
           sort=alt.EncodingSortField("diff", op="mean", order="descending"),
           axis=alt.Axis(labelFontSize=11.5, labelColor=INK, ticks=False, domain=False,
                         labelLimit=200))
game_dots = pg_base.mark_circle(size=34).encode(
    y=yo,
    x=alt.X("diff:Q", title="Crimes within 1 mile vs. matched days (each dot is one game)",
            scale=alt.Scale(domain=[-22, 22], clamp=True)),
    color=alt.condition(hover, alt.value(ORANGE), alt.value("#A9A9A9")),
    opacity=alt.condition(hover, alt.value(1), alt.value(0.55)),
    tooltip=[alt.Tooltip("opponent:N", title="Visiting team"), alt.Tooltip("date:N", title="Date"),
             alt.Tooltip("game:Q", title="Crimes that day"),
             alt.Tooltip("baseline:Q", title="Matched-day avg", format=".1f"),
             alt.Tooltip("diff:Q", title="Difference", format="+.1f")]
).add_params(hover)
team_mean = pg_base.mark_tick(thickness=3, size=16, color=INK).encode(
    y=yo, x="mean(diff):Q",
    tooltip=[alt.Tooltip("opponent:N", title="Visiting team"),
             alt.Tooltip("count(diff):Q", title="Games"),
             alt.Tooltip("mean(diff):Q", title="Average difference", format="+.1f")])
zero5 = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK).encode(x="x:Q")
team_chart = alt.layer(zero5, game_dots, team_mean).properties(
    width=860, height=alt.Step(15),
    title=title("Visiting teams: the noise is bigger than the gaps",
                ["Black tick = team average. Games against the same opponent spread about 5-6 "
                 "crimes apart, while team averages differ by about 2,",
                 "so this chart can't name a team that brings crime. Teams with 2+ home games "
                 "against Denver, 2021-2025. Hover a row to highlight its games."]),
    description="Strip plot of every home game by visiting team. Each team's games are widely "
                "scattered on both sides of zero, so no visiting team stands out.")

# ---------- footer ----------
footer_text = pd.DataFrame({"i": [0, 1, 2, 3], "t": [
    "Source: Denver Open Data crime offenses (2021-2025) and Broncos, Nuggets and Avalanche "
    "home schedules (532 games).",
    "Matched days = same weekday, within 4 weeks, with no home game for any of the three teams. "
    "Distances are to the team's own venue.",
    "Reported crime only: more police on game days can mean more reports. These are "
    "associations, not proof that games cause crime.",
    "Redesign by Ben Cotton, INFO 4602, Fall 2026. Built in Python with Altair."]})
footer = alt.Chart(footer_text).mark_text(align="left", font=SANS, fontSize=11,
                                          color=MUTED).encode(
    text="t:N", y=alt.Y("i:O", axis=None), x=alt.value(0)
).properties(width=860, height=64)

def style(chart):
    """Shared look for the dashboard and for every exported section."""
    return chart.configure(font=SANS, background="#FFFFFF").configure_view(
        stroke=None
    ).configure_axis(
        labelFont=SANS, titleFont=SANS, labelFontSize=11.5, titleFontSize=12,
        titleFontWeight="normal", titleColor=MUTED, labelColor=MUTED, gridColor="#ECECEC",
        domainColor="#BDBDBD", tickColor="#BDBDBD"
    ).configure_legend(
        labelFont=SANS, titleFont=SANS, titleFontWeight="normal", titleColor=MUTED,
        labelColor=INK, titleFontSize=12)


def build_dashboard(sport_param):
    layout = alt.vconcat(
        alt.hconcat(effect_chart, hour_chart, spacing=60),
        alt.hconcat(map_chart, group_chart, spacing=60),
        team_chart,
        footer,
        spacing=56,
    ).add_params(sport_param).properties(
        title=alt.TitleParams(
            "Broncos games bring more crime to the stadium. Nuggets and Avalanche games don't.",
            subtitle=["Denver home games 2021-2025, each compared with nearby non-game days that "
                      "fall on the same weekday. Use the sport buttons to switch every chart."],
            anchor="start", font=SERIF, fontSize=24, fontWeight="normal", color=INK,
            subtitleFont=SANS, subtitleFontSize=13.5, subtitleColor=MUTED, offset=18),
        padding={"left": 24, "right": 24, "top": 24, "bottom": 16},
        # resize=True lets the chart grow when a sport with more visiting teams is picked
        autosize=alt.AutoSizeParams(type="pad", resize=True),
        description="Interactive dashboard on crime near Denver sports venues on home game days.",
    )
    return style(layout)


dashboard = build_dashboard(sport_pick)


def dashboard_for(sport):
    """Static version of the whole dashboard fixed to one sport (for PNG export)."""
    return build_dashboard(alt.param(name="sport_pick", value=sport))


SECTIONS = {"effect": effect_chart, "hours": hour_chart, "map": map_chart,
            "offenses": group_chart, "teams": team_chart}


def section_for(name, sport):
    """One chart, fixed to one sport, for high-resolution images in the post."""
    fixed = alt.param(name="sport_pick", value=sport)
    return style(alt.vconcat(SECTIONS[name]).add_params(fixed).properties(
        padding={"left": 16, "right": 16, "top": 16, "bottom": 16}))


def section_interactive(name, default="Football"):
    """One chart with its own sport buttons, for embedding in the write-up page."""
    pick = alt.param(name="sport_pick", value=default,
                     bind=alt.binding_radio(options=SPORTS, name="Sport: "))
    return style(alt.vconcat(SECTIONS[name]).add_params(pick).properties(
        padding={"left": 8, "right": 8, "top": 8, "bottom": 8},
        autosize=alt.AutoSizeParams(type="pad", resize=True)))
