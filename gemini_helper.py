"""
gemini_helper.py
-----------------
All the AI logic lives here.
This file handles talking to the Gemini API and returning clean results.
"""

import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

# Load the API key from your .env file
load_dotenv()


def setup_gemini():
    """
    Reads the API key from .env and connects to Gemini.
    Call this once when the app starts.
    """
    api_key = os.getenv("GEMINI_API_KEY")

    # Friendly error if the key is missing
    if not api_key or api_key == "paste_your_key_here":
        raise ValueError(
            "No Gemini API key found!\n\n"
            "Steps to fix:\n"
            "1. Go to https://aistudio.google.com\n"
            "2. Click 'Get API Key'\n"
            "3. Open the .env file in this folder\n"
            "4. Replace 'paste_your_key_here' with your key\n"
            "5. Restart the app"
        )

    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-1.5-flash")  # free and fast


def summarise_notes(model, text: str) -> dict:
    """
    Sends the study text to Gemini.
    Returns a dictionary with:
      - summary       : 3-5 sentence plain summary
      - key_points    : list of 5 bullet points
      - quiz          : list of 5 questions (each with question + answer)
      - difficulty    : 'easy', 'medium', or 'hard'
      - topic_guess   : what subject Gemini thinks this is about

    Args:
        model : the Gemini model object from setup_gemini()
        text  : the study notes string entered by the user

    Returns:
        dict with the keys above, or raises an Exception on failure
    """

    # ── GUARDRAIL: minimum word count ──────────────────────────────────────────
    word_count = len(text.split())
    if word_count < 50:
        raise ValueError(
            f"Your text is too short ({word_count} words).\n"
            "Please enter at least 50 words so the AI has enough to work with."
        )

    # ── PROMPT ─────────────────────────────────────────────────────────────────
    # We tell Gemini exactly what JSON structure to return.
    # This is called "structured output prompting" — a key skill in the JD!
    prompt = f"""
You are a helpful study assistant. A student has given you their study notes below.

Your job is to:
1. Write a clear, simple summary (3-5 sentences) that a student can quickly read.
2. Extract exactly 5 key points as short bullet points.
3. Create exactly 5 quiz questions to test understanding, with answers.
4. Guess the difficulty level: easy / medium / hard.
5. Guess what subject or topic this is about in 3-5 words.

STUDY NOTES:
\"\"\"
{text}
\"\"\"

IMPORTANT: Reply ONLY with a valid JSON object. No extra text, no markdown, no code fences.
Use exactly this structure:

{{
  "summary": "Your 3-5 sentence summary here.",
  "key_points": [
    "Key point 1",
    "Key point 2",
    "Key point 3",
    "Key point 4",
    "Key point 5"
  ],
  "quiz": [
    {{"question": "Question 1?", "answer": "Answer 1"}},
    {{"question": "Question 2?", "answer": "Answer 2"}},
    {{"question": "Question 3?", "answer": "Answer 3"}},
    {{"question": "Question 4?", "answer": "Answer 4"}},
    {{"question": "Question 5?", "answer": "Answer 5"}}
  ],
  "difficulty": "easy",
  "topic_guess": "Topic name here"
}}
"""

    # ── CALL GEMINI ────────────────────────────────────────────────────────────
    response = model.generate_content(prompt)
    raw_text = response.text.strip()

    # ── PARSE JSON ─────────────────────────────────────────────────────────────
    # Sometimes Gemini wraps output in ```json ... ``` — remove that if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]          # grab middle part
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]                  # remove the word "json"
        raw_text = raw_text.strip()

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        raise ValueError(
            "Gemini returned an unexpected response format. "
            "Please try again — this is usually a one-time glitch."
        )

    return result