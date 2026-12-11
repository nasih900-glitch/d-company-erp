import ast
import hashlib
import shutil
from pathlib import Path
import subprocess

import pytest

from scripts.verify_code26_regression_freeze import (
    _verify_public_checkout,
    CODE25_BASE,
    CODE30_1_BASE,
    CODE30_2_BASE,
    CODE30_2_FREEZE_CONTROL_PATHS,
    CODE30_3_BASE,
    CODE30_3_FREEZE_CONTROL_PATHS,
    CODE30_4_BASE,
    CODE30_4_BUILD40_BASE,
    CODE30_4_BUILD41_BASE,
    CODE30_4_BUILD42_BASE,
    CODE30_4_BUILD43_BASE,
    CODE30_4_BUILD44_BASE,
    CODE30_4_BUILD45_BASE,
    CODE30_4_BUILD46_BASE,
    CODE30_4_BUILD47_BASE,
    CODE30_4_BUILD48_BASE,
    CODE30_4_BUILD49_BASE,
    CODE30_4_BUILD50_BASE,
    CODE30_4_BUILD51_BASE,
    CODE30_4_BUILD52_BASE,
    CODE30_4_BUILD53_BASE,
    CODE30_4_BUILD54_BASE,
    CODE30_4_BUILD55_BASE,
    CODE30_4_BUILD56_BASE,
    CODE30_4_BUILD57_BASE,
    CODE30_4_BUILD58_BASE,
    CODE30_4_BUILD59_BASE,
    CODE30_4_BUILD60_BASE,
    CODE30_4_BUILD61_BASE,
    CODE30_4_BUILD62_BASE,
    CODE30_4_BUILD63_BASE,
    CODE30_4_BUILD64_BASE,
    CODE30_4_BUILD65_BASE,
    CODE30_4_BUILD66_BASE,
    CODE30_4_BUILD67_BASE,
    CODE30_4_BUILD68_BASE,
    CODE30_4_BUILD69_BASE,
    CODE30_4_BUILD70_BASE,
    CODE30_4_BUILD71_BASE,
    CODE30_4_BUILD72_BASE,
    CODE30_4_BUILD73_BASE,
    CODE30_4_BUILD74_BASE,
    CODE30_4_BUILD75_BASE,
    CODE30_4_BUILD76_BASE,
    CODE30_4_BUILD77_BASE,
    CODE30_4_BUILD78_BASE,
    CODE30_4_BUILD79_BASE,
    CODE30_4_BUILD80_BASE,
    CODE30_4_BUILD81_BASE,
    CODE30_4_BUILD82_BASE,
    CODE30_4_BUILD83_BASE,
    CODE30_4_BUILD84_BASE,
    CODE30_4_BUILD85_BASE,
    CODE30_4_BUILD86_BASE,
    CODE30_4_BUILD88_BASE,
    CODE30_4_BUILD89_BASE,
    CODE30_4_BUILD90_BASE,
    CODE30_4_BUILD90_PATCH_BASE,
    CODE30_4_BUILD91_BASE,
    CURRENT_CODE30_4_BUILD,
    CODE30_4_FREEZE_CONTROL_PATHS,
    RegressionFreezeError,
    REVIEWED_CODE29_2_PRODUCTION_PATHS,
    REVIEWED_CODE29_2_TEST_SHA256,
    REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256,
    REVIEWED_CODE30_1_DELETION_REPLAY_PRODUCTION_PATHS,
    REVIEWED_CODE30_1_DELETION_REPLAY_SHA256,
    REVIEWED_CODE30_1_FEATURE_SHA256,
    REVIEWED_CODE30_1_RELEASE_TEST_SHA256,
    REVIEWED_CODE30_1_PRODUCTION_PATHS,
    REVIEWED_CODE30_2_PRODUCTION_PATHS,
    REVIEWED_CODE30_2_SHA256,
    REVIEWED_CODE30_3_PRODUCTION_PATHS,
    REVIEWED_CODE30_3_SHA256,
    REVIEWED_CODE30_4_PRODUCTION_PATHS,
    REVIEWED_CODE30_4_HOTFIX_SHA256,
    REVIEWED_CODE30_4_BUILD41_SHA256,
    REVIEWED_CODE30_4_BUILD42_SHA256,
    REVIEWED_CODE30_4_BUILD43_SHA256,
    REVIEWED_CODE30_4_BUILD44_SHA256,
    REVIEWED_CODE30_4_BUILD45_SHA256,
    REVIEWED_CODE30_4_BUILD46_SHA256,
    REVIEWED_CODE30_4_BUILD47_SHA256,
    REVIEWED_CODE30_4_BUILD48_SHA256,
    REVIEWED_CODE30_4_BUILD49_SHA256,
    REVIEWED_CODE30_4_BUILD50_SHA256,
    REVIEWED_CODE30_4_BUILD51_SHA256,
    REVIEWED_CODE30_4_BUILD52_SHA256,
    REVIEWED_CODE30_4_BUILD53_SHA256,
    REVIEWED_CODE30_4_BUILD54_SHA256,
    REVIEWED_CODE30_4_BUILD55_SHA256,
    REVIEWED_CODE30_4_BUILD56_SHA256,
    REVIEWED_CODE30_4_BUILD57_SHA256,
    REVIEWED_CODE30_4_BUILD58_SHA256,
    REVIEWED_CODE30_4_BUILD59_SHA256,
    REVIEWED_CODE30_4_BUILD60_SHA256,
    REVIEWED_CODE30_4_BUILD61_SHA256,
    REVIEWED_CODE30_4_BUILD62_SHA256,
    REVIEWED_CODE30_4_BUILD63_SHA256,
    REVIEWED_CODE30_4_BUILD64_SHA256,
    REVIEWED_CODE30_4_BUILD65_SHA256,
    REVIEWED_CODE30_4_BUILD66_SHA256,
    REVIEWED_CODE30_4_BUILD67_SHA256,
    REVIEWED_CODE30_4_BUILD68_SHA256,
    REVIEWED_CODE30_4_BUILD69_SHA256,
    REVIEWED_CODE30_4_BUILD70_SHA256,
    REVIEWED_CODE30_4_BUILD71_SHA256,
    REVIEWED_CODE30_4_BUILD72_SHA256,
    REVIEWED_CODE30_4_BUILD73_SHA256,
    REVIEWED_CODE30_4_BUILD74_SHA256,
    REVIEWED_CODE30_4_BUILD75_SHA256,
    REVIEWED_CODE30_4_BUILD76_SHA256,
    REVIEWED_CODE30_4_BUILD77_SHA256,
    REVIEWED_CODE30_4_BUILD78_SHA256,
    REVIEWED_CODE30_4_BUILD79_SHA256,
    REVIEWED_CODE30_4_BUILD80_SHA256,
    REVIEWED_CODE30_4_BUILD81_SHA256,
    REVIEWED_CODE30_4_BUILD82_SHA256,
    REVIEWED_CODE30_4_BUILD83_SHA256,
    REVIEWED_CODE30_4_BUILD84_SHA256,
    REVIEWED_CODE30_4_BUILD85_SHA256,
    REVIEWED_CODE30_4_BUILD86_SHA256,
    REVIEWED_CODE30_4_BUILD88_SHA256,
    REVIEWED_CODE30_4_BUILD89_SHA256,
    REVIEWED_CODE30_4_BUILD90_SHA256,
    REVIEWED_CODE30_4_BUILD90_PATCH_SHA256,
    REVIEWED_CODE30_4_BUILD91_SHA256,
    REVIEWED_CODE30_4_BUILD91_PATCH_SHA256,
    REVIEWED_CODE30_4_SHA256,
    REVIEWED_POST_CODE30_3_MAINTENANCE_SHA256,
    REVIEWED_CODE30_PRODUCTION_PATHS,
    REVIEWED_CODE30_TEST_SHA256,
    REVIEWED_PACKAGING_TEST_SHA256,
    REVIEWED_PACKAGING_UI_PATHS,
    REVIEWED_PRICING_TEST_SHA256,
    REVIEWED_WEB_AUTH_PATHS,
    _disable_counts,
    _missing_ordered_lines,
    _normalise_release_identity,
    _normalise_pos_notice_dynamic_state_host,
    _normalise_audit_reader_locator,
    _normalise_android_release_pipeline,
    _normalise_realtime_api_mock,
    _verify_post_code30_3_maintenance_bytes,
    _verify_code30_4_exact_delta,
    verify_repository,
)


