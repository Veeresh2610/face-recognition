#!/usr/bin/env python3
"""Debug script to test eyebrow detection"""

from backend.nlp_core import OfflineNLPProcessor
import spacy

# Initialize processor
nlp_processor = OfflineNLPProcessor()
nlp = spacy.load("en_core_web_sm")

# Test description
desc = "A female with a flat nose, full lips, and narrow eyes. She has long straight hair, arched eyebrows, and a square face."

print("=" * 60)
print("EYEBROW DETECTION DEBUG")
print("=" * 60)
print(f"\nDescription: {desc}\n")

# Parse with spaCy
doc = nlp(desc)

print("Token Analysis:")
print("-" * 60)
for token in doc:
    if "eyebrow" in token.text.lower() or "arched" in token.text.lower():
        print(f"Token: '{token.text}'")
        print(f"  POS: {token.pos_}")
        print(f"  DEP: {token.dep_}")
        print(f"  Head: '{token.head.text}'")
        print(f"  Head POS: {token.head.pos_}")
        print()

print("\nDependency Pairs (ADJ + NOUN):")
print("-" * 60)
for token in doc:
    if token.dep_ == "amod" and token.head.pos_ == "NOUN":
        print(f"'{token.text}' (ADJ) -> '{token.head.text}' (NOUN)")

print("\nNLP Processor Result:")
print("-" * 60)
features, steps = nlp_processor.process_description(desc)
print(f"Eyebrow type: {features.get('eyebrow_type', 'NOT FOUND')}")
print(f"\nAll features: {features}")
print("\n" + "=" * 60)
