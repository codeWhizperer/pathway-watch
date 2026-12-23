"""The sign-up conversation: one question at a time."""
from match import PATHWAY_NAMES, PROVINCES

QUESTIONS = [
    {
        "key": "consent",
        "text": "Welcome to Pathway Watch! I send Canadian immigration news that fits you. "
                "It's information, not immigration advice.\n\n"
                "Can I save your number and answers to choose your updates? "
                "You can send DELETE at any time to erase them.",
        "options": ["Yes", "No"],
    },
    {
        "key": "status",
        "text": "What are you right now?",
        "options": ["Student", "Worker", "Other"],
    },
    {
        "key": "province",
        "text": "Which province or territory do you live in?",
        "options": PROVINCES,
    },
    {
        "key": "would_move_to",
        "text": "Where else would you move to? You can pick several, like 3, 4. Send 0 for none.",
        "options": PROVINCES,
        "many": True,
    },
    {
        "key": "citizenship",
        "text": "Which country are you a citizen of? Type its name, or send 0 to skip. "
                "Some news is only for people from certain countries.",
    },
    {
        "key": "pathways",
        "text": "Which pathways are you considering? You can pick several. Send 0 if you're not sure.",
        "options": list(PATHWAY_NAMES.values()),
        "many": True,
    },
]


def show(step):
    """Turn a question into a message, with numbered options if it has any."""
    question = QUESTIONS[step]
    lines = [question["text"]]
    for number, option in enumerate(question.get("options", []), start=1):
        lines.append(f"{number}. {option}")
    return "\n".join(lines)


def read_answer(step, message):
    """Return the answer, or None if it makes no sense."""
    question = QUESTIONS[step]
    message = message.strip()

    if "options" not in question:
        if message == "0":
            return ""
        has_letters = any(letter.isalpha() for letter in message)
        return message if has_letters and len(message) <= 60 else None

    parts = message.replace(",", " ").split()
    if not parts or not all(part.isdecimal() for part in parts):
        return None

    numbers = [int(part) for part in parts]
    many = question.get("many", False)
    if many and numbers == [0]:
        return []
    if not many and len(numbers) != 1:
        return None
    if any(n < 1 or n > len(question["options"]) for n in numbers):
        return None

    chosen = [question["options"][n - 1] for n in dict.fromkeys(numbers)]
    return chosen if many else chosen[0]