ROOT = Path(__file__).resolve().parents[1]

# Keep the negative identity fixture permanently outside the accepted release
# sequence. A real next build is not a valid "future" sentinel because it
# becomes normalisable as soon as that release is added.
UNKNOWN_RELEASE_IDENTITY = (
    'assertEquals(2_000_000_000, BuildConfig.VERSION_CODE)\n'
    '"3.1.99999"\n'
    'version_code = 2000000000\n'
)


def _git_object_bytes(ref: str, path: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout


def _reviewed_code30_point4_maps(source: bytes) -> dict[str, dict[str, str]]:
    tree = ast.parse(source.decode("utf-8"))
    maps: dict[str, dict[str, str]] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        if not target.id.startswith("REVIEWED_CODE30_4") or not isinstance(node.value, ast.Dict):
            continue
        value = ast.literal_eval(node.value)
        if isinstance(value, dict):
            maps[target.id] = value
    return maps


def _current_reviewed_sha256(path: str, fallback: str) -> str:
    if path in REVIEWED_CODE30_4_BUILD91_PATCH_SHA256:
        return REVIEWED_CODE30_4_BUILD91_PATCH_SHA256[path]
    if path in REVIEWED_CODE30_4_BUILD91_SHA256:
        return REVIEWED_CODE30_4_BUILD91_SHA256[path]
    if path in REVIEWED_CODE30_4_BUILD90_PATCH_SHA256:
        return REVIEWED_CODE30_4_BUILD90_PATCH_SHA256[path]
    if path in REVIEWED_CODE30_4_BUILD90_SHA256:
        return REVIEWED_CODE30_4_BUILD90_SHA256[path]
    if path in REVIEWED_CODE30_4_BUILD89_SHA256:
        return REVIEWED_CODE30_4_BUILD89_SHA256[path]
    return REVIEWED_CODE30_4_BUILD88_SHA256.get(path) or REVIEWED_CODE30_4_BUILD86_SHA256.get(path) or REVIEWED_CODE30_4_BUILD85_SHA256.get(path) or REVIEWED_CODE30_4_BUILD84_SHA256.get(path) or REVIEWED_CODE30_4_BUILD83_SHA256.get(path) or REVIEWED_CODE30_4_BUILD82_SHA256.get(path) or REVIEWED_CODE30_4_BUILD81_SHA256.get(path) or REVIEWED_CODE30_4_BUILD80_SHA256.get(path) or REVIEWED_CODE30_4_BUILD79_SHA256.get(path) or REVIEWED_CODE30_4_BUILD78_SHA256.get(path) or REVIEWED_CODE30_4_BUILD77_SHA256.get(path) or REVIEWED_CODE30_4_BUILD76_SHA256.get(path) or REVIEWED_CODE30_4_BUILD75_SHA256.get(path) or REVIEWED_CODE30_4_BUILD74_SHA256.get(path) or REVIEWED_CODE30_4_BUILD73_SHA256.get(path) or REVIEWED_CODE30_4_BUILD72_SHA256.get(path) or REVIEWED_CODE30_4_BUILD71_SHA256.get(path) or REVIEWED_CODE30_4_BUILD70_SHA256.get(path) or REVIEWED_CODE30_4_BUILD69_SHA256.get(path) or REVIEWED_CODE30_4_BUILD68_SHA256.get(path) or REVIEWED_CODE30_4_BUILD67_SHA256.get(path) or REVIEWED_CODE30_4_BUILD66_SHA256.get(path) or REVIEWED_CODE30_4_BUILD65_SHA256.get(path) or REVIEWED_CODE30_4_BUILD64_SHA256.get(path) or REVIEWED_CODE30_4_BUILD63_SHA256.get(path) or REVIEWED_CODE30_4_BUILD62_SHA256.get(path) or REVIEWED_CODE30_4_BUILD61_SHA256.get(path) or REVIEWED_CODE30_4_BUILD60_SHA256.get(path) or REVIEWED_CODE30_4_BUILD59_SHA256.get(path) or REVIEWED_CODE30_4_BUILD58_SHA256.get(path) or REVIEWED_CODE30_4_BUILD57_SHA256.get(path) or REVIEWED_CODE30_4_BUILD56_SHA256.get(path) or REVIEWED_CODE30_4_BUILD55_SHA256.get(path) or REVIEWED_CODE30_4_BUILD54_SHA256.get(path) or REVIEWED_CODE30_4_BUILD53_SHA256.get(path) or REVIEWED_CODE30_4_BUILD52_SHA256.get(path) or REVIEWED_CODE30_4_BUILD51_SHA256.get(path) or REVIEWED_CODE30_4_BUILD50_SHA256.get(path) or REVIEWED_CODE30_4_BUILD49_SHA256.get(path) or REVIEWED_CODE30_4_BUILD48_SHA256.get(path) or REVIEWED_CODE30_4_BUILD47_SHA256.get(path) or REVIEWED_CODE30_4_BUILD46_SHA256.get(path) or REVIEWED_CODE30_4_BUILD45_SHA256.get(path) or REVIEWED_CODE30_4_BUILD44_SHA256.get(path) or REVIEWED_CODE30_4_BUILD43_SHA256.get(path) or REVIEWED_CODE30_4_BUILD42_SHA256.get(
        path,
        REVIEWED_CODE30_4_BUILD41_SHA256.get(
            path,
            REVIEWED_CODE30_4_HOTFIX_SHA256.get(
                path,
                REVIEWED_CODE30_4_SHA256.get(
                    path,
                    REVIEWED_CODE30_3_SHA256.get(
                        path, REVIEWED_CODE30_2_SHA256.get(path, fallback)
                    ),
                ),
            ),
        ),
    )


def test_ordered_baseline_lines_allow_additions_but_not_rewrites() -> None:
    baseline = "first\nsecond\nthird\n"
    assert not _missing_ordered_lines(baseline, "new\nfirst\nsecond\nextra\nthird\n")
    assert _missing_ordered_lines(baseline, "first\nchanged\nthird\n") == ["second"]


def test_release_identity_normalisation_is_limited_to_identity_tests() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(26, BuildConfig.VERSION_CODE)\n"3.1.15"\ncode 26 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_current_release_identity_normalises_directly_to_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(26, BuildConfig.VERSION_CODE)\n"3.1.16"\ncode 26 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code27_identity_normalises_directly_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(27, BuildConfig.VERSION_CODE)\n"3.1.17"\ncode 27 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code28_identity_normalises_directly_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(28, BuildConfig.VERSION_CODE)\n"3.1.18"\ncode 28 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code29_identity_normalises_directly_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(29, BuildConfig.VERSION_CODE)\n"3.1.20"\ncode 29 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_current_code29_patch_identity_normalises_directly_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(29, BuildConfig.VERSION_CODE)\n"3.1.21"\ncode 29 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code29_point1_build30_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(30, BuildConfig.VERSION_CODE)\n"3.1.22"\ncode 29 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code29_point2_build31_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(31, BuildConfig.VERSION_CODE)\n"3.1.23"\ncode 29 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_build33_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(33, BuildConfig.VERSION_CODE)\n"3.1.25"\ncode 30 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point1_build34_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(34, BuildConfig.VERSION_CODE)\n"3.1.26"\ncode 30.1 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point1_retry_build35_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(35, BuildConfig.VERSION_CODE)\n"3.1.27"\ncode 30.1 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point1_replay_build36_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(36, BuildConfig.VERSION_CODE)\n"3.1.28"\ncode 30.1 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point2_build37_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(37, BuildConfig.VERSION_CODE)\n"3.1.29"\ncode 30.2 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point3_build38_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(38, BuildConfig.VERSION_CODE)\n"3.1.30"\ncode 30.3 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point4_build39_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(39, BuildConfig.VERSION_CODE)\n"3.1.31"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point4_corrective_build40_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(40, BuildConfig.VERSION_CODE)\n"3.1.32"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point4_control_deck_build41_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(41, BuildConfig.VERSION_CODE)\n"3.1.33"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point4_polish_build42_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(42, BuildConfig.VERSION_CODE)\n"3.1.34"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )


