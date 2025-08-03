import os
import requests
import wikipedia
from dotenv import load_dotenv

# טוען משתני סביבה מקובץ .env
load_dotenv()

# הגדרת כתובות של שירותי API
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_FACT_CHECK_API_KEY = os.getenv("GOOGLE_FACT_CHECK_API_KEY")
GOOGLE_FACT_CHECK_API_URL = "https://factchecktools.googleapis.com/v1alpha1/claims:search"

# הגדרת כתובת הבקשה ל־OpenAI
OPENAI_HEADERS = {
    "Authorization": f"Bearer {OPENAI_API_KEY}",
    "Content-Type": "application/json"
}


def analyze_with_openai(text):
    """
    שולח את הטקסט למודל GPT לצורך ניתוח מיסאינפורמציה.
    """
    try:
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=OPENAI_HEADERS,
            json={
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": "אתה מודל שמנתח האם טענה מסוימת היא מיסאינפורמציה."},
                    {"role": "user", "content": f"אנא נתח את הטענה הזו: {text}"}
                ]
            }
        )
        result = response.json()
        return result["choices"][0]["message"]["content"], 0.7  # ניקוד ברירת מחדל
    except Exception as e:
        return f"(OpenAI Error) {str(e)}", 0.4


def check_with_wikipedia(text):
    """
    מחפש את נושא הטקסט בויקיפדיה ובודק אם יש עליו מידע.
    """
    try:
        results = wikipedia.search(text, results=1)
        if results:
            summary = wikipedia.summary(results[0], sentences=1)
            return True, summary
        return False, ""
    except:
        return False, ""


def check_with_google_factcheck(text):
    """
    בודק את הטענה מול מאגר Google Fact Check.
    """
    try:
        response = requests.get(
            GOOGLE_FACT_CHECK_API_URL,
            params={"query": text, "key": GOOGLE_FACT_CHECK_API_KEY}
        )
        result = response.json()
        if "claims" in result and len(result["claims"]) > 0:
            claim = result["claims"][0]
            return True, claim.get("text", "")
        return False, ""
    except:
        return False, ""


def analyze_text(text):
    """
    פונקציה ראשית – משלבת את כל הבדיקות ויוצרת ניתוח משולב + ציון.
    """
    # בדיקה עם OpenAI
    openai_analysis, base_score = analyze_with_openai(text)

    # בדיקה עם Wikipedia
    wiki_found, wiki_summary = check_with_wikipedia(text)

    # בדיקה עם Google Fact Check
    google_fact_found, google_fact = check_with_google_factcheck(text)

    # התחלת ציון
    score = int(base_score * 100)

    # אם ויקיפדיה מאשרת – תוספת נקודות
    if wiki_found:
        score += 20
    else:
        score -= 10

    # אם Google Fact Check מצא התאמה – תוספת נקודות משמעותית
    if google_fact_found:
        score += 30
    else:
        score -= 5

    # חיבור כל התשובות
    analysis = openai_analysis
    if wiki_found:
        analysis += f" | Wikipedia: {wiki_summary}"
    else:
        analysis += " | Wikipedia לא הצליחה לאמת את הנושא."

    if google_fact_found:
        analysis += f" | Google Fact Check: נמצא אימות – \"{google_fact}\""
    else:
        analysis += " | לא נמצא אימות בגוגל פקט-צ'ק."

    # החזרת תוצאה
    return {
        "score": max(min(score, 100), 0),
        "analysis": analysis
    }
