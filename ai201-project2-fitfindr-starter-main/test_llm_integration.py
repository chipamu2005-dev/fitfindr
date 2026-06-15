"""Test the LLM integration for FitFindr"""
from agent import run_agent
from utils.data_loader import get_example_wardrobe

print('Testing FitFindr Agent with LLM Integration...\n')
print('=' * 60)

result = run_agent(
    query='vintage graphic tee under $30, size M',
    wardrobe=get_example_wardrobe(),
)

print('Query Parse Result:')
print(f'  Description: {result["parsed"]["description"]}')
print(f'  Size: {result["parsed"]["size"]}')
print(f'  Max Price: {result["parsed"]["max_price"]}')
print()

if result['error']:
    print(f'ERROR: {result["error"]}')
else:
    print('✓ Search successful')
    print(f'  Selected Item: {result["selected_item"]["title"]}')
    print(f'  Price: ${result["selected_item"]["price"]}')
    print()
    
    print('✓ LLM Outfit Suggestion:')
    print(f'  {result["outfit_suggestion"]}')
    print()
    
    print('✓ LLM Fit Card:')
    print(f'  {result["fit_card"]}')
    print()

print('=' * 60)
print('LLM Integration Test Complete!')