def test_code30_point4_security_build43_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(43, BuildConfig.VERSION_CODE)\n"3.1.35"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_security_build44_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(44, BuildConfig.VERSION_CODE)\n"3.1.36"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_quality_build45_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(45, BuildConfig.VERSION_CODE)\n"3.1.37"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_operational_build46_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(46, BuildConfig.VERSION_CODE)\n"3.1.38"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_release_build47_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(47, BuildConfig.VERSION_CODE)\n"3.1.39"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_release_build48_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(48, BuildConfig.VERSION_CODE)\n"3.1.40"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_release_build49_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(49, BuildConfig.VERSION_CODE)\n"3.1.41"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_code30_point4_release_build50_identity_normalises_to_inherited_code25_baseline() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(50, BuildConfig.VERSION_CODE)\n"3.1.42"\ncode 30.4 artifact\n'
    assert _normalise_release_identity(path, current) == (
        'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\ncode 25 artifact\n'
    )
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_pos_notice_dynamic_state_host_normalises_only_the_approved_bytes() -> None:
    path = (
        "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/"
        "PosEmptyCatalogueUiTest.kt"
    )
    current = _git_object_bytes(CODE30_2_BASE, path).decode("utf-8")
    baseline = subprocess.run(
        ["git", "show", f"{CODE25_BASE}:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    normalised = _normalise_pos_notice_dynamic_state_host(path, current)

    assert normalised != current
    assert not _missing_ordered_lines(baseline, normalised)
    assert _normalise_pos_notice_dynamic_state_host("tests/other.kt", current) == current

    for mutated in (
        current + "\n",
        current.replace("                        state = state.value,", "", 1),
        current.replace(
            "                        state = state.value,",
            "                        state = state.value,\n                        state = state.value,",
            1,
        ),
    ):
        assert _normalise_pos_notice_dynamic_state_host(path, mutated) == mutated

    original_assertion = (
        '        compose.onNodeWithText("CONTINUE TO PAYMENT").assertDoesNotExist()'
    )
    assertion_mutation = current.replace(original_assertion, "", 1)
    assert _normalise_pos_notice_dynamic_state_host(path, assertion_mutation) == assertion_mutation
    assert _missing_ordered_lines(baseline, assertion_mutation) == [original_assertion]
    assert _normalise_pos_notice_dynamic_state_host(path, baseline) == baseline


def test_pipeline_normalisation_requires_the_exact_counted_transform() -> None:
    path = "tests/test_android_release_pipeline.py"
    current = (ROOT / path).read_text(encoding="utf-8")
    normalised = _normalise_android_release_pipeline(path, current)

    assert normalised != current
    assert (
        "        coordinated_job = workflow[coordinated_start:instrumentation_start]"
        in normalised
    )
    assert normalised.count(
        '            "needs: [coordinated-release-gates, android-instrumentation]",'
    ) == 2

    unexpected = current.replace(
        "class AndroidReleasePipelineTest",
        '            "needs: [coordinated-release-gates, production-image-gates, android-instrumentation]",\n\n'
        "class AndroidReleasePipelineTest",
        1,
    )
    assert _normalise_android_release_pipeline(path, unexpected) == unexpected


def test_disable_marker_counter_detects_new_skip_paths() -> None:
    baseline = "def test_money():\n    assert True\n"
    candidate = "@pytest.mark.skip\ndef test_money():\n    assert True\n"
    assert sum(_disable_counts(candidate)) > sum(_disable_counts(baseline))


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_PRICING_TEST_SHA256.items())
def test_pricing_test_rewrites_require_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(
        path,
        REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.get(
            path,
            REVIEWED_CODE30_1_FEATURE_SHA256.get(
                path,
                REVIEWED_CODE30_TEST_SHA256.get(
                    path, REVIEWED_CODE29_2_TEST_SHA256.get(path, expected_sha256)
                ),
            ),
        ),
    )
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_PACKAGING_TEST_SHA256.items())
def test_packaging_label_test_rewrite_requires_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(path, expected_sha256)
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_TEST_SHA256.items())
def test_code30_test_rewrites_require_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(
        path, REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.get(path, expected_sha256)
    )
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_1_FEATURE_SHA256.items())
def test_code30_point1_reviewed_files_require_exact_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(
        path, REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.get(path, expected_sha256)
    )
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.items()
)
def test_code30_point1_deletion_replay_files_require_exact_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(path, expected_sha256)
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_1_RELEASE_TEST_SHA256.items()
)
def test_code30_point1_release_tests_require_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(
        path,
        REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256.get(path, expected_sha256),
    )
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(
    ("path", "expected_sha256"),
    REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256.items(),
)
def test_code30_point1_build36_release_tests_require_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = (ROOT / path).read_bytes()
    current_expected = _current_reviewed_sha256(path, expected_sha256)
    assert hashlib.sha256(current).hexdigest() == current_expected
    assert hashlib.sha256(current + b"\n").hexdigest() != current_expected


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_2_SHA256.items())
def test_code30_point2_reviewed_delta_requires_exact_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    historical = _git_object_bytes(CODE30_2_BASE, path)
    assert hashlib.sha256(historical).hexdigest() == expected_sha256
    assert hashlib.sha256(historical + b"\n").hexdigest() != expected_sha256


def test_code30_point2_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_1_BASE, CODE30_2_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_2_SHA256) | set(CODE30_2_FREEZE_CONTROL_PATHS)
    )


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_3_SHA256.items())
def test_code30_point3_reviewed_delta_requires_exact_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    historical = _git_object_bytes(CODE30_3_BASE, path)
    assert hashlib.sha256(historical).hexdigest() == expected_sha256
    assert hashlib.sha256(historical + b"\n").hexdigest() != expected_sha256


