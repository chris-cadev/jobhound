from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Job:
    id: Optional[str] = None
    title: str = ""
    company: str = ""
    location: str = ""
    url: str = ""
    source: str = ""
    skills: str = ""
    description: str = ""
    frameworks: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    main_lesson: str = ""
    team_size: Optional[int] = None
    status: str = "New"
    notion_id: Optional[str] = None

    