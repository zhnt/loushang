"""Deterministic model intent and effects, independent of the client driver."""

import json
from collections import Counter
from time import perf_counter

PROMPTS = ("Check sample", "Which entry", "Which result")
REPLIES = ("Sample checked", "sample entry", "Check recorded")
COMMAND = "grep -q 'return 2' sample.py && echo checked >> checks.txt && cat checks.txt"
EDITED = b"def run():\n    return 2\n"


class Sample:
    def __init__(self, root, approve):
        self.root, self.approve = root, approve
        self.effect = root / "checks.txt"
        manifest, self.target = root / "pyproject.toml", root / "sample.py"
        manifest.write_text('[project.scripts]\nexample = "sample:run"\n')
        self.target.write_bytes(EDITED.replace(b"2", b"1"))
        self.actions = [
            ("read", {"path": str(manifest)}),
            ("grep", {"path": str(root), "pattern": "def run"}),
            (
                "edit",
                {
                    "path": str(self.target),
                    "edits": [{"oldText": "return 1", "newText": "return 2"}],
                },
            ),
            ("bash", {"cwd": str(root), "command": COMMAND, "timeout": 10}),
        ]
        self.calls, self.answers, self.decisions = [], [], []
        self.counts = Counter()
        self.times = []
        self.start = perf_counter()
        self.start_turn = False
        self.listeners = set()

    def observe(self):
        if self.start_turn and "first_ms" not in self.counts:
            self.counts["first_ms"] = round(1000 * (perf_counter() - self.start))

    def mark(self, stage):
        now = perf_counter()
        if isinstance(stage, int):
            assert "first_ms" in self.counts
        self.times.append((stage, round(1000 * (now - self.start)), dict(self.counts)))
        self.counts.clear()
        self.start = now

    def check_approval(self, text):
        action, risk, arguments = text.split("\n", 2)
        self.check_request(action, risk, json.loads(arguments))

    def check_request(self, action, risk, arguments):
        assert not self.decisions and risk
        assert action == COMMAND and risk == "Tool bash requires approval"
        assert arguments == self.actions[-1][1], sorted(arguments)
        assert self.target.read_bytes() == EDITED and not self.effect.exists()
        self.decisions.append(self.approve)

    async def model(self, request, prepared):
        prepared.payload_for_transport()
        self.counts["model"] += 1
        latest = request.context.messages[-1]
        if latest.role == "user":
            assert not self.calls or len(self.calls) == len(self.actions)
        else:
            assert latest.role == "toolResult"
            assert latest.tool_name == self.calls[-1]
            assert latest.is_error == (latest.tool_name == "bash" and not self.approve)
        yield {
            "type": "response_start",
            "response_id": f"fixture-{len(self.calls)}-{len(self.answers)}",
        }
        if len(self.calls) < len(self.actions):
            name, args = self.actions[len(self.calls)]
            assert name in {tool.name for tool in request.context.tools or ()}
            self.calls.append(name)
            yield {"type": "tool_call_start", "id": f"call-{name}", "name": name}
            yield {"type": "tool_call_args_delta", "delta": json.dumps(args)}
            yield {"type": "tool_call_done"}
            yield {"type": "stop_reason", "stop_reason": "toolUse"}
        else:
            answer = REPLIES[len(self.answers)]
            self.answers.append(answer)
            yield {"type": "text_delta", "text": answer}
            yield {"type": "stop_reason", "stop_reason": "stop"}
        yield {"type": "response_done"}

    def verify(self, session):
        assert self.decisions == [self.approve]
        assert self.target.read_bytes() == EDITED
        if self.approve:
            assert self.effect.read_bytes() == b"checked\n"
        else:
            assert not self.effect.exists()
        assert tuple(self.answers) == REPLIES
        expected = [name for name, _ in self.actions]
        assert self.calls == expected
        results = [m for m in session.messages if m.role == "toolResult"]
        assert [m.tool_name for m in results] == expected
        assert [m.tool_call_id for m in results] == [
            "call-" + name for name in expected
        ]
        texts = [
            "".join(getattr(part, "text", "") for part in m.content) for m in results
        ]
        assert "sample:run" in texts[0] and "def run" in texts[1]
        assert results[-1].is_error != self.approve
        if self.approve:
            assert "checked" in texts[-1]
            assert results[-1].details["exit_code"] == 0
        history = []
        for msg in session.messages:
            if msg.role in {"assistant", "user"}:
                text = (
                    msg.content
                    if isinstance(msg.content, str)
                    else "".join(getattr(p, "text", "") for p in msg.content)
                )
                if text:
                    history.append(text)
        assert history == [
            text for pair in zip(PROMPTS, REPLIES, strict=True) for text in pair
        ], len(history)
