import smtplib
from email.message import EmailMessage
import os
import html
from datetime import date,datetime
from dotenv import load_dotenv
import pandas as pd
from io import BytesIO
from datetime import datetime
from urllib.parse import quote


hour= datetime.now().strftime("%H")

today= date.today()

load_dotenv(".env", override=True)
load_dotenv("your_cv_config/file_config.env", override=True)


# Curated reading/watching list shown when a run has no matching jobs.
JOB_SEARCH_RESOURCES = [
    ("article", "Find jobs on LinkedIn: best practices (LinkedIn Help)",
     "https://www.linkedin.com/help/linkedin/answer/110912"),
    ("article", "How to use LinkedIn to search for a job (tech.co)",
     "https://tech.co/news/how-to-use-linkedin-to-job-search"),
    ("article", "What's the quickest way to find a job? 13 tips (Jobscan)",
     "https://www.jobscan.co/blog/whats-the-quickest-way-to-find-a-job-13-tips/"),
    ("article", "How to get a job fast: quick tips for job seekers (Coursera)",
     "https://www.coursera.org/articles/how-to-get-a-job-fast"),
    ("video", "How to use LinkedIn: top tips (Career.io)",
     "https://www.youtube.com/watch?v=wnXFqxLvKQU"),
    ("video", "How to network on LinkedIn & land a new job fast (AdviceWithErin)",
     "https://www.youtube.com/watch?v=Q41b3OBcE0c"),
]

_PILL_STYLE = (
    "display:inline-block; border:1px solid #d0d7de; border-radius:12px; "
    "padding:2px 10px; margin-right:6px; font-size:12px; color:#24292f; "
    "text-decoration:none;"
)


def _share_urls(job):
    """Prefilled share URLs (LinkedIn, WhatsApp, email) for one job."""
    link = str(job["apply_link"])
    text = f"{job['role']} at {job['company']}: {link}"
    subject = f"{job['role']} - {job['company']}"
    return [
        ("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={quote(link, safe='')}"),
        ("WhatsApp", f"https://wa.me/?text={quote(text, safe='')}"),
        ("Email", f"mailto:?subject={quote(subject, safe='')}&body={quote(text, safe='')}"),
    ]


def _share_pills_html(job):
    pills = "".join(
        f'<a href="{html.escape(url, quote=True)}" style="{_PILL_STYLE}">{label}</a>'
        for label, url in _share_urls(job)
    )
    return f'<div style="margin-top:8px;"><span style="color:#777; font-size:12px; margin-right:6px;">Share:</span>{pills}</div>'


def _linkedin_search_urls():
    """Same search as this run, on LinkedIn, last 7 days, one URL per location."""
    keywords = os.getenv("search_term") or ""
    locations = [loc.strip() for loc in (os.getenv("location") or "").split(",") if loc.strip()]
    if not locations:
        locations = [""]
    return [
        (loc, f"https://www.linkedin.com/jobs/search/?keywords={quote(keywords)}&location={quote(loc)}&f_TPR=r604800")
        for loc in locations
    ]


def _settings_tips():
    """Concrete tips built from the real search settings of this run."""
    tips = []
    hours_old = os.getenv("hours_old")
    if hours_old:
        tips.append(f"Raise hours_old (now {hours_old}) to look further back in time")
    score = os.getenv("score_config")
    if score:
        tips.append(f"Lower score_config (now {score}) to accept partial matches")
    city = os.getenv("city")
    if city:
        tips.append(f"Remove the city filter (now {city}) to see the whole country")
    if os.getenv("work_from_home") == "True":
        tips.append("Set work_from_home to False (now True) to include on-site roles")
    if os.getenv("remote_only") == "True":
        tips.append("Set remote_only to False (now True) to include hybrid and on-site roles")
    return tips


def _stats_sentence(stats):
    if not stats:
        return "Nothing matched your filters in this run."
    return (
        f"{stats.get('scraped', 0)} jobs scraped · {stats.get('after_work_mode', 0)} after the work-mode filter · "
        f"{stats.get('after_city', 0)} after the location filter · {stats.get('matched', 0)} with score ≥ "
        f"{os.getenv('score_config') or '?'}."
    )


def _no_jobs_plain(stats):
    lines = ["No matching jobs today.", _stats_sentence(stats), ""]
    tips = _settings_tips()
    if tips:
        lines.append("Try this (edit your_cv_config/file_config.env):")
        lines += [f"- {tip}" for tip in tips]
        lines.append("")
    lines.append("Search by hand:")
    lines += [f"- Same search on LinkedIn ({loc or 'any location'}, last 7 days): {url}" for loc, url in _linkedin_search_urls()]
    lines.append("")
    lines.append("Improve your job search:")
    lines += [f"- [{kind}] {title}: {url}" for kind, title, url in JOB_SEARCH_RESOURCES]
    return "\n".join(lines) + "\n"


