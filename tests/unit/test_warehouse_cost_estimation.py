import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(ROOT / "src/warehouse")
)

from cost_estimation import estimate_scan


def test_broad_scan_bytes():

    result = estimate_scan(25000, 30, 1, 512)

    assert result["broad_scan_bytes"] == 384000000


def test_filtered_scan_bytes():

    result = estimate_scan(25000, 30, 1, 512)

    assert result["filtered_scan_bytes"] == 12800000


def test_saved_bytes():

    result = estimate_scan(25000, 30, 1, 512)

    assert result["saved_bytes"] == 371200000


def test_reduction_percentage():

    result = estimate_scan(25000, 30, 1, 512)

    assert result["scan_reduction_percentage"] == 96.67


def test_multiple_partitions():

    result = estimate_scan(25000, 30, 5, 512)

    assert result["filtered_scan_bytes"] == 64000000


def test_full_partition_scan():

    result = estimate_scan(25000, 30, 30, 512)

    assert result["saved_bytes"] == 0
    assert result["scan_reduction_percentage"] == 0


@pytest.mark.parametrize(
    "parameters",
    [
        (0, 30, 1, 512),
        (25000, 0, 1, 512),
        (25000, 30, 0, 512),
        (25000, 30, 31, 512),
        (25000, 30, 1, 0),
    ],
)
def test_invalid_parameters(parameters):

    with pytest.raises(ValueError):
        estimate_scan(*parameters)


def test_estimation_label():

    result = estimate_scan(25000, 30, 1, 512)

    assert (
        result["measurement_type"]
        == "THEORETICAL_ESTIMATE"
    )