def test_code30_point3_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_2_BASE, CODE30_3_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_3_SHA256) | set(CODE30_3_FREEZE_CONTROL_PATHS)
    )


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_SHA256.items())
def test_code30_point4_signed_base_retains_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    signed = _git_object_bytes(CODE30_4_BASE, path)
    assert hashlib.sha256(signed).hexdigest() == expected_sha256
    assert hashlib.sha256(signed + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_HOTFIX_SHA256.items()
)
def test_code30_point4_signed_build40_retains_exact_reviewed_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD40_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD41_SHA256.items()
)
def test_code30_point4_build41_overlay_requires_exact_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD41_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD42_SHA256.items()
)
def test_code30_point4_build42_overlay_requires_exact_bytes(
    path: str,
    expected_sha256: str,
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD42_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD43_SHA256.items()
)
def test_code30_point4_build43_overlay_requires_exact_bytes(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD43_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD44_SHA256.items()
)
def test_code30_point4_build44_overlay_requires_exact_bytes(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD44_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD45_SHA256.items()
)
def test_code30_point4_build45_overlay_requires_exact_current_bytes(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD45_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD46_SHA256.items()
)
def test_code30_point4_build46_overlay_requires_exact_current_bytes(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD46_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD47_SHA256.items()
)
def test_code30_point4_build47_overlay_requires_exact_current_bytes(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD47_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD48_SHA256.items()
)
def test_code30_point4_build48_overlay_requires_exact_current_bytes(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD48_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_code30_point4_maps_through_build50_are_immutable() -> None:
    historical = _reviewed_code30_point4_maps(
        _git_object_bytes(CODE30_4_BUILD50_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = _reviewed_code30_point4_maps(
        (ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes()
    )
    assert historical
    for name, reviewed_map in historical.items():
        assert current[name] == reviewed_map


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD49_SHA256.items()
)
def test_code30_point4_build49_overlay_requires_exact_current_bytes(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD49_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD50_SHA256.items()
)
def test_code30_point4_build50_overlay_requires_exact_current_bytes(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD50_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_code30_point4_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_3_BASE, CODE30_4_BUILD86_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_SHA256)
        | set(CODE30_4_FREEZE_CONTROL_PATHS)
        | set(REVIEWED_POST_CODE30_3_MAINTENANCE_SHA256)
        | set(REVIEWED_CODE30_4_HOTFIX_SHA256)
        | set(REVIEWED_CODE30_4_BUILD41_SHA256)
        | set(REVIEWED_CODE30_4_BUILD42_SHA256)
        | set(REVIEWED_CODE30_4_BUILD43_SHA256)
        | set(REVIEWED_CODE30_4_BUILD44_SHA256)
        | set(REVIEWED_CODE30_4_BUILD45_SHA256)
        | set(REVIEWED_CODE30_4_BUILD46_SHA256)
        | set(REVIEWED_CODE30_4_BUILD47_SHA256)
        | set(REVIEWED_CODE30_4_BUILD48_SHA256)
        | set(REVIEWED_CODE30_4_BUILD49_SHA256)
        | set(REVIEWED_CODE30_4_BUILD50_SHA256)
        | set(REVIEWED_CODE30_4_BUILD51_SHA256)
        | set(REVIEWED_CODE30_4_BUILD52_SHA256)
        | set(REVIEWED_CODE30_4_BUILD53_SHA256)
        | set(REVIEWED_CODE30_4_BUILD54_SHA256)
        | set(REVIEWED_CODE30_4_BUILD55_SHA256)
        | set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))))))))
    )


