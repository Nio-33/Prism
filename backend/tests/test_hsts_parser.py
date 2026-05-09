from app.checks.security.hsts import parse_hsts


def test_parse_full_directive() -> None:
    result = parse_hsts("max-age=31536000; includeSubDomains; preload")
    assert result == {
        "max_age": 31_536_000,
        "include_subdomains": True,
        "preload": True,
    }


def test_parse_max_age_only() -> None:
    assert parse_hsts("max-age=15552000") == {
        "max_age": 15_552_000,
        "include_subdomains": False,
        "preload": False,
    }


def test_parse_is_case_insensitive() -> None:
    result = parse_hsts("MAX-AGE=600; INCLUDESUBDOMAINS; PRELOAD")
    assert result["max_age"] == 600
    assert result["include_subdomains"] is True
    assert result["preload"] is True


def test_parse_handles_quoted_max_age() -> None:
    assert parse_hsts('max-age="31536000"; includeSubDomains')["max_age"] == 31_536_000


def test_parse_tolerates_garbage() -> None:
    result = parse_hsts("max-age=notanumber; ; ; preload;")
    assert result["max_age"] == 0
    assert result["preload"] is True


def test_parse_empty() -> None:
    assert parse_hsts("") == {
        "max_age": 0,
        "include_subdomains": False,
        "preload": False,
    }
