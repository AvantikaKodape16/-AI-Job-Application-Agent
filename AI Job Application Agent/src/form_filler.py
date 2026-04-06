"""Intelligent form field filling logic"""
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import asyncio
import json
from src.ats_detector import ATSDetector, ATSPlatform
from src.candidate_manager import CandidateManager
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate

@dataclass
class FormField:
    """Represents a form field"""
    name: str
    type: str  # text, email, select, checkbox, radio, textarea, date, file
    label: str
    required: bool
    options: Optional[List[str]] = None
    value: Optional[str] = None

class FormFiller:
    """Fill form fields using precedence chain"""
    
    def __init__(self, candidate_id: str):
        self.candidate_id = candidate_id
        self.candidate_manager = CandidateManager(candidate_id)
        self.llm = ChatOpenAI(model_name="gpt-4", temperature=0.7)
        self.hitl_responses: Dict[str, str] = {}
    
    async def fill_field(
        self,
        field: FormField,
        job_context: Dict[str, Any],
        hitl_callback: Optional[callable] = None,
    ) -> tuple[Optional[str], bool]:  # (value, was_escalated)
        """
        Fill a form field using precedence chain:
        1. Profile database (personal info, work history, education, skills)
        2. Custom answers (pre-filled Q&A)
        3. LLM inference (based on candidate profile + job context)
        4. Human-in-the-loop (for ambiguous/sensitive fields)
        """
        
        # Step 1: Try database
        value = self._try_database(field)
        if value:
            return value, False
        
        # Step 2: Try custom answers
        value = self._try_custom_answers(field)
        if value:
            return value, False
        
        # Step 3: Try LLM inference
        value = await self._try_llm_inference(field, job_context)
        if value:
            return value, False
        
        # Step 4: Escalate to HITL if callback provided
        if hitl_callback and self._should_escalate(field):
            value = await hitl_callback(field, job_context)
            if value:
                # Save to custom answers for future runs
                self.candidate_manager.add_custom_answer(field.name, value)
                return value, False
            else:
                # Timeout - return None and mark as escalated
                return None, True
        
        # Return None if no value found
        return None, False
    
    def _try_database(self, field: FormField) -> Optional[str]:
        """Step 1: Try to get value from candidate database"""
        field_lower = field.name.lower()
        
        # Personal information
        candidate = self.candidate_manager.get_candidate()
        if not candidate:
            return None
        
        personal_map = {
            "first_name": candidate.name.split()[0] if candidate.name else None,
            "last_name": candidate.name.split()[-1] if candidate.name else None,
            "full_name": candidate.name,
            "name": candidate.name,
            "email": candidate.email,
            "phone": candidate.phone,
            "location": candidate.location,
            "city": candidate.location.split(",")[0] if candidate.location else None,
            "linkedin": candidate.linkedin_url,
            "github": candidate.github_url,
        }
        
        if field_lower in personal_map:
            return personal_map[field_lower]
        
        # Work history
        if "company" in field_lower or "employer" in field_lower:
            if candidate.work_history:
                return candidate.work_history[0].company
        
        if "job_title" in field_lower or "title" in field_lower:
            if candidate.work_history:
                return candidate.work_history[0].title
        
        if "experience" in field_lower or "years" in field_lower:
            if candidate.work_history:
                years = len(candidate.work_history)
                return f"{years} years"
        
        # Skills
        if "skills" in field_lower and candidate.skills:
            skills = [s.skill for s in candidate.skills]
            return ", ".join(skills[:5])  # Top 5 skills
        
        # Education
        if "education" in field_lower or "degree" in field_lower:
            if candidate.education:
                edu = candidate.education[0]
                return f"{edu.degree} in {edu.field}"
        
        if "university" in field_lower or "school" in field_lower:
            if candidate.education:
                return candidate.education[0].institution
        
        return None
    
    def _try_custom_answers(self, field: FormField) -> Optional[str]:
        """Step 2: Try to get value from custom answers"""
        # Map common field names to custom answer keys
        field_lower = field.name.lower()
        
        question_keys = [
            field_lower,
            field_lower.replace("_", "-"),
            field.label.lower().replace(" ", "_"),
        ]
        
        for key in question_keys:
            answer = self.candidate_manager.get_custom_answer(key)
            if answer:
                return answer
        
        return None
    
    async def _try_llm_inference(self, field: FormField, job_context: Dict[str, Any]) -> Optional[str]:
        """Step 3: Use LLM to infer reasonable answer"""
        candidate = self.candidate_manager.get_candidate()
        if not candidate:
            return None
        
        # Build context about candidate
        candidate_summary = f"""
Candidate: {candidate.name}
Experience: {self._get_experience_summary(candidate)}
Skills: {self._get_skills_summary(candidate)}
Education: {self._get_education_summary(candidate)}
"""
        
        job_summary = f"""
Job Title: {job_context.get('title', 'Not provided')}
Company: {job_context.get('company', 'Not provided')}
Description: {job_context.get('description', 'Not provided')[:500]}
"""
        
        prompt = ChatPromptTemplate.from_template("""
Based on the candidate profile and job context, provide a reasonable answer to this form field.

CANDIDATE PROFILE:
{candidate_summary}

JOB CONTEXT:
{job_summary}

FORM FIELD:
Name: {field_name}
Type: {field_type}
Label: {field_label}
Required: {required}

Provide ONLY the answer value, nothing else. If you cannot reasonably infer an answer, respond with: CANNOT_INFER
""")
        
        try:
            response = await asyncio.to_thread(
                self.llm.invoke,
                prompt.format(
                    candidate_summary=candidate_summary,
                    job_summary=job_summary,
                    field_name=field.name,
                    field_type=field.type,
                    field_label=field.label,
                    required=field.required,
                )
            )
            
            answer = response.content.strip()
            if answer and answer != "CANNOT_INFER":
                return answer
        except Exception as e:
            print(f"⚠️  LLM inference error: {e}")
        
        return None
    
    def _should_escalate(self, field: FormField) -> bool:
        """Determine if field should be escalated to human"""
        sensitive_keywords = [
            "salary", "compensation", "expectation",
            "visa", "sponsorship", "work_authorization",
            "notice_period", "availability",
            "demographic", "gender", "race", "ethnicity",
            "disability", "veteran",
        ]
        
        field_lower = field.name.lower()
        return any(keyword in field_lower for keyword in sensitive_keywords)
    
    def _get_experience_summary(self, candidate) -> str:
        """Summarize candidate experience"""
        if not candidate.work_history:
            return "No work history"
        
        total_years = len(candidate.work_history)
        roles = [f"{w.title} at {w.company}" for w in candidate.work_history[:3]]
        return f"{total_years} years: {'; '.join(roles)}"
    
    def _get_skills_summary(self, candidate) -> str:
        """Summarize candidate skills"""
        if not candidate.skills:
            return "No skills listed"
        
        skills = [f"{s.skill} ({s.proficiency})" for s in candidate.skills[:5]]
        return "; ".join(skills)
    
    def _get_education_summary(self, candidate) -> str:
        """Summarize candidate education"""
        if not candidate.education:
            return "No education listed"
        
        education = [f"{e.degree} in {e.field} from {e.institution}" for e in candidate.education]
        return "; ".join(education)