def test_code30_point4_build42_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD41_BASE, CODE30_4_BUILD42_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD42_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build43_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD42_BASE, CODE30_4_BUILD43_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD43_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build44_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD43_BASE, CODE30_4_BUILD44_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    exact = {path for path in changed if path}
    assert len(exact) == 24
    assert exact == (
        set(REVIEWED_CODE30_4_BUILD44_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build45_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD44_BASE, CODE30_4_BUILD45_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD45_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build46_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD45_BASE, CODE30_4_BUILD46_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD46_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build47_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD46_BASE, CODE30_4_BUILD47_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD47_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build48_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD47_BASE, CODE30_4_BUILD48_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD48_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build49_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD48_BASE, CODE30_4_BUILD49_BASE],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD49_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build50_delta_inventory_is_exact() -> None:
    changed = set(
        subprocess.run(
            ["git", "diff", "--name-only", CODE30_4_BUILD49_BASE, CODE30_4_BUILD50_BASE],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout.splitlines()
    )
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD50_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build51_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD50_BASE, CODE30_4_BUILD51_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD51_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build52_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD51_BASE, CODE30_4_BUILD52_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert {path for path in changed if path} == (
        set(REVIEWED_CODE30_4_BUILD52_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    )


def test_code30_point4_build53_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(["git", "diff", "--name-only", CODE30_4_BUILD52_BASE, CODE30_4_BUILD53_BASE], cwd=ROOT, check=True, capture_output=True, text=True).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD53_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)


def test_post_code30_point3_maintenance_bytes_reject_a_mutation(tmp_path: Path) -> None:
    for path in REVIEWED_POST_CODE30_3_MAINTENANCE_SHA256:
        destination = tmp_path / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((ROOT / path).read_bytes())

    errors: list[str] = []
    _verify_post_code30_3_maintenance_bytes(tmp_path, errors)
    assert not errors

    changed_path = "infra/scripts/apply-code30-3-combined-cleanup.sql"
    changed_file = tmp_path / changed_path
    changed_file.write_bytes(changed_file.read_bytes() + b"\n")
    _verify_post_code30_3_maintenance_bytes(tmp_path, errors)
    assert errors == [
        "reviewed post-Code30.3 maintenance file differs from its approved bytes: "
        + changed_path
    ]


def test_audit_reader_migration_only_normalises_one_locator() -> None:
    path = "tests/test_android_audit_isolation.py"
    previous = '        plan_read = source.index(\'JSONObject(device.executeShellCommand("cat $planPath"))\', outer_try)'
    current = "        plan_read = source.index('JSONObject(readInstructionFile(planPath))', outer_try)"
    assertion = "        self.assertLess(outer_finally, cleanup)"
    assert _normalise_audit_reader_locator(path, current) == previous
    assert _normalise_audit_reader_locator("tests/other.py", current) == current
    assert not _missing_ordered_lines(
        previous + "\n" + assertion,
        _normalise_audit_reader_locator(path, current + "\n" + assertion),
    )
    assert _missing_ordered_lines(
        previous + "\n" + assertion,
        _normalise_audit_reader_locator(path, current),
    ) == [assertion]


def test_realtime_fixture_normalisation_only_adds_required_auth_exports() -> None:
    path = "frontend/src/lib/realtime-lifecycle.test.ts"
    previous = "vi.mock('./api', () => ({ BASE_URL: '/api/v1', readAccessToken: () => 'test-token' }));"
    current = "vi.mock('./api', () => ({ BASE_URL: '/api/v1', readAccessToken: () => 'test-token', readSessionGeneration: () => 0, renewSessionAccessToken: async () => 'test-token' }));"
    assertion = "expect(TestSocket.instances).toHaveLength(2);"
    assert _normalise_realtime_api_mock(path, current) == previous
    assert _normalise_realtime_api_mock("frontend/src/lib/other.test.ts", current) == current
    assert not _missing_ordered_lines(
        previous + "\n" + assertion,
        _normalise_realtime_api_mock(path, current + "\n" + assertion),
    )


def test_code26_preserves_the_complete_code25_test_surface() -> None:
    try:
        report = verify_repository(ROOT, CODE25_BASE)
    except RegressionFreezeError as exc:
        pytest.fail(str(exc))
    # Immutable Code 25 currently contains exactly 491 tracked test/support
    # sources across backend, web, Android JVM/instrumentation and root gates.
    # A matcher change must be reviewed explicitly rather than silently
    # shrinking the frozen baseline.
    assert report.baseline_test_files == 491
    assert report.preserved_test_files == report.baseline_test_files
    assert {path for path in report.changed_production_files if path.startswith("frontend/src/")} == REVIEWED_WEB_AUTH_PATHS | {
        "frontend/src/modules/gaming/GamingScreen.tsx",
        "frontend/src/modules/gaming/gaming-tariff.test.ts",
    } | REVIEWED_PACKAGING_UI_PATHS | {
        path for path in REVIEWED_CODE29_2_PRODUCTION_PATHS if path.startswith("frontend/src/")
    } | {
        path for path in REVIEWED_CODE30_PRODUCTION_PATHS if path.startswith("frontend/src/")
    } | {
        path for path in REVIEWED_CODE30_1_PRODUCTION_PATHS if path.startswith("frontend/src/")
    } | {
        path
        for path in REVIEWED_CODE30_1_DELETION_REPLAY_PRODUCTION_PATHS
        if path.startswith("frontend/src/")
    } | {
        path
        for path in REVIEWED_CODE30_2_PRODUCTION_PATHS
        if path.startswith("frontend/src/")
    } | {
        path
        for path in REVIEWED_CODE30_3_PRODUCTION_PATHS
        if path.startswith("frontend/src/")
    } | {
        path
        for path in REVIEWED_CODE30_4_PRODUCTION_PATHS
        if path.startswith("frontend/src/")
    }


def test_build51_release_identity_normalisation_does_not_touch_business_tests() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(51, BuildConfig.VERSION_CODE)\n"3.1.43"\nversion_code = 51\n'
    expected = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == expected
    for business_test in (
        "backend/tests/unit/test_money.py",
        "backend/tests/integration/test_pos_refund_settlement.py",
        "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt",
    ):
        assert _normalise_release_identity(business_test, current) == current


def test_all_historical_reviewed_literal_maps_remain_unchanged_at_build50() -> None:
    def literal_maps(source: bytes) -> dict[str, object]:
        return {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }

    historical = literal_maps(
        _git_object_bytes(CODE30_4_BUILD50_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = literal_maps((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert historical
    assert "REVIEWED_CODE30_4_BUILD50_SHA256" in historical
    for name, reviewed_map in historical.items():
        assert current[name] == reviewed_map, name
    assert current.keys() - historical.keys() == {
        "REVIEWED_CODE30_4_BUILD51_SHA256",
        "REVIEWED_CODE30_4_BUILD52_SHA256",
        "REVIEWED_CODE30_4_BUILD53_SHA256",
        "REVIEWED_CODE30_4_BUILD54_SHA256",
        "REVIEWED_CODE30_4_BUILD55_SHA256",
        "REVIEWED_CODE30_4_BUILD56_SHA256",
        "REVIEWED_CODE30_4_BUILD57_SHA256",
        "REVIEWED_CODE30_4_BUILD58_SHA256",
        "REVIEWED_CODE30_4_BUILD59_SHA256",
        "REVIEWED_CODE30_4_BUILD60_SHA256",
        "REVIEWED_CODE30_4_BUILD61_SHA256",
        "REVIEWED_CODE30_4_BUILD62_SHA256",
        "REVIEWED_CODE30_4_BUILD63_SHA256",
        "REVIEWED_CODE30_4_BUILD64_SHA256",
        "REVIEWED_CODE30_4_BUILD65_SHA256",
        "REVIEWED_CODE30_4_BUILD66_SHA256",
        "REVIEWED_CODE30_4_BUILD67_SHA256",
        "REVIEWED_CODE30_4_BUILD68_SHA256",
        "REVIEWED_CODE30_4_BUILD69_SHA256",
        "REVIEWED_CODE30_4_BUILD70_SHA256",
        "REVIEWED_CODE30_4_BUILD71_SHA256",
        "REVIEWED_CODE30_4_BUILD72_SHA256",
        "REVIEWED_CODE30_4_BUILD73_SHA256",
        "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256",
    }


@pytest.mark.parametrize(
    ("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD51_SHA256.items()
)
def test_build51_reviewed_overlay_rejects_any_byte_change(
    path: str, expected_sha256: str
) -> None:
    current = _git_object_bytes(CODE30_4_BUILD51_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build51_exact_guard_refuses_changed_removed_linked_or_extra_source(
    tmp_path: Path, mutation: str
) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    # Include the separately reviewed controls when this test runs before their commit.
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD53_SHA256) | set(REVIEWED_CODE30_4_BUILD54_SHA256) | set(REVIEWED_CODE30_4_BUILD55_SHA256) | set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "backend/app/services/finance/tender_corrections.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        retained_bytes = target.read_bytes()
        target.unlink()
        external = tmp_path / "identical-external-source.py"
        external.write_bytes(retained_bytes)
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "backend/app/services/finance/unreviewed_build51_source.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


def test_build52_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(52, BuildConfig.VERSION_CODE)\n"3.1.44"\nversion_code = 52\n'
    expected = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == expected
    for path in (
        "backend/tests/unit/test_money.py",
        "backend/tests/integration/test_pos_refund_settlement.py",
        "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt",
    ):
        assert _normalise_release_identity(path, current) == current


def test_build53_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(53, BuildConfig.VERSION_CODE)\n"3.1.45"\nversion_code = 53\n'
    expected = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == expected


def test_all_frozen_build51_reviewed_literal_maps_remain_unchanged() -> None:
    def maps(source: bytes) -> dict:
        return {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = maps(_git_object_bytes(CODE30_4_BUILD51_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = maps((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert historical
    assert "REVIEWED_CODE30_4_BUILD51_SHA256" in historical
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {
        "REVIEWED_CODE30_4_BUILD52_SHA256",
        "REVIEWED_CODE30_4_BUILD53_SHA256",
        "REVIEWED_CODE30_4_BUILD54_SHA256",
        "REVIEWED_CODE30_4_BUILD55_SHA256",
        "REVIEWED_CODE30_4_BUILD56_SHA256",
        "REVIEWED_CODE30_4_BUILD57_SHA256",
        "REVIEWED_CODE30_4_BUILD58_SHA256",
        "REVIEWED_CODE30_4_BUILD59_SHA256",
        "REVIEWED_CODE30_4_BUILD60_SHA256",
        "REVIEWED_CODE30_4_BUILD61_SHA256",
        "REVIEWED_CODE30_4_BUILD62_SHA256",
        "REVIEWED_CODE30_4_BUILD63_SHA256",
        "REVIEWED_CODE30_4_BUILD64_SHA256",
        "REVIEWED_CODE30_4_BUILD65_SHA256",
        "REVIEWED_CODE30_4_BUILD66_SHA256",
        "REVIEWED_CODE30_4_BUILD67_SHA256",
        "REVIEWED_CODE30_4_BUILD68_SHA256",
        "REVIEWED_CODE30_4_BUILD69_SHA256",
        "REVIEWED_CODE30_4_BUILD70_SHA256",
        "REVIEWED_CODE30_4_BUILD71_SHA256",
        "REVIEWED_CODE30_4_BUILD72_SHA256",
        "REVIEWED_CODE30_4_BUILD73_SHA256",
        "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256",
    }


def test_all_frozen_build52_reviewed_literal_maps_remain_unchanged() -> None:
    historical = _reviewed_code30_point4_maps(
        _git_object_bytes(CODE30_4_BUILD52_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = _reviewed_code30_point4_maps(
        (ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes()
    )
    assert historical
    assert "REVIEWED_CODE30_4_BUILD52_SHA256" in historical
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD53_SHA256", "REVIEWED_CODE30_4_BUILD54_SHA256", "REVIEWED_CODE30_4_BUILD55_SHA256", "REVIEWED_CODE30_4_BUILD56_SHA256", "REVIEWED_CODE30_4_BUILD57_SHA256", "REVIEWED_CODE30_4_BUILD58_SHA256", "REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD52_SHA256.items())
def test_build52_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD52_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD53_SHA256.items())
def test_build53_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD53_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build53_exact_guard_refuses_source_mutations_after_positive_baseline(tmp_path: Path, mutation: str) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD53_SHA256) | set(REVIEWED_CODE30_4_BUILD54_SHA256) | set(REVIEWED_CODE30_4_BUILD55_SHA256) | set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "infra/scripts/verify-build53-pending-compatibility.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-helper.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "infra/scripts/unreviewed_build53_source.py"
        (candidate / path).write_text("UNREVIEWED = True\n")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


def test_build54_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(54, BuildConfig.VERSION_CODE)\n"3.1.46"\nversion_code = 54\n'
    expected = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == expected
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current


def test_all_frozen_build53_maps_remain_unchanged() -> None:
    historical = _reviewed_code30_point4_maps(_git_object_bytes(CODE30_4_BUILD53_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _reviewed_code30_point4_maps((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name,value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD54_SHA256", "REVIEWED_CODE30_4_BUILD55_SHA256", "REVIEWED_CODE30_4_BUILD56_SHA256", "REVIEWED_CODE30_4_BUILD57_SHA256", "REVIEWED_CODE30_4_BUILD58_SHA256", "REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build54_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(["git", "diff", "--name-only", CODE30_4_BUILD53_BASE, CODE30_4_BUILD54_BASE], cwd=ROOT, check=True, capture_output=True, text=True).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD54_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD54_SHA256.items())
def test_build54_reviewed_overlay_rejects_any_byte_change(path, expected_sha256) -> None:
    current = _git_object_bytes(CODE30_4_BUILD54_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build56_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(56, BuildConfig.VERSION_CODE)\n"3.1.49"\nversion_code = 56\n'
    expected = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == expected
    for path in (
        "backend/tests/unit/test_money.py",
        "backend/tests/integration/test_android_update_policy.py",
        "android-native/app/src/test/java/cloud/dcompany/erp/core/net/ClientPolicyMonotonicTest.kt",
    ):
        assert _normalise_release_identity(path, current) == current
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_signed_build55_literal_maps_remain_unchanged() -> None:
    def maps(source: bytes) -> dict[str, object]:
        return {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }

    historical = maps(_git_object_bytes(CODE30_4_BUILD55_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = maps((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical["REVIEWED_CODE30_4_BUILD55_SHA256"]) == 352
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD56_SHA256", "REVIEWED_CODE30_4_BUILD57_SHA256", "REVIEWED_CODE30_4_BUILD58_SHA256", "REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build56_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD55_BASE, CODE30_4_BUILD56_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD56_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD56_SHA256.items())
def test_build56_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD56_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build55_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(55, BuildConfig.VERSION_CODE)\n"3.1.48"\nversion_code = 55\n'
    expected = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == expected
    for path in (
        "backend/tests/unit/test_money.py",
        "backend/tests/integration/test_android_update_policy.py",
        "backend/tests/integration/test_gaming_participant_void.py",
        "android-native/app/src/test/java/cloud/dcompany/erp/core/net/ClientPolicyMonotonicTest.kt",
    ):
        assert _normalise_release_identity(path, current) == current
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_frozen_build54_literal_maps_remain_unchanged() -> None:
    def maps(source: bytes) -> dict[str, object]:
        return {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }

    historical = maps(
        _git_object_bytes(CODE30_4_BUILD54_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = maps((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert "REVIEWED_CODE30_4_BUILD54_SHA256" in historical
    assert "REVIEWED_CODE30_4_BUILD55_SHA256" not in historical
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD55_SHA256", "REVIEWED_CODE30_4_BUILD56_SHA256", "REVIEWED_CODE30_4_BUILD57_SHA256", "REVIEWED_CODE30_4_BUILD58_SHA256", "REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build55_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD54_BASE, CODE30_4_BUILD55_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD55_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD55_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD55_SHA256.items())
def test_build55_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD55_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build56_exact_guard_refuses_mutations_after_positive_baseline(
    tmp_path: Path, mutation: str
) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD55_SHA256) | set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors

    path = "backend/app/services/client_updates/policy.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-policy.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "backend/app/services/client_updates/unreviewed_build56_source.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


@pytest.mark.parametrize(
    "path",
    ("tests/test_build53_pending_compatibility.py", "tests/test_build54_pending_compatibility.py"),
)
def test_build55_historical_source_guards_only_fix_immutable_release_endpoints(path: str) -> None:
    expected = _git_object_bytes(CODE30_4_BUILD54_BASE, path).decode("utf-8")
    if path.endswith("test_build53_pending_compatibility.py"):
        replacements = (
            (
                '                "f78d567b2093671992be289133af22637e6d7b0d",\n                "--",\n',
                '                "f78d567b2093671992be289133af22637e6d7b0d",\n'
                '                "8506c7abdf15c92029226849f42b1b71fd6878d6",\n                "--",\n',
            ),
            (
                '    changed.update(\n'
                '        subprocess.run(\n'
                '            ["git", "diff", "--name-only", "--", "backend/app"],\n'
                '            cwd=ROOT,\n'
                '            check=True,\n'
                '            capture_output=True,\n'
                '            text=True,\n'
                '        ).stdout.splitlines()\n'
                '    )\n',
                "",
            ),
        )
    else:
        replacements = (
            (
                '                "8506c7abdf15c92029226849f42b1b71fd6878d6",\n                "--",\n',
                '                "8506c7abdf15c92029226849f42b1b71fd6878d6",\n'
                '                "5ad146ae076f5178acc2c8e4cb840ecbb0d0343a",\n                "--",\n',
            ),
            (
                '    assert (ROOT / "backend/app/__init__.py").read_text() == before.replace(\n',
                '    after = subprocess.run(\n'
                '        [\n'
                '            "git",\n'
                '            "show",\n'
                '            "5ad146ae076f5178acc2c8e4cb840ecbb0d0343a:backend/app/__init__.py",\n'
                '        ],\n'
                '        cwd=ROOT,\n'
                '        check=True,\n'
                '        capture_output=True,\n'
                '        text=True,\n'
                '    ).stdout\n'
                '    assert after == before.replace(\n',
            ),
        )
    for before, after in replacements:
        assert expected.count(before) == 1
        expected = expected.replace(before, after)
    assert (ROOT / path).read_text(encoding="utf-8") == expected


def test_build57_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(57, BuildConfig.VERSION_CODE)\n"3.1.50"\nversion_code = 57\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == baseline
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_29_signed_build56_literal_map_assignments_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD56_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 29
    assert len(REVIEWED_CODE30_4_BUILD56_SHA256) == 24
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD57_SHA256", "REVIEWED_CODE30_4_BUILD58_SHA256", "REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build57_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD56_BASE, CODE30_4_BUILD57_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD57_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD57_SHA256.items())
def test_build57_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD57_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build57_exact_guard_refuses_mutations_after_positive_baseline(tmp_path: Path, mutation: str) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "infra/scripts/verify-build55-pending-compatibility.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-helper.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "infra/scripts/unreviewed_build57_source.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


def test_build58_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(58, BuildConfig.VERSION_CODE)\n"3.1.51"\nversion_code = 58\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == baseline
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future



def test_all_30_signed_build57_literal_map_assignments_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD57_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 30
    assert len(REVIEWED_CODE30_4_BUILD57_SHA256) == 21
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD58_SHA256", "REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}



def test_build58_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD57_BASE, CODE30_4_BUILD58_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD58_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD58_SHA256.items())
def test_build58_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD58_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256



@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build58_exact_guard_refuses_mutations_after_positive_baseline(tmp_path: Path, mutation: str) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-helper.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "infra/scripts/unreviewed_build58_source.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


def test_build59_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(59, BuildConfig.VERSION_CODE)\n"3.1.52"\nversion_code = 59\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == baseline
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_31_signed_build58_literal_map_assignments_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD58_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 31
    assert len(REVIEWED_CODE30_4_BUILD58_SHA256) == 22
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD59_SHA256", "REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build59_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD58_BASE, CODE30_4_BUILD59_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD59_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD59_SHA256.items())
def test_build59_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD59_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build59_exact_guard_refuses_mutations_after_positive_baseline(tmp_path: Path, mutation: str) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "infra/scripts/verify-build55-pending-compatibility.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-helper.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "infra/scripts/unreviewed_build59_source.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


def test_build60_release_identity_normalisation_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    current = 'assertEquals(60, BuildConfig.VERSION_CODE)\n"3.1.53"\nversion_code = 60\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, current) == baseline
    assert _normalise_release_identity("backend/tests/unit/test_money.py", current) == current
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_32_signed_build59_literal_map_assignments_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD59_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 32
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD60_SHA256", "REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build60_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD59_BASE, CODE30_4_BUILD60_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD60_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD60_SHA256.items())
def test_build60_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD60_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build60_exact_guard_refuses_mutations_after_positive_baseline(tmp_path: Path, mutation: str) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "backend/app/services/staff_pay_estimate.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-estimate.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "backend/app/services/unreviewed_staff_pay.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


@pytest.mark.parametrize("mutation", ("bytes", "removed", "linked", "untracked"))
def test_build61_exact_guard_refuses_mutations_after_positive_baseline(tmp_path: Path, mutation: str) -> None:
    candidate = tmp_path / "candidate"
    subprocess.run(
        ["git", "clone", "--shared", "--quiet", "--no-hardlinks", str(ROOT), str(candidate)],
        check=True, capture_output=True,
    )
    for path in CODE30_4_FREEZE_CONTROL_PATHS | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))):
        destination = candidate / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    baseline_errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, baseline_errors)
    assert not baseline_errors, baseline_errors
    path = "backend/app/__init__.py"
    target = candidate / path
    if mutation == "bytes":
        target.write_bytes(target.read_bytes() + b"\n")
        expected = f"reviewed Code30.4 file differs from its approved bytes: {path}"
    elif mutation == "removed":
        target.unlink()
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    elif mutation == "linked":
        external = tmp_path / "identical-external-estimate.py"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)
        expected = f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
    else:
        path = "backend/app/services/unreviewed_staff_pay.py"
        (candidate / path).write_text("UNREVIEWED = True\n", encoding="utf-8")
        expected = f"unreviewed path entered the Code30.4 build-{CURRENT_CODE30_4_BUILD} delta: {path}"
    errors: list[str] = []
    _verify_code30_4_exact_delta(candidate, errors)
    assert expected in errors


def test_all_33_build60_literal_maps_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD60_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 33
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD61_SHA256", "REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build61_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD60_BASE, CODE30_4_BUILD61_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD61_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD61_SHA256.items())
def test_build61_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD61_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build61_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(61, BuildConfig.VERSION_CODE)\n"3.1.54"\nversion_code = 61\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def test_build62_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD61_BASE, CODE30_4_BUILD62_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD62_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)

@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD62_SHA256.items())
def test_build62_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD62_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build62_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(62, BuildConfig.VERSION_CODE)\n"3.1.55"\nversion_code = 62\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def test_all_34_build61_literal_maps_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD61_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 34
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD62_SHA256", "REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build63_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD62_BASE, CODE30_4_BUILD63_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD63_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)



@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD63_SHA256.items())
def test_build63_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD63_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build63_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(63, BuildConfig.VERSION_CODE)\n"3.1.56"\nversion_code = 63\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def test_all_35_build62_literal_maps_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD62_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 35
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD63_SHA256", "REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build64_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD63_BASE, CODE30_4_BUILD64_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD64_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD64_SHA256.items())
def test_build64_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD64_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build64_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(64, BuildConfig.VERSION_CODE)\n"3.1.57"\nversion_code = 64\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def test_all_36_build63_literal_maps_are_byte_identical() -> None:
    def assignments(source: bytes) -> dict[str, bytes]:
        lines = source.splitlines(keepends=True)
        return {
            node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(source.decode("utf-8")).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.startswith("REVIEWED_")
            and isinstance(node.value, ast.Dict)
        }
    historical = assignments(_git_object_bytes(CODE30_4_BUILD63_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 36
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD64_SHA256", "REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build65_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD64_BASE, CODE30_4_BUILD65_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD65_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD65_SHA256.items())
def test_build65_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD65_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build65_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(65, BuildConfig.VERSION_CODE)\n"3.1.58"\nversion_code = 65\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def test_build66_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD65_BASE, CODE30_4_BUILD66_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD66_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD66_SHA256.items())
def test_build66_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD66_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build66_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(66, BuildConfig.VERSION_CODE)\n"3.1.59"\nversion_code = 66\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future

def test_build67_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD66_BASE, CODE30_4_BUILD67_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD67_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD67_SHA256.items())
def test_build67_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD67_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build67_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(67, BuildConfig.VERSION_CODE)\n"3.1.60"\nversion_code = 67\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future

def test_build68_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD67_BASE, CODE30_4_BUILD68_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD68_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD68_SHA256.items())
def test_build68_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD68_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build68_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(68, BuildConfig.VERSION_CODE)\n"3.1.61"\nversion_code = 68\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future

def test_build69_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD68_BASE, CODE30_4_BUILD69_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD69_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD69_SHA256.items())
def test_build69_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD69_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build69_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(69, BuildConfig.VERSION_CODE)\n"3.1.62"\nversion_code = 69\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future

def test_build70_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD69_BASE, CODE30_4_BUILD70_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD70_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD70_SHA256.items())
def test_build70_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD70_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build70_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(70, BuildConfig.VERSION_CODE)\n"3.1.63"\nversion_code = 70\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future

