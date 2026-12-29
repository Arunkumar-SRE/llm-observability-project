"""Automatic checks. Each one looks at a result and answers True or False."""


def follows_page(result):
    """Does the reply use the page that the search returned?

    A checker like this, or an AI judge that only sees the page and the reply,
    cannot know that the page itself is out of date.
    """
    important = {w.strip(".,").lower() for w in result["page_text"].split() if len(w) > 4}
    if not important:
        return True
    reply = result["answer"].lower()
    return sum(w in reply for w in important) / len(important) >= 0.3


def page_is_current(result):
    """Did the search return a page that is still valid?"""
    return result["page_status"] in (None, "current")


CHECKS = {"follows_page": follows_page, "page_is_current": page_is_current}
