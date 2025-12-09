from openai import OpenAI
import os, json,re
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OpenAI_API"))

def generate_categories():
    PROMPT = """
    You are an expert quiz generator.
    Create a JSON with 10 categories, each with 10 subcategories.
    Format strictly as:
    {
      "categories": [
        {
          "name": "Category1",
          "subcategories": ["Sub1", "Sub2", "Sub3","Sub4", "Sub5", "Sub6","Sub7", "Sub8", "Sub9","sub10"]
        }
      ]
    }
    """
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": PROMPT}],
            temperature=0.3,
            max_tokens=600
        )
        raw = response.choices[0].message.content
        data = json.loads(raw)
        # Validate shape
        cats = []
        for c in data.get("categories", []):
            name = c.get("name") if isinstance(c, dict) else None
            subs = c.get("subcategories") if isinstance(c, dict) else []
            if name and isinstance(subs, list):
                cats.append({"name": name, "subcategories": subs})
        if cats:
            return {"categories": cats}
    except Exception:
        pass

    # Fallback hard-coded categories (safe default)
    return {
        "categories": [
            {"name": "General Knowledge", "subcategories": ["History", "Geography", "Science"]},
            {"name": "Programming", "subcategories": ["Python", "Algorithms", "Databases"]},
            {"name": "Math", "subcategories": ["Algebra", "Geometry", "Calculus"]}
        ]
    }


def _normalize_correct_key(raw_correct, options_dict):
    """
    Try to determine a letter A/B/C/D from the AI 'correct' value.
    options_dict keys are lowercase 'a','b','c','d' mapped to text.
    Returns uppercase letter 'A'..'D' or None.
    """
    if raw_correct is None:
        return None
    rc = str(raw_correct).strip()

    # Direct single-letter (A/B/C/D)
    if len(rc) == 1 and rc.upper() in "ABCD":
        return rc.upper()

    # If it contains "Option A" etc.
    m = re.search(r'([A-D])', rc.upper())
    if m:
        return m.group(1)

    # If the correct value matches one of the option texts exactly (case-insensitive)
    for letter, text in options_dict.items():
        if text and rc.lower() == text.lower():
            return letter.upper()

    # If the correct value contains the option text
    for letter, text in options_dict.items():
        if text and (text.lower() in rc.lower() or rc.lower() in text.lower()):
            return letter.upper()

    return None


def fetch_questions(category, subcategory, difficulty):
    RESPONSE_JSON = {
    "mcqs": [
        {
            "mcq": "question",
            "options": {"a": "choice1", "b": "choice2", "c": "choice3", "d": "choice4"},
            "correct": "a",
            "explanation": "Provide a short explanation for the correct answer."
        }
        ]
    }

    PROMPT_TEMPLATE = f"""
    Category: {category}
    SubCategory: {subcategory}
    Difficulty: {difficulty}

    Create 5 MCQ questions in JSON format like this:
    {RESPONSE_JSON}
    Do not repeat questions. try to generate new questions every time on the category and subcategory.
    give questions as per the difficulty.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": PROMPT_TEMPLATE}],
            temperature=0.3,
            max_tokens=800
        )
        raw = response.choices[0].message.content.strip()
        data = json.loads(raw)
    except Exception:
        data = {"mcqs": []}

    parsed = []
    for item in data.get("mcqs", []):
        mcq_text = item.get("mcq", "Question")
        raw_options = item.get("options", {}) or {}
        explanation = item.get("explanation", "No explanation provided.")
        # Build options dict with guaranteed keys a,b,c,d
        options = {
            'a': raw_options.get('a') or raw_options.get('A') or raw_options.get('option_a') or "",
            'b': raw_options.get('b') or raw_options.get('B') or raw_options.get('option_b') or "",
            'c': raw_options.get('c') or raw_options.get('C') or raw_options.get('option_c') or "",
            'd': raw_options.get('d') or raw_options.get('D') or raw_options.get('option_d') or ""
        }

        # Normalize the correct answer to a single letter
        correct_letter = _normalize_correct_key(item.get("correct"), options)
        if not correct_letter:
            # Try to infer from "answer" or default to 'A' if unknown
            correct_letter = 'A'

        parsed.append({
            "mcq": mcq_text,
            "options": options,
            "correct": correct_letter,
            "explanation": explanation
        })

    # If OpenAI failed to produce anything, give safe fallback questions
    if not parsed:
        parsed = [
            {
                "mcq": "What is the capital of France?",
                "options": {"a": "Paris", "b": "Berlin", "c": "Madrid", "d": "Rome"},
                "correct": "A",
                "explanation": "Paris is the capital and largest city of France."
            },
            {
                "mcq": "2 + 2 = ?",
                "options": {"a": "3", "b": "4", "c": "5", "d": "22"},
                "correct": "B",
                "explanation": "2 + 2 equals 4 because of basic arithmetic addition."
            },
            {
                "mcq": "Which language is primarily used for web backend in Django?",
                "options": {"a": "JavaScript", "b": "Java", "c": "Python", "d": "C#"},
                "correct": "C",
                "explanation": "Django is a Python-based web framework."
            }
        ]

    return {"mcqs": parsed}
