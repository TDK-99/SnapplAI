import pytest
import pandas as pd
from unittest.mock import patch

from src.smtp import send_email


@patch("smtplib.SMTP_SSL")
def test_send_email(mock_smtp, monkeypatch):
    # fake env vars so os.getenv doesn't return None
    monkeypatch.setenv("SMTP_USER", "fake@gmail.com")
    monkeypatch.setenv("SMTP_PASSWORD", "fake_password")
    monkeypatch.setenv("SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setenv("SMTP_PORT", "465")
    monkeypatch.setenv("search_term", "Data Engineer")

    # fake inputs for send_email
    fake_body = "Here are your job matches for today."

    fake_job_all = pd.DataFrame([
        {"role": "Data Engineer", "city": "Rome", "modality": "remote"},
        {"role": "Data Analyst", "city": "Milan", "modality": "hybrid"}
    ])

    fake_report = b"Summary: 2 jobs found, 1 remote match."

    # mock_smtp = fake class, .return_value = fake instance (the server)
    mock_server = mock_smtp.return_value.__enter__.return_value

    send_email(fake_body, fake_job_all, fake_report)

    mock_smtp.assert_called_once_with("smtp.gmail.com", 465)
    mock_server.login.assert_called_once_with("fake@gmail.com", "fake_password")
    mock_server.send_message.assert_called_once()

def _sent_html(mock_smtp):
    mock_server = mock_smtp.return_value.__enter__.return_value
    msg = mock_server.send_message.call_args.args[0]
    return msg.get_body(preferencelist=("html",)).get_content(), msg.get_body(preferencelist=("plain",)).get_content()


def _set_search_env(monkeypatch):
    monkeypatch.setenv("SMTP_USER", "fake@gmail.com")
    monkeypatch.setenv("SMTP_PASSWORD", "fake_password")
    monkeypatch.setenv("SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setenv("SMTP_PORT", "465")
    monkeypatch.setenv("search_term", "Data Engineer")
    monkeypatch.setenv("location", "Italy, Spain")
    monkeypatch.setenv("hours_old", "24")
    monkeypatch.setenv("score_config", "6")
    monkeypatch.setenv("city", "Roma")
    monkeypatch.setenv("work_from_home", "True")
    monkeypatch.setenv("remote_only", "False")


@patch("smtplib.SMTP_SSL")
def test_send_email_no_jobs_block(mock_smtp, monkeypatch):
    from src.smtp import JOB_SEARCH_RESOURCES
    _set_search_env(monkeypatch)
    stats = {"scraped": 12, "after_work_mode": 5, "after_city": 3, "matched": 0}

    send_email([], pd.DataFrame(), b"report", stats)

    html_part, plain_part = _sent_html(mock_smtp)
    assert "No matching jobs today" in html_part
    assert "12 jobs scraped" in html_part and "3 after the location filter" in html_part
    assert "hours_old (now 24)" in html_part
    assert "score_config (now 6)" in html_part
    assert "city filter (now Roma)" in html_part
    assert "work_from_home to False" in html_part
    assert "remote_only" not in html_part
    assert "keywords=Data%20Engineer&amp;location=Italy" in html_part
    assert "location=Spain" in html_part
    assert len(JOB_SEARCH_RESOURCES) == 6
    for _, _, url in JOB_SEARCH_RESOURCES:
        assert url in html_part
        assert url in plain_part


@patch("smtplib.SMTP_SSL")
def test_send_email_no_jobs_string_without_stats(mock_smtp, monkeypatch):
    _set_search_env(monkeypatch)

    send_email("No matching jobs found.", pd.DataFrame(), b"report")

    html_part, _ = _sent_html(mock_smtp)
    assert "No matching jobs today" in html_part
    assert "Nothing matched your filters" in html_part


@patch("smtplib.SMTP_SSL")
def test_send_email_share_links(mock_smtp, monkeypatch):
    _set_search_env(monkeypatch)
    job = {
        "score": 8, "location": "Italy", "city": "Rome", "company": "Acme & Co",
        "role": "Data Engineer", "work_mode": "remote", "a_summirize": "Good fit",
        "apply_link": "https://www.linkedin.com/jobs/view/123?a=1&b=2",
    }

    send_email([job, dict(job, role="Analyst")], pd.DataFrame([job]), b"report")

    html_part, _ = _sent_html(mock_smtp)
    encoded = "https%3A%2F%2Fwww.linkedin.com%2Fjobs%2Fview%2F123%3Fa%3D1%26b%3D2"
    assert html_part.count("linkedin.com/sharing/share-offsite/?url=" + encoded) == 2
    assert html_part.count("https://wa.me/?text=") == 2
    assert html_part.count("mailto:?subject=") == 2
    assert "Acme%20%26%20Co" in html_part
    assert 'href="https://www.linkedin.com/jobs/view/123?a=1&amp;b=2"' in html_part
    assert "No matching jobs today" not in html_part
