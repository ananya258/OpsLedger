import os

from pathlib import Path
from dotenv import load_dotenv
from google import genai


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")


if not API_KEY:
    raise ValueError("Gemini API key not found!")


client = genai.Client(api_key=API_KEY)


def ask_llm(prompt: str) -> str:

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text


if __name__ == "__main__":

    result = ask_llm(
        "Explain what an AI agent is in two sentences."
    )

    print(result)