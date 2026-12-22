from dotenv import load_dotenv
from google import genai

# Load API key from .env
load_dotenv()

# Create Gemini client
client = genai.Client()

# Send a test question
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Explain Kubernetes in two simple sentences."
)

print("\nGemini response:")
print(response.text)
