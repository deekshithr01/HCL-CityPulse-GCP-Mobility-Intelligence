
import pytest

from src.security.iam_policy import IAMPolicy


@pytest.fixture
def policy():
    return IAMPolicy()


def test_ingestion_can_write_raw(policy):
    assert policy.is_allowed("ingestion", "raw", "write")


def test_ingestion_can_write_quarantine(policy):
    assert policy.is_allowed("ingestion", "quarantine", "write")


def test_processing_can_read_raw(policy):
    assert policy.is_allowed("processing", "raw", "read")


def test_processing_can_write_refined(policy):
    assert policy.is_allowed("processing", "refined", "write")


def test_processing_can_write_curated(policy):
    assert policy.is_allowed("processing", "curated", "write")


def test_analytics_can_read_marts(policy):
    assert policy.is_allowed("analytics", "marts", "read")


def test_analytics_cannot_write_raw(policy):
    assert not policy.is_allowed("analytics", "raw", "write")


def test_analytics_cannot_modify_refined(policy):
    assert not policy.is_allowed("analytics", "refined", "write")


def test_analytics_cannot_read_quarantine(policy):
    assert not policy.is_allowed("analytics", "quarantine", "read")


def test_unknown_role_is_denied(policy):
    assert not policy.is_allowed("unknown", "marts", "read")


def test_unlisted_resource_is_denied(policy):
    assert not policy.is_allowed("analytics", "secret_data", "read")


def test_unlisted_action_is_denied(policy):
    assert not policy.is_allowed("analytics", "marts", "delete")


def test_check_access_returns_decision(policy):
    result = policy.check_access("analytics", "marts", "read")

    assert result["allowed"] is True
    assert result["message"] == "Access granted"


def test_denied_access_returns_message(policy):
    result = policy.check_access("analytics", "raw", "write")

    assert result["allowed"] is False
    assert result["message"].startswith("Access denied")
