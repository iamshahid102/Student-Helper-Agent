"""Shared helpers used by the CLI (main.py) and the API backend (server.py)."""


def extract_text(content):
    """Return plain text from a message content value.

    - str: returned unchanged.
    - list of content blocks: join the "text" of blocks with type == "text"
      in order and ignore all other blocks.
    - None or empty list: return "".
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    if isinstance(content, dict) and content.get("type") == "text":
        text = content.get("text")
        return text if isinstance(text, str) else ""
    return str(content)
