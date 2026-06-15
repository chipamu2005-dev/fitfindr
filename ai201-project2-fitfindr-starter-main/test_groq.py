import os
from utils.data_loader import load_listings, get_example_wardrobe

# Print whether GROQ key is present
print('GROQ_API_KEY present before import:', bool(os.environ.get('GROQ_API_KEY')))

try:
    from tools import suggest_outfit, create_fit_card
    print('GROQ_API_KEY present after import:', bool(os.environ.get('GROQ_API_KEY')))
    print('GROQ_API_KEY value after import:', os.environ.get('GROQ_API_KEY'))
except Exception as e:
    print('Failed to import tools:', e)
    raise

listings = load_listings()
if not listings:
    print('No listings found in dataset')
    raise SystemExit(1)

item = listings[0]
wardrobe = get_example_wardrobe()

print('\n--- Testing suggest_outfit() ---')
try:
    outfit = suggest_outfit(item, wardrobe)
    print('Outfit result:')
    print(outfit)
except Exception as e:
    print('suggest_outfit raised:', e)

print('\n--- Testing create_fit_card() ---')
try:
    fit_card = create_fit_card(outfit if 'outfit' in locals() else '', item)
    print('Fit card result:')
    print(fit_card)
except Exception as e:
    print('create_fit_card raised:', e)
