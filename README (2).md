# Lille Running Weather Dashboard

When is the best time to go running in Lille over the next 5 days?

## Why I built this

I'm trying to build a running habit. Every time I wanted to go for a run, I had to open a weather forecast and go through it hour by hour to decide when. It's a small step, but small steps make easy excuses not to go.

So I built this to answer the question in one look. I open the dashboard and see the best time to run in the next 5 days, so deciding takes seconds. The easier it is to decide, the easier it is to actually go.

## What it does

This project pulls hourly weather and air quality forecasts, gives every hour a running score from 0 to 100, and shows the results in a 2-page Power BI dashboard. The data updates itself every day with GitHub Actions.

## Dashboard

**Page 1: Best time**
Best score, best day and best hour, plus a table with the best hour of each day. Selecting a row shows the conditions for that hour: temperature, chance of rain, wind, air quality, dust (PM2.5) and sunrise and sunset. Air quality and dust come with a short label such as "Good" or "Clean air".

![Page 1](images/page1.png)

**Page 2: Overview**
A day slicer, three cards (rainy hours, good hours with a score of 70 or more, and the average score), the lowest temperature per day, a heatmap of the score by day and hour, and the average score per day.

![Page 2](images/page2.png)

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

1. **Collect:** the script calls two Open-Meteo endpoints (weather and air quality) for Lille.
2. **Clean:** the two tables are merged on time. Gaps of up to 3 hours in the air quality data are interpolated, and hours that still have no air quality data are dropped.
3. **Score:** each hour gets a score from 0 to 100 (see below). Only hours from 7am to 9pm are kept.
4. **Mark:** the best hour of each day is flagged with `is_best_of_day`, so Power BI can filter on it.
5. **Export:** the result is saved as `meteo_lille.csv`.
6. **Automate:** a GitHub Actions workflow runs the script every day and commits the new CSV to the repo.
7. **Visualise:** Power BI reads the CSV and calculates the dashboard measures in DAX.

## Running score

Each hour starts at 0 and earns points from four conditions, for a maximum of 100.

| Condition | Rule | Points |
|---|---|---|
| Temperature | 8 to 18 °C | 35 |
| | 4 to 8 °C or 18 to 20 °C | 22 |
| | 0 to 4 °C or 20 to 25 °C | 10 |
| Rain | More than 0.1 mm | score is 0 |
| | No rain and rain probability under 30% | 25 |
| | Otherwise | 12 |
| Wind | Under 15 km/h | 15 |
| | 15 to 25 km/h | 8 |
| Air quality (European AQI) | 20 or lower | 25 |
| | 21 to 40 | 18 |
| | 41 to 60 | 8 |

If the hour is after sunset or before sunrise, the score is multiplied by 0.7.

These thresholds are my own choices, based on my personal idea of good running weather. I have not validated them against any research, so treat the score as a simple guide.

## Data

| Source | Variables |
|---|---|
| [Open-Meteo forecast API](https://open-meteo.com/) | temperature, precipitation, precipitation probability, wind speed, sunrise, sunset |
| [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api) | European AQI, PM2.5 |

The air quality forecast only covers about 5 days, so the dashboard shows 5 days even though the weather forecast goes further. The last day can be partial, so the total number of hours can be below 75 (for example 67).

## Tools

Python (requests, pandas), GitHub Actions, Power BI (Power Query, DAX)

## Run it yourself

```bash
pip install -r requirements.txt
python Project_weather.py
```

This creates `meteo_lille.csv` in the same folder. To use it in Power BI, load the file with Get data, then refresh to pick up new data.

## Repo structure

```
.github/workflows/update.yml   daily GitHub Actions workflow
Project_weather.py             fetch, clean, score, export
requirements.txt               Python dependencies
meteo_lille.csv                latest forecast data, updated daily
images/                        dashboard screenshots
```

## Limitations and next steps

- The CSV is overwritten each day, so the dashboard shows the current forecast only, with no history. Keeping past runs would allow a comparison of forecast and actual weather.
- Hours that have already passed today are still in the data, so the best hour can be one that is already gone. A next step is to drop past hours.
- The scoring rules are subjective. A next step is to make them configurable, or to show how much each condition contributes to the score.
- The report refreshes by hand in Power BI Desktop. It is not published online.
- Because the data only covers 7am to 9pm, the daily minimum temperature on the dashboard is the daytime minimum, not the overnight one.
