"""Translate Hosted TUI bookmark arguments and display the Host response."""

import json
from collections.abc import Awaitable, Callable


async def prepare_bookmark(
    payload: dict[str, object], read: Callable[[str, str], Awaitable[dict[str, object]]],
) -> str:
    """Bind writes to the current transcript revision before normal submission."""
    if payload["op"] in {"set", "remove"}:
        result = await read('{"v":1,"op":"list"}', "bookmark")
        payload = {**payload, "expectedRevision": result["revision"]}
    return json.dumps(payload, ensure_ascii=False)


def bookmark_payload(args: str) -> dict[str, object]:
    """Translate slash arguments to bookmark v1, rejecting unsupported operations."""
    text = args.strip()
    if not text:
        return {"v": 1, "op": "list"}
    parts = text.split(maxsplit=1)
    op = parts[0]
    rest = parts[1].strip() if len(parts) > 1 else ""
    if op == "list":
        payload: dict[str, object] = {"v": 1, "op": "list"}
        if rest.startswith("--cursor "):
            bits = rest[len("--cursor "):].split(maxsplit=1)
            payload["cursor"] = bits[0]
            if len(bits) > 1:
                payload["query"] = bits[1]
        elif rest:
            payload["query"] = rest
        return payload
    if op == "show":
        if not rest:
            raise ValueError("usage: /bookmark show <recordId> [cursor]")
        bits = rest.split(maxsplit=1)
        payload = {"v": 1, "op": "show", "recordId": bits[0]}
        if len(bits) > 1:
            payload["cursor"] = bits[1]
        return payload
    if op in {"set", "rename"}:
        if not rest:
            raise ValueError("usage: /bookmark set <recordId> <name>")
        bits = rest.split(maxsplit=1)
        return {
            "v": 1,
            "op": "set",
            "recordId": bits[0],
            "name": bits[1] if len(bits) > 1 else "",
        }
    if op == "remove":
        if not rest:
            raise ValueError("usage: /bookmark remove <recordId>")
        return {"v": 1, "op": "remove", "recordId": rest.split(maxsplit=1)[0]}
    raise ValueError(
        "usage: /bookmark [list [query] | show <recordId> [cursor] "
        "| set <recordId> <name> | remove <recordId>]"
    )


def format_bookmark(data: dict[str, object]) -> str:
    """Render a bookmark response, tolerating absent optional records."""
    op = data.get("op")
    bookmark = data.get("bookmark")
    if not isinstance(bookmark, dict):
        bookmark = {}
    lines: list[str] = []
    if data.get("status") == "error":
        lines.append(f"{data.get('error') or data.get('message', 'error')} (revision {data.get('revision')})")
    elif op == "list":
        items = data.get("bookmarks")
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            name = item.get("name") or "(unnamed)"
            text = str(item.get("text", "")).replace("\n", " ")
            suffix = " …" if item.get("textTruncated") else ""
            lines.append(f"{item.get('recordId')}  {name}  {item.get('role')}  {text}{suffix}")
        if not data.get("complete"):
            lines.append(f"More: /bookmark list --cursor {data.get('next')}")
        if not lines:
            lines.append("No bookmarks")
    elif op == "show":
        record = data.get("record")
        if not isinstance(record, dict):
            record = {}
        name = bookmark.get("name")
        lines.append(f"{record.get('recordId')}  {name or '(unnamed)'}  {record.get('role')}")
        lines.append("--- text ---")
        lines.append(str(record.get("text", "")))
        if not data.get("textComplete"):
            lines.append(f"More: /bookmark show {record.get('recordId')} {data.get('nextText')}")
        previous = data.get("previous")
        following = data.get("next")
        if isinstance(previous, dict):
            lines.append(f"prev: {previous.get('recordId')}  {previous.get('text')}")
        if isinstance(following, dict):
            lines.append(f"next: {following.get('recordId')}  {following.get('text')}")
    elif op == "set":
        lines.append(f"{bookmark.get('recordId')}  {bookmark.get('name') or '(unnamed)'}")
    elif op == "remove":
        lines.append(f"Removed {data.get('recordId')}")
    return "\n".join(lines)
