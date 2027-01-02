"""Check the actual Rust client's published values independently of React."""

import asyncio
import json
import os

from .sample import PROMPTS, REPLIES


async def drive(sample, root, mux, member, session):
    child = await asyncio.create_subprocess_exec(
        os.environ["LOUSHANG_ENTRY_PROBE"],
        str(root),
        mux,
        session,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=2**20,
    )

    async def send(**value):
        child.stdin.write(json.dumps(value).encode() + b"\n")
        await child.stdin.drain()

    async def read():
        line = await child.stdout.readline()
        assert line, (sample.times, sample.counts)
        return json.loads(line)

    try:
        initial = (await read())["initial"]
        space = initial["muxSpace"]
        assert space["name"] == mux
        (current,) = space["members"]
        assert (
            current["memberId"] == member and current["session"]["sessionId"] == session
        )
        sample.mark("open")
        await asyncio.sleep(0.5)
        sample.mark("idle")
        sample.start_turn = True
        receipts = []
        answered_id = None
        for index, prompt in enumerate(PROMPTS):
            await send(op="submit", id=f"entry-{index}", text=prompt)
            projected = False
            while (
                not projected
                or receipts.count("submitted") != index + 1
                or "answered" not in receipts
            ):
                message = await read()
                if "ack" in message:
                    receipts.append(message["ack"])
                    sample.counts[message["ack"]] += 1
                    continue
                update = message["round"]
                sample.counts["rounds"] += 1
                assert update["muxSpaceId"] == space["muxSpaceId"]
                for field in ("connectionEpoch", "serviceInstanceId"):
                    assert update[field] == initial[field]
                (view,) = update["sessions"]
                source = view["source"]["source"]
                assert source["identity"] == current["session"]
                if view.get("pendingApprovals"):
                    (approval,) = view["pendingApprovals"]
                    assert approval["interactionId"]
                    if answered_id is None:
                        answered_id = approval["interactionId"]
                        sample.check_approval(approval["text"])
                        await send(
                            op="approve" if sample.approve else "deny",
                            id=approval["interactionId"],
                        )
                    else:
                        assert approval["interactionId"] == answered_id
                rows = [row.get("text") for row in source["records"]]
                if (
                    view["source"]["observation"]["status"] == "succeeded"
                    and not view["executions"].get("active")
                    and prompt in rows
                ):
                    assert rows.count(prompt) == rows.count(REPLIES[index]) == 1
                    projected = True
            sample.mark(index)
        assert receipts.count("answered") == 1
    finally:
        child.stdin.close()
        try:
            async with asyncio.timeout(10):
                await child.communicate()
        except TimeoutError:
            child.kill()
            await child.wait()
            raise
    assert child.returncode == 0
