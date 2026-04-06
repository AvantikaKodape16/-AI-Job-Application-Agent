"""Main agent orchestration using LangGraph"""
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
from langchain_core.messages import HumanMessage
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
import json

from src.database import DatabaseManager, SessionLocal
from src.candidate_manager import CandidateManager
from src.ats_detector import detect_ats
from src.form_filler import FormFiller, extract_form_fields, fill_form_on_page, FormField
from src.hitl_handler import create_hitl_callback
from src.utils import parse_job_metadata

class JobApplicationAgent:
    """Agent for autonomous job application"""
    
    def __init__(self, candidate_id: str):
        self.candidate_id = candidate_id
        self.candidate_manager = CandidateManager(candidate_id)
        self.db = SessionLocal()
        self.llm = ChatOpenAI(model_name="gpt-4", temperature=0.7)
    
    async def process_job(
        self,
        job_url: str,
        browser_context,
        headless: bool = False
    ) -> Dict[str, Any]:
        """Process single job application"""
        
        try:
            # Get job from database
            job = self.db.query(
                __import__('src.database', fromlist=['Job']).Job
            ).filter_by(url=job_url, candidate_id=self.candidate_id).first()
            
            if not job:
                # Create new job entry
                from src.database import Job
                job = Job(
                    candidate_id=self.candidate_id,
                    url=job_url,
                    status="processing"
                )
                self.db.add(job)
                self.db.commit()
            else:
                job.status = "processing"
                self.db.commit()
            
            print(f"\n🚀 Processing: {job_url}")
            
            # Open browser and navigate to job
            page = await browser_context.new_page()
            try:
                await page.goto(job_url, wait_until="networkidle")
                
                # Extract job metadata
                job_context = await self._extract_job_context(page, job_url)
                print(f"📋 Job: {job_context.get('title', 'N/A')} at {job_context.get('company', 'N/A')}")
                
                # Detect ATS
                ats_platform = await detect_ats(page, job_url)
                job.ats_platform = ats_platform
                self.db.commit()
                print(f"🔍 ATS Detected: {ats_platform}")
                
                # Extract form fields
                fields = await extract_form_fields(page, ats_platform)
                print(f"📝 Found {len(fields)} form fields")
                
                # Fill form
                form_filler = FormFiller(self.candidate_id)
                hitl_callback = await create_hitl_callback(timeout=30)
                
                filled_values: Dict[str, str] = {}
                unanswered_fields: List[Dict] = []
                
                for field in fields:
                    value, was_escalated = await form_filler.fill_field(
                        field,
                        job_context,
                        hitl_callback
                    )
                    
                    if value:
                        filled_values[field.name] = value
                    elif was_escalated:
                        # Job goes to backlog
                        job.status = "backlog"
                        job.unanswered_fields = [
                            {
                                "field_name": field.name,
                                "field_type": field.type,
                                "field_label": field.label,
                                "reason": "User timeout"
                            }
                        ]
                        self.db.commit()
                        print(f"⏳ Job moved to backlog: User timeout on field '{field.label}'")
                        return {"status": "backlog", "job_id": job.id}
                    elif field.required:
                        unanswered_fields.append({
                            "field_name": field.name,
                            "field_type": field.type,
                            "field_label": field.label,
                            "reason": "Could not determine value"
                        })
                
                # Fill form on page
                await fill_form_on_page(page, fields, filled_values, ats_platform)
                
                # Submit form
                await self._submit_form(page, ats_platform)
                print("✅ Form submitted!")
                
                # Update job status
                job.status = "completed"
                job.submitted_at = datetime.utcnow()
                if unanswered_fields:
                    job.unanswered_fields = unanswered_fields
                self.db.commit()
                
                return {
                    "status": "completed",
                    "job_id": job.id,
                    "unanswered_fields": unanswered_fields
                }
            
            finally:
                await page.close()
        
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            
            if job:
                job.status = "failed"
                job.failed_at = datetime.utcnow()
                job.failure_reason = str(e)
                self.db.commit()
            
            return {
                "status": "failed",
                "job_id": job.id if job else None,
                "error": str(e)
            }
    
    async def process_queue(self, browser_context, headless: bool = False):
        """Process all queued jobs for candidate"""
        
        queued_jobs = DatabaseManager.get_queued_jobs(self.candidate_id, self.db)
        print(f"\n📊 Found {len(queued_jobs)} queued jobs")
        
        for i, job in enumerate(queued_jobs, 1):
            print(f"\n[{i}/{len(queued_jobs)}] Starting job...")
            result = await self.process_job(job.url, browser_context, headless)
            
            if result["status"] == "backlog":
                print(f"Job moved to backlog - continuing with next...")
                continue
            elif result["status"] == "failed":
                print(f"Job failed - continuing with next...")
                continue
            
            # Small delay between jobs
            if i < len(queued_jobs):
                await asyncio.sleep(2)
        
        print("\n✨ Queue processing complete!")
    
    async def _extract_job_context(self, page, url: str) -> Dict[str, Any]:
        """Extract job context from page"""
        try:
            title = await page.query_selector("h1, .job-title, [class*='title']")
            company = await page.query_selector(".company, [class*='company'], .employer")
            description = await page.query_selector(".description, [class*='description'], .job-details")
            
            title_text = await title.text_content() if title else ""
            company_text = await company.text_content() if company else ""
            description_text = await description.text_content() if description else ""
            
            return {
                "url": url,
                "title": title_text.strip(),
                "company": company_text.strip(),
                "description": description_text.strip()[:1000],
                "ats_platform": "detecting..."
            }
        except Exception as e:
            print(f"⚠️  Error extracting context: {e}")
            return {
                "url": url,
                "title": "Unknown",
                "company": "Unknown",
                "description": ""
            }
    
    async def _submit_form(self, page, ats_platform: str):
        """Submit form"""
        try:
            # Try common submit button selectors
            selectors = [
                'button[type="submit"]',
                'button[class*="submit"]',
                'button:has-text("Submit")',
                'button:has-text("Apply")',
                'button:has-text("Next")',
            ]
            
            for selector in selectors:
                try:
                    button = await page.query_selector(selector)
                    if button and await button.is_visible():
                        await button.click()
                        await page.wait_for_timeout(2000)
                        return
                except:
                    continue
        except Exception as e:
            print(f"⚠️  Could not submit form: {e}")