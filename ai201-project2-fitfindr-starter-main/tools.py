"""
tools.py

The three required FitFindr tools. Each tool is a standalone function that
can be called and tested independently before being wired into the agent loop.

Complete and test each tool before moving to agent.py.

Tools:
    search_listings(description, size, max_price)  → list[dict]
    suggest_outfit(new_item, wardrobe)              → str
    create_fit_card(outfit, new_item)               → str
"""

import os
import random
import re

from dotenv import load_dotenv, find_dotenv
from groq import Groq

from utils.data_loader import load_listings

load_dotenv(find_dotenv())


# ── Groq client ───────────────────────────────────────────────────────────────

def _get_groq_client():
    """Initialize and return a Groq client using GROQ_API_KEY from .env."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not set. Add it to a .env file in the project root."
        )
    return Groq(api_key=api_key)


def _run_groq_chat(messages: list[dict], model: str = "gemma-7b-it", max_completion_tokens: int = 220) -> str:
    """Send a chat request to Groq and return the assistant's text response."""
    client = _get_groq_client()
    response = client.chat.completions.create(
        messages=messages,
        model=model,
        temperature=0.7,
        max_completion_tokens=max_completion_tokens,
    )
    # The Groq response object uses a typed `choices` list.
    return response.choices[0].message.content.strip()


def _format_wardrobe_items(wardrobe_items: list[dict]) -> str:
    if not wardrobe_items:
        return ""
    item_names = [item.get("name", item.get("title", "piece")) for item in wardrobe_items[:4]]
    if len(item_names) == 1:
        return item_names[0]
    if len(item_names) == 2:
        return f"{item_names[0]} and {item_names[1]}"
    return ", ".join(item_names[:-1]) + f", and {item_names[-1]}"


# ── Tool 1: search_listings ───────────────────────────────────────────────────

def search_listings(
    description: str,
    size: str | None = None,
    max_price: float | None = None,
) -> list[dict]:
    """
    Search the mock listings dataset for items matching the description,
    optional size, and optional price ceiling.

    Args:
        description: Keywords describing what the user is looking for
                     (e.g., "vintage graphic tee").
        size:        Size string to filter by, or None to skip size filtering.
                     Matching is case-insensitive (e.g., "M" matches "S/M").
        max_price:   Maximum price (inclusive), or None to skip price filtering.

    Returns:
        A list of matching listing dicts, sorted by relevance (best match first).
        Returns an empty list if nothing matches — does NOT raise an exception.
    """

    try:
        query = description.lower().strip()
        if not query:
            return []

        query_tokens = set(re.findall(r"\w+", query))
        listings = load_listings()
        scored_listings = []

        for item in listings:
            if size and size.lower() not in item["size"].lower():
                continue
            if max_price is not None and item["price"] > max_price:
                continue

            text = f"{item['title']} {item['description']}``".lower()
            text_tokens = set(re.findall(r"\w+", text))
            score = len(query_tokens & text_tokens)
            if score > 0:
                scored_listings.append((score, item))

        scored_listings.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in scored_listings]

    except Exception:
        return []

# ── Tool 2: suggest_outfit ────────────────────────────────────────────────────

def suggest_outfit(new_item: dict, wardrobe: dict) -> str:
    """
    Given a thrifted item and the user's wardrobe, suggest 1–2 complete outfits.
    """
    try:
        if not new_item or not isinstance(new_item, dict):
            return "No item provided to style."

        wardrobe_items = []
        if isinstance(wardrobe, dict):
            wardrobe_items = wardrobe.get("items", []) or []

        wardrobe_description = _format_wardrobe_items(wardrobe_items)
        new_item_title = new_item.get("title", "this find")
        new_item_desc = new_item.get("description", "")
        new_item_category = new_item.get("category", "piece")

        system_message = (
            "You are a style assistant. Suggest one to two complete outfits for a person who "
            "has thrifted a new item and wants to style it with their existing wardrobe."
        )
        user_message = (
            f"I found a thrifted item: {new_item_title}. "
            f"Category: {new_item_category}. "
            f"Description: {new_item_desc}. "
            f"My wardrobe includes: {wardrobe_description if wardrobe_description else 'no items yet'}. "
            "Write a short, friendly outfit suggestion that mentions how to wear the new piece "
            "and what to pair it with."
        )
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message},
        ]

        return _run_groq_chat(messages)
    except Exception:
        if not wardrobe_items:
            return (
                f"Style your {new_item.get('title', 'item')} with black jeans, white sneakers, "
                "and a simple layer for a clean, wearable look."
            )

        return (
            f"Pair your {new_item.get('title', 'item')} with {wardrobe_description}. "
            "Add a statement accessory or jacket to complete the outfit."
        )


# ── Tool 3: create_fit_card ───────────────────────────────────────────────────

def create_fit_card(outfit: str, new_item: dict) -> str:
    """
    Generate a short, shareable outfit caption for the thrifted find.
    """
    try:
        if not new_item or not isinstance(new_item, dict):
            return "Missing item information for caption."

        title = new_item.get("title", "this thrifted find")
        platform = new_item.get("platform", "a resale app")
        price = new_item.get("price")
        price_text = f"for ${price}" if price is not None else "for a steal"

        prompt_outfit = outfit.strip() if outfit and outfit.strip() else "a new piece I'm excited to style"
        system_message = (
            "You are a creative caption writer. Create a short, upbeat social caption for a thrifted item "
            "that mentions the item, price or platform if available, and the outfit suggestion. "
            "Keep the caption concise and shareable."
        )
        user_message = (
            f"I thrifted {title} {price_text} on {platform}. "
            f"The outfit suggestion is: {prompt_outfit}. "
            "Write a caption that feels fun and ready to post."
        )
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message},
        ]

        caption = _run_groq_chat(messages)
        if caption:
            return caption

        raise RuntimeError("Empty caption from Groq")
    except Exception:
        if not outfit or not outfit.strip():
            return f"Picked up this {new_item.get('title', 'this item')} today — can't wait to style it soon."

        emoji_options = ["🖤", "🔥", "✨", "🪩", "💫"]
        emoji = random.choice(emoji_options)

        return (
            f"Thrifted this {title} {price_text} on {platform} {emoji}. "
            f"{prompt_outfit}"
        )


