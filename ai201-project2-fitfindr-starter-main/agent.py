"""
agent.py

The FitFindr planning loop. Orchestrates the three tools in response to a
natural language user query, passing state between them via a session dict.

The LLM (via Groq) is responsible for:
  1. Parsing natural language queries to extract item description, size, and price
  2. Suggesting complete outfits based on the thrifted find and wardrobe
  3. Creating shareable fit cards

Complete tools.py and test each tool in isolation before implementing this file.

Usage (once implemented):
    from agent import run_agent
    from utils.data_loader import get_example_wardrobe

    result = run_agent(
        query="vintage graphic tee under $30, size M",
        wardrobe=get_example_wardrobe(),
    )
    print(result["fit_card"])
    print(result["error"])   # None on success
"""

from tools import search_listings, suggest_outfit, create_fit_card, _run_groq_chat
import re
import json


# ── LLM-powered query parser ──────────────────────────────────────────────────

def _parse_query_with_llm(query: str) -> dict:
    """
    Use the LLM to intelligently parse a natural language query and extract:
    - description: what the user is looking for
    - size: optional size preference
    - max_price: optional price ceiling
    
    This ensures the LLM handles semantic understanding of the query.
    
    Args:
        query: Natural language user query
        
    Returns:
        dict with keys: description, size (str or None), max_price (float or None)
    """
    try:
        system_message = (
            "You are a query parser. Extract search parameters from user queries about clothing. "
            "Return ONLY valid JSON with these keys: description, size, max_price. "
            "If a parameter is not mentioned, use null. "
            "size should be a string (e.g., 'M', 'L', 'XS/S'). "
            "max_price should be a number (e.g., 30.0) or null."
        )
        user_message = f"Parse this search query:\n{query}"
        
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message},
        ]
        
        response_text = _run_groq_chat(messages, max_completion_tokens=100)
        
        # Extract JSON from response (may have extra text)
        import re as regex
        json_match = regex.search(r'\{[^{}]*\}', response_text, regex.DOTALL)
        if json_match:
            parsed_json = json.loads(json_match.group())
            return {
                "description": parsed_json.get("description", query),
                "size": parsed_json.get("size"),
                "max_price": parsed_json.get("max_price"),
            }
        
        # Fallback: return query as description if parsing fails
        return {
            "description": query,
            "size": None,
            "max_price": None,
        }
    except Exception:
        # If LLM parsing fails, fall back to regex-based parsing
        return _parse_query_with_regex(query)


def _parse_query_with_regex(query: str) -> dict:
    """
    Fallback regex-based query parser when LLM parsing fails.
    
    Args:
        query: Natural language user query
        
    Returns:
        dict with keys: description, size (str or None), max_price (float or None)
    """
    parsed = {
        "description": query,
        "size": None,
        "max_price": None,
    }

    # size: look for patterns like 'size M' or 'size: M'
    m_size = re.search(r"size\s*[:]?\s*([XSML0-9/+-]+)", query, re.I)
    if m_size:
        parsed["size"] = m_size.group(1).upper()

    # max price: look for 'under $30' or 'under 30' or 'max $30'
    m_price = re.search(r"(?:under|below|<=|max)\s*\$?\s*(\d+(?:\.\d+)?)", query, re.I)
    if m_price:
        try:
            parsed["max_price"] = float(m_price.group(1))
        except ValueError:
            parsed["max_price"] = None

    return parsed


# ── session state ─────────────────────────────────────────────────────────────

def _new_session(query: str, wardrobe: dict) -> dict:
    """
    Initialize and return a fresh session dict for one user interaction.

    The session dict is the single source of truth for everything that happens
    during a run — it stores the original query, parsed parameters, tool results,
    and any error that caused early termination.

    You may add fields to this dict as needed for your implementation.
    """
    return {
        "query": query,              # original user query
        "parsed": {},                # extracted description / size / max_price
        "search_results": [],        # list of matching listing dicts
        "selected_item": None,       # top result, passed into suggest_outfit
        "wardrobe": wardrobe,        # user's wardrobe dict
        "outfit_suggestion": None,   # string returned by suggest_outfit
        "fit_card": None,            # string returned by create_fit_card
        "error": None,               # set if the interaction ended early
    }


# ── planning loop ─────────────────────────────────────────────────────────────

def run_agent(query: str, wardrobe: dict) -> dict:
    """
    Main agent entry point. Runs the FitFindr planning loop for a single
    user interaction and returns the completed session dict.

    The LLM (Groq) is responsible for:
    1. Parsing the user query via _parse_query_with_llm()
    2. Suggesting outfits via suggest_outfit()
    3. Creating fit cards via create_fit_card()

    Args:
        query:    Natural language user request
                  (e.g., "vintage graphic tee under $30, size M")
        wardrobe: User's wardrobe dict — use get_example_wardrobe() or
                  get_empty_wardrobe() from utils/data_loader.py

    Returns:
        The session dict after the interaction completes. Check session["error"]
        first — if it is not None, the interaction ended early and the other
        output fields (outfit_suggestion, fit_card) will be None.
    """
    session = _new_session(query, wardrobe)

    # Step 1: Parse the query using the LLM for intelligent natural language understanding
    try:
        parsed = _parse_query_with_llm(query)
        session["parsed"] = parsed
    except Exception as e:
        session["error"] = f"Query parsing failed: {e}"
        return session

    # Step 2: Call search_listings with parsed parameters
    try:
        results = search_listings(parsed["description"], parsed["size"], parsed["max_price"])
    except Exception as e:
        session["error"] = f"search_listings failed: {e}"
        return session

    # search_listings returns a list of items
    session["search_results"] = results
    if not results:
        session["error"] = "No listings matched your query. Try relaxing size or price."
        return session

    # Step 3: Select the top result
    session["selected_item"] = results[0]

    # Step 4: Use LLM to suggest outfit based on selected item and wardrobe
    try:
        outfit = suggest_outfit(session["selected_item"], session["wardrobe"])
        session["outfit_suggestion"] = outfit
    except Exception as e:
        session["error"] = f"suggest_outfit failed: {e}"
        return session

    # Step 5: Use LLM to create shareable fit card
    try:
        fit_card = create_fit_card(session["outfit_suggestion"], session["selected_item"])
        session["fit_card"] = fit_card
    except Exception as e:
        session["error"] = f"create_fit_card failed: {e}"
        return session

    # Success
    session["error"] = None
    return session


# ── CLI test ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from utils.data_loader import get_example_wardrobe, get_empty_wardrobe

    # print("=== Happy path: graphic tee ===\n")
    # session = run_agent(
    #     query="looking for a vintage graphic tee under $30",
    #     wardrobe=get_example_wardrobe(),
    # )
    # if session["error"]:
    #     print(f"Error: {session['error']}")
    # else:
    #     print(f"Found: {session['selected_item']['title']}")
    #     print(f"\nOutfit: {session['outfit_suggestion']}")
    #     print(f"\nFit card: {session['fit_card']}")

    # print("\n\n=== No-results path ===\n")
    # session2 = run_agent(
    #     query="designer ballgown size XXS under $5",
    #     wardrobe=get_example_wardrobe(),
    # )
    # print(session2)
    # print(f"Error message: {session2['error']}")

