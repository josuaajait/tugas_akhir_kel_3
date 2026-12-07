
import csv
import json
import shutil
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import prepare_independent_review_v4 as generator
import verify_independent_review_v4 as verifier

from validate_annotations import sha256, load_json


class IndependentReviewV4Tests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        temporary = tempfile.TemporaryDirectory()

        cls.addClassCleanup(temporary.cleanup)

        cls.root = Path(temporary.name)

        cls.source = cls.root / "original"

        with patch.object(
            generator, "OUTPUT", cls.source
        ):

            generator.run()

    def setUp(self):

        temporary = tempfile.TemporaryDirectory()

        self.addCleanup(temporary.cleanup)

        self.output = Path(
            temporary.name
        ) / "output"

        shutil.copytree(
            self.source,
            self.output
        )

        self.packet = self.output / "packet"

        self.manifest_path = (
            self.output / "private-manifest.json"
        )

    def save_json(self, path, data):

        path.write_text(
            json.dumps(data, indent=2) + "\n",
            encoding="utf-8",
            newline="\n"
        )

    def rebuild_test_checksums(self):

        checksums = {
            path.relative_to(self.packet).as_posix():
                sha256(path)
            for path in self.packet.rglob("*")
            if path.is_file()
            and path.name != "SHA256SUMS.json"
        }

        self.save_json(
            self.packet / "SHA256SUMS.json",
            checksums
        )

        archive = Path(
            shutil.make_archive(
                str(self.output / "review-packet-v4"),
                "zip",
                root_dir=self.packet
            )
        )

        manifest = load_json(self.manifest_path)

        manifest["packet_checksums"] = checksums

        manifest["archive_sha256"] = sha256(archive)

        self.save_json(
            self.manifest_path,
            manifest
        )

    def test_01_valid_packet(self):

        result = verifier.verify(self.output)

        self.assertEqual(
            result["case_count"], 45
        )

        self.assertEqual(
            result["pair_count"], 990
        )

        self.assertEqual(
            result["file_count"], 140
        )

    def test_02_modified_rubric_rejected(self):

        path = (
            self.packet / "rubrik-laravel-12-v4.md"
        )

        with path.open("ab") as file:

            file.write(b"\nModified rubric\n")

        self.rebuild_test_checksums()

        with self.assertRaises(ValueError):

            verifier.verify(self.output)

    def test_03_private_metadata_rejected(self):

        self.save_json(
            self.packet / "private-case-map.json",
            {"private": True}
        )

        self.rebuild_test_checksums()

        with self.assertRaises(ValueError):

            verifier.verify(self.output)

    def test_04_prefilled_annotation_rejected(self):

        path = self.packet / "labels.csv"

        with path.open(
            encoding="utf-8-sig",
            newline=""
        ) as file:

            rows = list(csv.DictReader(file))

        rows[0]["label"] = "COMPLIANT"

        with path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=generator.FIELDS
            )

            writer.writeheader()
            writer.writerows(rows)

        self.rebuild_test_checksums()

        with self.assertRaises(ValueError):

            verifier.verify(self.output)

    def test_05_duplicate_mapping_rejected(self):

        manifest = load_json(self.manifest_path)

        manifest["mapping"][0] = dict(
            manifest["mapping"][1]
        )

        self.save_json(
            self.manifest_path,
            manifest
        )

        with self.assertRaises(ValueError):

            verifier.verify(self.output)

    def test_06_modified_tool_evidence_rejected(self):

        path = (
            self.packet / "cases"
            / "REV-001"
            / "tool-evidence.json"
        )

        evidence = load_json(path)

        evidence["php_lint"]["exit_code"] = 999

        self.save_json(path, evidence)

        self.rebuild_test_checksums()

        with self.assertRaises(ValueError):

            verifier.verify(self.output)

    def test_07_archive_tampering_rejected(self):

        archive = (
            self.output / "review-packet-v4.zip"
        )

        with archive.open("ab") as file:

            file.write(b"modified archive")

        with self.assertRaises(ValueError):

            verifier.verify(self.output)

    def test_08_leakage_detection(self):

        path = self.output / "example.php"

        path.write_text(
            "<?php\n// mutation target SYN-001\n",
            encoding="utf-8"
        )

        flags = verifier.scan_case(
            path, "REV-001"
        )

        self.assertEqual(len(flags), 1)

        self.assertEqual(
            flags[0]["line"], 2
        )

    def test_09_overwrite_protection(self):

        before = {
            path.relative_to(self.output).as_posix():
                sha256(path)
            for path in self.output.rglob("*")
            if path.is_file()
        }

        with patch.object(
            generator, "OUTPUT", self.output
        ):

            with self.assertRaises(ValueError):

                generator.run()

        after = {
            path.relative_to(self.output).as_posix():
                sha256(path)
            for path in self.output.rglob("*")
            if path.is_file()
        }

        self.assertEqual(before, after)


if __name__ == "__main__":

    unittest.main(verbosity=2)