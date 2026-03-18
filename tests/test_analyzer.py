import pandas as pd
import pytest
from core.analyzer import (
    calculate_basic_stats,
    generate_dietary_tags,
    search_item,
    filter_by_max_nutrient,
)


@pytest.fixture
def nutrition_df():
    """Minimal nutritional DataFrame that mirrors the Starbucks CSV structure."""
    return pd.DataFrame({
        "Item":       ["Latte", "Mocha", "Espresso", "Protein Box"],
        "Calories":   [190.0,   360.0,   5.0,        470.0],
        "Fat (g)":    [7.0,     14.0,    0.0,        18.0],
        "Carb. (g)": [19.0,    52.0,    1.0,        45.0],
        "Fiber (g)": [0.0,     2.0,     0.0,        5.0],
        "Protein":   [12.0,    13.0,    1.0,        25.0],
        "Sodium":    [150.0,   200.0,   10.0,       600.0],
    })


@pytest.fixture
def generic_df():
    """DataFrame with no recognisable nutritional columns."""
    return pd.DataFrame({
        "Name":   ["Alice", "Bob"],
        "Score":  [88, 92],
        "Grade":  ["B", "A"],
    })


# --- calculate_basic_stats ---

class TestCalculateBasicStats:
    def test_returns_avg_calories_for_nutrition_data(self, nutrition_df):
        stats = calculate_basic_stats(nutrition_df)
        assert "Avg Calories" in stats

    def test_avg_calories_value(self, nutrition_df):
        stats = calculate_basic_stats(nutrition_df)
        expected = round(nutrition_df["Calories"].mean(), 1)
        assert stats["Avg Calories"] == f"{expected} kcal"

    def test_watchlist_items_present(self, nutrition_df):
        stats = calculate_basic_stats(nutrition_df)
        assert "Highest Calorie Item" in stats
        assert "Highest Protein Item" in stats
        assert "Highest Carb Item" in stats
        assert "Highest Sodium Item" in stats

    def test_highest_calorie_item_correct(self, nutrition_df):
        stats = calculate_basic_stats(nutrition_df)
        assert "Protein Box" in stats["Highest Calorie Item"]

    def test_generic_fallback_for_non_nutrition_data(self, generic_df):
        stats = calculate_basic_stats(generic_df)
        assert "Total Rows" in stats
        assert "Avg Calories" not in stats

    def test_generic_total_rows_correct(self, generic_df):
        stats = calculate_basic_stats(generic_df)
        assert stats["Total Rows"] == "2"


# --- generate_dietary_tags ---

class TestGenerateDietaryTags:
    def test_adds_dietary_profile_column(self, nutrition_df):
        tagged = generate_dietary_tags(nutrition_df)
        assert "Dietary Profile" in tagged.columns

    def test_high_protein_tag(self, nutrition_df):
        tagged = generate_dietary_tags(nutrition_df)
        protein_box_tag = tagged.loc[tagged["Item"] == "Protein Box", "Dietary Profile"].values[0]
        assert "High Protein" in protein_box_tag

    def test_low_calorie_tag(self, nutrition_df):
        tagged = generate_dietary_tags(nutrition_df)
        espresso_tag = tagged.loc[tagged["Item"] == "Espresso", "Dietary Profile"].values[0]
        assert "Low Calorie" in espresso_tag

    def test_keto_friendly_tag(self, nutrition_df):
        tagged = generate_dietary_tags(nutrition_df)
        espresso_tag = tagged.loc[tagged["Item"] == "Espresso", "Dietary Profile"].values[0]
        assert "Keto-Friendly" in espresso_tag

    def test_high_carb_tag(self, nutrition_df):
        tagged = generate_dietary_tags(nutrition_df)
        mocha_tag = tagged.loc[tagged["Item"] == "Mocha", "Dietary Profile"].values[0]
        assert "High Carb" in mocha_tag

    def test_standard_tag_when_no_rules_match(self, nutrition_df):
        tagged = generate_dietary_tags(nutrition_df)
        latte_tag = tagged.loc[tagged["Item"] == "Latte", "Dietary Profile"].values[0]
        assert latte_tag == "Standard"

    def test_returns_original_df_if_columns_missing(self, generic_df):
        result = generate_dietary_tags(generic_df)
        assert "Dietary Profile" not in result.columns

    def test_does_not_mutate_original(self, nutrition_df):
        original_cols = list(nutrition_df.columns)
        generate_dietary_tags(nutrition_df)
        assert list(nutrition_df.columns) == original_cols


# --- search_item ---

class TestSearchItem:
    def test_finds_matching_item(self, nutrition_df):
        result = search_item(nutrition_df, "Latte")
        assert len(result) == 1
        assert result["Item"].iloc[0] == "Latte"

    def test_case_insensitive(self, nutrition_df):
        result = search_item(nutrition_df, "latte")
        assert len(result) == 1

    def test_partial_match(self, nutrition_df):
        result = search_item(nutrition_df, "Latt")
        assert len(result) == 1

    def test_empty_query_returns_all(self, nutrition_df):
        result = search_item(nutrition_df, "")
        assert len(result) == len(nutrition_df)

    def test_no_match_returns_empty(self, nutrition_df):
        result = search_item(nutrition_df, "Frappuccino")
        assert result.empty


# --- filter_by_max_nutrient ---

class TestFilterByMaxNutrient:
    def test_filters_above_threshold(self, nutrition_df):
        result = filter_by_max_nutrient(nutrition_df, ['calorie'], 200)
        assert all(result["Calories"] <= 200)

    def test_all_pass_high_threshold(self, nutrition_df):
        result = filter_by_max_nutrient(nutrition_df, ['calorie'], 1000)
        assert len(result) == len(nutrition_df)

    def test_none_pass_zero_threshold(self, nutrition_df):
        # All calories are > 0 and none are NaN, so result should be empty
        result = filter_by_max_nutrient(nutrition_df, ['calorie'], 0)
        assert result.empty

    def test_nan_rows_are_kept(self):
        df = pd.DataFrame({"Item": ["A", "B"], "Calories": [500.0, None]})
        result = filter_by_max_nutrient(df, ['calorie'], 100)
        assert "B" in result["Item"].values  # NaN row should survive the filter

    def test_returns_all_if_no_matching_column(self, generic_df):
        result = filter_by_max_nutrient(generic_df, ['calorie'], 100)
        assert len(result) == len(generic_df)
