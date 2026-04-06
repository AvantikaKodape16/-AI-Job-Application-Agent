"""Human-in-the-Loop handler for ambiguous form fields"""
import asyncio
from typing import Optional, Callable
from src.form_filler import FormField
from datetime import datetime
import sys

class HITLHandler:
    """Manage human-in-the-loop interactions"""
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.responses: dict = {}
    
    async def request_input(
        self,
        field: FormField,
        job_context: dict,
        on_timeout: Optional[Callable] = None
    ) -> Optional[str]:
        """Request user input with timeout"""
        
        print("\n" + "="*80)
        print("⏱️  HUMAN-IN-THE-LOOP: Form Field Requires Input")
        print("="*80)
        print(f"Job: {job_context.get('company', 'Unknown')} - {job_context.get('title', 'Unknown')}")
        print(f"ATS: {job_context.get('ats_platform', 'Unknown')}")
        print(f"\nField: {field.label or field.name}")
        print(f"Type: {field.type}")
        print(f"Required: {'Yes' if field.required else 'No'}")
        
        if field.options:
            print(f"Options: {', '.join(field.options)}")
        
        print(f"\n⏳ You have {self.timeout} seconds to respond...")
        print("Your answer (or press Enter to skip): ", end="", flush=True)
        
        # Run input in executor to avoid blocking
        loop = asyncio.get_event_loop()
        
        try:
            response = await asyncio.wait_for(
                loop.run_in_executor(None, sys.stdin.readline),
                timeout=self.timeout
            )
            user_input = response.strip()
            
            if user_input:
                print(f"✅ Saved: '{user_input}'")
                return user_input
            else:
                print("⏭️  Skipped")
                return None
        
        except asyncio.TimeoutError:
            print(f"\n⏰ Timeout! No response in {self.timeout} seconds")
            if on_timeout:
                on_timeout(field, job_context)
            return None
        
        except KeyboardInterrupt:
            print("\n⚠️  User interrupted")
            return None
    
    async def handle_field(
        self,
        field: FormField,
        job_context: dict,
        on_timeout: Optional[Callable] = None
    ) -> Optional[str]:
        """Handle ambiguous field"""
        return await self.request_input(field, job_context, on_timeout)

async def create_hitl_callback(timeout: int = 30) -> Callable:
    """Create HITL callback for form filler"""
    handler = HITLHandler(timeout)
    
    async def callback(field: FormField, job_context: dict) -> Optional[str]:
        return await handler.request_input(field, job_context)
    
    return callback