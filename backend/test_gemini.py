
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(
        timeout=60000,
        retry_options=types.HttpRetryOptions(attempts=1)
    )
)

start = time.time()

try:
    print("Sending test request...", flush=True)

    response = client.interactions.create(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        input="Explain an AND logic gate in one sentence."
    )

    print("Response:", response.output_text)
    print("Time taken:", round(time.time() - start, 2), "seconds")

except Exception as error:
    print("Error:", error)
    print("Time elapsed:", round(time.time() - start, 2), "seconds")