def _no_jobs_html(stats):
    tips = _settings_tips()
    tips_html = ""
    if tips:
        tips_html = (
            '<div style="font-weight:bold; font-size:14px; margin-top:10px;">Try this</div>'
            '<div style="color:#777; font-size:12px;">Edit your_cv_config/file_config.env</div>'
            '<ul style="margin:6px 0 0 18px; padding:0; font-size:14px;">'
            + "".join(f'<li style="margin:4px 0;">{html.escape(tip)}</li>' for tip in tips)
            + "</ul>"
        )
    search_html = "".join(
        f'<li style="margin:4px 0;"><a href="{html.escape(url, quote=True)}">'
        f'Same search on LinkedIn ({html.escape(loc or "any location")}, last 7 days) &rarr;</a></li>'
        for loc, url in _linkedin_search_urls()
    )
    resources_html = "".join(
        f'<li style="margin:4px 0;"><a href="{html.escape(url, quote=True)}">{html.escape(title)}</a>'
        f'{" &#9654;" if kind == "video" else ""}</li>'
        for kind, title, url in JOB_SEARCH_RESOURCES
    )
    return f"""\
    <div style="border:1px dashed #d0d7de; border-radius:8px; padding:14px; background:#f6f8fa;">
      <div style="font-weight:bold; font-size:15px;">No matching jobs today</div>
      <div style="font-size:14px; margin-top:6px;">{html.escape(_stats_sentence(stats))}</div>
      {tips_html}
      <div style="font-weight:bold; font-size:14px; margin-top:10px;">Search by hand</div>
      <ul style="margin:6px 0 0 18px; padding:0; font-size:14px;">{search_html}</ul>
      <div style="font-weight:bold; font-size:14px; margin-top:10px;">Improve your job search</div>
      <ul style="margin:6px 0 0 18px; padding:0; font-size:14px;">{resources_html}</ul>
    </div>
"""


def _job_plain_block(job):
    return (
        f"{job['role']} - {job['company']} (score {job['score']}/10)\n"
        f"{job['city']}, {job['location']} - {job['work_mode']}\n"
        f"{job['a_summirize']}\n"
        f"Apply: {job['apply_link']}\n"
    )


def _job_html_card(job):
    return f"""\
    <div style="border:1px solid #e1e4e8; border-radius:8px; padding:12px; margin-bottom:10px;">
      <div style="font-weight:bold; font-size:15px;">{html.escape(str(job['role']))} &mdash; {html.escape(str(job['company']))}</div>
      <div style="color:#777; font-size:13px; margin:4px 0;">{html.escape(str(job['city']))}, {html.escape(str(job['location']))} &middot; {html.escape(str(job['work_mode']))} &middot; score {job['score']}/10</div>
      <div style="font-size:14px; margin-bottom:6px;">{html.escape(str(job['a_summirize']))}</div>
      <a href="{html.escape(str(job['apply_link']), quote=True)}" style="font-size:13px;">Apply &rarr;</a>
      {_share_pills_html(job)}
    </div>
"""


def send_email(jobs,job_all,report,stats=None):
    # `stats` holds the real per-stage counts of this run (see main.py); it is
    # optional so callers without it still get the no-jobs block.

    if isinstance(jobs, str) or not jobs:
        body = "RESULT:\n\n" + _no_jobs_plain(stats)
        jobs_html = _no_jobs_html(stats)
    else:
        body = "RESULT:\n\n" + "\n".join(_job_plain_block(job) for job in jobs)
        jobs_html = "".join(_job_html_card(job) for job in jobs)

    # Minimal HTML alternative: same result as one card per job, readable on
    # mobile, with apply links clickable. Clients without HTML support fall
    # back to the plain-text `body` above.
    html_body = f"""\
<html>
  <body style="font-family: Arial, Helvetica, sans-serif; color:#222;">
    <p style="color:#777; margin-top:0;">{os.getenv("search_term")} &middot; {today}</p>
    {jobs_html}
  </body>
</html>
"""

    # SMTP config is provider-agnostic: host/port/credentials come from env.
    # Defaults keep Gmail working out of the box, and the GMAIL_* vars are still
    # honored as a fallback so existing setups don't break.
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    smtp_user = os.getenv("SMTP_USER") or os.getenv("GMAIL_USER")
    smtp_password = os.getenv("SMTP_PASSWORD") or os.getenv("GMAIL_APP_PASSWORD")

    msg = EmailMessage()
    msg["Subject"] = f"SnapplAI - {os.getenv("search_term")} {today}--{hour}"
    msg["From"] = smtp_user
    msg["To"] = smtp_user
    msg.set_content(body)
    msg.add_alternative(html_body, subtype="html")

    buffer_excel = BytesIO()

    with pd.ExcelWriter(buffer_excel, engine='openpyxl') as writer:
        job_all.to_excel(writer, index=False, sheet_name="all jobs")
    
    jobs_log = buffer_excel.getvalue()
    
    msg.add_attachment(
        jobs_log,
        maintype="application",
        subtype="xlsx",
        filename=f"jobs_filter_{today}.xlsx"
    )

    msg.add_attachment(
        report,
        maintype="application",
        subtype="txt",
        filename=f"analytics_{os.getenv("search_term")}_{today}.txt"
    )
    
    

    try:
        # Port 465 uses implicit SSL (Gmail); other ports (e.g. 587 for
        # Outlook/Office365) use STARTTLS over a plain connection.
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port) as s:
                s.login(smtp_user, smtp_password)
                s.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port) as s:
                s.starttls()
                s.login(smtp_user, smtp_password)
                s.send_message(msg)
    except Exception as e:
        print(f"Email failed: {e}", flush=True)