def test_build71_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD70_BASE, CODE30_4_BUILD71_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD71_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD71_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD71_SHA256.items())
def test_build71_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD71_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build71_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(71, BuildConfig.VERSION_CODE)\n"3.1.64"\nversion_code = 71\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def _literal_map_assignments(source: bytes) -> dict[str, bytes]:
    lines = source.splitlines(keepends=True)
    return {
        node.targets[0].id: b"".join(lines[node.lineno - 1:node.end_lineno])
        for node in ast.parse(source.decode("utf-8")).body
        if isinstance(node, ast.Assign) and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id.startswith("REVIEWED_")
        and isinstance(node.value, ast.Dict)
    }


def test_all_37_build64_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD64_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 37
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD65_SHA256", "REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_all_38_build65_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD65_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 38
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD66_SHA256", "REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}

def test_all_39_build66_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD66_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 39
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD67_SHA256", "REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}

def test_all_40_build67_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD67_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 40
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD68_SHA256", "REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}

def test_all_41_build68_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD68_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 41
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD69_SHA256", "REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}

def test_all_42_build69_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD69_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 42
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD70_SHA256", "REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}

def test_all_43_build70_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD70_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    assert len(historical) == 43
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD71_SHA256", "REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build72_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD71_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize("record", ["empty directory", "dangling link"])
def test_public_checkout_refuses_private_transfer_paths(tmp_path: Path, record: str) -> None:
    errors: list[str] = []
    _verify_public_checkout(tmp_path, errors)
    assert not errors

    archive = tmp_path / "docs/cloud-migration"
    archive.parent.mkdir()
    if record == "empty directory":
        archive.mkdir()
    else:
        archive.symlink_to(tmp_path / "absent")
    _verify_public_checkout(tmp_path, errors)
    assert errors == ["Private transfer data is forbidden in the public checkout."]


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD72_SHA256.items())
def test_build72_reviewed_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD72_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build73_release_identity_normalisation_is_narrow() -> None:
    path = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(73, BuildConfig.VERSION_CODE)\n"3.1.66"\nversion_code = 73\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(path, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(path, future) == future


def test_all_build71_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD71_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD72_SHA256", "REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_all_build72_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(
        _git_object_bytes(CODE30_4_BUILD72_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD73_SHA256", "REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}

def test_all_build73_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(
        _git_object_bytes(CODE30_4_BUILD73_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD74_SHA256", "REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD74_SHA256.items())
def test_build74_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD74_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build74_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(74, BuildConfig.VERSION_CODE)\n"3.1.67"\nversion_code = 74\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source


def test_all_build74_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(
        _git_object_bytes(CODE30_4_BUILD74_BASE, "scripts/verify_code26_regression_freeze.py")
    )
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD75_SHA256", "REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD75_SHA256.items())
def test_build75_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD75_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build75_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(75, BuildConfig.VERSION_CODE)\n"3.1.68"\nversion_code = 75\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_build75_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD74_BASE, CODE30_4_BUILD75_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD75_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD76_SHA256.items())
def test_build76_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD76_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build76_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(76, BuildConfig.VERSION_CODE)\n"3.1.69"\nversion_code = 76\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build75_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD75_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD76_SHA256", "REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build76_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD75_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD77_SHA256.items())
def test_build77_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD77_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build77_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(77, BuildConfig.VERSION_CODE)\n"3.1.70"\nversion_code = 77\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build76_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD76_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD77_SHA256", "REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build77_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD76_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD78_SHA256.items())
def test_build78_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD78_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build78_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(78, BuildConfig.VERSION_CODE)\n"3.1.71"\nversion_code = 78\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build77_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD77_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD78_SHA256", "REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build78_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD77_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD79_SHA256.items())
def test_build79_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD79_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build79_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(79, BuildConfig.VERSION_CODE)\n"3.1.72"\nversion_code = 79\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build78_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD78_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD79_SHA256", "REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build79_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD78_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD80_SHA256.items())
def test_build80_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD80_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build80_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(80, BuildConfig.VERSION_CODE)\n"3.1.73"\nversion_code = 80\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build79_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD79_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD80_SHA256", "REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build80_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD79_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD81_SHA256.items())
def test_build81_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD81_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build81_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(81, BuildConfig.VERSION_CODE)\n"3.1.74"\nversion_code = 81\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build80_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD80_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD81_SHA256", "REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build81_current_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD80_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))) & set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD82_SHA256.items())
def test_build82_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD82_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build82_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(82, BuildConfig.VERSION_CODE)\n"3.1.75"\nversion_code = 82\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    future = UNKNOWN_RELEASE_IDENTITY
    assert _normalise_release_identity(identity, future) == future


