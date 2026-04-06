"""Candidate profile management"""
from typing import Optional, Dict, List
from src.database import (
    DatabaseManager, Candidate, SessionLocal, CustomAnswer
)
from datetime import datetime

class CandidateManager:
    """Manage candidate profiles and data"""
    
    def __init__(self, candidate_id: str):
        self.candidate_id = candidate_id
        self.db = SessionLocal()
    
    def __del__(self):
        self.db.close()
    
    def get_candidate(self) -> Optional[Candidate]:
        """Get candidate profile"""
        return DatabaseManager.get_candidate(self.candidate_id, self.db)
    
    def add_work_history(
        self,
        company: str,
        title: str,
        start_date: str,  # YYYY-MM-DD
        end_date: Optional[str] = None,
        description: Optional[str] = None
    ):
        """Add work experience"""
        return DatabaseManager.add_work_history(
            self.candidate_id, company, title, start_date, end_date, description, self.db
        )
    
    def add_education(
        self,
        institution: str,
        degree: str,
        field: str,
        graduation_date: str  # YYYY-MM-DD
    ):
        """Add education"""
        return DatabaseManager.add_education(
            self.candidate_id, institution, degree, field, graduation_date, self.db
        )
    
    def add_skill(self, skill: str, proficiency: str = "intermediate"):
        """Add skill"""
        return DatabaseManager.add_skill(self.candidate_id, skill, proficiency, self.db)
    
    def add_custom_answer(self, question_key: str, answer: str):
        """Add or update custom answer"""
        return DatabaseManager.add_custom_answer(
            self.candidate_id, question_key, answer, self.db
        )
    
    def get_custom_answer(self, question_key: str) -> Optional[str]:
        """Get custom answer"""
        return DatabaseManager.get_custom_answer(self.candidate_id, question_key, self.db)
    
    def get_all_custom_answers(self) -> Dict[str, str]:
        """Get all custom answers"""
        return DatabaseManager.get_all_custom_answers(self.candidate_id, self.db)
    
    def profile_to_dict(self) -> Dict:
        """Convert profile to dictionary"""
        candidate = self.get_candidate()
        if not candidate:
            return {}
        
        return {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "phone": candidate.phone,
            "location": candidate.location,
            "linkedin_url": candidate.linkedin_url,
            "github_url": candidate.github_url,
            "resume_path": candidate.resume_path,
            "work_history": [
                {
                    "company": w.company,
                    "title": w.title,
                    "start_date": w.start_date.isoformat() if w.start_date else None,
                    "end_date": w.end_date.isoformat() if w.end_date else None,
                    "description": w.description,
                }
                for w in candidate.work_history
            ],
            "education": [
                {
                    "institution": e.institution,
                    "degree": e.degree,
                    "field": e.field,
                    "graduation_date": e.graduation_date.isoformat() if e.graduation_date else None,
                }
                for e in candidate.education
            ],
            "skills": [
                {
                    "skill": s.skill,
                    "proficiency": s.proficiency,
                }
                for s in candidate.skills
            ],
            "custom_answers": self.get_all_custom_answers(),
        }