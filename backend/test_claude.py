
import os

from dotenv import load_dotenv
from anthropic import (
    Anthropic,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
    APIConnectionError,
    APIStatusError,
)

# ==========================================
# LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()

api_key = os.getenv("ANTHROPIC_API_KEY")
model = os.getenv(
    "CLAUDE_MODEL",
    "claude-haiku-5-5"
)

if not api_key:
    raise RuntimeError(
        "ANTHROPIC_API_KEY was not found. "
        "Check your .env file."
    )

# ==========================================
# INITIALIZE CLAUDE CLIENT
# ==========================================

client = Anthropic(
    api_key=api_key,
    timeout=30.0,
    max_retries=0,
)

# ==========================================
# TEST API CONNECTION
# ==========================================

def test_claude_connection():
    print("Testing Claude API connection...")
    print(f"Model: {model}")

    try:
        response = client.messages.create(
            model=model,
            max_tokens=100,
            messages=[
                {
                    "role": "user",
                    "content": (
                        "You are assisting NoteSpark, "
                        "an educational animation system. "
                        "Reply with one short sentence "
                        "confirming that you are ready "
                        "to help explain engineering concepts."
                    ),
                }
            ],
        )

        print("\nClaude API connection successful!")

        print("\nClaude response:")

        for block in response.content:
            if block.type == "text":
                print(block.text)

        print("\nToken usage:")
        print(
            "Input tokens:",
            response.usage.input_tokens
        )
        print(
            "Output tokens:",
            response.usage.output_tokens
        )

    except AuthenticationError:
        print(
            "Authentication failed. "
            "Check your API key."
        )

    except NotFoundError:
        print(
            "Model not found or unavailable. "
            "Check CLAUDE_MODEL."
        )

    except BadRequestError as error:
        print("Invalid API request:")
        print(error)

    except RateLimitError:
        print(
            "Rate limit or quota reached. "
            "Check your API usage."
        )

    except APIConnectionError:
        print(
            "Unable to connect to Anthropic. "
            "Check your internet connection."
        )

    except APIStatusError as error:
        print(
            "Anthropic API returned status:",
            error.status_code
        )

# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    test_claude_connection()
