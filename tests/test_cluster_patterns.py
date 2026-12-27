"""Checks the Q8 clustering on made-up daily patterns. Run with: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from cluster_patterns import HOURS, cluster, score_k  # noqa: E402


def patterns():
    """Ten places that peak at 08:00 and ten that peak at 17:00, with a little noise."""
    noise = np.random.default_rng(1).uniform(0.9, 1.1, (20, 24))
    noise[:10, 8] += 10
    noise[10:, 17] += 10
    names = [f"am{i}" for i in range(10)] + [f"pm{i}" for i in range(10)]
    return pd.DataFrame(noise / noise.sum(axis=1, keepdims=True), index=names, columns=HOURS)


def test_places_are_grouped_and_named_by_their_shape():
    shares = patterns()
    for seed in (1, 2):  # the names must not depend on K-means' own numbering
        labels = cluster(shares, ["Morning", "Evening"], seed)
        assert (labels[shares.index.str.startswith("am")] == "Morning").all()
        assert (labels[shares.index.str.startswith("pm")] == "Evening").all()


def test_both_methods_find_the_two_real_groups():
    scores = score_k(patterns())
    assert scores.silhouette.idxmax() == 2 and scores.elbow_distance.idxmax() == 2
