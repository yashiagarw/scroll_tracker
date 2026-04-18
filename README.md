# Scroll AI Tracker

An intelligent, end-to-end UX analytics framework that tracks user interactions behind the scenes, captures optimized screenshots of active application usage, extracts UI text via OCR, and processes it using a powerful Large Language Model (Groq Llama 3.1 – llama-3.1-8b-instant) with a RAG subsystem to deliver actionable UX insights.

Unlike traditional analytics tools, this system understands why a user stopped scrolling, what they are reading, and whether they are casually browsing or showing purchase intent.

---

## Key Features

* Smart Chrome Extension
  Tracks scroll pauses (debounce logic), mouse idle behavior, and clicks. Automatically captures screenshots when meaningful user interactions are detected.

* Computer Vision Pipeline (OCR)
  Processes base64 screenshots using Pillow (grayscale conversion, contrast enhancement, thresholding) and extracts structured UI text via pytesseract.

* Heuristic Engine
  Applies rule-based logic before LLM processing (e.g., /cart → high intent, low scroll depth → bounce risk) to reduce hallucinations and improve accuracy.

* High-Performance Backend
  Built with FastAPI using async workflows. Screenshots are deduplicated using perceptual hashing (imagehash) to avoid redundant processing.

* LLM-Powered UX Engine
  Uses Groq's llama-3.1-8b-instant model with a carefully designed system prompt to generate structured, non-repetitive JSON insights grounded in OCR data.

* RAG System
  Stores and retrieves past user interactions using FAISS and SentenceTransformers for context-aware analysis.

* Interactive Dashboard
  Streamlit + Plotly dashboard visualizing engagement metrics, drop-offs, and attention scores in real-time.

---

## System Architecture

```text
/scroll_extension
├── extension/      # Chrome Extension (event capture)
├── backend/        # FastAPI + OCR + LLM + RAG
├── dashboard/      # Streamlit analytics dashboard
```

---

## Prerequisites

1. Python 3.9+
2. Tesseract OCR installed

   * Mac: brew install tesseract
   * Ubuntu: sudo apt install tesseract-ocr
3. Groq API Key
4. MongoDB Atlas (or local instance)

---

## Quick Start Guide

### Backend

```bash
cd backend/
pip install -r requirements.txt
uvicorn main:app --reload
```

Create a .env file:

```env
GROQ_API_KEY=your_api_key_here
MONGO_URI=your_mongodb_connection
```

---

### Chrome Extension

1. Open chrome://extensions/
2. Enable Developer Mode
3. Click Load Unpacked
4. Select the extension/ folder

---

### Dashboard

```bash
cd dashboard/
pip install -r requirements.txt
streamlit run app.py
```

---

## Use Cases

* UX Research & Product Analytics
* User Engagement Tracking
* AI-powered Behavior Analysis
* Screen Content Understanding using OCR
* E-commerce intent detection

---

## Future Scope & Improvements

This project is actively under development and will be extended with more advanced capabilities:

* Machine Learning models for predictive behavior analysis
* Advanced RAG pipelines for deeper contextual reasoning
* Heatmaps, session replay & richer UX analytics
* Real-time streaming architecture (Kafka / WebSockets)
* Integration with analytics & BI tools

Note: The core system is functional, and the project is continuously evolving with more intelligent and scalable features.

---

## Author

Yashi Agarwal

---

## Support

If you found this project useful, consider giving it a star on GitHub!
