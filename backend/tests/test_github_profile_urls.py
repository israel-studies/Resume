"""
Verifies GitHub profile extraction never guesses an identity.
"""

from backend.app.model.github.github_profile_url_extraction_model import (
    extract_approved_github_profile,
    parse_github_profile_url,
    parse_github_repository_ref,
)


def test_one_profile_url_is_canonical():
    text = "Portfolio: https://github.com/octocat and some other text."
    assert extract_approved_github_profile(text) == "https://github.com/octocat"


def test_repository_only_text_is_not_a_profile():
    text = "See https://github.com/octocat/hello for a project."
    assert extract_approved_github_profile(text) is None


def test_multiple_profiles_are_skipped():
    text = "https://github.com/octocat\nhttps://github.com/hubot"
    assert extract_approved_github_profile(text) is None


def test_profile_plus_another_owners_repository_is_skipped():
    text = "https://github.com/octocat\nhttps://github.com/hubot/demo"
    assert extract_approved_github_profile(text) is None


def test_malformed_and_non_github_urls_are_skipped():
    assert parse_github_profile_url("https://github.com.evil/octocat") is None
    assert parse_github_profile_url("https://user:pass@github.com/octocat") is None
    assert parse_github_profile_url("javascript:alert(1)") is None
    assert parse_github_profile_url("https://gist.github.com/octocat") is None
    assert extract_approved_github_profile("not a url") is None


def test_repository_ref_must_match_approved_owner():
    assert parse_github_repository_ref("hello", "octocat") == ("octocat", "hello")
    assert parse_github_repository_ref("octocat/hello", "octocat") == ("octocat", "hello")
    assert parse_github_repository_ref("hubot/hello", "octocat") is None
    assert parse_github_repository_ref("https://evil.example/octocat/hello", "octocat") is None
    assert parse_github_repository_ref("../secrets", "octocat") is None
    assert parse_github_repository_ref("https://github.com/octocat/hello", "octocat") == (
        "octocat",
        "hello",
    )
