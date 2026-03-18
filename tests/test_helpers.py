import pandas as pd
import pytest
from utils.helpers import get_column_safely


@pytest.fixture
def sample_df():
    return pd.DataFrame(columns=["Item", "Calories", "Fat (g)", "Protein (g)", "Carb. (g)"])


def test_get_column_safely_exact_match(sample_df):
    assert get_column_safely(sample_df, ["calories"]) == "Calories"


def test_get_column_safely_partial_match(sample_df):
    """Should match 'Fat (g)' when searching for 'fat'."""
    assert get_column_safely(sample_df, ["fat"]) == "Fat (g)"


def test_get_column_safely_case_insensitive(sample_df):
    assert get_column_safely(sample_df, ["PROTEIN"]) == "Protein (g)"


def test_get_column_safely_column_order_wins(sample_df):
    """Column iteration order takes priority: 'Protein (g)' appears before 'Carb. (g)'
    in the DataFrame, so it is returned first regardless of keyword order."""
    result = get_column_safely(sample_df, ["carb", "protein"])
    assert result == "Protein (g)"


def test_get_column_safely_no_match(sample_df):
    assert get_column_safely(sample_df, ["caffeine"]) is None


def test_get_column_safely_empty_df():
    empty_df = pd.DataFrame()
    assert get_column_safely(empty_df, ["calories"]) is None
