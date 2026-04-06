import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import create_engine, Column, String, Text, DateTime, Date, JSON, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship
from sqlalchemy.dialects.postgresql import UUID
import sqlalchemy as sa

from src.config import settings

# Database setup
engine = create_engine(settings.database_url, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db() -> Session:
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============================================
# ORM Models
# ============================================

class Candidate(Base):
    """User/Candidate profile"""
    __tablename__ = "candidates"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20), nullable=True)
    location = Column(String(255), nullable=True)
    linkedin_url = Column(String(500), nullable=True)
    github_url = Column(String(500), nullable=True)
    resume_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    work_history = relationship("WorkHistory", back_populates="candidate", cascade="all, delete-orphan")
    education = relationship("Education", back_populates="candidate", cascade="all, delete-orphan")
    skills = relationship("Skill", back_populates="candidate", cascade="all, delete-orphan")
    custom_answers = relationship("CustomAnswer", back_populates="candidate", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="candidate", cascade="all, delete-orphan")

class WorkHistory(Base):
    """Candidate work experience"""
    __tablename__ = "work_history"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_id = Column(String(36), ForeignKey("candidates.id"), nullable=False)
    company = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    description = Column(Text, nullable=True)
    
    # Relationship
    candidate = relationship("Candidate", back_populates="work_history")

class Education(Base):
    """Candidate education"""
    __tablename__ = "education"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_id = Column(String(36), ForeignKey("candidates.id"), nullable=False)
    institution = Column(String(255), nullable=False)
    degree = Column(String(255), nullable=False)
    field = Column(String(255), nullable=False)
    graduation_date = Column(Date, nullable=False)
    
    # Relationship
    candidate = relationship("Candidate", back_populates="education")

class Skill(Base):
    """Candidate skills"""
    __tablename__ = "skills"
    __table_args__ = (
        UniqueConstraint("candidate_id", "skill", name="uq_candidate_skill"),
    )
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_id = Column(String(36), ForeignKey("candidates.id"), nullable=False)
    skill = Column(String(255), nullable=False)
    proficiency = Column(String(50), default="intermediate")  # beginner, intermediate, advanced, expert
    
    # Relationship
    candidate = relationship("Candidate", back_populates="skills")

class CustomAnswer(Base):
    """Pre-filled answers to common form questions"""
    __tablename__ = "custom_answers"
    __table_args__ = (
        UniqueConstraint("candidate_id", "question_key", name="uq_candidate_question"),
        Index("ix_candidate_question", "candidate_id", "question_key"),
    )
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_id = Column(String(36), ForeignKey("candidates.id"), nullable=False)
    question_key = Column(String(255), nullable=False)
    answer = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    candidate = relationship("Candidate", back_populates="custom_answers")

class Job(Base):
    """Job application tracking"""
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("candidate_id", "url", name="uq_candidate_job_url"),
        Index("ix_candidate_status", "candidate_id", "status"),
    )
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_id = Column(String(36), ForeignKey("candidates.id"), nullable=False)
    url = Column(String(1000), nullable=False)
    company = Column(String(255), nullable=True)
    title = Column(String(255), nullable=True)
    ats_platform = Column(String(100), nullable=True)  # workday, greenhouse, lever, linkedin, custom
    status = Column(String(50), default="queued")  # queued, processing, completed, failed, backlog
    submitted_at = Column(DateTime, nullable=True)
    failed_at = Column(DateTime, nullable=True)
    failure_reason = Column(Text, nullable=True)
    unanswered_fields = Column(JSON, default=list)  # List of fields agent couldn't answer
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    candidate = relationship("Candidate", back_populates="jobs")

# ============================================
# Database Initialization
# ============================================

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized")

def drop_db():
    """Drop all tables (for testing/reset)"""
    Base.metadata.drop_all(bind=engine)
    print("✅ Database dropped")

# ============================================
# Database Operations
# ============================================

