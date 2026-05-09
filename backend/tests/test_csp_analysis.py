from app.checks.security.csp import analyze_csp


def test_strict_csp_no_unsafe() -> None:
    a = analyze_csp("default-src 'self'; script-src 'self'")
    assert a["unsafe_inline"] is False
    assert a["unsafe_eval"] is False
    assert a["has_nonce"] is False
    assert a["has_hash"] is False


def test_detects_unsafe_inline() -> None:
    assert analyze_csp("script-src 'self' 'unsafe-inline'")["unsafe_inline"] is True


def test_detects_unsafe_eval() -> None:
    assert analyze_csp("script-src 'unsafe-eval'")["unsafe_eval"] is True


def test_detects_nonce() -> None:
    assert analyze_csp("script-src 'nonce-abc123'")["has_nonce"] is True


def test_detects_sha_hash() -> None:
    a = analyze_csp("script-src 'sha256-AAAA'")
    assert a["has_hash"] is True


def test_directive_presence_flags() -> None:
    a = analyze_csp("default-src 'self'; script-src 'self'; img-src https:")
    assert a["has_default_src"] is True
    assert a["has_script_src"] is True


def test_case_insensitive() -> None:
    a = analyze_csp("SCRIPT-SRC 'UNSAFE-INLINE'")
    assert a["unsafe_inline"] is True