def test_all_build81_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD81_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD82_SHA256", "REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


def test_build82_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD81_BASE, CODE30_4_BUILD82_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD82_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD82_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


def test_all_build82_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD82_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD83_SHA256", "REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD83_SHA256.items())
def test_build83_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD83_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build83_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(83, BuildConfig.VERSION_CODE)\n"3.1.76"\nversion_code = 83\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    assert _normalise_release_identity(identity, UNKNOWN_RELEASE_IDENTITY) == UNKNOWN_RELEASE_IDENTITY


def test_build83_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD82_BASE, CODE30_4_BUILD83_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD83_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD83_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


def test_all_build83_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD83_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD84_SHA256", "REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD84_SHA256.items())
def test_build84_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD84_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build84_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(84, BuildConfig.VERSION_CODE)\n"3.1.77"\nversion_code = 84\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    assert _normalise_release_identity(identity, UNKNOWN_RELEASE_IDENTITY) == UNKNOWN_RELEASE_IDENTITY


def test_build84_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD83_BASE, CODE30_4_BUILD84_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD84_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD84_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


def test_all_build84_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD84_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD85_SHA256", "REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD85_SHA256.items())
def test_build85_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD85_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build85_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(85, BuildConfig.VERSION_CODE)\n"3.1.78"\nversion_code = 85\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    assert _normalise_release_identity(identity, UNKNOWN_RELEASE_IDENTITY) == UNKNOWN_RELEASE_IDENTITY


