from bitwarden_deduplicator.grouping import normalize_domain


def test_subdomain_collapses_to_registered_domain():
    assert normalize_domain("https://mail.google.com/inbox") == "google.com"
    assert normalize_domain("https://accounts.google.com") == "google.com"
    assert normalize_domain("google.com") == "google.com"


def test_public_suffix_multi_level():
    assert normalize_domain("https://foo.example.co.uk") == "example.co.uk"
    assert normalize_domain("https://user.github.io") == "github.io"


def test_ip_and_localhost_passthrough():
    assert normalize_domain("http://127.0.0.1:8080/path") == "127.0.0.1"
    assert normalize_domain("http://localhost") == "localhost"


def test_empty_or_malformed():
    assert normalize_domain("") is None
    assert normalize_domain("not a url") == "not a url"
