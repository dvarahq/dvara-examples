"""Asks the agent one thing and prints what it did. Run it with: docker compose run --rm ask "your question"

Only the Python standard library. It uses AgentRun's REST API: it starts a run, follows it, puts any question the agent
asks to you, and prints the answer.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("AGENT_RUN_URL", "http://agent-run:8080")
ENDED = ("SUCCEEDED", "FAILED", "CANCELLED")
SHOWN = {"TOOL_STARTED": "started", "TOOL_COMPLETED": "done", "TOOL_FAILED": "failed"}


def call(method, path, body=None, extra=None):
    headers = {"Authorization": "Bearer " + os.environ["CALLER_KEY_ME"], "Content-Type": "application/json"}
    headers.update(extra or {})
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as refused:
        sys.exit(f"AgentRun refused {method} {path}: {refused.code} {refused.read().decode(errors='replace')}")


def wait_until_ready(base, seconds=120):
    """AgentRun needs some seconds after `docker compose up` before it answers."""
    stop, told = time.monotonic() + seconds, False
    while True:
        try:
            with urllib.request.urlopen(base + "/actuator/health/readiness", timeout=5):
                return
        except OSError as problem:
            if time.monotonic() > stop:
                sys.exit(f"{base} is not ready ({problem}). Look at: docker compose logs")
        if not told:
            print("Waiting for AgentRun to be ready ...", flush=True)
            told = True
        time.sleep(1)


def answer_questions(run, seen):
    for question in call("GET", f"/api/v1/interactions?status=OPEN&runId={run}")["items"]:
        if question["id"] in seen:
            continue
        seen.add(question["id"])
        print("\nThe agent asks:", question["prompt"]["prompt"], flush=True)
        reply = input("Your answer: ").strip()
        call("POST", f"/api/v1/interactions/{question['id']}/response", {"answer": reply})


def main():
    prompt = " ".join(sys.argv[1:]).strip()
    if not prompt:
        sys.exit('Say what to ask, for example: docker compose run --rm ask "your question"')
    for base in [BASE, *os.environ.get("ALSO_WAIT_FOR", "").split()]:
        wait_until_ready(base)
    deployments = call("GET", "/api/v1/deployments")["items"]
    if not deployments:
        sys.exit("AgentRun serves no agent. Look at: docker compose logs agent-run")
    token = os.environ.get("DELEGATED_TOKEN")
    extra = {"X-Dvara-Delegated-Authorization": "Bearer " + token} if token else None
    run = call("POST", f"/api/v1/deployments/{deployments[0]['id']}/runs", {"input": {"prompt": prompt}}, extra)["id"]
    print("Run", run, flush=True)
    seen, shown = set(), 0
    while True:
        view = call("GET", f"/api/v1/runs/{run}")
        events = call("GET", f"/api/v1/runs/{run}/events?limit=200")["items"]
        for event in events[shown:]:
            if event["type"] in SHOWN:
                print(" ", (event.get("payload") or {}).get("name", "tool"), SHOWN[event["type"]], flush=True)
        shown = len(events)
        if view["lifecycle"] in ENDED:
            break
        answer_questions(run, seen)
        time.sleep(0.5)
    if view["lifecycle"] != "SUCCEEDED":
        sys.exit(f"The run ended {view['lifecycle']}: {json.dumps(events[-1].get('payload'))}")
    print("\n" + events[-1]["payload"]["output"]["content"])


if __name__ == "__main__":
    main()
