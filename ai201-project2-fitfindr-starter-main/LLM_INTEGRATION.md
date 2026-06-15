# FitFindr LLM Integration Guide

## Overview
The LLM (Groq via `groq-python` SDK) is fully integrated into FitFindr for intelligent outfit suggestions and fit card creation. The API key is securely loaded from `.env`.

## API Configuration
- **API Key Location**: `../.env` (parent directory)
- **Environment Variable**: `GROQ_API_KEY`
- **Model**: `gemma-7b-it` (7B parameter instruction-tuned model)
- **SDK**: `groq` Python package

## LLM-Powered Components

### 1. Query Parsing (`agent.py`)
**Function**: `_parse_query_with_llm(query: str) -> dict`

The LLM intelligently extracts three parameters from natural language:
- `description`: What the user is looking for (semantic understanding)
- `size`: Optional size preference (e.g., "M", "XS/S")
- `max_price`: Optional price ceiling (e.g., 30.0)

**Flow**:
1. User enters: "vintage graphic tee under $30, size M"
2. LLM parses with semantic understanding
3. Returns structured JSON with extracted parameters
4. Fallback to regex parser (`_parse_query_with_regex()`) if LLM fails

---

### 2. Outfit Suggestion (`tools.py`)
**Function**: `suggest_outfit(new_item: dict, wardrobe: dict) -> str`

The LLM generates complete outfit suggestions:
- Takes the thrifted item and user's wardrobe
- Creates 1-2 outfit ideas that style the new piece
- Considers wardrobe synergy and aesthetic coherence

**LLM Call**:
```python
messages = [
    {"role": "system", "content": "You are a style assistant..."},
    {"role": "user", "content": "I found {item}. My wardrobe includes..."},
]
return _run_groq_chat(messages)  # LLM generates outfit suggestion
```

---

### 3. Fit Card Creation (`tools.py`)
**Function**: `create_fit_card(outfit: str, new_item: dict) -> str`

The LLM creates shareable social media captions:
- Takes the outfit suggestion and item details (price, platform)
- Generates upbeat, concise captions ready to post
- Includes relevant details (price, platform) naturally

**LLM Call**:
```python
messages = [
    {"role": "system", "content": "You are a creative caption writer..."},
    {"role": "user", "content": "I thrifted {item} for ${price}. Outfit: {outfit}"},
]
return _run_groq_chat(messages)  # LLM generates shareable caption
```

---

## Agent Flow

```
User Query
    ↓
[Step 1] _parse_query_with_llm()  ← LLM CALL #1: Parse query
    ↓
[Step 2] search_listings()  ← Regex-based search
    ↓
[Step 3] Select top result
    ↓
[Step 4] suggest_outfit()  ← LLM CALL #2: Generate outfit
    ↓
[Step 5] create_fit_card()  ← LLM CALL #3: Create caption
    ↓
Return session with results
```

---

## Testing the Integration

### Quick Test (Python REPL)
```python
from agent import run_agent
from utils.data_loader import get_example_wardrobe

result = run_agent(
    query="vintage graphic tee under $30, size M",
    wardrobe=get_example_wardrobe(),
)

print("Error:", result["error"])  # Should be None on success
print("Selected Item:", result["selected_item"]["title"])
print("Outfit:", result["outfit_suggestion"])
print("Fit Card:", result["fit_card"])
```

### Via Web UI
```bash
python app.py
# Open http://localhost:7860
```

---

## Error Handling

All LLM functions have fallback mechanisms:
- **Query Parser**: Falls back to regex if LLM fails
- **Outfit Suggestion**: Returns generic suggestion if LLM fails
- **Fit Card**: Returns formatted caption with emoji if LLM fails

---

## Dependencies
- `groq` — Groq API client
- `python-dotenv` — Load environment variables
- `gradio` — Web interface (app.py)

Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

---

## Key Points

✅ **LLM is responsible for**:
- Semantic query parsing (3 parameters extracted)
- Creative outfit suggestions based on wardrobe synergy
- Shareable social media captions

✅ **API keys are secure**:
- Loaded from `.env` (never hardcoded)
- Loaded via `load_dotenv(find_dotenv())`

✅ **Graceful fallbacks**:
- All LLM calls have error handling
- Fallback logic ensures functionality even if LLM fails
