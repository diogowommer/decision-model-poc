"""Minimal, explicit normalization for synthetic VIP messages."""

from html.parser import HTMLParser

NORMALIZATION_VERSION = "synthetic-text-v1"


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in {"script", "style", "blockquote"}:
            self.hidden += 1
        elif tag in {"br", "p", "div", "li"} and not self.hidden:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "blockquote"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def normalize_messages(messages: list[dict]) -> str:
    """Keep VIP-authored text and explicit order; remove HTML and > quoted lines.

    The fixture order is chronological. This is not a production email parser:
    unmarked signatures/history, MIME, attachments and forwarded emails need an adapter.
    """
    result = []
    for message in messages:
        if message.get("author") != "vip":
            continue
        text = message.get("text", "")
        if not isinstance(text, str):
            raise ValueError("Message text must be a string")
        parser = _Text()
        parser.feed(text)
        cleaned = "\n".join(
            line.strip()
            for line in "".join(parser.parts).splitlines()
            if line.strip() and not line.lstrip().startswith(">")
        )
        if cleaned:
            result.append(f"VIP message {message['id']}:\n{cleaned}")
    return "\n\n".join(result)
