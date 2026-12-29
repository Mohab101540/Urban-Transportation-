"""Facts that need more than one chart of the dashboards, for section 19 of report_details.

Reads the files behind the dashboards and writes outputs/eda/dashboard_findings.json.

Usage: python python/dashboard_findings.py    # run the scripts for Q1 to Q7 first
"""
import json

import pandas as pd

from common import OUTPUTS, PROCESSED

SQL, VIEWS = OUTPUTS / "sql", PROCESSED / "tableau"
KEEP = 10  # both lists on the dashboards show ten rows


def busiest_hours(hourly):
    """Busiest weekday hour of each borough, and the share of its riders in both peaks."""
    weekday = hourly[(hourly.day_number <= 5) & (hourly.borough != "Unknown")]
    riders = weekday.pivot_table(index=["mode", "borough"], columns="hour", values="riders",
                                 aggfunc="sum", fill_value=0)
    share = 100 * riders.div(riders.sum(axis=1), axis=0)
    return pd.DataFrame({"busiest_hour": riders.idxmax(axis=1),
                         "percent_7_to_8": share.loc[:, 7:8].sum(axis=1).round(1),
                         "percent_14_to_18": share.loc[:, 14:18].sum(axis=1).round(1)})


def main():
    """Combine the dashboard files into one summary for each borough and busy route."""
    top = pd.read_csv(SQL / "q3_1_busiest_routes.csv").head(KEEP)
    worst = pd.read_csv(SQL / "q5_2_worst_segments.csv").head(KEEP)
    routes = pd.read_csv(SQL / "q6_1_busy_and_slow_routes.csv")
    segments = pd.read_csv(VIEWS / "v_d2_segments.csv")
    segments["loses_30"] = 1 - segments.baseline_minutes / segments.peak_minutes >= 0.3

    # The dashboard and query q5_3 must count the same segments.
    common = pd.read_csv(SQL / "q5_3_how_common.csv").set_index("speed_lost").segments
    assert segments.loses_30.sum() == common["5 30% or more"]

    by_borough = segments.groupby("borough").loses_30.agg(["sum", "count"])
    by_borough["percent"] = (100 * by_borough["sum"] / by_borough["count"]).round(1)
    hours = busiest_hours(pd.read_csv(VIEWS / "v_d1_hourly.csv")).reset_index()
    results = {
        "busiest_routes": top[["place", "route_id"]].merge(
            routes[["route_id", "speed_mph", "median_speed_of_type", "quadrant"]],
            on="route_id", how="left").to_dict("records"),
        "worst_segments_on_busiest_routes": worst[worst.route_id.isin(top.route_id)]
            .route_id.value_counts().to_dict(),
        "quadrants_by_borough": pd.crosstab(routes.borough, routes.quadrant).to_dict("index"),
        "segments_losing_30_percent": by_borough.to_dict("index"),
        "weekday_hours_by_borough": hours.to_dict("records"),
    }
    out = OUTPUTS / "eda" / "dashboard_findings.json"
    out.write_text(json.dumps(results, indent=2), "utf-8")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
