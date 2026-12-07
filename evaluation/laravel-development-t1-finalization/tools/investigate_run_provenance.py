
"""Investigasi fingerprint source historis T1 secara read-only."""

import hashlib
import json
import subprocess

from pathlib import Path
from collections import defaultdict


ROOT = Path(__file__).resolve().parents[3]

RUNS = {
    "products": (
        "runs/"
        "20261204T081134Z_loop_"
        "3f500b32b77d48dcb4f44f2c4b8f281e"
    ),
    "books": (
        "runs/"
        "20261204T083143Z_loop_"
        "5213303ac273492690a18055b01438b5"
    ),
    "inventory_items": (
        "runs/"
        "20261204T084308Z_loop_"
        "c6ed6419f2334394b6ff23b987e3745c"
    ),
    "notes": (
        "runs/"
        "20261204T085356Z_interactive_"
        "ab1e4fca5bc74d01a67c57b441bbc0ff/"
        "runs/"
        "20261204T085513Z_loop_"
        "2819430d58b446848fe56dbb069739ce"
    )
}

EXPECTED_PRODUCTS = (
    "7aebab274067f8cfefb99aead4aaa5a5e"
    "e2021ea063cf30f4529fd15fd5e18a4"
)

EXPECTED_OTHERS = (
    "da8cb84199501be8ad8fab7e8f46216b"
    "9d72060bb2ded7b9b2fda2fe7a8dd970"
)

REFERENCES = (
    "HEAD",
    "94a439e",
    "b354d1f",
    "c930c55",
    "af0c939",
    "2044f73",
    "stash@{0}",
    "stash@{0}^1",
    "stash@{0}^2"
)

BLOB_CACHE = {}


def require(condition, message):

    if not condition:

        raise ValueError(message)


def git(*arguments):

    result = subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        capture_output=True,
        check=False
    )

    if result.returncode != 0:

        raise RuntimeError(
            result.stderr.decode(
                "utf-8",
                errors="replace"
            )
        )

    return result.stdout


def git_text(*arguments):

    return git(*arguments).decode(
        "utf-8"
    ).strip()


def sha256(content):

    return hashlib.sha256(
        content
    ).hexdigest()


def normalized_digest(content):

    normalized = content.replace(
        b"\r\n",
        b"\n"
    )

    return sha256(normalized)


def provenance_hash(file_hashes):

    """Reproduce provenance._tree_hash."""

    digest = hashlib.sha256()

    # Original T1 runs were performed on Windows.
    ordered_paths = sorted(
        file_hashes,
        key=lambda path: path.casefold()
    )

    require(
        len({
            path.casefold()
            for path in ordered_paths
        }) == len(ordered_paths),
        "Ambiguous case-insensitive source paths."
    )

    for relative_path in ordered_paths:

        digest.update(
            relative_path.encode("utf-8")
            + b"\0"
        )

        digest.update(
            bytes.fromhex(
                file_hashes[relative_path]
            )
        )

    return digest.hexdigest()


def working_tree_snapshot():

    source = ROOT / "critic_agent"

    files = {}

    for path in source.glob("*.py"):

        require(
            path.is_file()
            and not path.is_symlink(),
            f"Invalid working source: {path}"
        )

        relative_path = path.relative_to(
            ROOT
        ).as_posix()

        files[relative_path] = (
            normalized_digest(
                path.read_bytes()
            )
        )

    require(
        bool(files),
        "No working source files found."
    )

    return files


def blob_digest(object_id):

    if object_id not in BLOB_CACHE:

        content = git(
            "cat-file",
            "blob",
            object_id
        )

        BLOB_CACHE[object_id] = (
            normalized_digest(content)
        )

    return BLOB_CACHE[object_id]


def git_snapshot(reference):

    raw = git(
        "ls-tree",
        "-r",
        "-z",
        reference,
        "--",
        "critic_agent/"
    )

    files = {}

    for entry in raw.split(b"\0"):

        if not entry:

            continue

        metadata, path_bytes = entry.split(
            b"\t",
            1
        )

        mode, object_type, object_id = (
            metadata.decode("ascii").split()
        )

        relative_path = path_bytes.decode(
            "utf-8"
        )

        path = Path(relative_path)

        if (
            path.parent.as_posix()
            != "critic_agent"
            or path.suffix != ".py"
        ):

            continue

        require(
            object_type == "blob"
            and mode in ("100644", "100755"),
            f"Unexpected source entry: {relative_path}"
        )

        files[relative_path] = blob_digest(
            object_id
        )

    return files


def load_run_manifests():

    manifests = {}

    for resource, relative_path in RUNS.items():

        path = (
            ROOT
            / relative_path
            / "run_manifest.json"
        )

        require(
            path.is_file(),
            f"Manifest missing: {resource}"
        )

        manifests[resource] = json.loads(
            path.read_text(
                encoding="utf-8-sig"
            )
        )

    return manifests


