"""Checks the capacity and traffic rules on small made-up examples. Run with: python -m pytest"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from clean_capacity_traffic import (copied_between_sites, flag_days, link_stops,  # noqa: E402
                                    number_series, split_series, to_degrees, uncertain_clock,
                                    weighted_load)


def times(start, periods):
    return list(pd.date_range(start, periods=periods, freq="15min"))


def day_of_counts(site, series, volumes):
    return pd.DataFrame({"site_id": site, "series": series, "date_key": 20230501,
                         "volume": volumes})


def test_load_is_weighted_by_trips():
    frame = pd.DataFrame({"load_percentage": [1.0, 0.2], "trips_measured": [1, 9]})
    assert weighted_load(frame) == pytest.approx(0.28)  # the plain average is 0.60


def test_recorders_are_followed_through_shuffled_chunks():
    a1, a2 = times("2023-05-01 00:00", 8), times("2023-05-01 02:00", 8)
    b1, b2 = times("2023-05-01 00:00", 6), times("2023-05-01 01:30", 8)
    found = split_series(pd.Series(b2 + a1 + a2 + b1)).tolist()
    b_label, a_label = found[0], found[8]
    assert a_label != b_label
    assert found == [b_label] * 8 + [a_label] * 16 + [b_label] * 6


def test_a_skipped_interval_does_not_start_a_new_recorder():
    whole = times("2023-05-01 00:00", 12)
    gap = [t for t in whole if t != pd.Timestamp("2023-05-01 01:00")]
    assert split_series(pd.Series(gap + whole)).tolist() == [0] * 11 + [1] * 12


def test_an_unclear_continuation_stops_the_run():
    first = times("2023-05-01 00:00", 4)
    with pytest.raises(SystemExit):
        split_series(pd.Series(times("2023-05-01 01:00", 4) + first + first))


def test_series_numbers_do_not_depend_on_file_order():
    quiet = pd.DataFrame({"site_id": "1-N", "time": times("2023-05-01", 8), "volume": 5})
    busy = quiet.assign(volume=50)
    for order in ([quiet, busy], [busy, quiet]):
        counts = pd.concat(order, ignore_index=True)
        series, repeated = number_series(counts)
        assert list(repeated) == ["1-N"]
        assert set(series[counts.volume == 50]) == {1} and set(series[counts.volume == 5]) == {2}


def test_a_recording_published_at_two_sites_is_found():
    def site(name, extra):
        return pd.concat([pd.DataFrame({"site_id": name, "series": series, "volume": volumes,
                                        "time": times("2023-05-01", 4)})
                          for series, volumes in ((1, [9, 8, 7, 6]), (2, [1, 2, 3, 4 + extra]))])
    counts = pd.concat([site("1-E", 0), site("2-W", 1)])
    assert copied_between_sites(counts, ["1-E", "2-W"]) == [
        {"sites": ["1-E", "2-W"], "series": 1, "identical_times": 4}]


def test_days_are_complete_for_each_series_separately():
    counts = pd.concat([day_of_counts("1-N", 1, [3] * 96), day_of_counts("1-N", 2, [3] * 95)],
                       ignore_index=True)
    complete, _ = flag_days(counts)
    assert complete[counts.series == 1].all() and not complete[counts.series == 2].any()


def test_a_dead_counter_is_flagged_but_a_quiet_night_is_not():
    counts = pd.concat([day_of_counts("1-N", 1, [0] * 96),
                        day_of_counts("2-N", 1, [0] * 95 + [1])], ignore_index=True)
    complete, all_zero = flag_days(counts)
    assert complete.all()  # a dead counter still looks complete, so it needs its own flag
    assert all_zero[counts.site_id == "1-N"].all() and not all_zero[counts.site_id == "2-N"].any()


def test_clock_is_uncertain_only_until_the_recording_ends():
    dates = [20230311, 20230312, 20230313, 20230401]
    days = pd.DataFrame({"site_id": "1-N", "series": 1, "date_key": dates})
    other = pd.DataFrame({"site_id": "2-N", "series": 1, "date_key": [20230313]})
    found = uncertain_clock(pd.concat([days, other], ignore_index=True))
    assert found.tolist() == [False, True, True, False, False]


def test_state_plane_feet_become_degrees_in_new_york():
    # The projection's own origin: 40 10' N, 74 W, at 300,000 m east.
    longitude, latitude = to_degrees(300000 * 3937 / 1200, 0)
    assert (longitude, latitude) == pytest.approx((-74, 40 + 1 / 6), abs=1e-6)


def test_only_stops_within_250_metres_are_linked():
    metre = 1 / 111_050  # degrees of latitude per metre near New York
    sites = pd.DataFrame({"site_id": ["1-N"], "latitude": [40.7], "longitude": [-74.0]})
    stops = pd.DataFrame({"stop_id": [1, 2], "longitude": -74.0,
                          "latitude": [40.7 + 245 * metre, 40.7 + 255 * metre]})
    links = link_stops(sites, stops)
    assert links.stop_id.tolist() == [1]
    assert links.distance_m[0] == pytest.approx(245, abs=1)
