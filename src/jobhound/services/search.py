from jobspy import scrape_jobs

from jobhound.core.job import Job
from jobhound.core.helpers import (
    get_source_from_url,
    extract_frameworks_and_languages,
    extract_main_lesson,
)


def search_jobs(
    search_term: str = "software engineer",
    location: str = "remote",
    results_wanted: int = 50,
    **kwargs
) -> list[Job]:
    """
    Search for jobs using jobspy and convert to Job entities.
    """
    base_kwargs = {
        "site_name": ["indeed", "linkedin", "zip_recruiter"],
        "search_term": search_term,
        "location": location,
        "results_wanted": results_wanted,
    }
    base_kwargs.update(kwargs)

    jobs = scrape_jobs(**base_kwargs)

    if jobs.empty:
        return []

    records = []
    for _, job in jobs.iterrows():
        url = job.get("job_url")
        if not url:
            continue

        skills = job.get("skills") or ""
        description = job.get("description") or ""
        frameworks, languages = extract_frameworks_and_languages(skills, description)
        main_lesson = extract_main_lesson(description)

        team_size = None
        if job.get("company_num_employees"):
            try:
                team_size = int(job.get("company_num_employees"))
            except (ValueError, TypeError):
                pass

        records.append(Job(
            title=job.get("title"),
            company=job.get("company"),
            location=job.get("location"),
            url=url,
            source=get_source_from_url(url),
            skills=skills,
            description=description,
            frameworks=frameworks,
            languages=languages,
            main_lesson=main_lesson,
            team_size=team_size,
        ))

    return records