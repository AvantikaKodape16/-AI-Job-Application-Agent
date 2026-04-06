"""ATS Platform Detection"""
from typing import Optional
from bs4 import BeautifulSoup
import re
from enum import Enum

class ATSPlatform(str, Enum):
    WORKDAY = "workday"
    GREENHOUSE = "greenhouse"
    LEVER = "lever"
    LINKEDIN = "linkedin"
    CUSTOM = "custom"

class ATSDetector:
    """Detect ATS platform from URL and page content"""
    
    # URL patterns
    URL_PATTERNS = {
        ATSPlatform.WORKDAY: [
            r"workday\.com",
            r"myworkday\.com",
            r"workdayrecruitment",
        ],
        ATSPlatform.GREENHOUSE: [
            r"greenhouse\.io",
            r"app\.greenhouse\.io",
        ],
        ATSPlatform.LEVER: [
            r"lever\.co",
            r"jobs\.lever\.co",
        ],
        ATSPlatform.LINKEDIN: [
            r"linkedin\.com/jobs/view",
            r"linkedin\.com/jobs",
        ],
    }
    
    # DOM Fingerprints (class names, IDs, data attributes)
    DOM_FINGERPRINTS = {
        ATSPlatform.WORKDAY: [
            "wcag-content",
            "gwt-HTML",
            "data-reactroot",
            "workday-application",
        ],
        ATSPlatform.GREENHOUSE: [
            "form-container",
            "greenhouse_field",
            "ember-view",
            "app--container",
        ],
        ATSPlatform.LEVER: [
            "lever-postings",
            "lever-job",
            "posting",
            "lever-application",
        ],
        ATSPlatform.LINKEDIN: [
            "show-easy-apply-button",
            "easy-apply-button",
            "jobs-apply",
            "linkedin-job-title",
        ],
    }
    
    # Form field patterns specific to ATS
    FORM_PATTERNS = {
        ATSPlatform.WORKDAY: [
            r"data-test-id.*name",
            r"workday.*field",
        ],
        ATSPlatform.GREENHOUSE: [
            r"greenhouse.*id",
            r"data-question.*id",
        ],
        ATSPlatform.LEVER: [
            r"lever.*field",
            r"application.*field",
        ],
    }
    
    @staticmethod
    def detect_from_url(url: str) -> Optional[ATSPlatform]:
        """Detect ATS platform from URL"""
        for platform, patterns in ATSDetector.URL_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, url, re.IGNORECASE):
                    return platform
        return None
    
    @staticmethod
    def detect_from_dom(page_html: str) -> Optional[ATSPlatform]:
        """Detect ATS platform from DOM structure"""
        soup = BeautifulSoup(page_html, "html.parser")
        
        for platform, fingerprints in ATSDetector.DOM_FINGERPRINTS.items():
            for fingerprint in fingerprints:
                # Check for class names
                if soup.find(attrs={"class": re.compile(fingerprint, re.IGNORECASE)}):
                    return platform
                # Check for IDs
                if soup.find(attrs={"id": re.compile(fingerprint, re.IGNORECASE)}):
                    return platform
                # Check for data attributes
                if soup.find(attrs={"data-test-id": re.compile(fingerprint, re.IGNORECASE)}):
                    return platform
        
        return None
    
    @staticmethod
    def detect(url: str, page_html: Optional[str] = None) -> ATSPlatform:
        """Detect ATS platform (URL first, then DOM, fallback to CUSTOM)"""
        # Try URL detection first
        platform = ATSDetector.detect_from_url(url)
        if platform:
            return platform
        
        # Try DOM detection if HTML provided
        if page_html:
            platform = ATSDetector.detect_from_dom(page_html)
            if platform:
                return platform
        
        # Default to custom
        return ATSPlatform.CUSTOM
    
    @staticmethod
    def get_form_selectors(platform: ATSPlatform) -> dict:
        """Get form field selectors for detected ATS"""
        selectors = {
            ATSPlatform.WORKDAY: {
                "input": 'input[data-test-id*="field"]',
                "select": 'select[data-test-id*="field"]',
                "textarea": 'textarea[data-test-id*="field"]',
                "checkbox": 'input[type="checkbox"]',
                "radio": 'input[type="radio"]',
                "submit": 'button[type="submit"]',
            },
            ATSPlatform.GREENHOUSE: {
                "input": 'input[data-question-id]',
                "select": 'select[data-question-id]',
                "textarea": 'textarea[data-question-id]',
                "checkbox": 'input[type="checkbox"]',
                "radio": 'input[type="radio"]',
                "submit": 'button[class*="submit"]',
            },
            ATSPlatform.LEVER: {
                "input": 'input[name][class*="field"]',
                "select": 'select[name][class*="field"]',
                "textarea": 'textarea[name][class*="field"]',
                "checkbox": 'input[type="checkbox"]',
                "radio": 'input[type="radio"]',
                "submit": 'button[class*="submit"]',
            },
            ATSPlatform.LINKEDIN: {
                "input": 'input[type="text"]',
                "select": 'select',
                "textarea": 'textarea',
                "checkbox": 'input[type="checkbox"]',
                "radio": 'input[type="radio"]',
                "submit": 'button[aria-label*="Apply"]',
            },
        }
        
        return selectors.get(platform, selectors[ATSPlatform.CUSTOM])

async def detect_ats(page, url: str) -> str:
    """Detect ATS platform from Playwright page"""
    try:
        page_html = await page.content()
        platform = ATSDetector.detect(url, page_html)
        return platform.value
    except Exception as e:
        print(f"⚠️  ATS detection error: {e}")
        return ATSPlatform.CUSTOM.value