"""Utility functions"""
from typing import Dict, Any
import re
from urllib.parse import urlparse

def parse_job_metadata(url: str) -> Dict[str, Any]:
    """Parse job metadata from URL"""
    parsed = urlparse(url)
    
    return {
        "domain": parsed.netloc,
        "path": parsed.path,
        "scheme": parsed.scheme,
    }

def extract_company_from_url(url: str) -> str:
    """Extract company name from URL"""
    parsed = urlparse(url)
    domain = parsed.netloc.replace("www.", "")
    company = domain.split(".")[0]
    return company.capitalize()

def sanitize_field_name(name: str) -> str:
    """Sanitize field name for storage"""
    return name.lower().replace(" ", "_").replace("-", "_")

def generate_resume_tailored(
    base_resume: str,
    job_description: str,
    llm
) -> str:
    """Generate tailored resume using LLM"""
    # This would use LLM to tailor resume
    return base_resume

def generate_cover_letter(
    candidate_name: str,
    company_name: str,
    job_title: str,
    llm
) -> str:
    """Generate cover letter using LLM"""
    # This would use LLM to generate cover letter
    pass