import os
import json
import asyncio
import re
from groq import AsyncGroq
from dotenv import load_dotenv

load_dotenv()

# Initialize Groq Client
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "your-groq-api-key")
client = AsyncGroq(api_key=GROQ_API_KEY)

MODEL_NAME = "llama-3.1-8b-instant"

def clean_ocr(ocr_text: str) -> str:
    """Trim to roughly 500 relevant characters and remove excessive whitespace/noise."""
    clean_text = " ".join(ocr_text.split())
    return clean_text[:500]

def generate_hints(interaction_text: str, ocr_text: str) -> str:
    """Generate rule-based hints based on URL, scroll depth, and interaction data to guide the LLM."""
    interaction_lower = interaction_text.lower()
    
    hints = []
    
    # 1. URL Analysis
    url = ""
    for line in interaction_text.split('\n'):
        if line.startswith("URL:"):
            url = line.replace("URL:", "").strip().lower()
            break
            
    if any(kw in url for kw in ["product", "item", "/p/", "dp", "shop"]):
        hints.append("PAGE TYPE RULE: URL explicitly contains product/shop keywords. -> section_type MUST be 'product' or 'listing'.")
    elif any(kw in url for kw in ["search", "query", "?q=", "catalog"]):
        hints.append("PAGE TYPE RULE: URL indicates search/catalog. -> User is exploring or searching.")
    elif any(kw in url for kw in ["checkout", "cart", "basket", "payment"]):
        hints.append("PAGE TYPE RULE: URL is checkout/cart -> extremely high intent to purchase.")
    elif any(kw in url for kw in ["home", "index"]):
        hints.append("PAGE TYPE RULE: URL is homepage -> User is starting journey.")
        
    # 2. Interaction Analysis
    # Check Click Data explicitly
    if "click data" in interaction_lower or "reason for capture: click" in interaction_lower:
        hints.append("INTERACTION RULE: User explicitly clicked. -> engagement_level MUST map to 'High'.")
        
    # Scroll Extraction and checking Drop-off
    scroll_depth_match = re.search(r"scroll depth:\s*(\d+(\.\d+)?)", interaction_lower)
    if scroll_depth_match:
        depth = float(scroll_depth_match.group(1))
        if depth < 30:
            hints.append(f"INTERACTION RULE: Scroll depth is very low (< 30). -> possible quick drop-off or bouncing if no clicks exist.")
        elif depth > 1000:
            hints.append("INTERACTION RULE: Scroll depth is very deep (> 1000). -> user is exploring extensively.")

    # Pause checking
    if "reason for capture: scroll_pause" in interaction_lower:
        hints.append("INTERACTION RULE: User paused scrolling. -> Infer intent heavily from OCR text (what are they pausing to read?).")

    if not hints:
        hints.append("No explicit heuristic rules matched. Make your best logical inference based solely on OCR.")

    return "\n- ".join(hints)

def fallback_insight(ocr_text: str, interaction_text: str) -> dict:
    """Fallback logic guaranteeing valid output if LLM entirely fails."""
    ocr_lower = ocr_text.lower()
    url = ""
    for line in interaction_text.split('\n'):
        if line.startswith("URL:"):
            url = line.lower()
            break

    # Rule-based fallback section assignment
    section = "unknown"
    if "product" in url or "price" in ocr_lower or "$" in ocr_lower or "₹" in ocr_lower:
        section = "product"
    elif "checkout" in url or "cart" in url:
        section = "checkout"
    elif "search" in url or "category" in url:
        section = "listing"
    elif "home" in url or "index" in url:
        section = "header"

    # Default to medium, unless click is present
    engagement = "High" if "click" in interaction_text.lower() else "Medium"
    
    return {
        "section_type": section,
        "attention_score": 60 if engagement == "High" else 30,
        "engagement_level": engagement,
        "key_content_summary": "Insight inferred from heuristic fallback rules due to LLM processing failure."
    }

