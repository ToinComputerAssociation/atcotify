import pandas as pd
import pytest

import cogs.school_rank as school_rank
from cogs.school_rank import collect_school_names, filter_school_choices

SCHOOLS = [
    ("開成高等学校", "high"),
    ("開成中学校", "junior_high"),
    ("筑波大学附属中学校", "junior_high"),
    ("筑波大学附属高等学校", "high"),
]


def fake_tables():
    junior = pd.DataFrame({"学校名": ["筑波大学附属中学校", "開成中学校", "筑波大学附属中学校"]})
    high = pd.DataFrame({"学校名": ["筑波大学附属高等学校", "開成高等学校"]})
    return {
        "junior_high": ({"1年": junior}, {}),
        "high": ({"1年": high}, {}),
    }


def test_collect_school_names_dedupes_and_sorts():
    schools = collect_school_names(fake_tables())
    assert schools == sorted(SCHOOLS)
    assert len(schools) == len(set(schools))


def test_filter_empty_query_returns_first_page():
    assert filter_school_choices(SCHOOLS, "") == SCHOOLS
    assert filter_school_choices(SCHOOLS, "", limit=2) == SCHOOLS[:2]


def test_filter_by_partial_name():
    assert filter_school_choices(SCHOOLS, "開成") == [
        ("開成高等学校", "high"),
        ("開成中学校", "junior_high"),
    ]


def test_filter_by_abbreviation():
    # asset/school_abbreviations.yaml の略称（筑附）でも検索できる
    assert filter_school_choices(SCHOOLS, "筑附") == [
        ("筑波大学附属中学校", "junior_high"),
        ("筑波大学附属高等学校", "high"),
    ]


@pytest.fixture(autouse=True)
def reset_school_names_cache(monkeypatch):
    monkeypatch.setattr(school_rank, "_school_names_by_type", {})


def test_update_school_names_cache_and_get_cached():
    junior = pd.DataFrame(
        {"学校名": ["筑波大学附属中学校", "開成中学校", "筑波大学附属中学校"]}
    )
    high = pd.DataFrame({"学校名": ["筑波大学附属高等学校", "開成高等学校"]})
    school_rank.update_school_names_cache("junior_high", {"1年": junior})
    school_rank.update_school_names_cache("high", {"1年": high})
    assert school_rank.get_cached_school_names() == sorted(SCHOOLS)


def test_autocomplete_uses_cache_without_fetching(monkeypatch):
    def fail_fetch(school_type):
        raise AssertionError("autocomplete から取得してはいけない")

    monkeypatch.setattr(school_rank, "fetch_school_rank_tables", fail_fetch)
    school_rank.update_school_names_cache(
        "high", {"1年": pd.DataFrame({"学校名": ["開成高等学校"]})}
    )
    assert school_rank.get_school_names_for_autocomplete() == [
        ("開成高等学校", "high")
    ]


def test_load_all_school_names_prefers_cache(monkeypatch):
    def fail_fetch(school_type):
        raise AssertionError("キャッシュがあるのに取得してはいけない")

    monkeypatch.setattr(school_rank, "fetch_school_rank_tables", fail_fetch)
    school_rank.update_school_names_cache(
        "high", {"1年": pd.DataFrame({"学校名": ["開成高等学校"]})}
    )
    assert school_rank.load_all_school_names() == [("開成高等学校", "high")]