class DatabaseManager:
    """Manager for database operations"""
    
    @staticmethod
    def create_candidate(
        name: str,
        email: str,
        phone: Optional[str] = None,
        location: Optional[str] = None,
        linkedin_url: Optional[str] = None,
        github_url: Optional[str] = None,
        resume_path: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Candidate:
        """Create new candidate"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            candidate = Candidate(
                name=name,
                email=email,
                phone=phone,
                location=location,
                linkedin_url=linkedin_url,
                github_url=github_url,
                resume_path=resume_path
            )
            db.add(candidate)
            db.commit()
            db.refresh(candidate)
            return candidate
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def get_candidate(candidate_id: str, db: Optional[Session] = None) -> Optional[Candidate]:
        """Get candidate by ID"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            return db.query(Candidate).filter(Candidate.id == candidate_id).first()
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def add_work_history(
        candidate_id: str,
        company: str,
        title: str,
        start_date: str,
        end_date: Optional[str] = None,
        description: Optional[str] = None,
        db: Optional[Session] = None
    ) -> WorkHistory:
        """Add work history to candidate"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            from datetime import datetime
            work = WorkHistory(
                candidate_id=candidate_id,
                company=company,
                title=title,
                start_date=datetime.strptime(start_date, "%Y-%m-%d").date(),
                end_date=datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None,
                description=description
            )
            db.add(work)
            db.commit()
            db.refresh(work)
            return work
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def add_education(
        candidate_id: str,
        institution: str,
        degree: str,
        field: str,
        graduation_date: str,
        db: Optional[Session] = None
    ) -> Education:
        """Add education to candidate"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            from datetime import datetime
            education = Education(
                candidate_id=candidate_id,
                institution=institution,
                degree=degree,
                field=field,
                graduation_date=datetime.strptime(graduation_date, "%Y-%m-%d").date()
            )
            db.add(education)
            db.commit()
            db.refresh(education)
            return education
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def add_skill(
        candidate_id: str,
        skill: str,
        proficiency: str = "intermediate",
        db: Optional[Session] = None
    ) -> Skill:
        """Add skill to candidate"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            skill_obj = Skill(
                candidate_id=candidate_id,
                skill=skill,
                proficiency=proficiency
            )
            db.add(skill_obj)
            db.commit()
            db.refresh(skill_obj)
            return skill_obj
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def add_custom_answer(
        candidate_id: str,
        question_key: str,
        answer: str,
        db: Optional[Session] = None
    ) -> CustomAnswer:
        """Add or update custom answer"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            existing = db.query(CustomAnswer).filter(
                CustomAnswer.candidate_id == candidate_id,
                CustomAnswer.question_key == question_key
            ).first()
            
            if existing:
                existing.answer = answer
                existing.updated_at = datetime.utcnow()
            else:
                existing = CustomAnswer(
                    candidate_id=candidate_id,
                    question_key=question_key,
                    answer=answer
                )
                db.add(existing)
            
            db.commit()
            db.refresh(existing)
            return existing
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def get_custom_answer(
        candidate_id: str,
        question_key: str,
        db: Optional[Session] = None
    ) -> Optional[str]:
        """Get custom answer"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            answer = db.query(CustomAnswer).filter(
                CustomAnswer.candidate_id == candidate_id,
                CustomAnswer.question_key == question_key
            ).first()
            return answer.answer if answer else None
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def get_all_custom_answers(
        candidate_id: str,
        db: Optional[Session] = None
    ) -> Dict[str, str]:
        """Get all custom answers as dictionary"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            answers = db.query(CustomAnswer).filter(
                CustomAnswer.candidate_id == candidate_id
            ).all()
            return {answer.question_key: answer.answer for answer in answers}
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def add_job(
        candidate_id: str,
        url: str,
        company: Optional[str] = None,
        title: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Job:
        """Add job to queue"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            job = Job(
                candidate_id=candidate_id,
                url=url,
                company=company,
                title=title,
                status="queued"
            )
            db.add(job)
            db.commit()
            db.refresh(job)
            return job
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def get_queued_jobs(
        candidate_id: str,
        db: Optional[Session] = None
    ) -> List[Job]:
        """Get queued jobs for candidate"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            return db.query(Job).filter(
                Job.candidate_id == candidate_id,
                Job.status == "queued"
            ).order_by(Job.created_at).all()
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def update_job_status(
        job_id: str,
        status: str,
        failure_reason: Optional[str] = None,
        unanswered_fields: Optional[List] = None,
        db: Optional[Session] = None
    ) -> Job:
        """Update job status"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = status
                job.updated_at = datetime.utcnow()
                
                if status == "completed":
                    job.submitted_at = datetime.utcnow()
                elif status == "failed":
                    job.failed_at = datetime.utcnow()
                    job.failure_reason = failure_reason
                
                if unanswered_fields:
                    job.unanswered_fields = unanswered_fields
                
                db.commit()
                db.refresh(job)
            return job
        finally:
            if close_after:
                db.close()
    
    @staticmethod
    def get_all_jobs(
        candidate_id: str,
        db: Optional[Session] = None
    ) -> List[Job]:
        """Get all jobs for candidate"""
        if db is None:
            db = SessionLocal()
            close_after = True
        else:
            close_after = False
        
        try:
            return db.query(Job).filter(
                Job.candidate_id == candidate_id
            ).order_by(Job.updated_at.desc()).all()
        finally:
            if close_after:
                db.close()