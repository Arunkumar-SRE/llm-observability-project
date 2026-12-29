"""Reads the policy pages and searches them.

The bug of this project lives here: the first version of the search
does not look at the page's status, so it can return an old policy.
"""
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "policies"
SMALL_WORDS = {"a", "the", "my", "i", "is", "was", "what", "should", "do", "to", "how", "can", "it", "or", "and", "of"}


def load_pages():
    pages = []
    for file in sorted(FOLDER.glob("*.md")):
        head, text = file.read_text(encoding="utf-8").split("\n\n", 1)
        page = dict(line.split(": ", 1) for line in head.splitlines())
        page["page"] = file.name
        page["text"] = text.strip()
        pages.append(page)
    return pages


def words(text):
    clean = "".join(c if c.isalnum() else " " for c in text.lower())
    return set(clean.split()) - SMALL_WORDS


def exact_title(question, page):
    simple = lambda text: "".join(c for c in text.lower() if c.isalnum())
    return simple(page["title"]) in simple(question)


def search(question, only_current):
    """Return the page that matches the question best, or None."""
    pages = load_pages()
    if only_current:  # this line is the fix
        pages = [p for p in pages if p["status"] == "current"]

    def score(page):
        return len(words(question) & words(page["title"])) + (2 if exact_title(question, page) else 0)

    best = max(pages, key=score)
    return best if score(best) > 0 else None
