"""Turn a list of alerts into one short message."""


def clean_title(title):
    """'Notice – Changes to X' becomes 'Changes to X'."""
    if title.startswith("Notice"):
        return title[len("Notice"):].lstrip(" –-")
    return title


def build_message(alerts):
    count = len(alerts)
    lines = [f"*{count} update{'' if count == 1 else 's'} for you*"]

    for number, alert in enumerate(alerts, start=1):
        lines.append("")
        lines.append(f"{number}. *{clean_title(alert['title'])}*")
        lines.append(f"Why you: {alert['reason']}")
        lines.append(alert["link"])

    return "\n".join(lines)
