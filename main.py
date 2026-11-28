from src.daily_scraper import job_scraper
from src.ai_agents import agentic_summarize,agentic_analyze
from src.smtp import send_email
import logging
import pandas as pd
logging.getLogger("google_genai.models").setLevel(logging.ERROR)


def main():
    jobs= job_scraper()

    # Real counts of each pipeline stage, shown in the no-jobs email.
    stats = {"scraped": len(jobs), "after_work_mode": 0, "after_city": 0, "matched": 0}

    print("Number of jobs found:", stats["scraped"], flush=True)

    if jobs.empty:
        print("no jobs scraped, sending the no-jobs email...", flush=True)
        send_email([], pd.DataFrame(), b"=== Job Search Analytics ===\n\nNo jobs scraped in this run.", stats)
        print("email sent, process completed.", flush=True)
        return

    jobs,report= agentic_summarize(jobs)
    stats["after_work_mode"] = len(jobs)

    print("Number of jobs after work mod filter:", stats["after_work_mode"])

    print("summarization done, now analyzing jobs...", flush=True)

    jobs, job_all,count_id= agentic_analyze(jobs)
    stats["after_city"] = len(job_all)
    stats["matched"] = count_id

    print("analysis done, now sending email...", flush=True)

    print("Number of jobs after city filter:", stats["after_city"])

    send_email(jobs,job_all,report,stats)

    print("email sent, process completed.", flush=True)



main()