async def extract_form_fields(page, platform: str) -> List[FormField]:
    """Extract form fields from page based on detected ATS"""
    fields = []
    detector = ATSDetector()
    selectors = detector.get_form_selectors(ATSPlatform(platform))
    
    try:
        # Get all form inputs
        inputs = await page.query_selector_all("input, select, textarea")
        
        for element in inputs:
            try:
                field_type = await element.evaluate("el => el.type || el.tagName.toLowerCase()")
                field_name = await element.evaluate("el => el.name || el.id || ''")
                field_label = await element.evaluate("""
                    el => {
                        const label = document.querySelector(`label[for="${el.id}"]`);
                        return label ? label.textContent : el.placeholder || '';
                    }
                """)
                required = await element.evaluate("el => el.required || false")
                
                # Get options for select fields
                options = None
                if field_type == "select":
                    options = await element.evaluate("""
                        el => Array.from(el.querySelectorAll('option'))
                            .map(opt => opt.value)
                            .filter(v => v)
                    """)
                
                if field_name:
                    fields.append(FormField(
                        name=field_name,
                        type=field_type,
                        label=field_label,
                        required=required,
                        options=options,
                    ))
            except Exception as e:
                print(f"⚠️  Error extracting field: {e}")
                continue
    
    except Exception as e:
        print(f"⚠️  Error extracting form fields: {e}")
    
    return fields

async def fill_form_on_page(
    page,
    fields: List[FormField],
    values: Dict[str, str],
    platform: str
) -> bool:
    """Fill form fields on the page"""
    filled_count = 0
    
    for field in fields:
        if field.name not in values:
            continue
        
        value = values[field.name]
        
        try:
            selector = f'input[name="{field.name}"], select[name="{field.name}"], textarea[name="{field.name}"]'
            element = await page.query_selector(selector)
            
            if not element:
                print(f"⚠️  Field not found: {field.name}")
                continue
            
            if field.type == "select":
                await element.select_option(value=value)
            elif field.type == "checkbox":
                if value.lower() in ["yes", "true", "1"]:
                    await element.check()
            elif field.type == "radio":
                await page.check(f'input[name="{field.name}"][value="{value}"]')
            else:
                await element.fill(value)
            
            filled_count += 1
            print(f"✅ Filled: {field.name} = {value[:50]}")
        
        except Exception as e:
            print(f"❌ Error filling {field.name}: {e}")
    
    return filled_count > 0