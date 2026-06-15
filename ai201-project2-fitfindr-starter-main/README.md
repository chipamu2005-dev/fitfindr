# FitFindr — Starter Kit

This starter kit contains everything you need to begin Project 2.

## What's Included

```
ai201-project2-fitfindr-starter/
├── data/
│   ├── listings.json          # 40 mock secondhand listings
│   └── wardrobe_schema.json   # Wardrobe format + example wardrobe
├── utils/
│   └── data_loader.py         # Helper functions for loading the data
├── planning.md                # Your planning template — fill this out first
└── requirements.txt           # Python dependencies
```

## Setup

```bash
pip install -r requirements.txt
```

Set your Groq API key in a `.env` file (get a free key at [console.groq.com](https://console.groq.com)):
```
GROQ_API_KEY=your_key_here
```

## The Mock Listings Dataset

`data/listings.json` contains 40 mock secondhand listings across categories (tops, bottoms, outerwear, shoes, accessories) and styles (vintage, y2k, grunge, cottagecore, streetwear, and more).

Each listing has: `id`, `title`, `description`, `category`, `style_tags`, `size`, `condition`, `price`, `colors`, `brand`, and `platform`.

Load it with:
```python
from utils.data_loader import load_listings
listings = load_listings()
```

## The Wardrobe Schema

`data/wardrobe_schema.json` defines the format your agent uses to represent a user's existing wardrobe. It includes:

- `schema`: field definitions for a wardrobe item
- `example_wardrobe`: a sample wardrobe with 10 items you can use for testing
- `empty_wardrobe`: a starting template for a new user

Load an example wardrobe with:
```python
from utils.data_loader import get_example_wardrobe
wardrobe = get_example_wardrobe()
```

## Where to Start

1. **Read `planning.md` and fill it out before writing any code.**
2. Verify the data loads correctly by running `python utils/data_loader.py`.
3. Build and test each tool individually before connecting them through your planning loop.

Your implementation files go in this same directory. There's no required file structure for your agent code — organize it however makes sense for your design.

## How the Planning Loop Works

The FitFindr agent is not just a sequence of tools. It makes decisions at each step based on the information it has and the results returned so far.

### 1. Parse the user request first
The agent begins by extracting the key search parameters from the user's natural-language query:
- `description`: what the user wants to find
- `size`: if the query includes a size like `size M`
- `max_price`: if the query includes a budget like `under $30`

If the query is missing optional details like size, the agent continues without them instead of failing immediately.

### 2. Search for a matching item
The first tool called is `search_listings(description, size, max_price)`.
This tool searches the mock listings dataset and returns the most relevant item matches.

Decision logic here:
- If there are results, the agent selects the top result as the item to style.
- If there are no results, the agent stops the loop and returns an error message explaining that no matching listings were found.

### 3. Style the selected item
Once a shopping result is selected, the agent calls `suggest_outfit(new_item, wardrobe)`.
This tool uses the selected item and the user’s wardrobe to generate outfit ideas.

Decision logic here:
- If the wardrobe is empty, the tool may return a safe, generic styling suggestion.
- If the tool fails or returns no outfit text, the agent falls back to a simple outfit tip instead of breaking the session.

### 4. Create the fit card caption
After the outfit suggestion is available, the agent calls `create_fit_card(outfit, new_item)`.
This tool generates a short social caption that mentions the thrifted item, where it came from if available, and the final outfit.

Decision logic here:
- If the outfit text is missing, the tool produces a fallback caption like “Picked up this item today — can’t wait to style it soon.”
- If `new_item` is missing, the agent should detect that and stop with a helpful error instead of returning a bad caption.

### 5. Return the final result
The final output includes:
- the selected item from search results
- the outfit suggestion
- the fit card caption
- any error details if the workflow ended early

The planning loop is complete only when the agent has verified that each step succeeded or has handled failure gracefully.

## What decisions the agent makes

A reader should understand that the agent does not blindly call every tool. It follows a simple state-driven workflow:

- Parse the query into structured search parameters.
- Use the search tool only if the parsed query is valid.
- Continue to outfit styling only if search produced a result.
- Generate the fit card only if there is an outfit suggestion.
- Stop early with a user-friendly error if a critical step fails.

This is the core decision-making process: the agent advances only when it has the required data, and it uses fallback behavior when optional data is missing.

## State and session flow

The agent stores all intermediate data in a session dictionary so each tool can use the results of the previous step.

Tracked state includes:
- `query`: the user's original input
- `parsed`: structured query fields like `description`, `size`, and `max_price`
- `search_results`: the list returned by `search_listings`
- `selected_item`: the single item chosen from the search results
- `wardrobe`: the user's wardrobe data
- `outfit_suggestion`: the result from `suggest_outfit`
- `fit_card`: the result from `create_fit_card`
- `error`: a message when the workflow stops early

Each tool receives only the state it needs. For example, `suggest_outfit()` receives the selected item and wardrobe, while `create_fit_card()` receives the outfit text and the selected item.

### Error handling behavior

The agent is designed to keep the workflow predictable:
- If `search_listings()` returns no matches, the loop ends with a helpful message.
- If `suggest_outfit()` cannot create a useful style suggestion, there is a fallback suggestion rather than a hard failure.
- If `create_fit_card()` cannot produce a caption, it returns a simple fallback caption.

This means the README explains not only the happy path, but also what happens when the agent must make a decision to stop or recover.

## Example interaction

A complete user interaction looks like this:

1. User says: “I’m looking for a vintage graphic tee under $30. I mostly wear baggy jeans and chunky sneakers.”
2. The agent parses the query into:
   - description: `vintage graphic tee`
   - max_price: `30`
   - wardrobe: the provided wardrobe data
3. The agent calls `search_listings(...)`.
4. The agent selects the top matching item and calls `suggest_outfit(...)`.
5. The agent uses that outfit suggestion to call `create_fit_card(...)`.
6. The final response includes the selected item, styling advice, and a caption.

That is the logic the README now documents, so someone new can understand the planning loop and the decisions the agent makes at each stage.