def compare_run_metadata(manifests):

    groups = defaultdict(list)

    for resource, manifest in manifests.items():

        provenance = manifest["provenance"]

        fingerprint = provenance[
            "prototype_source_sha256"
        ]

        expected = (
            EXPECTED_PRODUCTS
            if resource == "products"
            else EXPECTED_OTHERS
        )

        require(
            fingerprint == expected,
            f"Unexpected run fingerprint: {resource}"
        )

        groups[fingerprint].append(resource)

        print()
        print("Resource:", resource)
        print("Created at:", manifest["created_at"])
        print("Source fingerprint:", fingerprint)
        print("Status:", manifest["status"])
        print("Stop reason:", manifest["stop_reason"])
        print("Revision count:", manifest["revision_count"])
        print("Harness image:", manifest["image_id"])

    require(
        len(groups) == 2,
        "Unexpected historical fingerprint groups."
    )

    fields = {
        "Prototype version": lambda m: (
            m["prototype_version"]
        ),
        "Profile": lambda m: m["profile"],
        "Ruleset": lambda m: m["ruleset"],
        "Ruleset SHA256": lambda m: (
            m["ruleset_sha256"]
        ),
        "Pint table SHA256": lambda m: (
            m["pint_table_sha256"]
        ),
        "Pint image ID": lambda m: (
            m["pint_image_id"]
        ),
        "Model configuration": lambda m: (
            m["options"]
        ),
        "Model identity": lambda m: (
            m["provenance"]["model_identity"]
        ),
        "Feedback limit": lambda m: (
            m["feedback_limit"]
        ),
        "Maximum revisions": lambda m: (
            m["max_revisions"]
        ),
        "Model timeout": lambda m: (
            m["model_timeout_seconds"]
        ),
        "Environment": lambda m: (
            m["environment"]
        ),
        "Observed tool versions": lambda m: (
            m["provenance"]["tools"]
        ),
        "Observed hardware": lambda m: (
            m["provenance"]["hardware"]
        ),
        "Test timeout": lambda m: (
            m["provenance"]["tests"][
                "test_timeout_seconds"
            ]
        )
    }

    print()
    print("SHARED CONFIGURATION COMPARISON")

    for name, getter in fields.items():

        values = [
            getter(manifest)
            for manifest in manifests.values()
        ]

        same = all(
            value == values[0]
            for value in values
        )

        print(
            f"{name}:",
            "SAME" if same else "DIFFERENT"
        )

    return groups


def fingerprint_label(digest):

    if digest == EXPECTED_PRODUCTS:

        return "PRODUCTS_MATCH"

    if digest == EXPECTED_OTHERS:

        return "BOOKS_INVENTORY_NOTES_MATCH"

    return "NO_HISTORICAL_MATCH"


def compare_snapshots(first, second):

    added = sorted(
        set(second) - set(first)
    )

    removed = sorted(
        set(first) - set(second)
    )

    changed = sorted(
        path
        for path in set(first) & set(second)
        if first[path] != second[path]
    )

    return {
        "added": added,
        "removed": removed,
        "changed": changed
    }


def print_snapshot_difference(
    first_name,
    first,
    second_name,
    second
):

    result = compare_snapshots(
        first,
        second
    )

    print()
    print(f"{first_name} -> {second_name}")

    for category, paths in result.items():

        print(
            f"  {category}: {len(paths)}"
        )

        for path in paths:

            print("   ", path)


def scan_git_history():

    commits = git_text(
        "log",
        "--all",
        "--format=%H",
        "--",
        "critic_agent/"
    ).splitlines()

    matches = defaultdict(list)

    scanned = 0

    for commit in dict.fromkeys(commits):

        files = git_snapshot(commit)

        if not files:

            continue

        scanned += 1

        digest = provenance_hash(files)

        if digest in (
            EXPECTED_PRODUCTS,
            EXPECTED_OTHERS
        ):

            matches[digest].append(commit)

    return scanned, matches


