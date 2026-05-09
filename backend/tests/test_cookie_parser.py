from app.checks.security.cookies import analyze_cookie


def test_fully_flagged_cookie_has_no_issues() -> None:
    a = analyze_cookie("sid=abc123; Secure; HttpOnly; SameSite=Lax; Path=/")
    assert a["name"] == "sid"
    assert a["secure"] is True
    assert a["http_only"] is True
    assert a["samesite"] == "lax"
    assert a["issues"] == []


def test_missing_secure_flag() -> None:
    a = analyze_cookie("sid=abc; HttpOnly; SameSite=Strict")
    assert "missing Secure" in a["issues"]


def test_missing_httponly_flag() -> None:
    a = analyze_cookie("sid=abc; Secure; SameSite=Lax")
    assert "missing HttpOnly" in a["issues"]


def test_missing_samesite_flag() -> None:
    a = analyze_cookie("sid=abc; Secure; HttpOnly")
    assert "missing SameSite" in a["issues"]


def test_invalid_samesite_value() -> None:
    a = analyze_cookie("sid=abc; Secure; HttpOnly; SameSite=Bogus")
    assert any("invalid SameSite" in issue for issue in a["issues"])


def test_samesite_none_requires_secure() -> None:
    a = analyze_cookie("sid=abc; HttpOnly; SameSite=None")
    assert "SameSite=None requires Secure" in a["issues"]


def test_case_insensitive_flag_recognition() -> None:
    a = analyze_cookie("sid=abc; SECURE; httponly; samesite=LAX")
    assert a["issues"] == []
