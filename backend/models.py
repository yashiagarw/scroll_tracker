from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, Any, List

# Incoming request schema
class InteractionData(BaseModel):
    url: str
    scroll_depth: Optional[float] = None
    max_scroll_depth: Optional[float] = None
    scroll_speed: Optional[float] = None
    mouse_position: Optional[Dict[str, float]] = None
    click_data: Optional[Dict[str, Any]] = None
    mouse_pause_data: Optional[Dict[str, Any]] = None
    scroll_data: Optional[Dict[str, Any]] = None

class CapturePayload(BaseModel):
    screenshot: str  # base64 encoded jpeg string
    interaction_data: InteractionData
    reason: str
    url: HttpUrl
    timestamp: int

# Outgoing/Stored AI Insights schema
class ProcessedInsight(BaseModel):
    url: str
    timestamp: int
    reason: str
    image_hash: str
    
    # LLM Extracted Fields
    section_type: str
    attention_score: int  # 0 - 100
    engagement_level: str
    key_content_summary: str
    
    # Additional Context
    scroll_behavior: Optional[Dict[str, Any]] = None
    click_activity: Optional[Dict[str, Any]] = None

# API Response schema
class AnalyticsResponse(BaseModel):
    engagement_score: int
    most_viewed_section: str
    drop_off_point: str
    suggestions: List[str]