def main():

    print("=" * 78)
    print("T1.3.1 - INVESTIGASI PROVENANCE HISTORIS")
    print("=" * 78)

    branch = git_text(
        "branch",
        "--show-current"
    )

    require(
        branch == "johannes-t1-finalization",
        "Unexpected active branch."
    )

    original_status = git(
        "status",
        "--porcelain",
        "-z"
    )

    print("Active branch:", branch)

    manifests = load_run_manifests()

    manifest_hashes = {
        resource: sha256(
            (
                ROOT
                / relative_path
                / "run_manifest.json"
            ).read_bytes()
        )
        for resource, relative_path in RUNS.items()
    }

    groups = compare_run_metadata(
        manifests
    )

    print()
    print("=" * 78)
    print("WORKING TREE AND GIT SNAPSHOTS")
    print("=" * 78)

    snapshots = {}

    snapshots["WORKING_TREE"] = (
        working_tree_snapshot()
    )

    for reference in REFERENCES:

        try:

            snapshots[reference] = (
                git_snapshot(reference)
            )

        except RuntimeError as error:

            print()
            print(
                "Snapshot unavailable:",
                reference
            )

            print(
                "Reason:",
                str(error).strip()
            )

    matches = defaultdict(list)

    for name, files in snapshots.items():

        if not files:

            continue

        digest = provenance_hash(files)

        label = fingerprint_label(digest)

        print()
        print("Snapshot:", name)
        print("Source files:", len(files))
        print("Source SHA256:", digest)
        print("Classification:", label)

        if label != "NO_HISTORICAL_MATCH":

            matches[digest].append(name)

    print()
    print("=" * 78)
    print("SOURCE SNAPSHOT DIFFERENCES")
    print("=" * 78)

    for first, second in (
        ("HEAD", "WORKING_TREE"),
        ("b354d1f", "HEAD"),
        ("c930c55", "b354d1f"),
        ("stash@{0}^1", "stash@{0}"),
        ("HEAD", "stash@{0}")
    ):

        if (
            first in snapshots
            and second in snapshots
        ):

            print_snapshot_difference(
                first,
                snapshots[first],
                second,
                snapshots[second]
            )

    print()
    print("=" * 78)
    print("GIT HISTORY FINGERPRINT SEARCH")
    print("=" * 78)

    scanned, historical_matches = (
        scan_git_history()
    )

    print("Commits scanned:", scanned)

    for digest, commits in (
        historical_matches.items()
    ):

        print()
        print("Historical SHA256:", digest)

        for commit in commits:

            print(
                "Matching commit:",
                commit
            )

    product_candidates = (
        matches.get(EXPECTED_PRODUCTS, [])
        + historical_matches.get(
            EXPECTED_PRODUCTS,
            []
        )
    )

    other_candidates = (
        matches.get(EXPECTED_OTHERS, [])
        + historical_matches.get(
            EXPECTED_OTHERS,
            []
        )
    )

    print()
    print("=" * 78)
    print("MATCHING HISTORICAL SNAPSHOTS")
    print("=" * 78)

    print(
        "Products candidates:",
        product_candidates
    )

    print(
        "Books, Inventory, Notes candidates:",
        other_candidates
    )

    if product_candidates and other_candidates:

        first = product_candidates[0]
        second = other_candidates[0]

        first_files = (
            snapshots[first]
            if first in snapshots
            else git_snapshot(first)
        )

        second_files = (
            snapshots[second]
            if second in snapshots
            else git_snapshot(second)
        )

        print_snapshot_difference(
            first,
            first_files,
            second,
            second_files
        )

        conclusion = (
            "BOTH_FINGERPRINTS_RECONSTRUCTED"
        )

    elif product_candidates:

        conclusion = (
            "PRODUCTS_FINGERPRINT_RECONSTRUCTED_ONLY"
        )

    elif other_candidates:

        conclusion = (
            "OTHER_RESOURCES_FINGERPRINT_RECONSTRUCTED_ONLY"
        )

    else:

        conclusion = (
            "NO_MATCHING_SNAPSHOT_FOUND"
        )

    for resource, relative_path in RUNS.items():

        current_hash = sha256(
            (
                ROOT
                / relative_path
                / "run_manifest.json"
            ).read_bytes()
        )

        require(
            current_hash
            == manifest_hashes[resource],
            f"Manifest changed: {resource}"
        )

    require(
        git("status", "--porcelain", "-z")
        == original_status,
        "Git working status changed."
    )

    print()
    print("=" * 78)
    print("INVESTIGATION SUMMARY")
    print("=" * 78)

    print("Historical runs:", len(manifests))
    print("Historical fingerprint groups:", len(groups))

    print(
        "Products fingerprint reconstructed:",
        "YES" if product_candidates else "NO"
    )

    print(
        "Other fingerprint reconstructed:",
        "YES" if other_candidates else "NO"
    )

    print(
        "CRLF normalized before hashing: YES"
    )

    print(
        "CRLF/LF-only explanation sufficient: NO"
    )

    print("Historical manifests modified: NO")
    print("Git working status changed: NO")
    print("Stash applied: NO")
    print("Branch switched: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")

    print("Reconstruction result:", conclusion)

    print(
        "Historical change cause proven: "
        "NOT AUTOMATICALLY ESTABLISHED"
    )

    print("Investigation completed: YES")


if __name__ == "__main__":

    main()
