#!/usr/bin/env python3
"""Test script to verify hair style component mapping"""

from backend.nlp_core import OfflineNLPProcessor

# Initialize processor
nlp = OfflineNLPProcessor()

# Test different hair styles
test_cases = [
    "A male with curly hair and a square face",
    "A bald man with thick eyebrows",
    "A man with short hair and narrow eyes",
    "A male with wavy hair and a round head",
    "A man with straight hair and a goatee",
    "A male with medium hair and arched eyebrows"
]

print("=" * 60)
print("HAIR STYLE COMPONENT MAPPING TEST")
print("=" * 60)

for desc in test_cases:
    print(f"\nDescription: {desc}")
    features, steps = nlp.process_description(desc)
    
    if "error" in features:
        print(f"  ERROR: {features['error']}")
        continue
    
    print(f"  Detected hair_style: {features.get('hair_style', 'NONE')}")
    
    components = nlp.get_component_ids(features)
    hair_path = components.get('hair', 'NOT FOUND')
    print(f"  Hair component path: {hair_path}")
    
print("\n" + "=" * 60)
