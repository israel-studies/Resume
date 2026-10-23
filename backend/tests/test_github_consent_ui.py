"""
Verifies the Hebrew RTL GitHub consent disclosure is optional and unchecked.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CV_PAGE = (ROOT / "frontend" / "src" / "pages" / "CandidateCvPage.tsx").read_text(
    encoding="utf-8"
)
CSS = (ROOT / "frontend" / "src" / "App.css").read_text(encoding="utf-8")
HTML = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

DISCLOSURE = (
    "כאשר קורות החיים כוללים קישור לפרופיל GitHub, המערכת יכולה לבדוק מידע ציבורי "
    "על הפרויקטים שלך לצורך הערכת ההתאמה למשרה. הבדיקה תתבצע רק באישורך, ולא תכלול "
    "מאגרים פרטיים או הרצת קוד. היעדר קישור GitHub או אי-מתן אישור לא יפגעו בעצם "
    "הגשת המועמדות."
)
CHECKBOX = "אני מאשר/ת ניתוח של מידע ציבורי מפרופיל GitHub שמופיע בקורות החיים שלי."


def test_cv_page_has_unchecked_hebrew_github_consent():
    assert DISCLOSURE in CV_PAGE
    assert CHECKBOX in CV_PAGE
    assert 'lang="he"' in CV_PAGE
    assert 'dir="rtl"' in CV_PAGE
    assert 'id="github-analysis-disclosure"' in CV_PAGE
    assert 'aria-describedby="github-analysis-disclosure"' in CV_PAGE
    assert 'id="github-analysis-consent"' in CV_PAGE
    assert "useState(false)" in CV_PAGE
    assert "defaultChecked" not in CV_PAGE
    assert "checked={githubConsent}" in CV_PAGE
    assert 'dir="rtl"' in HTML
    assert 'lang="he"' in HTML
    assert ".github-consent" in CSS
    assert "min-height: 44px" in CSS
