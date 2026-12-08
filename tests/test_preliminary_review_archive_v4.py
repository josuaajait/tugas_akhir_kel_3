
import hashlib
import json
import sys
import tempfile
import unittest
import warnings
import zipfile

from pathlib import Path
from unittest.mock import patch


TOOLS = (
    Path(__file__).resolve().parents[1]
    / "corpora/laravel-12-v1-development/tools"
)

sys.path.insert(0, str(TOOLS))

import archive_preliminary_review_v4 as archiver


class PreliminaryArchiveTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)
        self.output = self.root / "archive-output"
        self.archive = self.root / "fixture.zip"

        self.source_name = "evidence/sample.json"
        self.source_data = b'{"fixture": true}\n'

        self.source = self.root / self.source_name
        self.source.parent.mkdir()
        self.source.write_bytes(self.source_data)

        self.sources = {
            self.source_name: {
                "sha256": hashlib.sha256(
                    self.source_data
                ).hexdigest(),
                "size_bytes": len(self.source_data),
            }
        }

        self.manifest = {
            "ground_truth_finalized": False,
            "files": self.sources,
        }

        self.locked = {
            "count": 990,
            "decisions": {
                "ACCEPT": 984,
                "REVISE": 6,
            },
            "distribution": {
                "COMPLIANT": 855,
                "VIOLATED": 62,
                "NOT_APPLICABLE": 53,
                "UNDETERMINED": 20,
            },
        }

    def make_archive(
        self,
        data=None,
        manifest=None,
        include_source=True,
        duplicate=False,
    ):
        if data is None:
            data = self.source_data

        if manifest is None:
            manifest = self.manifest

        with zipfile.ZipFile(
            self.archive,
            "w",
            compression=zipfile.ZIP_DEFLATED,
        ) as archive:

            if include_source:
                archive.writestr(
                    self.source_name,
                    data,
                )

            archive.writestr(
                archiver.MANIFEST_NAME,
                json.dumps(manifest),
            )

            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter(
                        "ignore",
                        UserWarning,
                    )

                    archive.writestr(
                        self.source_name,
                        data,
                    )

    def test_valid_archive(self):
        self.make_archive()

        result = archiver.verify_archive(
            self.archive
        )

        self.assertEqual(
            result,
            self.manifest,
        )

    def test_modified_content_rejected(self):
        self.make_archive(
            data=b'{"fixture": false}\n'
        )

        with self.assertRaisesRegex(
            ValueError,
            "Archived checksum mismatch",
        ):
            archiver.verify_archive(
                self.archive
            )

    def test_duplicate_members_rejected(self):
        self.make_archive(duplicate=True)

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate archive members",
        ):
            archiver.verify_archive(
                self.archive
            )

    def test_missing_member_rejected(self):
        self.make_archive(
            include_source=False
        )

        with self.assertRaisesRegex(
            ValueError,
            "Archive member mismatch",
        ):
            archiver.verify_archive(
                self.archive
            )

    def test_incorrect_size_rejected(self):
        self.sources[
            self.source_name
        ]["size_bytes"] += 1

        self.make_archive()

        with self.assertRaisesRegex(
            ValueError,
            "Archived size mismatch",
        ):
            archiver.verify_archive(
                self.archive
            )

    def test_final_ground_truth_claim_rejected(self):
        self.manifest[
            "ground_truth_finalized"
        ] = True

        self.make_archive()

        with self.assertRaisesRegex(
            ValueError,
            "Invalid archive ground truth status",
        ):
            archiver.verify_archive(
                self.archive
            )

    def test_archive_creation(self):
        before = self.source.read_bytes()

        with patch.multiple(
            archiver,
            REPO=self.root,
            OUTPUT=self.output,
        ), patch.object(
            archiver,
            "verify_final_review",
            return_value=self.locked,
        ), patch.object(
            archiver,
            "collect_sources",
            return_value=self.sources,
        ), patch.object(
            archiver,
            "git_command",
            side_effect=[
                "44fecce",
                "test-branch",
            ],
        ):
            manifest, digest = (
                archiver.create_archive()
            )

        archive_path = (
            self.output
            / archiver.ARCHIVE_NAME
        )

        self.assertTrue(
            archive_path.is_file()
        )

        self.assertEqual(
            digest,
            archiver.sha256(archive_path),
        )

        self.assertEqual(
            archiver.verify_archive(
                archive_path
            ),
            manifest,
        )

        self.assertEqual(
            manifest["count"],
            990,
        )

        self.assertEqual(
            manifest["file_count"],
            1,
        )

        self.assertFalse(
            manifest["ground_truth_finalized"]
        )

        self.assertFalse(
            manifest["authorized_for_blind_review"]
        )

        self.assertEqual(
            before,
            self.source.read_bytes(),
        )

        checksum_file = (
            self.output
            / "SHA256SUMS.txt"
        )

        self.assertEqual(
            checksum_file.read_text(
                encoding="utf-8"
            ).strip(),
            f"{digest}  {archiver.ARCHIVE_NAME}",
        )

        external_manifest = (
            self.output
            / archiver.MANIFEST_NAME
        )

        self.assertEqual(
            archiver.load_json(
                external_manifest
            ),
            manifest,
        )

    def test_archive_overwrite_rejected(self):
        self.output.mkdir()

        marker = self.output / "existing.txt"

        marker.write_text(
            "Preserve existing evidence",
            encoding="utf-8",
        )

        with patch.object(
            archiver,
            "OUTPUT",
            self.output,
        ):
            with self.assertRaisesRegex(
                ValueError,
                "Evidence archive already exists",
            ):
                archiver.create_archive()

        self.assertEqual(
            marker.read_text(
                encoding="utf-8"
            ),
            "Preserve existing evidence",
        )

    def test_source_changes_abort_archive(self):
        changed_sources = {
            self.source_name: {
                "sha256": "0" * 64,
                "size_bytes": len(
                    self.source_data
                ),
            }
        }

        with patch.multiple(
            archiver,
            REPO=self.root,
            OUTPUT=self.output,
        ), patch.object(
            archiver,
            "verify_final_review",
            return_value=self.locked,
        ), patch.object(
            archiver,
            "collect_sources",
            side_effect=[
                self.sources,
                changed_sources,
            ],
        ), patch.object(
            archiver,
            "git_command",
            side_effect=[
                "44fecce",
                "test-branch",
            ],
        ):
            with self.assertRaisesRegex(
                ValueError,
                "Source files changed during archiving",
            ):
                archiver.create_archive()

        self.assertFalse(
            self.output.exists()
        )


if __name__ == "__main__":
    unittest.main()