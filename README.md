# Lille Running Weather Dashboard

When should I go running in Lille over the next few days?

## Why I made this

I'm trying to build a running habit, and I kept finding excuses. One of them was the weather. Before every run I had to open a forecast and scroll through it hour by hour to work out when to go. It's a tiny step, but it was enough to put me off.

So I built a dashboard that answers the question in one look. I open it, see the best hour of each day, and decide in a few seconds. If deciding is easy, actually going should be easier too.

## What it does

A Python script pulls hourly weather and air quality forecasts for Lille and gives every hour a running score from 0 to 100. The results go into a CSV file. GitHub Actions runs the script every day and a 2-page Power BI dashboard reads the CSV.

## The dashboard

**Best time**
The best score, best day and best hour at the top, and a table with the best hour of each day. Clicking a row shows the conditions for that hour: temperature, chance of rain, wind, air quality, dust (PM2.5), and sunrise and sunset.

![Best time page](images/Page%201.png)

**Overview**
A day slicer, three cards (rainy hours, good hours with a score of 70 or more, average score), the lowest temperature per day, a heatmap of the score by day and hour, and the average score per day.

![Overview page](images/Page%202.png)

## How it works

```mermaid
flowchart LR
    A[Open-Meteo<br>weather API] --> C
    B[Open-Meteo<br>air quality API] --> C
    subgraph GA[GitHub Actions, daily]
        C[Python script<br>clean and score] --> D[meteo_lille.csv<br>committed to repo]
    end
    D --> E[Power BI dashboard]
```

The script (`Project_weather.py`) does this:

1. Calls two Open-Meteo APIs, one for weather and one for air quality, and merges them by hour.
2. Fills small gaps (up to 3 hours) in the air quality data. Hours that still have no air quality data are dropped.
3. Keeps the hours from 7am to 9pm, and only the days that have all of those 15 hours. The air quality forecast is shorter than the weather forecast, so the last day is often cut off. I drop it instead of comparing a half day with full days.
4. Scores every hour (see below).
5. Marks the best hour of each day, so Power BI can filter on it.
6. Saves everything to `meteo_lille.csv`.

The GitHub Actions workflow runs this every day and commits the new CSV to the repo. In Power BI I refresh by hand to load it.

## How the score works

Each hour earns points from four conditions, up to 100 in total.

| Condition | Rule | Points |
|---|---|---|
| Temperature | 8 to 18 °C | 35 |
| | 4 to 8 °C or 18 to 20 °C | 22 |
| | 0 to 4 °C or 20 to 25 °C | 10 |
| Rain | More than 0.1 mm | score is 0 |
| | No rain and under 30% chance | 25 |
| | Otherwise | 12 |
| Wind | Under 15 km/h | 15 |
| | 15 to 25 km/h | 8 |
| Air quality (European AQI) | 20 or lower | 25 |
| | 21 to 40 | 18 |
| | 41 to 60 | 8 |

If the hour is before sunrise or after sunset, the score is multiplied by 0.7.

I picked these thresholds myself, based on what I personally like in running weather. I haven't checked them against any research, so the score is a rough guide, not a science.

## Data

| Source | Variables |
|---|---|
| [Open-Meteo forecast API](https://open-meteo.com/) | temperature, rain, rain probability, wind speed, sunrise, sunset |
| [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api) | European AQI, PM2.5 |

The air quality forecast is shorter than the weather one, so the dashboard usually ends up with 4 or 5 full days (60 or 75 hours), depending on when the script runs.

## Run it yourself

```bash
pip install -r requirements.txt
python Project_weather.py
```

This creates `meteo_lille.csv` next to the script. Load it in Power BI with Get data, and refresh whenever you want newer data.

## Repo structure

```
.github/workflows/update.yml   daily GitHub Actions workflow
Project_weather.py             fetch, clean, score, export
requirements.txt               Python dependencies
meteo_lille.csv                latest forecast, updated daily
images/                        dashboard screenshots
```

## Limitations

- The CSV is overwritten every day, so there is no history. Keeping old runs would let me compare the forecast with what actually happened.
- Hours that have already passed today are still in the data, so the best hour can be one that is already gone. I'd like to drop those.
- The scoring rules are my own and not validated.
- The report only refreshes by hand in Power BI Desktop. It isn't published online.
- The data only covers 7am to 9pm, so the daily lowest temperature is the daytime lowest, not the overnight one.

## Tools

Python (requests, pandas), GitHub Actions, Power BI (Power Query, DAX)
