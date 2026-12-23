"""Decide which updates matter to a user, and why."""

# Titles containing these are never about someone's immigration plans
OFF_TOPIC = [
    "to make an announcement", "to highlight", "to announce",
    "survey", "passport", "excise tax", "deduction",
    "child benefit", "indigenous name", "statement on", "statement by",
    "citizenship week", "right of citizenship", "citizenship representatives",
    "sport investments",
]

# Who an update is for: label -> words to look for
AUDIENCES = {
    "student": ["international student", "study permit", "co-op work permit", "post-graduation work permit"],
    "worker": ["temporary worker", "work permit holder", "foreign worker"],
    "refugee": ["refugee", "resettlement", "removal risk", "asylum"],
    "family sponsor": ["parents and grandparents", "sponsor a"],
}

# Which pathway an update is about: id in the pathways table -> words to look for
PATHWAYS = {
    "cec": ["express entry", "canadian experience class"],
    "ontario_workforce": ["workforce priority", "ontario immigrant nominee"],
}

PATHWAY_NAMES = {
    "cec": "Canadian Experience Class",
    "ontario_workforce": "Ontario Workforce Priority",
}

# Things that affect everyone who wants to become a permanent resident
EVERYONE = ["levels plan", "permanent residence fees"]

# News for people from one country: country -> word to look for in the title
COUNTRIES = {
    "Afghanistan": "afghan", "Haiti": "haiti", "Hong Kong": "hong kong",
    "Indonesia": "indonesia", "Iran": "iran", "Israel": "israel",
    "Lebanon": "leban", "Malaysia": "malaysia", "Palestine": "palestin",
    "Sudan": "sudan", "Syria": "syria", "Uganda": "uganda",
    "Ukraine": "ukrain", "Venezuela": "venezuel",
}

PROVINCES = [
    "Ontario", "Quebec", "British Columbia", "Alberta", "Manitoba",
    "Saskatchewan", "Nova Scotia", "New Brunswick",
    "Newfoundland and Labrador",
    "Prince Edward Island", "Yukon", "Northwest Territories", "Nunavut",
]


def has_any(text, words):
    text = text.lower()
    return any(word.lower() in text for word in words)


def find_labels(text, rules):
    """Return every label whose words appear in the text."""
    return {label for label, words in rules.items() if has_any(text, words)}


def judge(update, user):
    """Return (level, reason). Level is alert, weekly, unsure or skip."""
    title = update["title"]
    text = update["summary"] or ""

    if has_any(title, OFF_TOPIC):
        return "skip", "Not about immigration plans"

    places = {p for p in PROVINCES if p.split(" and ")[0].lower() in title.lower()}
    my_places = {user["province"], *user["would_move_to"]}
    if places and not places & my_places:
        return "skip", f"About {', '.join(sorted(places))}"

    countries = {c for c, word in COUNTRIES.items() if word in title.lower()}
    citizenship = (user["citizenship"] or "").lower()
    is_mine = any(COUNTRIES[c] in citizenship for c in countries)
    if countries and citizenship and not is_mine:
        return "skip", f"For people from {', '.join(sorted(countries))}"

    # The title is the best clue. Use the full text only if the title says nothing.
    level = "alert"
    audiences = find_labels(title, AUDIENCES)
    pathways = find_labels(title, PATHWAYS)
    everyone = has_any(title, EVERYONE + ["permanent residence"])
    if not (audiences or pathways or everyone):
        level = "weekly"
        audiences = find_labels(text, AUDIENCES)
        pathways = find_labels(text, PATHWAYS)
        everyone = has_any(text, EVERYONE)

    # Someone who isn't sure yet hears about every pathway
    considering = set(user["pathways"]) or set(PATHWAYS)
    my_pathways = pathways & considering
    if my_pathways:
        names = ", ".join(PATHWAY_NAMES[p] for p in sorted(my_pathways))
        return level, f"It's about {names}"
    if user["status"] in audiences:
        return level, f"You are a {user['status']}"
    if user["next_status"] in audiences:
        return "weekly", f"You plan to be a {user['next_status']} next"
    if everyone:
        return "weekly", "Affects everyone applying for permanent residence"
    if audiences or pathways:
        return "skip", f"About {', '.join(sorted(audiences | pathways))}"
    return "unsure", "Could not tell who this is for"
