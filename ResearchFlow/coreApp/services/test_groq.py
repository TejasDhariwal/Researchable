import os

key = os.getenv("GROQ_API_KEY")

print("Key exists:", key is not None)
print("Key length:", len(key) if key else 0)
print("Starts with gsk_:", key.startswith("gsk_") if key else False)
print("Has surrounding whitespace:", key != key.strip() if key else False)