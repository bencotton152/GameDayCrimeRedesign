# Game Day Crime in Denver, Redesigned

Final individual redesign for INFO 4602 (Fall 2026) by Ben Cotton.

This site rebuilds our group's Tableau dashboard on crime near Denver's stadiums on Broncos, Nuggets and Avalanche home game days as an interactive Altair dashboard. It walks through a critique of the original, the redesign and the reasoning behind it.

## What's in this repository

| Path | What it is |
|---|---|
| `index.html` | The write-up: critique, redesign, takeaways |
| `dashboard.html` | The full interactive dashboard on its own page |
| `charts/*.json` | Vega-Lite specs exported from Altair (the page loads these) |
| `code/Game_Day_Crime_Redesign.ipynb` | Notebook: analysis and all Altair chart code |
| `code/charts.py`, `code/pipeline.py` | The same chart and analysis code as plain Python |
| `code/data/` | Tidy data files the charts are built from |
| `img/` | The original dashboard and the annotated critique |
| `css/article.css`, `js/article.js` | Page layout and chart loading |

## Rebuilding the charts

Run the notebook (Colab works). The analysis cell needs `crime.csv` and `games.csv` from the original project in `raw/`. Otherwise it uses the tidy files in `data/`. The export cell rewrites `charts/*.json`. Copy those into this repository's `charts/` folder.

## Publishing

GitHub Pages: Settings → Pages → Deploy from a branch → `main` / root.

Data: Denver Open Data crime offenses, 2021 to 2025. Reported crime only; associations, not causes.
