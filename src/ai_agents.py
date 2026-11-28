import pandas as pd
from pypdf import PdfReader
from dotenv import load_dotenv
import os
import json
from google import genai
from google.genai import types
import time
from io import BytesIO

from src.pydantic import JobSummary, JobScore
from src.llm import generate_content_resilient

load_dotenv(".env", override=True)
load_dotenv("your_cv_config/file_config.env", override=True)
client = genai.Client(api_key=os.getenv("LLM_GEMINI"))


def agentic_summarize(jobs): # summirize the description and create an output of dettail of the job descriprion
    
    city =os.getenv("location")

    system_prompt= """ 
    Extract structured data from a job posting. Return ONLY valid JSON, no markdown, no text.
    If not in the posting, use null. Do not invent. Keep original language for title and responsibilities. Ignore benefits, perks, company values.
    Few IMPORTANT note:
    - for the role take from {row["title"]} 
    - for city take from  {row["location"]} always in english and only the city
    - if {row["location"]} is empty then search the city in{row["description"]}, and if you dont find nothing it means the location isn't specified: put exactly "Remote - Unspecified" as the city, do not guess or invent a city
    """

    load_dotenv(".env", override=True)

    # Nothing scraped: skip the LLM calls and the analytics on empty columns.
    if jobs.empty:
        return jobs, b"=== Job Search Analytics ===\n\nNo jobs scraped in this run."

    for index, row in jobs.iterrows():
        response = generate_content_resilient(
            client,
            contents=f"{row["location"]},{row["title"]}, {row["description"]}",
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0,
                response_mime_type="application/json",
                response_schema=JobSummary # forza output JSON
            ),
            row_num=index
        )
        jobs.at[index, "summary"] = response.text
        time.sleep(7)  # wait 7 seconds between requests to avoid rate limiting

    jobs["summary_parsed"] = jobs["summary"].apply(json.loads)

    df_expanded = pd.json_normalize(jobs["summary_parsed"])

    jobs = pd.concat([jobs, df_expanded], axis=1)

    jobs = jobs.drop(columns=[
    'site', 'job_url_direct', 'date_posted', 'job_type', 'salary_source',
    'interval', 'min_amount', 'max_amount', 'currency', 'emails',
    'listing_type', 'company_logo', 'company_addresses',
    'company_num_employees', 'company_revenue', 'company_description',
    'skills', 'experience_range', 'company_rating', 'company_reviews_count',
    'vacancy_count', 'work_from_home_type','summary','summary_parsed','company_url_direct'
    ])

    def build_analytics_report(df: pd.DataFrame) -> str:
        lines = ["=== Job Search Analytics ===\n"]

        lines.append("🔎 Jobs:")

        counts = df["id"].count()
        lines.append(f"\n📊Count job: {counts}")
        
        lines.append("\n📍 Cities:")
        lines.append(df["city"].value_counts().to_string())

        avg_exp = df["experience_years_min"].mean()
        lines.append(f"\n📊 Avg min experience years: {avg_exp:.1f}")

        lines.append("\n🎯 Seniority:")
        lines.append(df["seniority"].value_counts().to_string())

        lines.append(f"\n💼 Roles found ({df['role'].nunique()} unique):")
        lines.append(df["role"].value_counts().to_string())

        lines.append("\n🏠 Modality:")
        lines.append(df["modality"].value_counts().to_string())

        lines.append("\n🌍 Languages:")
        lines.append(df["languages"].explode().value_counts().to_string())

        return "\n".join(lines)

    report = build_analytics_report(jobs)

    buffer_report = BytesIO()
    buffer_report.write(report.encode("utf-8"))
    report = buffer_report.getvalue()


    if os.getenv("work_from_home") == "True":
        jobs = jobs[jobs["modality"].isin(["remote","hybrid"])]
    else:
        jobs

    if os.getenv("remote_only") == "True":
        jobs = jobs[jobs["modality"].isin(["remote"])]
    else:
        jobs
        

        
    return jobs, report



def agentic_analyze(jobs): # agentic ai that compare your cv with the output of summarize for define an analisys for give a score
    # Every job was filtered out upstream (e.g. by work mode): nothing to score.
    if jobs.empty:
        return [], pd.DataFrame(), 0

    reader = PdfReader(os.getenv("dir_cv"))
    cv = ""
    for page in reader.pages:
        text = page.extract_text()
        if text:
            cv += text
    system_prompt = f"""
    
    You are a job-fit evaluator. You will receive a candidate CV and a job description summary. Your task is to assess how well the candidate fits the role.

                ## Candidate CV
                {cv}

                ## Evaluation criteria (use ALL of these in your analysis)
                1. **Skills overlap** — how many required/preferred skills does the CV cover?
                2. **Seniority alignment** — does the candidate's experience level match what the role asks for?
                3. **Domain relevance** — is the candidate's industry/domain experience relevant?
                4. **Title alignment** — how close is the candidate's current/past titles to this role?
                5. **Location/remote fit** — remote roles always fit. On-site/hybrid roles fit only if in the candidate's city or {os.getenv("relocation")} is True

                ## Scoring rubric
                - 1-3: Poor fit — major gaps in required skills or seniority mismatch, Overqualified (e.g. 2+ yrs for stage/internship)? Max 3.
                - 4-5: Partial fit — some relevant skills but significant gaps remain
                - 6-7: Good fit — most key skills covered, minor gaps only
                - 8-9: Strong fit — skills, seniority, and domain all align well
                - 10: Near-perfect fit — candidate matches almost every requirement"""
    response_list= []
    for index, row in jobs.iterrows():
        response = generate_content_resilient(
            client,
            contents=f"""{row["title"]},{row["location"]},{row["city"]},{row["company"]}, {row["seniority"]}, {row["modality"]}, {row["experience_years_min"]},
                        {row["required_skills"]}, {row["nice_to_have_skills"]}, {row["required_education"]}, {row["languages"]},{row["job_url"]}""",
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0,
                response_mime_type="application/json",
                response_schema=JobScore  # forza output JSON
            ),
            row_num=index
        )
        response_list.append(response.text)
        time.sleep(7)  # wait 7 seconds between requests to avoid rate limiting

    #normilize output as dataframe

    parsed = [json.loads(x) for x in response_list]

    jobs_score = pd.json_normalize(parsed)


    # filter df with env score


    

    if "score" not in jobs_score.columns:
        # No job was scored: return empty results so send_email shows the
        # no-jobs block instead of crashing on undefined job_all/count_id.
        jobs_score = []
        job_all = pd.DataFrame()
        count_id = 0
    else:
        if not os.getenv("city"):
            jobs_score
            if os.getenv("country_no"):
                        for country in os.getenv("country_no").split(","):
                            jobs_score = jobs_score[~jobs_score["location"].str.contains(country.strip(), case=False, na=False)]
            job_all= jobs_score
        else:
            city =os.getenv("city").split(",")
            jobs_score= jobs_score[jobs_score["city"].isin(city) | (jobs_score["city"] == "Remote - Unspecified")]
            if os.getenv("country_no"):
                        for country in os.getenv("country_no").split(","):
                            jobs_score = jobs_score[~jobs_score["location"].str.contains(country.strip(), case=False, na=False)]
            job_all= jobs_score
        jobs_score = jobs_score[jobs_score["score"]>=int(os.getenv("score_config"))]
        jobs_score = jobs_score[["score", "location", "city", "company", "role", "work_mode", "a_summirize", "apply_link"]]
        
        count_id = int(jobs_score["role"].count())
        jobs_score = jobs_score.to_dict(orient="records")

        
    return jobs_score, job_all,count_id



        