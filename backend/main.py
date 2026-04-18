import uvicorn
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any

from models import CapturePayload, ProcessedInsight, AnalyticsResponse
from utils import get_image_hash, extract_text_from_base64_image
from database import is_duplicate_insight, store_insight
from llm_service import extract_insight
from rag_service import retrieve_similar_context, format_rag_context, add_to_rag

app = FastAPI(title="UX Analytics API")

# Enable CORS for Extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def process_insight_task(payload: CapturePayload, img_hash: str):
    """
    Background worker to process the insight without blocking the API response.
    """
    # 1. Format text
    interaction_text = f"URL: {payload.url}\n"
    interaction_text += f"Reason for capture: {payload.reason}\n"
    if payload.interaction_data.scroll_depth:
        interaction_text += f"Scroll Depth: {payload.interaction_data.scroll_depth}\n"
    if payload.interaction_data.mouse_position:
        interaction_text += f"Mouse Pos: {payload.interaction_data.mouse_position}\n"
    if payload.interaction_data.click_data:
        interaction_text += f"Click Data: {payload.interaction_data.click_data}\n"

    # 1.5 Extract OCR Text
    print(f"Extracting OCR text for image hash {img_hash}...")
    ocr_text = extract_text_from_base64_image(payload.screenshot)

    # 2. Get RAG Context
    similar_past = retrieve_similar_context(interaction_text)
    rag_context = format_rag_context(similar_past)
    
    # 3. Call LLM
    print(f"Calling LLM for URL {payload.url} with hash {img_hash}...")
    llm_result = await extract_insight(ocr_text, interaction_text, rag_context)

    # 🔥 FINAL FIX (IMPORTANT)
    if not payload.interaction_data.click_data:
        llm_result["engagement_level"] = "Medium"
        llm_result["attention_score"] = min(llm_result.get("attention_score", 70), 70)
        
    # 4. Form processed Insight
    insight = ProcessedInsight(
        url=str(payload.url),
        timestamp=payload.timestamp,
        reason=payload.reason,
        image_hash=img_hash,
        section_type=llm_result.get("section_type", "unknown"),
        attention_score=llm_result.get("attention_score", 0),
        engagement_level=llm_result.get("engagement_level", "Unknown"),
        key_content_summary=llm_result.get("key_content_summary", ""),
        scroll_behavior=payload.interaction_data.scroll_data,
        click_activity=payload.interaction_data.click_data
    )
    
    # 5. Store to DB
    insight_dict = insight.model_dump()
    await store_insight(insight_dict)
    
    # 6. Add to RAG for future
    rag_text = f"{insight.section_type} on {insight.url} - {insight.key_content_summary}"
    add_to_rag(insight_dict, rag_text)
    
    print(f"Successfully processed insight for {payload.url}")


@app.post("/api/v1/capture", response_model=AnalyticsResponse)
async def handle_capture(payload: CapturePayload, background_tasks: BackgroundTasks):
    """
    Endpoint receiving data from Chrome Extension.
    Performs fast deduplication, then passes heavy LLM work to background task.
    """
    # Compute image hash
    img_hash = get_image_hash(payload.screenshot)
    
    # Check duplicate
    is_dup = await is_duplicate_insight(img_hash)
    if is_dup:
        # Return quick response without storing
        print(f"Duplicate image hash skipped: {img_hash}")
        return AnalyticsResponse(
            engagement_score=0,
            most_viewed_section="Duplicate Check Skipped",
            drop_off_point="N/A",
            suggestions=["Image duplicate detected. No new insight generated."]
        )
        
    # Queue the heavy work
    background_tasks.add_task(process_insight_task, payload, img_hash)
    
    return AnalyticsResponse(
        engagement_score=50, # Placeholder until async job syncs or socket update
        most_viewed_section="Analyzing...",
        drop_off_point="Analyzing...",
        suggestions=["Insight processing started asynchronously due to model size."]
    )
@app.get("/test-db")
async def test_db():
    await store_insight({
        "test": "yashi",
        "timestamp": "now"
    })
    return {"message": "inserted"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
# from fastapi import FastAPI
# app = FastAPI()
