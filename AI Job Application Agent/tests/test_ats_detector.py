"""Test ATS detection"""
import pytest
from src.ats_detector import ATSDetector, ATSPlatform

def test_detect_from_url_workday():
    """Test Workday URL detection"""
    url = "https://careers.workday.com/example"
    result = ATSDetector.detect_from_url(url)
    assert result == ATSPlatform.WORKDAY

def test_detect_from_url_greenhouse():
    """Test Greenhouse URL detection"""
    url = "https://jobs.greenhouse.io/example"
    result = ATSDetector.detect_from_url(url)
    assert result == ATSPlatform.GREENHOUSE

def test_detect_from_url_lever():
    """Test Lever URL detection"""
    url = "https://jobs.lever.co/example"
    result = ATSDetector.detect_from_url(url)
    assert result == ATSPlatform.LEVER

def test_detect_from_url_linkedin():
    """Test LinkedIn URL detection"""
    url = "https://www.linkedin.com/jobs/view/1234567890"
    result = ATSDetector.detect_from_url(url)
    assert result == ATSPlatform.LINKEDIN

def test_detect_unknown_url():
    """Test unknown URL fallback"""
    url = "https://example-company.com/careers"
    result = ATSDetector.detect_from_url(url)
    assert result is None