async def extract_insight(ocr_text: str, interaction_text: str, rag_context: str, retries: int = 1) -> dict:
    """
    Calls Groq LLM to extract UX insights from OCR text using a strict JSON prompt and advanced precomputation rules.
    """
    
    ocr_text_clean = clean_ocr(ocr_text)
    if len(ocr_text_clean) < 3:
        ocr_text_clean = "[No readable text extracted from screenshot]"

    computed_hints = "- " + generate_hints(interaction_text, ocr_text_clean)

    prompt = f"""You are a UX behavior analyst generating insights from user interaction data.
STRICT MODE — FOLLOW ALL RULES.

--- DATA INPUT ---
Page Content (Cleaned OCR):
{ocr_text_clean}

Physical Interaction Data:
{interaction_text}

Historical Context:
{rag_context}

--- SYSTEM HINTS (MANDATORY GUIDERAILS) ---
{computed_hints}

---

1. ENGAGEMENT RULE (MANDATORY)
* If NO click_activity → NEVER "High"
* Only scroll / passive viewing → Medium
* No interaction at all → Low
* Clicks / strong interaction → High
If unsure → Medium

---

2. ATTENTION SCORE (STRICT RANGE)
* Low → 30–50
* Medium → 50–70
* High → 70–85
Rules:
* Do NOT always give 85
* Vary scores naturally
* Avoid repeating same number

---

3. NO EXAGGERATION
STRICTLY FORBIDDEN:
* "strong purchase intent"
* "likely to buy"
* "intensely evaluating"
* "high intent user"
Only describe what is visible.

---

4. OCR-BASED INTERPRETATION
Use ONLY what is visible:
* Ratings → "reviewing ratings"
* Price / discount → "checking pricing or offers"
* Size / options → "evaluating options"
* Product info → "exploring product details"
DO NOT GUESS anything beyond OCR.

---

5. NATURAL LANGUAGE (NO REPETITION)
Rotate phrases:
* "User is browsing product options"
* "User is checking pricing and offers"
* "User is reviewing ratings and feedback"
* "User is exploring product details"
* "User is scanning available items"

---

6. PAGE TYPE LOGIC
* Listing page → browsing / scanning
* Product page → viewing details
* Reviews → reading feedback

---

7. EDGE CASE
If OCR unclear:
{{
"section_type": "unknown",
"attention_score": 40,
"engagement_level": "Low",
"key_content_summary": "Limited visible content; user interaction appears minimal."
}}

---

8. OUTPUT FORMAT
Return ONLY valid JSON:
{{
"section_type": "product | listing | homepage | checkout | unknown",
"attention_score": <number strictly between 30-85>,
"engagement_level": "Low | Medium | High",
"key_content_summary": "short realistic UX insight"
}}

---

FINAL RULE:
* Be realistic, not dramatic
* Be grounded in OCR
* Avoid repetition
* Avoid defaulting to High

Return JSON only.
"""

    print(f"\n--- OCR Text Passed to LLM Preview ({len(ocr_text_clean)} chars) ---\n{ocr_text_clean[:300]}\n-------------------------------------------------\n")

    for attempt in range(retries + 1):
        try:
            chat_completion = await client.chat.completions.create(
                messages=[
                    {"role": "system", "content": "You are a JSON-only API that outputs highly actionable UX analytics."},
                    {"role": "user", "content": prompt}
                ],
                model=MODEL_NAME,
                temperature=0.2, 
                max_tokens=600,
                response_format={"type": "json_object"}
            )
            
            response_text = chat_completion.choices[0].message.content
            print(f"\n--- Raw LLM JSON Output (Attempt {attempt+1}) ---\n{response_text}\n-------------------------------------------\n")
            
            result = json.loads(response_text)
            
            # --- Output Consistency Handling ---
            # Ensure all required fields are present and valid, replacing failures with defaults
            output = {
                "section_type": result.get("section_type", "unknown"),
                "attention_score": result.get("attention_score", 0),
                "engagement_level": result.get("engagement_level", "Medium"),
                "key_content_summary": result.get("key_content_summary", "No useful summary provided.")
            }
            
            # Normalize Engagement level 
            valid_engagements = ["High", "Medium", "Low"]
            if output["engagement_level"] not in valid_engagements:
                output["engagement_level"] = "Medium"
                
            # Type safety
            try:
                output["attention_score"] = int(output["attention_score"])
            except ValueError:
                output["attention_score"] = 0
                
            return output

        except Exception as e:
            error_msg = str(e).lower()
            if "rate limit" in error_msg or "429" in error_msg:
                print(f"Rate limited by API. Attempt {attempt + 1}/{retries + 1}. Retrying in 2 seconds...")
                if attempt < retries:
                    await asyncio.sleep(2)
                    continue
            print(f"Error querying Groq LLM: {e}")
            break # Break loop if not retry-able
            
    # Trigger Fallback if everything critically failed
    print("Falling back to purely rule-based insight generation...")
    return fallback_insight(ocr_text_clean, interaction_text)
