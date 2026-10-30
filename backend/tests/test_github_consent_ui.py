"""
Verifies the Hebrew RTL GitHub consent disclosure is optional and unchecked.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CV_PAGE = (ROOT / "frontend" / "src" / "view" / "pages" / "CandidateCvManagementPage.view.tsx").read_text(
    encoding="utf-8"
)
CV_CONTROLLER = (
    ROOT / "frontend" / "src" / "controller" / "pages" / "CandidateCvManagementPage.controller.ts"
).read_text(encoding="utf-8")
CSS = (ROOT / "frontend" / "src" / "view" / "styles" / "appComponents.css").read_text(encoding="utf-8")
HTML = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

DISCLOSURE = (
    "כאשר קורות החיים כוללים קישור לפרופיל GitHub, המערכת יכולה לבדוק מידע ציבורי "
    "על הפרויקטים שלך לצורך הערכת ההתאמה למשרה. הבדיקה תתבצע רק באישורך, ולא תכלול "
    "מאגרים פרטיים או הרצת קוד. היעדר קישור GitHub או אי-מתן אישור לא יפגעו בעצם "
    "הגשת המועמדות."
)
CHECKBOX = "אני מאשר/ת ניתוח של מידע ציבורי מפרופיל GitHub שמופיע בקורות החיים שלי."
JOB_PAGE = (ROOT / "frontend" / "src" / "view" / "pages" / "CandidateJobDetailAndApplyPage.view.tsx").read_text(
    encoding="utf-8"
)
LABELS = (ROOT / "frontend" / "src" / "view" / "hebrewLabels.view.ts").read_text(encoding="utf-8")
CV_API = (ROOT / "frontend" / "src" / "model" / "cvs" / "candidateCvApi.model.ts").read_text(encoding="utf-8")
DENIED = "ניתוח GitHub לא אושר"
SKIPPED = (
    "האישור ניתן, אך לא נמצא קישור לפרופיל GitHub בקורות החיים, ולכן ניתוח GitHub דולג"
)
GRANTED = "האישור ניתן עבור "


def test_cv_page_has_unchecked_hebrew_github_consent():
    assert DISCLOSURE in CV_PAGE
    assert CHECKBOX in CV_PAGE
    assert 'lang="he"' in CV_PAGE
    assert 'dir="rtl"' in CV_PAGE
    assert 'id="github-analysis-disclosure"' in CV_PAGE
    assert 'aria-describedby="github-analysis-disclosure"' in CV_PAGE
    assert 'id="github-analysis-consent"' in CV_PAGE
    assert "useState(false)" in CV_CONTROLLER
    assert "defaultChecked" not in CV_PAGE
    assert "checked={githubConsent}" in CV_PAGE
    assert 'dir="rtl"' in HTML
    assert 'lang="he"' in HTML
    assert ".github-consent" in CSS
    assert "min-height: 44px" in CSS


def test_profile_consent_toggle_is_saved_without_replacing_the_cv():
    assert "updateGithubAnalysisConsent" in CV_API
    assert "/candidate/cv/github-consent" in CV_API
    assert "updateGithubAnalysisConsent" in CV_CONTROLLER
    assert "setGithubConsent(current?.github_analysis_consent" in CV_CONTROLLER
    before_delete = CV_CONTROLLER.split("async function onDelete", 1)[0]
    assert "setGithubConsent(false)" not in before_delete


def test_application_details_distinguish_the_three_github_consent_cases():
    assert "hebrewGithubAnalysisStatus" in LABELS
    assert DENIED in LABELS
    assert SKIPPED in LABELS
    assert GRANTED in LABELS
    assert "hebrewGithubAnalysisStatus(" in JOB_PAGE
    assert "github_analysis_consent" in JOB_PAGE
    assert "github_profile_url" in JOB_PAGE
