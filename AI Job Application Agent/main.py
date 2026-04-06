#!/usr/bin/env python3
"""Main entry point for job application agent"""

import asyncio
import argparse
from pathlib import Path
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src.config import settings
from src.database import init_db, SessionLocal, DatabaseManager
from src.agent import JobApplicationAgent
from src.candidate_manager import CandidateManager
from src.utils import parse_job_metadata
from demo.seed_candidate import seed_demo_candidate
from demo.seed_jobs import seed_demo_jobs

async def run_demo():
    """Run complete demo"""
    print("\n" + "="*80)
    print("🚀 AI JOB APPLICATION AGENT - DEMO")
    print("="*80)
    
    # Initialize database
    init_db()
    
    # Seed demo candidate
    print("\n📝 Setting up demo candidate...")
    candidate_id = seed_demo_candidate()
    print(f"✅ Demo candidate created: {candidate_id}")
    
    # Seed demo jobs
    print("\n🔗 Setting up demo jobs...")
    job_urls = seed_demo_jobs(candidate_id)
    print(f"✅ {len(job_urls)} demo jobs added to queue")
    
    # Process jobs
    print("\n🤖 Starting agent...")
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=settings.headless_mode)
        context = await browser.new_context()
        
        agent = JobApplicationAgent(candidate_id)
        await agent.process_queue(context, headless=settings.headless_mode)
        
        await context.close()
        await browser.close()
    
    # Print summary
    await print_status(candidate_id)

async def print_status(candidate_id: str = None):
    """Print job application status"""
    print("\n" + "="*80)
    print("📊 JOB APPLICATION STATUS")
    print("="*80)
    
    db = SessionLocal()
    
    if candidate_id:
        jobs = DatabaseManager.get_all_jobs(candidate_id, db)
    else:
        jobs = db.query(
            __import__('src.database', fromlist=['Job']).Job
        ).all()
    
    # Print table header
    print(f"\n{'Job ID':<36} | {'Company':<20} | {'Status':<12} | {'ATS':<15}")
    print("-" * 95)
    
    # Print jobs
    for job in jobs:
        print(f"{job.id:<36} | {str(job.company)[:20]:<20} | {job.status:<12} | {str(job.ats_platform):<15}")
    
    # Print summary
    by_status = {}
    for job in jobs:
        by_status[job.status] = by_status.get(job.status, 0) + 1
    
    print(f"\n📈 Summary: {by_status}")
    db.close()

async def run_queue(candidate_id: str):
    """Process job queue for candidate"""
    print(f"\n🤖 Processing queue for candidate: {candidate_id}")
    
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=settings.headless_mode)
        context = await browser.new_context()
        
        agent = JobApplicationAgent(candidate_id)
        await agent.process_queue(context, headless=settings.headless_mode)
        
        await context.close()
        await browser.close()

def main():
    """Main CLI"""
    parser = argparse.ArgumentParser(description="AI Job Application Agent")
    
    parser.add_argument(
        "--mode",
        choices=["demo", "queue"],
        default="demo",
        help="Run mode: demo (seeded data) or queue (real)"
    )
    parser.add_argument(
        "--candidate",
        type=str,
        help="Candidate ID (for queue mode)"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print job application status"
    )
    
    args = parser.parse_args()
    
    if args.status:
        asyncio.run(print_status(args.candidate))
    elif args.mode == "demo":
        asyncio.run(run_demo())
    elif args.mode == "queue":
        if not args.candidate:
            print("❌ --candidate required for queue mode")
            exit(1)
        asyncio.run(run_queue(args.candidate))

if __name__ == "__main__":
    main()