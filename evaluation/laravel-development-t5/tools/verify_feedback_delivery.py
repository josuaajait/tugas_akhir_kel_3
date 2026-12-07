
import hashlib

from audit_feedback_baseline import (
    ROOT,
    EVIDENCE,
    load_events,
    load_json,
    require,
    sha256
)

from critic_agent.laravel_profile import (
    revision_prompt_laravel
)


RUNS = {
    "products": (
        ROOT / "runs"
        / "20261204T081134Z_loop_3f500b32b77d48dcb4f44f2c4b8f281e"
    ),
    "books": (
        ROOT / "runs"
        / "20261204T083143Z_loop_5213303ac273492690a18055b01438b5"
    ),
    "inventory_items": (
        ROOT / "runs"
        / "20261204T084308Z_loop_c6ed6419f2334394b6ff23b987e3745c"
    ),
    "notes": (
        ROOT / "runs"
        / "20261204T085356Z_interactive_ab1e4fca5bc74d01a67c57b441bbc0ff"
        / "runs"
        / "20261204T085513Z_loop_2819430d58b446848fe56dbb069739ce"
    )
}


def verify_event(event):

    resource = event["resource"]
    iteration = event["iteration"]

    run = RUNS[resource]

    require(
        run.is_dir(),
        f"Original run archive missing: {run}"
    )

    source = run / "attempts" / str(iteration)

    following = (
        run / "attempts" / str(iteration + 1)
    )

    portable = EVIDENCE / resource

    original_feedback_path = source / "feedback.json"

    archived_feedback = load_json(
        original_feedback_path
    )

    require(
        archived_feedback == event["feedback"],
        f"Original feedback mismatch: {resource}/{iteration}"
    )

    require(
        sha256(original_feedback_path)
        == sha256(
            portable / "attempts"
            / str(iteration) / "feedback.json"
        ),
        f"Feedback fingerprint mismatch: {resource}/{iteration}"
    )

    spec = load_json(run / "spec.json")

    require(
        spec == load_json(portable / "spec.json"),
        f"Specification mismatch: {resource}"
    )

    previous_output = (
        source / "response.txt"
    ).read_bytes().decode("utf-8")

    prompt_path = following / "prompt.txt"

    actual_bytes = prompt_path.read_bytes()

    actual_prompt = actual_bytes.decode("utf-8")

    reconstructed = revision_prompt_laravel(
        spec,
        previous_output,
        archived_feedback
    )

    require(
        reconstructed == actual_prompt,
        f"Revision prompt mismatch: {resource}/{iteration}"
    )

    actual_hash = hashlib.sha256(
        actual_bytes
    ).hexdigest()

    result = load_json(
        following / "result.json"
    )

    portable_result = load_json(
        portable / "attempts"
        / str(iteration + 1)
        / "result.json"
    )

    require(
        result == portable_result,
        f"Revision result mismatch: {resource}/{iteration}"
    )

    require(
        result["prompt_sha256"] == actual_hash,
        f"Revision prompt checksum mismatch: {resource}/{iteration}"
    )

    require(
        result.get("model_called") is True,
        f"Model call not recorded: {resource}/{iteration}"
    )

    request = result.get("model_request", {})

    transport = (
        request.get("transport_attempts") or []
    )

    transport_success = any(
        attempt.get("outcome") == "ok"
        for attempt in transport
    )

    return {
        "resource": resource,
        "source_iteration": iteration,
        "revision_iteration": iteration + 1,
        "available_findings": len(event["findings"]),
        "included_findings": len(
            archived_feedback["findings"]
        ),
        "prompt_bytes": len(actual_bytes),
        "prompt_sha256": actual_hash,
        "prompt_match": True,
        "model_called": True,
        "transport_success": transport_success
    }


def main():

    events = load_events()

    tracked_paths = set()

    for event in events:

        iteration = event["iteration"]

        run = RUNS[event["resource"]]

        source = (
            run / "attempts" / str(iteration)
        )

        following = (
            run / "attempts" / str(iteration + 1)
        )

        tracked_paths.update([
            run / "spec.json",
            source / "feedback.json",
            source / "response.txt",
            following / "prompt.txt",
            following / "result.json"
        ])

    tracked_paths.update(
        path
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    )

    original_hashes = {
        path: sha256(path)
        for path in tracked_paths
    }

    results = []

    print()
    print("=" * 80)
    print("T5 ARCHIVED FEEDBACK DELIVERY VERIFICATION")
    print("=" * 80)

    for event in events:

        result = verify_event(event)

        results.append(result)

        print(
            f"{result['resource']}/"
            f"{result['source_iteration']} -> "
            f"revision {result['revision_iteration']}: "
            f"feedback="
            f"{result['included_findings']}/"
            f"{result['available_findings']}, "
            f"prompt_bytes={result['prompt_bytes']}, "
            f"prompt_match=PASS, "
            f"transport_ok={result['transport_success']}"
        )

    require(
        len(results) == 10,
        "Unexpected feedback event count."
    )

    require(
        sum(
            row["included_findings"]
            for row in results
        ) == 41,
        "Unexpected delivered finding count."
    )

    require(
        sum(
            row["available_findings"]
            for row in results
        ) == 108,
        "Unexpected eligible finding count."
    )

    for path, expected in original_hashes.items():

        require(
            sha256(path) == expected,
            f"Original evidence modified: {path}"
        )

    successful_transports = sum(
        row["transport_success"]
        for row in results
    )

    prompt_sizes = [
        row["prompt_bytes"]
        for row in results
    ]

    print()
    print("=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)

    print("Feedback events:", len(results))
    print("Prompt reconstruction: 10/10 PASS")
    print("Prompt checksum verification: 10/10 PASS")
    print("Recorded model calls: 10/10")

    print(
        "Recorded successful transports:",
        f"{successful_transports}/10"
    )

    print("Eligible findings: 108")
    print("Findings embedded in prompts: 41")
    print("Findings omitted from prompts: 67")

    print(
        "Mean revision prompt bytes:",
        round(
            sum(prompt_sizes) / len(prompt_sizes),
            2
        )
    )

    print(
        "Maximum revision prompt bytes:",
        max(prompt_sizes)
    )

    print("Original evidence modified: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Independent server receipt verified: NO")
    print("Model comprehension verified: NO")
    print("Archived prompt verification: PASS")


if __name__ == "__main__":

    try:

        main()

    except (OSError, ValueError, KeyError) as error:

        raise SystemExit(
            f"Feedback verification failed: {error}"
        ) from None
