
import argparse
import json
import tempfile

from pathlib import Path

from critic_agent.laravel_profile import (
    ANALYZERS, profile_manifest
)

from critic_agent.static import StaticEnvironmentError
from critic_agent.sandbox import SandboxError
from critic_agent.pint import PintRunner

from validate_annotations import require, sha256

from component_evaluator_v4 import (
    normalize_predictions
)


PROFILE = "laravel-12-v3"

STRUCTURE_RULES = {
    f"LV-S{number:02d}"
    for number in range(1, 8)
}

BODY_RULES = {
    "LV-V01",
    "LV-V04",
    "LV-I01",
    "LV-I02",
    "LV-E01",
    "LV-E02",
    "LV-E03",
    "LV-R01",
    "LV-R02",
    "LV-R03"
}

CONDITIONAL_RULES = {
    "LV-V02",
    "LV-V03",
    "LV-V05",
    "LV-G05"
}


def infer_checked_rules(result):
    """Conservative coverage mapping for the v3 detector."""

    require(
        result["ruleset"] == PROFILE,
        "Unexpected detector profile."
    )

    findings = {
        finding["check"]
        for finding in result["findings"]
    }

    if "LV-S01" in findings:
        return {"LV-S01"}

    checked = {
        "LV-S01",
        "LV-S02",
        "LV-S03"
    }

    if "LV-S03" not in findings:

        checked.update({
            "LV-S04",
            "LV-S06"
        })

        if "LV-S04" not in findings:

            checked.update({
                "LV-S05",
                "LV-S07"
            })

    if result["structure_ok"]:

        checked.update(STRUCTURE_RULES)
        checked.update(BODY_RULES)

    # Conditional rule completion is not established
    # by the existing v3 result interface.

    return checked


def run_detector(
    case_id,
    controller,
    specification,
    *,
    php="php",
    pint_runner=None
):

    controller = Path(controller)
    specification = Path(specification)

    controller_hash = sha256(controller)
    specification_hash = sha256(specification)

    code = controller.read_bytes().decode("utf-8")

    spec = json.loads(
        specification.read_text(
            encoding="utf-8-sig"
        )
    )

    static_result = None
    static_error = None
    pint_result = None
    checked = set()

    try:

        static_result = ANALYZERS[PROFILE](
            code,
            spec,
            php
        )

        checked = infer_checked_rules(
            static_result
        )

    except StaticEnvironmentError as error:

        static_error = str(error)

    if pint_runner is not None and static_result:

        syntax_invalid = any(
            finding["check"] == "LV-S01"
            for finding in static_result["findings"]
        )

        if not syntax_invalid:

            try:

                pint_result = pint_runner.check(
                    controller,
                    spec["controller"]
                )

            except (SandboxError, OSError) as error:

                pint_result = {
                    "status": "ERROR",
                    "reason": str(error)
                }

    predictions = normalize_predictions(
        case_id,
        static_result,
        pint_result,
        expected_profile=PROFILE,
        checked_rules=checked,
        static_error=static_error
    )

    require(
        sha256(controller) == controller_hash
        and sha256(specification) == specification_hash,
        "Detector input was modified."
    )

    return {
        "case_id": case_id,
        "profile": PROFILE,
        "profile_manifest": profile_manifest(PROFILE),
        "controller_sha256": controller_hash,
        "spec_sha256": specification_hash,
        "coverage_method": "CONSERVATIVE_V3_ADAPTER",
        "checked_rules": sorted(checked),
        "static_result": static_result,
        "static_error": static_error,
        "pint_result": pint_result,
        "predictions": predictions,
        "candidate_execution": False,
        "dynamic_tests_executed": False,
        "reference_labels_used": False
    }


def smoke_test(php="php", enable_pint=False):

    # A new synthetic fixture, outside the T3 corpus.

    specification = {
        "spec_id": "widgets_smoke",
        "spec_version": "1.0",
        "resource": "widgets",
        "model": "Widget",
        "controller": "WidgetController",
        "fields": [
            {
                "name": "name",
                "type": "string",
                "rules": [
                    "required",
                    "string",
                    "max:100"
                ]
            }
        ],
        "operations": {
            "index": {
                "success_status": 200
            },
            "store": {
                "success_status": 201,
                "validation_error_status": 422
            },
            "show": {
                "success_status": 200,
                "not_found_status": 404
            },
            "update": {
                "success_status": 200,
                "validation_error_status": 422,
                "not_found_status": 404
            },
            "destroy": {
                "success_status": 204,
                "not_found_status": 404
            }
        }
    }

    code = """<?php

namespace App\\Http\\Controllers;

class WidgetController
{
    public function index()
    {
        return response()->json([], 200);
    }
}
"""

    with tempfile.TemporaryDirectory() as temporary:

        root = Path(temporary)

        controller = root / "WidgetController.php"
        spec = root / "spec.json"

        controller.write_bytes(
            code.encode("utf-8")
        )

        spec.write_text(
            json.dumps(specification, indent=2),
            encoding="utf-8"
        )

        runner = (
            PintRunner(output_root=root / "pint")
            if enable_pint else None
        )

        result = run_detector(
            "SMOKE-001",
            controller,
            spec,
            php=php,
            pint_runner=runner
        )

        indexed = {
            row["rule_id"]: row["status"]
            for row in result["predictions"]
        }

        require(
            result["static_error"] is None,
            "PHP smoke test failed."
        )

        require(
            indexed["LV-S01"] == "COMPLIANT",
            "Unexpected syntax result."
        )

        require(
            indexed["LV-S04"] == "VIOLATED",
            "Missing method violation not detected."
        )

        require(
            indexed["LV-R01"] == "NOT_EVALUATED",
            "Skipped response check misclassified."
        )

        require(
            len(indexed) == 22,
            "Incomplete prediction matrix."
        )

        if enable_pint:

            require(
                indexed["LV-G01"] in {
                    "COMPLIANT",
                    "VIOLATED"
                },
                "Pint smoke test failed."
            )

        else:

            require(
                indexed["LV-G01"]
                == "NOT_EVALUATED",
                "Unexpected Pint execution."
            )

        print("Detector smoke test: PASS")
        print("Profile:", result["profile"])
        print("Rules:", len(indexed))
        print("LV-S01:", indexed["LV-S01"])
        print("LV-S04:", indexed["LV-S04"])
        print("LV-R01:", indexed["LV-R01"])
        print("LV-G01:", indexed["LV-G01"])
        print("Candidate execution: NO")
        print("Research corpus used: NO")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--php", default="php")

    parser.add_argument(
        "--pint",
        action="store_true"
    )

    args = parser.parse_args()

    smoke_test(
        args.php,
        args.pint
    )