def test_build85_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD84_BASE, CODE30_4_BUILD85_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD85_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


def test_all_build85_literal_maps_are_byte_identical() -> None:
    historical = _literal_map_assignments(_git_object_bytes(CODE30_4_BUILD85_BASE, "scripts/verify_code26_regression_freeze.py"))
    current = _literal_map_assignments((ROOT / "scripts/verify_code26_regression_freeze.py").read_bytes())
    for name, value in historical.items():
        assert current[name] == value, name
    assert current.keys() - historical.keys() == {"REVIEWED_CODE30_4_BUILD86_SHA256", "REVIEWED_CODE30_4_BUILD88_SHA256", "REVIEWED_CODE30_4_BUILD89_SHA256", "REVIEWED_CODE30_4_BUILD90_SHA256", "REVIEWED_CODE30_4_BUILD90_PATCH_SHA256", "REVIEWED_CODE30_4_BUILD91_SHA256", "REVIEWED_CODE30_4_BUILD91_PATCH_SHA256"}


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD86_SHA256.items())
def test_build86_overlay_rejects_any_byte_change(path: str, expected_sha256: str) -> None:
    current = _git_object_bytes(CODE30_4_BUILD86_BASE, path)
    assert hashlib.sha256(current).hexdigest() == expected_sha256
    assert hashlib.sha256(current + b"\n").hexdigest() != expected_sha256


def test_build86_release_identity_is_narrow() -> None:
    identity = "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt"
    source = 'assertEquals(86, BuildConfig.VERSION_CODE)\n"3.1.79"\nversion_code = 86\n'
    baseline = 'assertEquals(25, BuildConfig.VERSION_CODE)\n"3.1.14"\nversion_code=25\n'
    assert _normalise_release_identity(identity, source) == baseline
    assert _normalise_release_identity("unrelated/test.kt", source) == source
    assert _normalise_release_identity(identity, UNKNOWN_RELEASE_IDENTITY) == UNKNOWN_RELEASE_IDENTITY


def test_build86_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.run(
        ["git", "diff", "--name-only", CODE30_4_BUILD85_BASE, CODE30_4_BUILD86_BASE],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD86_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    assert not set(REVIEWED_CODE30_4_BUILD86_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS)


def test_build88_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", CODE30_4_BUILD86_BASE, CODE30_4_BUILD88_BASE],
        cwd=ROOT, text=True,
    ).splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD88_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD88_SHA256.items())
def test_build88_pins_historical_source(path: str, expected_sha256: str) -> None:
    assert hashlib.sha256(_git_object_bytes(CODE30_4_BUILD88_BASE, path)).hexdigest() == expected_sha256


def test_build89_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", CODE30_4_BUILD88_BASE, CODE30_4_BUILD89_BASE],
        cwd=ROOT, text=True,
    ).splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD89_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD89_SHA256.items())
def test_build89_pins_historical_source(path: str, expected_sha256: str) -> None:
    assert hashlib.sha256(_git_object_bytes(CODE30_4_BUILD89_BASE, path)).hexdigest() == expected_sha256


def test_build90_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", CODE30_4_BUILD89_BASE, CODE30_4_BUILD90_BASE],
        cwd=ROOT, text=True,
    ).splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD90_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD90_SHA256.items())
def test_build90_pins_historical_source(path: str, expected_sha256: str) -> None:
    assert hashlib.sha256(_git_object_bytes(CODE30_4_BUILD90_BASE, path)).hexdigest() == expected_sha256


def test_build90_patch_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", CODE30_4_BUILD90_BASE, CODE30_4_BUILD90_PATCH_BASE],
        cwd=ROOT, text=True,
    ).splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD90_PATCH_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD90_PATCH_SHA256.items())
def test_build90_patch_pins_historical_source(path: str, expected_sha256: str) -> None:
    assert hashlib.sha256(_git_object_bytes(CODE30_4_BUILD90_PATCH_BASE, path)).hexdigest() == expected_sha256


def test_build91_draft_historical_delta_inventory_is_exact() -> None:
    changed = set(subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", CODE30_4_BUILD90_PATCH_BASE, CODE30_4_BUILD91_BASE],
        cwd=ROOT, text=True,
    ).splitlines())
    assert changed == set(REVIEWED_CODE30_4_BUILD91_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD91_SHA256.items())
def test_build91_draft_pins_historical_source(path: str, expected_sha256: str) -> None:
    assert hashlib.sha256(_git_object_bytes(CODE30_4_BUILD91_BASE, path)).hexdigest() == expected_sha256


def test_build91_current_delta_inventory_is_exact() -> None:
    tracked = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", CODE30_4_BUILD91_BASE],
        cwd=ROOT, text=True,
    )
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, text=True,
    )
    assert set(tracked.splitlines()) | set(untracked.splitlines()) == (
        set(REVIEWED_CODE30_4_BUILD91_PATCH_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS
    )
    assert not set(REVIEWED_CODE30_4_BUILD91_PATCH_SHA256) & CODE30_4_FREEZE_CONTROL_PATHS


@pytest.mark.parametrize(("path", "expected_sha256"), REVIEWED_CODE30_4_BUILD91_PATCH_SHA256.items())
def test_build91_pins_exact_materialized_source(path: str, expected_sha256: str) -> None:
    candidate = ROOT / path
    assert candidate.is_file() and not candidate.is_symlink()
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == expected_sha256
