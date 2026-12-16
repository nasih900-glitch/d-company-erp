#!/usr/bin/env python3
"""Fail closed when Code 26 through Code30.4 weakens the proven Code 25 surface.

This is deliberately release-specific.  Code 25 is the behavioural baseline;
Code 26 may add tests and narrowly change the allow-listed failure paths. Code
27 additionally carries the reviewed deployment correction and Web session
expiry repair. Code 28 hardens the release scanner path. Original Code 29
carries the reviewed image-format and Android quantity corrections; corrected
Code 29 adds coordinated identity and the reviewed installer lock path. Current
Code 29 adds only the reviewed POS-notice, inventory-layout, Web session,
refresh-lock, owner-approved pricing-card, Code 29.1 packaging-label, and the
reviewed Code29.2 customer-playtime draft. Code30 adds the reviewed saved-customer
lookup. Code30.1 adds the independently reviewed future-clock Stop recovery,
rejected-session attention correction, and customer-deletion replay fence. Its
build-35 retry changed only coordinated identity and two stale release fixtures;
build 36 carries the exact reviewed replay correction. Code30.2 adds only the
exact reviewed finance, receipt-evidence, Google Sheets mirror, Room 51,
Alembic 0078, release metadata and five-mode business-audit delta below.
Code30.3 adds the reviewed stale Gaming cleanup reconciliation at Room 52 and
Alembic 0079, atomic split tender at Alembic 0080, immutable cleanup report
identity at Alembic 0081, Web station-transfer parity,
business-day shift timing, coordinated release identity, tests and operator
documentation. Code30.4 adds reviewed PS5 friend participation and 60-to-30
package amendment at Alembic 0083-0085 and Room 53, paid non-PS5 extensions,
local app-health capture and a bounded Gaming refresh. Build 42 adds the
reviewed Android control-deck polish and coordinated release identity.
The immutable Code30.2 through Code30.4 build-57 bytes are read from their
release commits. The current build-58 overlay pins only scroll-helper regression
coverage, bounded test diagnostics/cleanup and coordinated identity; it preserves
the earlier application, policy and guarded preservation maps.
Source admission does not assert signing, deployment or tablet acceptance.
No release layer
may delete, disable, reorder, or rewrite an existing test
outside the exact fixture-only normalization or exact reviewed-test hashes below.
The sole reviewed audit-reader locator migration below preserves every
credential-cleanup assertion while following the corrected UTF-8 reader.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


CODE25_BASE = "715ba8c2671c7fbceb362ab59052a8a128b67668"
POS_NOTICE_TEST_PATH = (
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/"
    "PosEmptyCatalogueUiTest.kt"
)
POS_NOTICE_TEST_SHA256 = (
    "b56a28fda657fd04490b5dd055e24c524747dd3ba5b1b2e5f34af79f7e907ef5"
)
REFRESH_LOCKING_TEST_PATH = "backend/tests/integration/test_auth_refresh_locking.py"
REFRESH_LOCKING_TEST_SHA256 = (
    "719ba8b478d70e2a6a565f564b785df8e4ee7f89c0f92260891c4e7e808887cf"
)
REVIEWED_PRICING_TEST_SHA256 = {
    "backend/tests/unit/test_gaming_tariff_catalog.py": (
        "26ab1a7adb35ee4110b0357854c07f363c42cc191845d3d9cc10770f98836699"
    ),
    "backend/tests/integration/test_gaming_tariff_pos_e2e.py": (
        "98838882791dc32c9fac9a42932b3743611962f02a8e0b32cb0e5c427e101f1f"
    ),
    "backend/tests/integration/test_gaming_phase2_contracts.py": (
        "7d37f3fb0ae085fb61e92a24ffbb5415cca20dc4b26ae9f667ceece3be48d4db"
    ),
    "backend/tests/integration/test_captured_shift_opening.py": (
        "c2723589654819903ed6d5d3ae7d362e6389a18c9b4ea42becee947279ddf04f"
    ),
    "backend/tests/integration/test_gaming_co_owner_stop.py": (
        "bf30afe6916d6ad8c3547ae5de9ba94e6a1f4bc9f354d7743783d4d39e8b3d80"
    ),
    "frontend/src/modules/gaming/gaming-tariff.test.ts": (
        "03b1f1ca87c7e04c3d6e48470403ac383080384d1bc69a0282e3f9e4a0771e50"
    ),
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt": (
        "fe8f3202225b2ee0387c26bca1ffd3b6477434f17336b5cca7aaf5ed771893ac"
    ),
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt": (
        "a9db63a7cc106918c04929b3b0c02dc6fce0b9c52695a838adce83f3125dd547"
    ),
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModelRecoveryTest.kt": (
        "5a90ad73d21081150ab012ea33774457164accfa413ef3e6da5fe0be65ce0314"
    ),
    "android-native/app/src/test/java/cloud/dcompany/erp/core/sync/GamingPackageExtensionReplayPolicyTest.kt": (
        "6292de870fa7c02ecb99bfe2d81e8e99a1561b3faee8c8f5807409cf674208f1"
    ),
}
REVIEWED_PACKAGING_TEST_SHA256 = {
    "frontend/src/modules/settings/tabs/SystemHealthTab.test.tsx": (
        "0c6e16e7c782ef96463685ea8509b7f0a61070a5e4305c1540188dc7ac7d2724"
    ),
}
REVIEWED_CODE29_2_TEST_SHA256 = {
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt": "92f604eeeac4ebf0c39d9c8a13778764b2611d2ecd8b740e458d486d3b94bff1",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/GamingCentreFeatureProfileTest.kt": "e26fdac9a83f152af8ab7dae5b80014516f88f47f93a0e78978524ea9270c9f0",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinancePresentationPolicyTest.kt": "6754029ae8b59b5c9a0c1b273f8f9e735a3be243b88f8ee527be2e36af537535",
    "backend/tests/integration/test_points_reservation_balance.py": "ef4bd05349fde10b2e1c14bc2b968e388f9a76318bceaad8e471f6a9912118a1",
    "frontend/src/lib/product-profile.test.ts": "c6f6a2e6a53967c85abda6ab9c6ff343b4cb2922e4258b4b5a97f1b64a2ba6b1",
}
REVIEWED_CODE30_TEST_SHA256 = {
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt": "898d83ae44d48ba617a0b62eb8536a00239ddf8759b9605e08a9976c5bf59abe",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt": "3663476bd9d05f4ad077e1660a446dcdbb6dcf73fa4451b10e6164a696c77220",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingApiContractTest.kt": "a91358fff7ea9c147c346dd2a20941f6cac156c91f012a6bb2e1cd745fd1b3a1",
}
REVIEWED_CODE30_1_FEATURE_SHA256 = {
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/GamingDaoRecoveryTest.kt": "67be6534b8c2406417b80e7318fd513ce9df3f1b9b06ca095aae7dba96cb8c09",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingRejectedSessionAttentionUiTest.kt": "c38975352ac4cb969768e08f51991ae7d367636c4d762882e04f6aae33c5cd11",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingDao.kt": "e1eb103fdbc7a5d81a692866ebb43301a8d060226631b0d54f6fcf672c98b392",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt": "fff2bcae008980284f10fb716360a5e5e4bfe5858761c410c1bdd7b861188272",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt": "32f179c36c70e30eca5e18f715da49124313a320f018f73e8f74f9cdbebad7eb",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt": "c49ccecb37b5fec8c91068621f6b05b809a9ef95c331fb014f81916491d51f6b",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/db/GamingStopClockRecoveryPolicyTest.kt": "a191996d165e5cdb610f8a591aba585136a611a444e74c0e7603b791bc5c5fc6",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingRejectedSessionAttentionTest.kt": "501cd87284160a359803d5000fb77ab0c9aeaab8ea8dc6d485350b44df8b3800",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt": "7f8a5d364aed38b56799338b07737a34aa9e76eed0b2607092815fcfc2723acd",
}
REVIEWED_CODE30_1_DELETION_REPLAY_SHA256 = {
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/48.json': 'ed4e5f971d18dc0f7402a65bd3f9ca4224094e157e7bd80b068a07dc6201aa7f',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '69ddf22569fcf73baf9a589d524c629d129990ade6f7bd45a892d0b665fe5662',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt': '7cd46297dd83875e39e68f21564bf352c7794bbd50febd33f452d09630c1eafd',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/CustomerDao.kt': '851aeee68320705ae3db67439d9440b21a63acdefb584cac9a1b762c4457044a',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/CustomerEntities.kt': 'b348b94c416790f73adb519e30566448f32702afc7228a97df1b4934b6e5b9bc',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': 'd5dcf35eed34f3fd3fc2ab0cc6b1e73b4d7cc77c9ad20bb2af39463222e49d56',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Entities.kt': '23199787a5c26756c429d29cb41072366b82be8bc54399e2eb1c7c74986ffe82',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt': 'd86a6415bc2aa8a7c682303bc24f7d28c7f59ccf593a5c652add857e08b757d1',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': '4b89a5410ef53890b071b3aeb398aa174b35e11f055e4dc8c691cdd6b5ea78bd',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftResolution.kt': '2fe2e918ef1f5a5240fb02a67034cf98865e97eec27727f7971258593ec71c69',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt': 'c47b7f46f3d60dbca617528d15a799a432ccea0c8b46590a556dab9e88ea7f9f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': '8dd7d0fe023a0ca29d7c2d86d6d09f18d325ce3b20027ae3197e73732d1c689d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '40776c7078ae050e93994bb2c0a72c7a1d907659510dd225d9d8396f1f25d7d3',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersApi.kt': '6e14af04f35990d634a8927153601d261dedbae638a4acda5eaf9f686ad350cf',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersModels.kt': '4440d4df905e3853162be4bcff39037d443275641ee91d6ed6c5613015679ae7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersViewModel.kt': '9035607b527888720ea491b9f9030e67d3be0dc325da2f63686a009c76285eb5',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt': 'b0cd75ae324edcd5ca1203dc14948342491f68aa9141f394abb2d11abe60cbf8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': 'd0a23da7fd3a1b8b6a14ff7f80ac264af7ce4aa09a4cbda85a32f2517c2f266e',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/auth/CacheScopeTest.kt': 'f02ca9009e3367f163ba09098372669092ced8c2a8ca22d5485741c6f226394a',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/db/ShiftResolutionPolicyTest.kt': 'a643694d9662ea2a0fe4ce980cfd512436c6fc6f1fd86ba5d887510efc7fdfec',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/net/CustomerDirectoryEvidenceContractTest.kt': '1968295eb6485a00cdcef1281988a047c66ea88e072ce32b6e22328372f4204b',
    'backend/alembic/versions/0073_customer_deletion_replay_fence.py': 'e51b8e23c0ac0be960c32df61d3192c5148aa2adbfea860fadaa6b64c29fcf57',
    'backend/app/api/v1/customers/router.py': '219bfed3e7497789727c5fca20589c5f44f7f7aa4dbc44a3004ba8b79689cca7',
    'backend/app/api/v1/gaming/router.py': '3485f73cf572863ef4f8bdd1e132c10d84e2e2fda2a77a392842beaec246a396',
    'backend/app/api/v1/pos/router.py': 'b1530c67aee5d2af1e70f7a2300f736f5fe2b3ebccbfeef9d066b23e0d3e345d',
    'backend/app/core/roles.py': '556d305d21598cc510f8523b4bc420518b06b955613f712bedcb9621fd2d8e2a',
    'backend/app/main.py': '51f2d88341e3d21a90c69359f259a9a2470e137b6a1d86698691744d7c93469a',
    'backend/app/models/__init__.py': '282230862ac225bec3f2f8ffa4f80d9360d66b8becb9ce963cdd99191a0dda7f',
    'backend/app/models/customer.py': '25d8b7f8867eccf67b020403b17ff43af081399948bc21b2ce3e33962f443a83',
    'backend/app/models/gaming.py': '90b5b6e6e60a0de7b9113e6ac5de23c042480bd8670761aee1ab7495909931b3',
    'backend/app/models/pos.py': '98c62a3dcf31e0a8439ed5933e1770d897a3911bdf6fcd00f9a7beb649d4d673',
    'backend/app/services/customers/deletion_fence.py': 'f95200aa156b42ed587cd7d2fa15f424f82767ea5ae7cb2f3274d0202e54fabc',
    'backend/tests/integration/test_checkout_claim_contention.py': 'f79adb4c6b082bd51fcc0dd697ecc1535b86e45ba2607583c304ec435d3935a6',
    'backend/tests/integration/test_customer_delete.py': '8952d317f0a4517bb5118f1900854daf8bc8609782817e2575e3a7f508ab1c6c',
    'backend/tests/integration/test_customer_deletion_replay.py': 'f507dd21a24eae1f2a9561a8c4055f9e129f7426e34ea219a78a628b356b1216',
    'backend/tests/integration/test_customer_playtime_draft.py': '0866a4b317cd915c88ef448292a42cf885e0aa13a3138008ef6008f6b0382a5d',
    'backend/tests/integration/test_gaming_tariff_pos_e2e.py': '561bce88b6fad16faf19c0a7e106b480a110609d0ec0e0fe584c83e98e9a14cb',
    'backend/tests/unit/test_customers_router_upsert_race.py': '54347746c08f9a542d12935dd947ff4edd58baf131bffdebd6154e2eb921811e',
    'backend/tests/unit/test_gaming_reconciliation.py': '0fa654889e3f4f1cdcf28ff62f99fbb5d1c2646d71c2574bf47c19962c7c7214',
    'backend/tests/unit/test_membership_benefits.py': '3a306a748a5583af9e8c8c8861a056218ec128feaf67b4cc6d5b3775a25bff0d',
    'backend/tests/unit/test_operational_route_integrity.py': '3814a5a683b5b694064dca09b7179b366f3b686ea357314eeedce142c6997a4a',
    'frontend/src/lib/erp-api-customer-directory.test.ts': 'aaa1cd1e93ea29bd3d269efda503d4830ae3b182988e1ee5f37bc7f0e0d2b499',
    'frontend/src/lib/erp-api-pos-settlement.test.ts': 'f38bddfb347f33989b7566ec11336f79d139953c6b48a2de79381f5af3e7017d',
    'frontend/src/lib/erp-api.ts': '65747d9001ed333d93d840f119297768e6cd46e2adb1721be4b5894b64c1f36f',
    'frontend/src/lib/retry-drafts.test.ts': '05e0b325414fbb0be8d66e1d7328cf7a6f2d043e9609def59902ca7e5d4d0d15',
    'frontend/src/lib/retry-drafts.ts': '657be62ed9989faf2c83de80545a5a878ea37ba55fd529fbec905633d556801d',
    'frontend/src/modules/pos/LivePOSScreen.tsx': '03f1115fb6fb29c3e6c512d50de38bf8f888ae587444db064dcc9bbb01252b83',
}
REVIEWED_CODE30_1_RELEASE_TEST_SHA256 = {
    "backend/tests/unit/test_release_contracts.py": "be3895b1832adc5ece154682107195ba96bb39008f38faabcf9bd9541f18af10",
    "backend/tests/unit/test_remote_assistance_contract.py": "6158e31cbbb74455e247ad161c9c97da844081152fd9da79dd7e8a19a2113216",
}

REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256 = {
    "backend/tests/unit/test_release_contracts.py": "f8157a52d62a20df2c2d9180244a0b7891df773a6421a2b5e9ccbf01d441260d",
    "backend/tests/unit/test_remote_assistance_contract.py": "32fdd6b87e3bc50cb146c9ed1888592f1ba43d568a8b996692b0138eada6fd1c",
}

CODE30_1_BASE = "3b534fdc76a5463475d58f44686f91608e1e2601"
CODE30_2_BASE = "3ea84be4718a794d5a2e8efc7ac9bcacbc0cee01"
# Tag v3.1.30: the PR 16 merge commit released as Code30.3.
CODE30_3_BASE = "ad5adfb93c3488f1f931ca27da53824aa57d3dc5"
# Signed v3.1.31 / build 39: preserved as the reviewed, unoffered Code30.4
# source. The corrective v3.1.32 release is checked by a separate overlay.
CODE30_4_BASE = "5bfa54c8d960a91e99144d2b04978ea73a6196a5"
# Signed v3.1.32 / build 40: immutable base for the additive build-41 UI patch.
CODE30_4_BUILD40_BASE = "b503290a48ad3693b3913c5a77b1f7bbce219c46"
# Signed v3.1.33 / build 41: immutable base for the build-42 UI polish.
CODE30_4_BUILD41_BASE = "099daa28ea5b9cb3c4b167a66c82302896ad4acc"
# Tagged v3.1.34 / build 42: failed unsigned image-gate candidate, never retag.
CODE30_4_BUILD42_BASE = "1c1c7582eb8d6d6c509ddddc159014af10ce5f89"
# Tagged v3.1.35 / build 43: unsigned; cancelled before signing for TLS inventory.
CODE30_4_BUILD43_BASE = "8418e349eac0707ef62629f6cd3b7dc434690436"
# v3.1.36 / build 44: immutable source for the build-45 quality overlay.
CODE30_4_BUILD44_BASE = "d915a66c9dee0d22c1a7018e2e79bc8ca9e0d7ab"
# v3.1.37 / build 45: immutable source for the build-46 operational overlay.
CODE30_4_BUILD45_BASE = "ee025b5b78dff7397e16612cad80aebd1a4904d3"
# Signed v3.1.38 / build 46: immutable, unoffered source. Build 47 uses a
# separate overlay so this historical allow map never moves.
CODE30_4_BUILD46_BASE = "b743d7715d22c5ce92f79edc9a371df28930a6a1"
# Published v3.1.39 / build 47: build48 extends its frozen bytes separately.
CODE30_4_BUILD47_BASE = "986584a4e24dc6ab777ab89afe4f6fec374229c6"
# v3.1.40 / build 48: immutable source for the build-49 UI overlay.
CODE30_4_BUILD48_BASE = "4058fb29e70789a9bb3fa62b2d580330b25db8a3"
# Published v3.1.41 / build 49: build50 extends its frozen bytes separately.
CODE30_4_BUILD49_BASE = "a834b63d32c45513ab5c8fd9d4de417acc0a96c6"
# Published v3.1.42 / build 50: immutable base for the reviewed build-51 overlay.
CODE30_4_BUILD50_BASE = "29e32b440ab8dc162b6c8f5d40f8283fad53ce04"
# Frozen cancelled/unsigned Build51 source; never substitute it for deployed Build50.
CODE30_4_BUILD51_BASE = "a44397d53d94fb4c83b3fc9ffe696dbf4dce3168"
# Withheld v3.1.44 / build 52 source; build 53 extends its frozen bytes.
CODE30_4_BUILD52_BASE = "f78d567b2093671992be289133af22637e6d7b0d"
# Signed Build53 deployment refused before migration; immutable predecessor source.
CODE30_4_BUILD53_BASE = "8506c7abdf15c92029226849f42b1b71fd6878d6"
# Signed/deployed v3.1.46 / build54; immutable predecessor for build55.
CODE30_4_BUILD54_BASE = "5ad146ae076f5178acc2c8e4cb840ecbb0d0343a"
# Signed but unoffered build55; its failed-deployment source remains immutable.
CODE30_4_BUILD55_BASE = "f1be9f9ed62e535cf845eb9bbf678ddfe61b0e56"
CODE30_4_BUILD56_BASE = "b5a61d774f0eb232db8765322450fb3987fd7e56"
CODE30_4_BUILD57_BASE = "dae7dc09911e6d0c724b235f0e6fcb5419c244c7"
CODE30_4_BUILD58_BASE = "6eb61bf097afb7d6e306f3878a64f266adf451a1"
# Signed, unoffered Build 59 is immutable; Build 60 uses a separate scoped overlay.
CODE30_4_BUILD59_BASE = "226f1dc3e29d6a521153338cda9fc67f31b2087d"
CODE30_4_BUILD60_BASE = "3401d1fb985f272c5cef568421cf3638c2c2e528"
CODE30_4_BUILD61_BASE = "21b162e39737fca27f85176523c717c798ca8ac1"
CODE30_4_BUILD62_BASE = "c0a81380fa104f843f7857d0c95d1b705b1f1d1d"
CODE30_4_BUILD63_BASE = "83cfea900df093f2af3406ca93eb179c0da29390"
CODE30_4_BUILD64_BASE = "6e783ababf508cac7758de1f7411b47dedd5d66e"
CODE30_4_BUILD65_BASE = "9e31d0daaa5fbf8b46647a213f6e7beab1ca087a"
CODE30_4_BUILD66_BASE = "77356ad775df549ee526f667483f9c456fe3406f"
CODE30_4_BUILD67_BASE = "6224fccac9be7f32c0119ef73b8ed66f9c1aec3c"
CODE30_4_BUILD68_BASE = "a207fc4df01d021c2f447fe31d2aaac550311946"
CODE30_4_BUILD69_BASE = "0b15b6a87516125b4ef2628b7b89b84853f3058b"
CODE30_4_BUILD70_BASE = "ab5db9dab901cab31a97899ac8a6789ad4819c89"
# Immutable deployed Build 71; Build 72 overlays the complete new source delta.
CODE30_4_BUILD71_BASE = "b9b19bd2462e0f417922849a455e12116e8207e2"
CODE30_4_BUILD72_BASE = "c6a1697dd5a2dfa52c23225e49535dd69a02ef51"
CODE30_4_BUILD73_BASE = "8e650723f7e559c84819ef56fe933260fe3fbd94"
CODE30_4_BUILD74_BASE = "272b8e5197fbf9c51939e87946e936e04cf312b3"
CODE30_4_BUILD81_BASE = "0eaff836e8b0411ab21ccace04468f3d1cca613f"
CODE30_4_BUILD82_BASE = "eb9dbbd99fd9d0e98fcf02cd1534c9720ad6e7a1"
CODE30_4_BUILD83_BASE = "d1bf955cdea25726af2a6996fd1a331aea8c868d"
CODE30_4_BUILD84_BASE = "405407452507930bac0e4eb8021fe0ec8eb09ae6"
CODE30_4_BUILD85_BASE = "4f46b55f214b064e5059a6a41cff4019cd4791a8"
CODE30_4_BUILD86_BASE = "88f6c94c10065206c7433bf42b90b84fe254ca1e"
CODE30_4_BUILD88_BASE = "636b4052b1bc098b6908ad365a4d3510bc8b23a4"
CODE30_4_BUILD89_BASE = "4060ad9c72db9f1e05859031173a1fead85577f2"
CODE30_4_BUILD90_BASE = "87aad9c2e67bbf9e04d32291229d3d33d571444e"
CODE30_4_BUILD90_PATCH_BASE = "f450007ee42c2a109ff648b8e95ddf4e8b63b6cc"
CODE30_4_BUILD91_BASE = "402376a7099b9dac489bbb52b501774d5ac32651"
CURRENT_CODE30_4_BUILD = 91
CODE30_4_BUILD80_BASE = "66317203a6db380962824393293e21d4d59ed6a1"
CODE30_4_BUILD79_BASE = "9cecce5b035d0341ad390d9818a9f8162edce2d6"
CODE30_4_BUILD78_BASE = "91fd778cb56c1867eaca2eb6a4713607c92e36c8"
CODE30_4_BUILD77_BASE = "f3178f70b4994c46fd0d2e48af76bbb7606c941b"
CODE30_4_BUILD76_BASE = "2c9f3e779de4c24078aecb6d351b468e545aabcc"
CODE30_4_BUILD75_BASE = "b2a53816213399a614a24d4ef507d7512ef18060"
CODE30_2_FREEZE_CONTROL_PATHS = frozenset({
    "scripts/verify_code26_regression_freeze.py",
    "tests/test_code26_regression_freeze.py",
    "tests/test_code29_installer_correction.py",
})
CODE30_3_FREEZE_CONTROL_PATHS = frozenset({
    "scripts/verify_code26_regression_freeze.py",
    "tests/test_code26_regression_freeze.py",
    "tests/test_code29_installer_correction.py",
})
CODE30_4_FREEZE_CONTROL_PATHS = frozenset({
    "scripts/verify_code26_regression_freeze.py",
    "tests/test_code26_regression_freeze.py",
    "tests/test_code29_installer_correction.py",
})
CODE30_2_AUDIT_PLAN_PATH = (
    "android-native/audit-driver/plans/code26-gaming-finance-physical.json"
)

REVIEWED_CODE30_2_SHA256 = {
    '.env.example': '66fd8cd61ac04567a1dfb62d4c01544703f906891fc389bccee7237112bf5798',
    '.env.production.example': '03f61cec1976d892fcc8811415a1c28d4a2ddb159fb59fc362277a354b7c419c',
    '.github/actions/scan-production-images/action.yml': 'b53dab26ae6210b989efbec5d51ad2c5943438ab4e22f0bb33f169d7d627a74d',
    '.github/workflows/ci.yml': '3b2c72c546451f1c5f09d170c0e86fb0febe30e8239b2a682ded2e8c575ee482',
    '.github/workflows/release.yml': '5c286c572df8a571198891df341c11c49f049b2c862fa8449e17ccd941fefb6a',
    'AGENTS.md': '8f35996f40e1605fbaebe3c1aea5c9298358a2102a29db6714fdfa9d88454219',
    'PROJECT_STATE.md': 'f903c4c8fcb5718444d060f771527b495aff6905c78bc84305c7f5049ed1d556',
    'README.md': 'a7f0bc467e7ad7a2c1017ee16ca6aefffb38534013cf482c707da37b49d9dca2',
    'android-native/app/build.gradle.kts': '670d78a194343f219c0c384cf415850c5f9b79b2b21f825daccfbdba288ea06b',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/49.json': '2413682411447dc1e2e592dfb76bd6930777d562195cfdbee4f9cdedc9cae907',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/50.json': '1d72e3af8f5b966a7716827e5b10bf2f7a0655c65f942170c5b5b50c7133b43c',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/51.json': 'a4595ce62288cf3134a9b41c86e8b2286c95198ec5fd25b87e78b524c1dce968',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/auth/CacheIsolationRoomTest.kt': '094ef0cec067a8dee1003ace2e1a86389b588e796d8c127803b6b03b62dbbb64',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/FinanceOutboxConfirmationTest.kt': 'd11c2358ee46d7257d1399d3a323b725b9b283a1f0355a837789646c0f79f214',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '2089676b2851ec8b74cb9ba772e026617d9d092482584e4a15e3e6db4c6a2af1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDaoTest.kt': 'ee3afc90b89d080a2889a00b88ae57ba7a53a3144162fabf821f7f24c12a9e5c',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/ShiftRejectedOpenRecoveryDaoTest.kt': 'af83b4a12d3f5a3747dda1616b2e882b85fb53389a8993a6fe489f7e925409b8',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/finance/ExpenseReceiptRecoveryUiTest.kt': '0a53aad7dddb9c2e707441246ab61574ed865c67aede6cb0059b27d6f4368d38',
    'android-native/app/src/main/AndroidManifest.xml': 'c4000f524a447d72bc7d8e01df58a3959ca4dcea390795264fdaa306aa9947d3',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt': 'ba4c5dce0016b9dde01f685cd18102d8b7eca13882fa8cd0c2d447a93fdb37dc',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': '7fa9b9e7bb425cc3098c942d1a0224f4d3d6b0cbe89bf99a6d27765cd014aed9',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/FinanceDao.kt': '8132f786d1f46bbdd5905ffe4062007a460c2355f5f19c3bd2290a75c2e1b76f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/FinanceEntities.kt': '825afbe6af3694b15ddf1f2d28ed9715d272552032597c77d37469714e22806f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': 'b234dd77e048f3668a80c68c63162103d9ad3017fee78471830a86315e173e2f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/OutboxSafetyDao.kt': '0c564fdf7a0f80d10a43ac37e0b1d4fce4887caae8203f2b29fcd5be3a93d470',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDao.kt': 'dbd9b6e72b9924b5517fc1487864eb5b36090bcb1608a5bcd54418646fb9ced1',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftEntities.kt': '1db400d4c77007f0aa9ccb66a637600c4874de7b94d6c36ca25239dd7631ebaa',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/DiagnosticRuntime.kt': '9b5c0c5016dbed2849ae27d42790f22d1a340d19d84f9aa37972fe8cc64bcc5a',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/ShiftMapping.kt': '566d4b71300d912723051d45bcf843232bba5df045fb7f49403768d4a2af28cc',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': 'd78000cde7a17264cc2a15e73dd5cac0a45968b3f7299bef7b1bcb31f7e8e2e0',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/CashExpenseShiftPolicy.kt': 'b934dd5678e8ecf05999c84b0b2a54dbd415879df9c95ef8053916ecd9accf78',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/ExpensePaymentPolicy.kt': 'f8bcccca22bc564c27fb081c13b0ed09be6c334b3970b4f792faadc64ee789b6',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/ExpenseReceiptFileProvider.kt': '8f30a31561a1d32b21be8a6f1fa81e0d2bd3c5ca63bc24bda415ca6c2caeca89',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/ExpenseReceiptPicker.kt': '72a025f4c3a6cf0f9f73a4f51ce57e71c4a3f49b6e1d938bfd19854a6c68ff21',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/ExpenseReceiptRecovery.kt': '5bd22166057cfc58bf7b60148c0c9e1ce54086cc9cb6ae95b676297b09f97f28',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceApi.kt': 'c95464b3fc04a59e6fb3dcd3ccf6b289446468dbaa726ac7a044bc05e5b045c9',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceCacheMapping.kt': '44b9566e178362e9a45ac53ea34d21a67e1a89192f8baee2953d8a47ef0692eb',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceModels.kt': 'a66ca5f75c5179ec3eebf74257cb0a95eca299c39078cfc28aee0a719386ea36',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt': '7e35db04d4076fec0fd1ae04a92eaab24d7c735fad10b24c3ca5c60111c0ad6e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceViewModel.kt': '2712bdd41d9fa26820139a697a1bfae4dbb7a62f89c1b40f97b5e7c2f6b55f08',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftApi.kt': '99ac35124372bf85e92e13a7a2f9a1c3c090797b38f7b64618c45a73482e9a1f',
    'android-native/app/src/main/res/xml/expense_receipt_file_paths.xml': '60aa51d686b9b96b1787aecaf0338737765e0c25b4658825d8ced4ee5f9b2b13',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '3a581f59363d824cfe3a095906e2b29b98d8d729202f8754af6e41928f4c2503',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/auth/CacheScopeTest.kt': 'eed46c2ed750d5698e34a4aea2c78f487932f3dd4eb4e114fddf1e99b1536624',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/ShiftAccountingContractTest.kt': 'c4c72b9cc6790f7ef8d0e1083001f77ebb6a16a673ac21eb5dd70c43d5502f9a',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/CashExpenseShiftPolicyTest.kt': '2574bbbe631326280e899ef86496cd2d47133041869cbe64f2cc649a71b59294',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/ExpensePaymentPolicyTest.kt': 'df5bfd67bc909b17dc36fd3101afba060b4e504ef5d29348863278b27e374799',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/ExpenseReceiptPolicyTest.kt': 'bd22b3e304e19639b5726a58e8413e064c46564879ddaec2e05083ac4b37ec5a',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/ExpenseReceiptRecoveryTest.kt': '5558b10d75ad4b5908545967c28674ad37b78cf0ce5e1312ee327b4edca54a45',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinanceFormBusyContractTest.kt': '3b0254bfa48c55b375a61d685b6bcf786de677c687246ea1552c7d99183af9ab',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinancePresentationPolicyTest.kt': '1acba44fca0131c0f64a236474ef1cfc29ab266b2923f1ab02acd9ac7faac75b',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinanceRefreshArchitectureTest.kt': '312c7a28dac459ae58c0af624b0791c3210ab5aa80c1b3d3aa3e3654b29f5e85',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinanceWireContractTest.kt': 'b79a1edf5e81321b48b2a58975fdb5e0d0fe3637bf1cbb9a03e7b068f7954f97',
    'android-native/audit-driver/plans/code26-gaming-finance-physical.json': 'c5657ca804eb994724d0a216c3cdf789e4aef074a2cd3a1c203003c8d71b7bce',
    'backend/alembic/versions/0074_expense_receipt_evidence.py': '7809ee7ce3bf3b417e6315a0818aa1ea491265fb9d347f5bb48053a182b72835',
    'backend/alembic/versions/0075_google_sheets_delivery_outbox.py': '5afb8a1ca5b0f4e01cbcc195455b1dbebd7099f47c428e62ff81f506b7e2254a',
    'backend/alembic/versions/0076_google_sheets_mirror_config.py': '0d997527fa19142f3a22196f9ba0c5d3a47041e14d7de99f93f50b0034ba2772',
    'backend/alembic/versions/0077_modern_cash_expense_drawer.py': '64eec1b7d6f803c40eb972ae4302fa30dee8283736b5f3804a818a54b00bcb09',
    'backend/alembic/versions/0078_finance_cash_source_corrections.py': '92b138402555bd456c12a44755dd2253d41d0e43b68a47f7612b4c2a28dee902',
    'backend/app/__init__.py': '3a2d88986b5ede4cfbe3815d507473de0906948ad9e83c44263df57a821756cc',
    'backend/app/api/v1/finance/router.py': '9b7b1261967e6d7f71b6a3c737a842050654069c16fbd834d89474e5313c1f54',
    'backend/app/api/v1/memberships/router.py': '81010109cf22243468cd89c46fd42548d71a1cc46c4b9b94a272b20115dab41c',
    'backend/app/api/v1/pos/router.py': '08e592d0b8b3383ec0150a87d14b1158496c90d983e1b9da9e39e13b4b56019b',
    'backend/app/api/v1/router.py': '0f0e7d3373440f6640ac97e9d3e4d65b55b8d4c5f36f369ac75a7128d0932184',
    'backend/app/api/v1/settings/google_sheets.py': '06f1db71cad62abd0e6c0431f0856faf228948cba56639b43207f84cf95d8fed',
    'backend/app/api/v1/settings/router.py': '95b5dd0b65b6ee41e0c253ee80477452a19651698914c6f5660ef271c2a5e205',
    'backend/app/core/cleanup_replay_fence.py': '98197540c36d5b7e41011dab31c505d40dde254d126a07e32d5e89c4a88da6e1',
    'backend/app/core/config.py': 'aa711049503fe97da5a0bce887e574e11cbd6bccb8d98709e6abc0f206c01a90',
    'backend/app/core/idempotency.py': '0344bd3214d992138ce41d739c4f368c54ec64207b5e23add533c34bc9060466',
    'backend/app/main.py': '79971c4d9a947b3faf460100ccefe6e46240aa9d21844478189eab8dd7c5c8a3',
    'backend/app/models/__init__.py': 'ec878311f61767145e0aef178dc63fbd317d92d960412098793fc823f1ab6d7d',
    'backend/app/models/finance.py': 'db63f098495f232968e67ceb33df9ac29592eac6c3373af81df8bd0db5e8bccd',
    'backend/app/models/google_sheets_delivery.py': '6796bfa531bc11601123c8b1df5a0efa95f1cbf427fc7efca5851a666687f972',
    'backend/app/models/tenant.py': '38402bbb35fe340e4c208719a39428ee47d188e803574b6527fddfd93416653f',
    'backend/app/services/accounting/ledger.py': '79fda3b6141d9f3b23cf047d5464602dd410c0c2e2c63dbb61a8100ad094db93',
    'backend/app/services/audit/recorder.py': 'c4ec6727c898c523fe05965f16ffeafa4231a13e6cf493993d2b9af3fc665380',
    'backend/app/services/integrations/google_sheets.py': '28f84828deba7cd9372234ca9856da0dfb1c2c16f0adce1fd98801a15f42472f',
    'backend/app/services/integrations/google_sheets_mirror.py': 'f8dec72035821b7f2fe1628f921f43112687a44eca55f0b4fff0ca0f9bb02f3d',
    'backend/app/services/integrations/google_sheets_runtime.py': 'ec46a14d7f9751e8f1108e4ac068bb6e50178f3f72301950e43ffddd707c7ef8',
    'backend/app/services/integrations/google_sheets_secrets.py': '07063a73737e9f09194af502145e8dbb90de15859218a00eda355969ecfe2940',
    'backend/app/services/reports/aggregator.py': '8badfd44ddd7c48dc044b71e1628ba46ec39dc318ec8671f5a988bec2fbd8ed5',
    'backend/pyproject.toml': '27c2ecb01e484af01a6d044b8336be8a98ec0793ce0297b2889df6c954db2955',
    'backend/requirements-ci.in': '6fd9e8fc806692da3fc44f64a14cdaac29be9084d03b1bc6bd93bae2f65f9824',
    'backend/requirements-ci.lock': 'f77e16af56632cecac34a6e2011f8570b0fb05bce8caec089272a5a4e57a8fe9',
    'backend/requirements.lock': 'cd319d2a4dc1c29497d7470f4cc8136a126e44d516b731873dade51c6b2d9b81',
    'backend/scripts/physical_audit_fixture.py': '6ec73f1155a8a4e7a8026325420393dc7ea65eaa6341693cc7fec361e86eedbc',
    'backend/tests/integration/test_captured_shift_opening.py': '1ba2b8ef28fb24ee04802822e616827199ffc2e3f3d7adf43a4f6083bf560406',
    'backend/tests/integration/test_code21_cash_expense_compatibility.py': '68bde11fd81d68b0b528183943742f9cf3aecd58c0c79ea20e2846f595bad111',
    'backend/tests/integration/test_code30_finance_migration_downgrades.py': '858ca43b66e99db731ea1d32022e086868c16fa4953c5035e35d91a134d4567f',
    'backend/tests/integration/test_expense_google_sheets_mirror.py': '44abf67ff4854d440be616aa837642aeadb86ebcba9137afe3788762bbdddf9c',
    'backend/tests/integration/test_expense_receipts.py': 'f360415385d7d5daef970e7fec600c154e710225ef9bdea7bfffb4e7efeefe7b',
    'backend/tests/integration/test_finance_cash_corrections_migration.py': '74cfd8cd36f218b07139a1ccf5049ea97d3e3db1c400c3e0be91860048417f3f',
    'backend/tests/integration/test_finance_google_sheets_events.py': 'a0719b4943e3e261f588e21fe29933d2eded6cb457432a75af68dd7e3bae816f',
    'backend/tests/integration/test_finance_source_integrity.py': '2e132bf1b672446f0621b2d1c3f0f1b1f276779af0deaac9ec7fe1f7ee74d74b',
    'backend/tests/integration/test_google_sheets_settings.py': '76bb0937c9ab57d4df7e07a86f9910b7109642597ec9270967ca000df9f636a8',
    'backend/tests/integration/test_inventory_purchase_accounting.py': 'b667ba256fa4119f5a334eb3b8af5f7f54c5da283df7c4043b362ceb9cbdce4e',
    'backend/tests/integration/test_membership_migration_downgrade.py': '4cfc5a04e1fba35d57af10d2f0b8037e2350865fa5fb7a601bf7b13c2ebce78f',
    'backend/tests/integration/test_modern_cash_expense_migration.py': 'e4205c36814dc532bb69df446c307e8f76eab61e0297c55be571e4ad6d54832a',
    'backend/tests/integration/test_modern_cash_expenses.py': '59dc6cb54c042a8611a12ff9b1730dfd8202d6cc5ce1acadfda9b5372357a4e6',
    'backend/tests/integration/test_pos_refund_migration_downgrade.py': 'b7e3d6e54279a9a1b86c8f385f474c320fd0a562998f78a2c56e5ca7cc6d2638',
    'backend/tests/integration/test_production_seed_acceptance.py': 'ea7cca2c614df9b07af49a84237a17230c4267836b987798f94a18f4d6faa5df',
    'backend/tests/integration/test_report_branch_source_integrity.py': '2f68c8e5815a5b0a30bdccd342eca81a2cc25a6c1f89a92e9695f6ded58898fc',
    'backend/tests/integration/test_tip_payout_concurrency.py': 'b653d351d4c86f5c85752fbc41a24549a1c4514d39c2d010fd0d3dbd1aad2bc0',
    'backend/tests/unit/test_accounting_provenance.py': 'bfdba1611c72bff1e6da037d77d0cc55a93e8c22c3321b1894438b75134b3e8c',
    'backend/tests/unit/test_assets.py': '4d543c1280926c5f41caf9e3f00ef4cb1e975696a434fe9f45864fbf0c63db63',
    'backend/tests/unit/test_audit_secret_redaction.py': '101f6452b0891df196d9d12345643ab57ddb44f30567dfbc1540d0bbf8ef8a0f',
    'backend/tests/unit/test_capital_entries_idempotency.py': '054ff548682988c96c00b9916e5dc160a205e0ea1456bcddeffac1528536b903',
    'backend/tests/unit/test_checkout_claims.py': '40f07f0965bb6ad2fa201348ca1e6be6a2cd8ec13e8ac07c457d548be73ccf36',
    'backend/tests/unit/test_cleanup_replay_fence.py': 'd8df1132b84c0e5f66232f707e9c12509d58113e921c43ad71c6b8760752f81a',
    'backend/tests/unit/test_client_compatibility.py': 'fecc5ce4dc39d75ab485a4962f3c2c971aefdb585f043bee8db097302397a809',
    'backend/tests/unit/test_depreciation.py': '8370f2966c898f0d6c79d15ab67e86f90b058a5115925c108e80deaf8999f4c5',
    'backend/tests/unit/test_event_ticket_report_integrity.py': '0c77c9d5d1f7c1c458447b8c9144b4c370d6a0de8cbf7f0f8d68d55590e48210',
    'backend/tests/unit/test_expense_receipt_files.py': 'bec15e1718f4aa3b0361d3dee26a5ade57fe2d7130494ca357e728f6dd6d910c',
    'backend/tests/unit/test_expenses_idempotency.py': '7124464e657c889459eff66d7f195b0ee37ab812b5203f7071dcce05cc5b0999',
    'backend/tests/unit/test_finance_branch_scope.py': 'c181de828a1bfce3a259897436c0c77825089adcd326e7a2f587edb98f72342d',
    'backend/tests/unit/test_google_sheets_mirror.py': '2eb847388cf602615c601b4dda1bbe7bf92ceb90fd96e183fc088f10c7fcddab',
    'backend/tests/unit/test_google_sheets_secrets.py': '431dff200e05f859415eea6e7aadba9e3b0ebbbf0bf82cecd7e106491a8a461f',
    'backend/tests/unit/test_google_sheets_sink.py': '49845165e4d67d3ae2f4343a2eac94d933838cbc04cc3655276cfbd610add09c',
    'backend/tests/unit/test_manual_collections.py': 'a632516c4e6ea6aa3a9f16bdb3cf08f2ead5658ff1007d88524a27c7629977ef',
    'backend/tests/unit/test_membership_benefits.py': '151b40c9fe0feb4518dd381ac380bc828dd8c0a3ef03adf28cf12972ccd8d71b',
    'backend/tests/unit/test_membership_google_sheets_mirror.py': 'dfb6c42b3b4e1878fbf6047454450b1cd2171fda1bdf783973d86538ad02cd5a',
    'backend/tests/unit/test_operational_route_integrity.py': '24a98fd7d2ecbc46be304545877438f85bf9a883828fff6f08e789c1b1eb41c7',
    'backend/tests/unit/test_release_audit_fixes.py': 'd6706b64378c8a36884fcb5a36b7baf41fd10c2cd78c70722e95e67b3ae6f0b1',
    'backend/tests/unit/test_release_contracts.py': 'c64f20ed978d61e47cdfa999695c4b56c59486432de97059cc652ca5284d3638',
    'backend/tests/unit/test_remote_assistance_contract.py': '7507fd3dd7b5b9ae016bef8980bf1af33622c17fcd3726541a039b1ab7c04498',
    'backend/tests/unit/test_report_roundoff_reconciliation.py': 'b4cbf5e7c80a08eb55f7eae08e48a1f4a3c9efeec87fa1c26281211afe1b7635',
    'backend/tests/unit/test_runtime_release_parity.py': 'a019ae232496fdc50a4bcfd57aabbc4641824a4ae472118113b73c03eee43028',
    'backend/tests/unit/test_settings_timezone_validation.py': '06c4e48ef802e828e50c6736dec36476ffbd490f1d3286a21ddea103d36a763a',
    'backend/tests/unit/test_tip_payouts.py': 'ecfd81049f24179c7a12c412dda4ea680613dbc5cdf5c0a8a6ca39a81d87df99',
    'backend/tests/unit/test_tip_refund_ledger.py': 'e74d1326e92eda95d5e32985bb6807c651d6547ce92d1d7e4a631099f5d0fc8d',
    'docker-compose.prod.yml': '6e1812b5ccefb1699852b04d1935c4eee293b23674bcc5b15c5ca49fc94f5274',
    'docs/CODE30_2_PATCH_CANDIDATE.md': '10d78d1f46a9ccf1f8e2e62afc1ee3ba618193bb38bc07f280f9d4d09cd085fb',
    'docs/CODE30_2_PRODUCTION_TRIAL_CLEANUP.md': '5cf3171f0ee7060672c764ca14a73781061a69c384a557c44af3fdb7241e37f6',
    'docs/DISTRIBUTION.md': '353c82284e479a59288ee5a00575a6972c2a7c03b7844ef6e6c8847348645e9c',
    'docs/GOOGLE_SHEETS.md': '125b7bae2fc7f4c32f17b24af0f45dac179e4044bf8b32c8029ef781e8633de9',
    'docs/PLAY_INTERNAL_TESTING.md': '665f405ebefd1f569c60c2c5b832616b3912e84b2528296bcf4bd74a3a7033a1',
    'docs/SERVER_DRIVEN_ANDROID_UPDATES.md': 'd159094ad70327b50de834b246c05646c4d4e09bdb9b6d77100233a0c3c8ccae',
    'frontend/.env.example': '7a824bff9fb42f1c71cc1fc1d797991426ef488bffd1678973083c880401425d',
    'frontend/CAPACITOR.md': 'de6a9586ac0522b54e1530fe7a47b592cd516b2f418a6c66e6f59eb95ea253bd',
    'frontend/ios/App/App/DCompanyNativeApp.swift': 'f94b30ad03e3f24ac9bbf7e6e14efe928f86686eeea6fe69f0f2fab564022428',
    'frontend/package-lock.json': '95d256dbdab21ca635b2a78c2e6553eb46e7636dfd77eef24061c1922f41a712',
    'frontend/package.json': 'ec288274907b2751b9046cda34c26f872ddaeb5a4ebaae41c93197cc8f5bda93',
    'frontend/src/lib/erp-api-expense-receipts.test.ts': '8c107ca318b825c7aaa90019690a82bfa1a17a1192b3c96ccb7348956c4f9b11',
    'frontend/src/lib/erp-api.ts': '5710cb2e3e01a20fa8e35c7ebc8fa4a08fbf8650f753af0c2008a43a56d1f9b8',
    'frontend/src/lib/google-sheets-report-contract.test.ts': '833222ddacf09ef1bceae2c8e3f354387cb75d5d757c3f0cdae659edb9b7fd50',
    'frontend/src/lib/google-sheets.ts': '8dd4bb32eacf0c8e1f4739e675c6aa9216aa55f9cdaff3a6ed6b495216d51d8b',
    'frontend/src/lib/ios-finance-expense-contract.test.ts': '24eb80144bbf2beb16a394de22b8d06d14db3ca8a1ea2ea404a38992cd2e4fc6',
    'frontend/src/lib/manual-collections.test.ts': 'a645155eb91f2258a2e741b97f6990134a416b0100cfd7de5aade2275185e74b',
    'frontend/src/lib/manual-collections.ts': 'f267a294daa6c57038c4edf6f1cd9b7aa10f1fbd5bc23db9472d4a2461ff63fc',
    'frontend/src/modules/finance/ExpenseReceiptPicker.test.tsx': '3fc98abcd975e95f576d65efd1da07838f95cd82eaf746318a2bb2f71a949059',
    'frontend/src/modules/finance/FinanceScreen.tsx': 'a95f431fa000252df330a900ebdcb38286670af3be92bb66c2a3318195ee4d3d',
    'frontend/src/modules/finance/ManualCollectionsTab.tsx': 'cd81af5d34397f368670b53baec56316c0fef83ff282c124c0781a87f6498d69',
    'frontend/src/modules/finance/TipPayoutsTab.tsx': '6b790bcf91613fb4d18a6b1111d721f10a9c513d596227c8955f019fd8ac910c',
    'frontend/src/modules/finance/expense-payment-policy.test.ts': 'd57163996b9f1f73c744fa8ce22b032115e9d1d4b371e9fdb5208b97d81dcdb2',
    'frontend/src/modules/finance/expense-payment-policy.ts': 'daa31c555e034be7b6fc0b56513b8f91713c050bbf00d3b439881dafae65e82f',
    'frontend/src/modules/finance/expense-receipts.test.ts': '9e1f6b29d3e647079f7516baa65ca9f21f39c2c78e723a999aeb8ea9e9cdab95',
    'frontend/src/modules/finance/expense-receipts.ts': 'ff20036bd5edde4c2bb4d36d53bb389e526ad445aeb55d262fd3a802fca9aa5c',
    'frontend/src/modules/pos/POSScreen.tsx': 'caebdc75d17494130cbf99c3ac20efc88b6548e5a7c82f7884f3e8b060e518e9',
    'frontend/src/modules/reports/ReportsScreen.tsx': 'd1e6f9e6afb9c13c005692eefd1d9a75daecbe541de8f7e9ed19b3747765c971',
    'frontend/src/modules/settings/apps-script.txt': 'cbf401b2b7612b049d338a38ab4e53f0e78d7afda2d92782c3477f7b94d1f6d0',
    'frontend/src/modules/settings/tabs/SheetsTab.tsx': '7cafb1ea0fdcf193f7629dc2dda5e5302988f50390a7db4207f99c004e015d61',
    'infra/docker/backend.Dockerfile': '6ea2f833c7a5eff6f2427a433f99b447ebabd901fdc6bc077a54ae1a39548016',
    'infra/docker/caddy.Dockerfile': 'e5f0486572636a283a81b5ed2415936cd06836537d394644b801b0b9de054bee',
    'infra/docker/frontend.Dockerfile': 'e49dd25cb75dbbf962a118cd328a0d174fc0f60b29263662d225297fe843475c',
    'infra/docker/postgres.Dockerfile': '1e627f5ba7378f3d478a44eafbec6ef9c983523ce19934256de8cd44748a9ee6',
    'infra/docker/redis.Dockerfile': '58889cfedb7886bc873e41c490ab605914cc7e2a0d25c0aa8b6ff393c7a9aa58',
    'infra/docker/zlib/bbc2ccf3-gzvprintf-return.patch': '7d00ee29be5e636d30da2890961e83e35cee0b152333ecd97a46ae2e71eb5d47',
    'infra/docker/zlib/build-patched-zlib.sh': '78691bfd52786075e8b1cb18468631e19ff486d4bffeab864e3795851baaf285',
    'infra/docker/zlib/cve-2026-85091-followup.patch': '96040ee84d0d187905283912dbd3f7b66ac2033976a2ceefe9b8cca63143d9c2',
    'infra/docker/zlib/cve-2026-85091.patch': '110ff14375733173d8aa54574473424fbd7dfe4b81f1ca34a759c6fe14b15b14',
    'infra/docker/zlib/e3dc0a85-null-guard.patch': '183bc8b9dd078a41a62de5c2d905d9b0196b45bc46f100d7e4147ec228207c74',
    'infra/docker/zlib/verify-patched-zlib.sh': '3861a94f4afeec339e80370fd7e975b2e46147c163a1bcb9e780b4dc29d35f11',
    'infra/scripts/cleanup-code30-production-trial-data.sh': '5b9fa8cf3654ef31e14aa2736af979059e3255e3adb31a3525a0fb1d16523128',
    'infra/scripts/cleanup-code30-production-trial-data.sql': '262a3c25969b551b8d903ed2b098e7304c3be70deaf1fcd7c30466c11b557e2b',
    'infra/scripts/generate-secrets.sh': '51f1c4f51dd0e4087321783ba2885c75cf873ab114a92fbdc89396839bd363aa',
    'infra/scripts/generate-zlib-vex.py': '3db0ab0c518c4cd5c51da997d61b8680aa7a10fb60fd91225fd299a39bb3d742',
    'infra/scripts/install-on-vm.sh': '34a3d17aef06b85ff83d5a19157c9c48b5671c300418c1947d25f5fd6cebd3e1',
    'infra/scripts/run-hardened-image-scanners.sh': 'f08782e27aa43b7d45c2c7e0c9e00f3c16e119b255b17e9e9a8597c8d45cbd9e',
    'infra/scripts/validate-production-env.sh': '9ad57de9b9f14292a70c3b877954f01bef7e40eb5b34cbc46dec9089ef9ac76b',
    'infra/scripts/verify-code30-2-emulator-quarantine.py': '872fe1fa068de5c4f329ffaf5cc573df8d8938a72d9e370903dc5d9bf8c15585',
    'infra/scripts/verify-code30-2-post-cleanup-state.py': '656513f46cec9d4acf128a9010a7fd020ab4f330581636d019224524fc855ef2',
    'infra/scripts/verify-code30-2-post-cleanup-state.sql': '7f04d3f18c0f2813c314751636197529af904aa34f2fb49c7de14112ca7dcd66',
    'infra/scripts/verify-production-runtime-images.sh': '9602119873f07a0fa0a163eb32b3ad58806281e14dea92d2c9c5ab45a204261c',
    'infra/scripts/verify-zlib-vex.py': '6dab14083e7313cdfe0262f3daec430ffd1de17e3736d15e70a45133bcc101ed',
    'infra/security/vex/zlib-cve-2026-85091.openvex.json': '5008f90d2b7bcdedd955d30c35618aae1f2c25c81fe3190d6adefdccab882bc7',
    'integrations/google-sheets/Code.gs': 'cbf401b2b7612b049d338a38ab4e53f0e78d7afda2d92782c3477f7b94d1f6d0',
    'ops/runtime_release_parity.py': 'b9d8348e91785e24eb4e49d7c768b23f96197c978a1c62607d27afa3edcbdf8f',
    'releases/android/README.md': '790179dffcf20aa3834b85f0cf26dd0953bdeecfb19a4bb93be3fc8a4356e786',
    'releases/evidence/code30-2-emulator-quarantine.json': '379c6368936d03223e19482cc840c2a9d2483dc9a96909fba22cd9f59911eec8',
    'scripts/analyze_code26_physical_evidence.py': '26c94d9abf88cd5211fccdcf3dddd3fe16edc8a653f8c18d0f0d1ff921e20e57',
    'scripts/run_code26_physical_business_audit.sh': 'a778888fde9676de966363f6574f733e214c5d8052f26b31dd55e733bfb17986',
    'tests/test_android_release_pipeline.py': '4a42d04a662c0da55a2969e3a37ebac4556253d80880c92f8af3c91492b98dc5',
    'tests/test_android_release_version.py': 'c3b15d5ef03e2dac384dd9ab2801d9166ac3439cae0607a9d621b84ea8c380fb',
    'tests/test_android_runtime_parity.py': 'bf06d06c8673404e8b7760a0974a876ca4b8517ff898ab57276f5146712cf1fb',
    'tests/test_caddy_dependency_security.py': '523d90bd475ef1bd71e1e820f4b5053dc26f2d1a3581ddabafee39d257797b8e',
    'tests/test_ci_docker_connection.py': '617fff5d994cdfe2e41ed823c7abe2c373e9ad363d9c553535d9d4d8a5d59b45',
    'tests/test_code26_physical_audit_lane.py': 'eaa3104cbe3faca655dcf866b05008e1a8acde3d2f456c8cb3a9b99d638befed',
    'tests/test_code30_2_emulator_quarantine_evidence.py': '5612c7dc5c7b628313103eea10d127822dbe322f945241a0477e23c9ffae94bd',
    'tests/test_code30_2_freeze_path_safety.py': '2eea4de59f8e4c842daefcf60416a36b23c966a39171a6671a4e80ec642ca22b',
    'tests/test_code30_2_post_cleanup_installer_guard.py': 'ab8f1ce3f7885038088a1d24cb4725eff3fac0ae2c996e11cbae58d86506f8e4',
    'tests/test_docker_context_safety.py': '26d848d57fb31e026c4f1c1130dcdee13dec71e037ab51af1f2c4697393ab390',
    'tests/test_hardened_scanner_runtime.py': '5efeeb8f4b514ba593a3dc5573877689df6fb496e5cf6a620973b36ce0eff1c6',
    'tests/test_production_installer_safety.py': 'f56fe08679aa450551d76f4c93399d28be04321d8f3aff2b66a67d542d05ea88',
    'tests/test_production_trial_cleanup_safety.py': '84acc4184f901cae6f1a0f2b6bcdf94effa4f4c655a84124a192f602189399b1',
    'tests/test_zlib_security_remediation.py': 'e44842f9bad30b0d852bc88229537163ea690b71b42f33637ae5ec97213a081d',
}
REVIEWED_CODE30_2_PRODUCTION_PATHS = frozenset(
    path
    for path in REVIEWED_CODE30_2_SHA256
    if path.startswith(("backend/app/", "frontend/src/", "android-native/app/src/main/"))
)

# Generated only after the complete Code30.3 source, tests and documentation
# are final. Freeze-control files are deliberately excluded to avoid a
# self-referential hash cycle and are protected by the exact delta inventory.
REVIEWED_CODE30_3_SHA256 = {
    '.env.production.example': '2d27c01669a55f951340e0b6396a2f8f21e0c3135ce9095c2e417bf0148fbc2b',
    'AGENTS.md': '5528afa7ed65d18289156759974694c82b1de9d6eff5921d917d7bc0b14d25c8',
    'PROJECT_STATE.md': '3374b2bd03ca9583eae66db807735c6575d0da84649f60a32a26c65423379a39',
    'README.md': '4e4b7aaf033df3b479e8aafad13778731ceb2849d1403b72df2409345fe60f80',
    'android-native/app/build.gradle.kts': '611f1734facfa6b068f2c67d6473ee5d30f2b4f5b0cda78399e6ea9fc39133a4',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/52.json': '9a8fc37ba4dc9af70ee71cf55571d7bca85a3b2a9230de44df6375dd9766bb19',
    'android-native/app/src/androidTest/assets/cloud.dcompany.erp.core.db.ErpDatabase/52.json': '9a8fc37ba4dc9af70ee71cf55571d7bca85a3b2a9230de44df6375dd9766bb19',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/GamingCleanupProtocolBridgeTest.kt': '32c951d3ce7d350673f2f7c5d92e54d8f65a644d8e1730fa9313b05bad531779',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/GamingDaoRecoveryTest.kt': 'b8722b402c648256994c743be1b29d8ca39194ea47a027fd0f6a216dc0145dab',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/HeldOrderDaoRecoveryTest.kt': '5c79c91383bad93ab310ce972cb48febaa0439a8fda27e30ab426e2cfc4e2346',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '33a66476e72ec8659a99e6c4671d3fb68cf9707491ec4656dcaba455205f8e25',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '69f6cec4228ba56eb08d11aea1bb5c10ab55c777958a10964717494cf0af3a06',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': 'd3337be5d19a43fa68e43f89fa285a8fbd85a66ad1e4def7dbc050d5951e7127',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/inventory/InventoryAdjustmentImeUiTest.kt': 'bf229b13147fddeda84ec1875331cc2a5eb79db027067621f8ed3029ca7c9c4e',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': 'ca1270de27bcb1f554451e05bcc05ee492ee5a725b5eea4388023d8a9261a881',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/checkout/SplitPaymentPlan.kt': '0e1d78a34f3ff09a6cf2a8b508db8c8e1bbd838aaf5d85f24ff745e2f8e9fa1f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/checkout/SplitPaymentSettlementPolicy.kt': '69cc13a137b26f11e1a7edec9ccbaf7766f34c988c02e06da21294b548595a8d',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': '925196944d0a9f8e7cc99d3bdb24a6e95caa9180560d6fab87f080d821c8ad25',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingCleanupEvidence.kt': '21efe186f6f9ffb98a3bff34deb83fa262c31712ed9044d76f4ee36cbecdb72b',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingDao.kt': 'a0d481c51201b54b105a17b4ab9c61034cc3fbcd0c91357f117948b860df8537',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt': '06d3b4e09c9191fc60a9bccdc510a065dab6517ec9372496a849dda66582dad5',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/HeldOrderEntities.kt': 'f0d2d25b0c8e04f2ddee38fa422e9f08bd73ca54ab5d432884a75c6959aa2201',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': '6fd389016c4de445eb82f188a9e7a797b06d0f5de4164930d149b4af5379dd4a',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/PosReceipt.kt': '8e42c994aa69dfa5017cd26181a05ef024509fc606bd6e8d2ffbd1b84378d505',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDao.kt': '9ae0b93167a170f4af513a58eee18eab5fab5863b85d0f3a37e5844b702e0403',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftDao.kt': 'e766cf3ecf76d75b917fd6ee7bedc8432a067de8eb537d1574af9f48423ab143',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ErpApi.kt': '0f513ec44f128f165df45ea57a920e12cf349cf7ce3c789dff62bc1ae20a5de5',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt': '5a5a862f0c897442620a38f8497431b3ddd6be21e76701cd87af607090b7a426',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteAssistanceCoordinator.kt': '41a20a28b2d21ee4757cffae3bc02d6648795beeee0b3fb143b658f4c28ae4f1',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteDeviceProof.kt': '292a73ec519ab4ab438845b1fe91e599dd9425a0f055052134105b9be83eb601',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': 'e7fa16020cec907fb324d48e4dedbd307ec8aed93ec73163a4c507a1bcf83420',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '2ce7aa5de8392926f5027b818a8cc0ed373fd0d6a1d2dfa46e5a4eba9e312e1f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '1158e6cebb252e3f4be6748568e6ba58b23c4f9b253cb44f801682f1ada8ffa3',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt': '9af537642c480638a2a35859af0725277b30af322573c5c00163fa1ef8f0c1b2',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'dfbe430a5d3319d7f9b12a75e894365da6416b7f97b050ea4c6d37bbc946f231',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': 'f14fccfa5069c88608c1671ca589f735654b87d9ed2fbb40eda28fbcd4c537c6',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftApi.kt': 'c89e8ed00bf7afc51c3128c22a5de80bc0c5c0c90b0f9cb0c77cda09eebb456c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftBusinessDayPresentation.kt': '913e869598145c737f1dfaac27388247c4fe99cc8d1fd1293031676422a57eb5',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': 'afb82838b6e5f78e0081b57f1580e90353f09386c8f1b5065c3026fcac58424a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt': '7d0514b53890903cbe94146bcb997ce2a99038ae28826a64beb8306750263c0b',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'b79ab5ce6af73a4dde844492d2c18edb9980ded1c97cf50874d074e857564f96',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/SplitPaymentPlanTest.kt': '8315a5be264da56d18b25cdbea4c75a45f303fa31190115c432dbf9355787d7b',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/SplitPaymentSettlementPolicyTest.kt': '9af9cc97dab2e1ecf109171dec01b54fa1ca11196e89e97ece8e17c3d4b5c4a4',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/db/PosReceiptMappingTest.kt': '882bca6613ff4fcc77c1b43fa618c628b852e9f308edb05bb7c72190aa1b858a',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/net/PaymentBundleApiContractTest.kt': '741ef9187d31e3db52ea67327885c218313d06d1ffc57c029f84766942555a40',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteDeviceProofTest.kt': 'e438561899eae8fbc294091c53cc91ca6fd621db250cde9e3f5656b35ff7f3b5',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/GamingSessionResolutionTest.kt': '681fe07ecef67f933460ce5228489157d39126e21bef4d63919ee14d44cb811e',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/HeldPaymentFeedbackTest.kt': '8537e40bfc24bdb54109d026a7b3fe13527afc5b94f749764aa5dd8528ed4971',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosReceiptPrintTest.kt': '48d1d96c46cacdfc53ec513f39bbbf399e804e5de2d2604cdb7d75335f69b211',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt': '28e4cfbedcf4c423846b2a9ff6bd02909af65e6b9f2b04f798c6330f992d162d',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftBusinessDayPresentationTest.kt': '7f9549a377b607336848979fc5c6efc088ddf62567e9e133464028ff1c984cd9',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftClosePresentationTest.kt': '6f63ecc420822b8fbfc030311a817f4f8cf0f8229ca48d2aacd6a7a437c48d5d',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftResultDismissalTest.kt': 'ed666a1689bffcce9069b50f3811890d4c58f6b1e29affff30da79d6ca0b3a46',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftStaffFeedbackTest.kt': '196596b3c56575e3f7b7a05c57de77097d9570f80831d1debfc60cf4285f8694',
    'android-native/audit-driver/plans/code26-gaming-finance-physical.json': '40c4177e7d65d53dc8bf83baae58a45185c3eeb755de3225a622b27ca62cf6ca',
    'backend/alembic/versions/0079_client_gaming_cleanup_reconciliation.py': '34a6e9c2e3be8bb97caec261fb116bdfb7ac88a53f2c7be0092a03d0b97508a6',
    'backend/alembic/versions/0080_atomic_split_payment_bundles.py': '9d69cf68e9b8df826683d8b0b1b7f34bf3479efa61d8e75befec6dcd076bf799',
    'backend/alembic/versions/0081_gaming_cleanup_report_app_identity.py': '4510f6ff361364cdb6a25f33f20efe5bf661d6709ee9ed5d074e21b01d4823cb',
    'backend/alembic/versions/0082_shift_opening_clock_skew.py': '8924c012660a871a65de0135b22fe0247c0f09cfd299c8bdd7c9a928ef74cb5f',
    'backend/app/__init__.py': '25136e08c5ccf41aa0de1345e00f459dbf4bc416ea3fd8dfaf0264b4fabb24cd',
    'backend/app/api/v1/client_diagnostics/router.py': 'f194c83e0d7411f3aad09ddd0175c0fd57388116950a27d62614befd5e4252d2',
    'backend/app/api/v1/client_installations/router.py': '8e9799a85429e9358cd7ba11bb6447c7978fd3ec29de84ca87530cf51c42fb0f',
    'backend/app/api/v1/pos/router.py': '4ae20b886dceb6152f7729868584a8fdc726c17154569769894deb79096ac0a3',
    'backend/app/core/cleanup_replay_fence.py': 'dadfb679fdef79ac6817a40b3cbd6b5b54b56a340d94e1fc051e5465d63881d0',
    'backend/app/models/__init__.py': 'b9992ad9cfb1fc8559d628a57b656407ac5623903fd8dd5a9c6fb8bff03dad66',
    'backend/app/models/client_gaming_cleanup_reconciliation.py': 'b775e0056f117bf32dddff080dc68fe65141c73d0c07af7b7605840f53534339',
    'backend/app/models/pos.py': '7d27eb13cd5b86b0e7d32367811e48465ba34cd0e26f48312446ea35d7ae4485',
    'backend/app/services/audit/recorder.py': 'fc67db3928051f034fc1a349fd7f5578d0c46a31461309876a5ddc65cf4cea06',
    'backend/app/services/pos/shift_capture.py': 'bbf6c2a6ac6d9e46f8efb3af667b6bcc902389d9ed3fa13f6edc24d66383153b',
    'backend/pyproject.toml': '34356d2a7dbabf09381284a9a1ff33e42ceceec670a699e56fde51532dcda544',
    'backend/tests/integration/test_captured_shift_migration.py': '465bbe56fee84ea25f9532f7fcb61dcc8c0ad41503d78c6ad67d5e119b18f4ca',
    'backend/tests/integration/test_captured_shift_opening.py': 'b7929678aa8de871f3640759900ed0cfda62bc0c9ca23b5fabe91a73840fffd3',
    'backend/tests/integration/test_client_diagnostics_system_health.py': '9f6cc99dd3c146e9a84e2e90304b451f2907c6baad66f7f674653a2a76f4c57b',
    'backend/tests/integration/test_code30_post_cleanup_state_query.py': 'fe01fbf1710a5c5649768f9f2f782f075931766e0a3bf3d408e1b95271e6a02b',
    'backend/tests/integration/test_gaming_cleanup_http.py': '394cbf4e9eb843b7188f3b8b9c86ad4df5f06bd15c81cb5151d4cf5dde601c44',
    'backend/tests/integration/test_gaming_cleanup_migration_0079.py': 'dfa2a503d22ace6257f9bbbcca5acbec2d9ab4f2d06aa9b851969bded60d9d73',
    'backend/tests/integration/test_pos_split_payment_bundle.py': '3a04b5cdf86560d1f88d3e8dfd0969bfb2f1af076999a31a5446f1c3ea9b211d',
    'backend/tests/integration/test_production_business_quiescence_query.py': 'af021ac7966adb994cad6639872e59c70affebf905b4e6483d42c254f599003f',
    'backend/tests/integration/test_remote_assistance_device_auth.py': '76194b0ab5ac3dfd540dbfeddf955e5fb7e0524215b96471042fdec5d824b21a',
    'backend/tests/integration/test_versioned_cleanup_shift_replay.py': '52a37cadcf6b9394d0646a8d2abe65866c7476e07690a0053974a1055f9032cd',
    'backend/tests/unit/test_audit_secret_redaction.py': '45f66df05b6b7b7137c0b294fd4bdbb49cbc24f95d9c8860525345174ebd6c2a',
    'backend/tests/unit/test_gaming_cleanup_migration.py': 'b3dbfbfa7c9b871b5f251c310aa931a56b06131d113a3e0468a82f7d74b494ef',
    'backend/tests/unit/test_gaming_cleanup_reconciliation.py': '3b8365a7a5c7c927ed5efdcdb143265093062a8eb82d981fe5895f9c35094afb',
    'backend/tests/unit/test_operational_route_integrity.py': '6dd18e20006c99d244669129317424070e5c8aceadaf084d5116d4d9a9d04883',
    'backend/tests/unit/test_pos_payment_contract.py': '711f9186f2077a7940108313d2d65b98b61cdd3bdf1800838370cfddced45732',
    'backend/tests/unit/test_release_contracts.py': 'bab77017922c612b39ffebdfcd0d170abd761e0e606f961ba7c89f19d9f74664',
    'backend/tests/unit/test_remote_assistance_contract.py': '10a77a261b70a7d7cf3fe9dc9127973e2b3f9087170d0e8ee03f28b37dc0f251',
    'backend/tests/unit/test_shift_capture.py': '377943070b70dd736add1b6d90f2b6f37d551cbec36cd9c20f02a3b46eb01fff',
    'backend/tests/unit/test_shift_recovery_scope.py': 'e3246be8d42b0145369f5c271c4544ed40808969ae36134eaf25517ef4ee2782',
    'backend/tests/unit/test_versioned_cleanup_replay_fence.py': '2c54af9f1d18436d6026a385a3260e87a65ec3954fdf2b6e18b77ea45a41b4c4',
    'docker-compose.prod.yml': 'e1792fcc15346bbc73cd13d39e38421bdc0f4ae8f0157744f430aa0b6e6bb8e7',
    'docs/CODE30_3_PATCH_CANDIDATE.md': '78e4ebc11df6cf4a53365db86381d6cf9d27c8339ef7a39f3b0f18d300da11e7',
    'docs/DISTRIBUTION.md': '9685e5e29ef6985db194cf574bc9cf47473728d2f276d73ab05dccee8a570e46',
    'docs/PLAY_INTERNAL_TESTING.md': '746be6f15eaed7e9c90d6263cf9924440cba5a66fa6366498f5f4fd5cc808a84',
    'docs/SERVER_DRIVEN_ANDROID_UPDATES.md': 'a139651ac49a994abaffc789c3987d9eff45783eec2611f40d639cd7d77ee4d4',
    'frontend/.env.example': '125f63dbbb4cf54bd48dc617fd39e8b6721c9827fe2194f0a5fca7ef8cfc110a',
    'frontend/package-lock.json': '6591b6902f3b8603ee1dfa70c9936e6c2622425ba0d00f8cc053b3fcf05f556c',
    'frontend/package.json': '057f99c90de1883555f99a17a3df42c6342c65cb296e72e46582efda6f7dd2cc',
    'frontend/src/lib/erp-api-gaming.test.ts': '4b6fb01291375da34043161fd980f745ece636030926839367eaf3b046e658d4',
    'frontend/src/lib/erp-api-pos-checkout-claim.test.ts': '468f46ee98f8ba58b5ac3b9b7995bc99e4bdd9acc8869bb7bf5d9d4d33247b15',
    'frontend/src/lib/erp-api-shifts.test.ts': '29bfc2781aeaa562c5b0839f42f2f1970011a39db3827d259ba7377e9af83c9a',
    'frontend/src/lib/erp-api-system-health.test.ts': 'f5b6b5f266922c4ac322d100e9cb5656c5ac4059dd337494bcdc69f549c20734',
    'frontend/src/lib/erp-api.ts': '915b936e8b8e61f98f96b22f2e898e2fb45928e26cc8437952fcda85cb60eb80',
    'frontend/src/lib/retry-drafts.test.ts': '4f98bf6c0e63ffeb98b852fba2fa1205a885fe6e15f854b79978bdeb4f3ea9d4',
    'frontend/src/lib/retry-drafts.ts': 'd826dc9138817eb26254c8ad89018bebeba69117efe86992b340c1119a4212a7',
    'frontend/src/modules/gaming/GamingCleanupRecoveryPanel.test.ts': '3f2acf1bca90afb40a7928f8bedfdcc63b684fe1f4883e4eb590166c8dcd02c5',
    'frontend/src/modules/gaming/GamingCleanupRecoveryPanel.tsx': '84ff54538f91b65929f8a8cde36a4f904d19cbd5a5af63812e65f5c59fc46067',
    'frontend/src/modules/gaming/GamingScreen.tsx': '310f7da1f872f1328df2a5ff10251745108662b995f986e669ef3dfc875b81e0',
    'frontend/src/modules/gaming/GamingTransfer.test.tsx': '9b0b701fbd8dcfadf1e88a4b0bf0f161eabe8b64c516ba511e85df2d6a3777b9',
    'frontend/src/modules/gaming/GamingTransfer.tsx': 'a908696fbe607a38bb54c4722d6a37cffcf1dd0f6bc84ed83759b7881288df71',
    'frontend/src/modules/gaming/gaming-reconciliation.test.ts': 'f6aa7ecfa8ac40dfcd98acd55970e873325931ceb58ab0e9c89ff2ef77c5ea24',
    'frontend/src/modules/gaming/gaming-write-access.test.tsx': '3f3d4341b789c8aaa57963585def8c33d558ed83b231f1be24cdf505e9ae02cd',
    'frontend/src/modules/gaming/gaming-write-controls.tsx': 'f608397870270cae35f5b981c3cc3996d72c9f7e589ecde349f25b177b0ac1b9',
    'frontend/src/modules/pos/LivePOSScreen.tsx': '085fc3a9cd694e1166aa2d91ec72df229b80cb61a0b4b90a5f8137501bf7784d',
    'frontend/src/modules/pos/LiveReceipt.test.tsx': '97c23fe5f104f55f0be70d71aa83b5056bc509d76a9f81c5e44838478f8a1a4a',
    'frontend/src/modules/pos/LiveReceipt.tsx': '3ecad94760c70d876eca712947d441b6c7ffe5e483b7ab16e6945b8d0918decd',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.test.tsx': '43d0c8eef53bb81f718e2cddcc451ac846aaefa4b10b32e702b0f9be5c1c306e',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': 'd8a0be1e1d1d386092af2dee59fcc28154ab3291f5948521ce2bdb0bc2996339',
    'frontend/src/modules/pos/PosMoneyInput.test.tsx': 'e09d9bfb01180dbbec2c9aa348cde6b5014fdd60a165f2f8ccf17fb5c19c39dd',
    'frontend/src/modules/pos/PosMoneyInput.tsx': '08fb6a936bd557eac6f03691864eea85ef5d837fb09e5f3f81084ede85c11e23',
    'frontend/src/modules/pos/ShiftRecoveryCandidates.test.tsx': '428d1f63329ff63d6c7b4cb0ca715fc8d81e0a070cdfc5d6b59df2d93a7f1003',
    'frontend/src/modules/pos/shift-business-days.test.ts': '74c8c03b24a2b8edd1a91122526e0b8bbf60dd433d331f87052cd0938df8f5fe',
    'frontend/src/modules/pos/shift-business-days.ts': '18acf4b57566a392105e2d32c0b487b0397ddc54d7f4e63ad1f916fa8632fc80',
    'frontend/src/modules/pos/split-payment-receipt.test.ts': '59fa458c1eebb99ad16b25390137d655f1ca0a319c6cdb8445264a523fdd04f1',
    'frontend/src/modules/pos/split-payment-receipt.ts': '1ca9631ff837420529d381ec0128f7b14b3f5efd48c050362b10eed34b280bd0',
    'frontend/src/modules/settings/tabs/DevicesUpdatesTab.test.tsx': '2c2ffc490aef5c41f3d5615bd9484f724573a52087d2860a606a5adab1c3e8b7',
    'frontend/src/modules/settings/tabs/DevicesUpdatesTab.tsx': 'fe7903d28ba0d8178d292cf73dff4304597a6e76f6f8596ba28d62a47917379b',
    'frontend/src/modules/settings/tabs/SystemHealthTab.test.tsx': '061dc6bf9a2556314f39584d06604c38e36816b2f75b9136db723f3c9cae8add',
    'frontend/src/modules/settings/tabs/SystemHealthTab.tsx': 'de073ffbf2c490149ff2fd8215523b3ee717050870432d3629ebf6ef525be438',
    'infra/scripts/cleanup-code30-3-trial-data.sh': '86d23b2b6a660e7fbd8bc60278c5f07b3d2faa70951a0302b15576ab3c80c329',
    'infra/scripts/cleanup-code30-3-trial-data.sql': '07e7c62f4241d37864c17c54edd52da0cb05492bd23b465cc9f70aba1addc90d',
    'infra/scripts/install-on-vm.sh': '342b1b95d3e3a45dce744df60a52a384baf675a4561f3654ab410518cd093349',
    'infra/scripts/verify-code30-2-post-cleanup-state.py': '082505999c3967f2a2a39b2fcfb333d2ddc4fbf935f5d863cdace9a032a43943',
    'infra/scripts/verify-code30-2-post-cleanup-state.sql': '6cb51504a99a489b2fc9e4a501f05124a224d6c637a145c60184c100c2272116',
    'infra/scripts/verify-production-business-quiescence.py': '5a73d1c857fe1059eabc1ea7e96918484075e6b5cd384b09705ed0c786259eaa',
    'infra/scripts/verify-production-business-quiescence.sql': '2bfddd29da35f3ebfaa4570c4d9df92096f45dd28073b9e07026b7c87ad20b4c',
    'protocol-fixtures/gaming_cleanup_full_flow_v1.json': '55c12884d82408ae412b1825721ea71f8f02d214dfba730a49e2f077103f7be1',
    'releases/android/README.md': 'f69738fc8d5498a03254a3db28468f8e32c691d7c08b035de369219516020118',
    'scripts/analyze_code26_physical_evidence.py': 'f1f010ef89710a56e7cde8a83aebfd88abde2c3e7b482846df978a4edc3597f1',
    'scripts/run_android_instrumentation_ci.sh': '6dde37c6062f6708cbb1b972c763b76680540d9e19f310b58293873e83f45d3b',
    'scripts/run_code26_physical_business_audit.sh': '2f1833630a4e20b41db252f1d2a83ab73920c9b3591667e82d8a92bb2ee9f99c',
    'scripts/verify_android_instrumentation_shards.py': '0cc074c0a65e4b18754fb4077d2f0198f001bfa0cb11917f94292014b31cf669',
    'tests/test_android_instrumentation_shards.py': '7fc9b7984d1abb008ab4e6255aeee7fdd5f8ae71bab27352cf8d1af90601888a',
    'tests/test_android_release_version.py': '20e146e4b53d42785cf17c81bce6b324f503467485b58b2129031f5d28b2e8ca',
    'tests/test_code26_physical_audit_lane.py': '5de12c5b22587dbd2c8309bb5ad46d242118869981a7c187ea30b45ff0f887ce',
    'tests/test_code30_2_post_cleanup_installer_guard.py': 'de3b8c2676d3efdb3e998069b9b62b19c69447d7b8ba3fb7d1eb51659ec1221f',
    'tests/test_production_installer_safety.py': '14cbb1dfd6906426756427eb6741eec6a45ba4d6905eecfe90f17e0673c718f8',
}
REVIEWED_CODE30_3_PRODUCTION_PATHS = frozenset(
    path
    for path in REVIEWED_CODE30_3_SHA256
    if path.startswith(("backend/app/", "frontend/src/", "android-native/app/src/main/"))
)
# Generated only after the complete Code30.4 source, tests and documentation
# are final. Freeze-control files are excluded to avoid a self-hash cycle and
# are protected by the exact delta inventory.
REVIEWED_CODE30_4_SHA256 = {
    '.env.production.example': 'f1391f80a3c3bf1a1b07f8bd8987d696ce1f097b3093d386dcd3e8c3568ab3bf',
    'PROJECT_STATE.md': 'a44e64af117727e8736c961afa7d9b42bb182bcd7c1cc73f7f9f4f1b49119c26',
    'android-native/app/build.gradle.kts': '48941fcde2790aa84830257e13f1b43173027a78eb31b2b257b86fc6ea264b2b',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/53.json': 'ae270ada72977f1ea7ed17dd088d661a83f0746a4a161e5c593b0aceeebd257b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/auth/CacheIsolationRoomTest.kt': 'a84fdb737d1a134f1fae2f7d8788c25d7a27844ea32a13d1306a9850a5c560d9',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/GamingSessionActionDaoTest.kt': '734b77edc83a78f6257313b94e3e87fcee99fa571d83b57f0b91f3bf0a719e00',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '4042820261b66e353d77b1aad87fbfa159df097911d7dbdbe6c1946d8012588b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': 'd71237be59fee834482f18adb51120f84c1d2317e7eaded7eabf1aab0d5a117e',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '7315325f1e44fd73fb427e051c0142984bddd0839c9e6ffd3ae5b8809adb65b4',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt': 'e384f4ce5263c8a19e04eeffa116d88bda60dad3726b7cfeb87370de3cee6968',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': 'cbc2190c82710c3f16ef711c77fd36c143f6432d1eab627ab1ecf537213f1e21',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingDao.kt': '16a0020b40d2afad43dbeb530055cffe0f36875ff71924120095f7f6ee4df0c5',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt': 'ebed486415a0bd8ad233bf0afb407e55307638845dc3fdbae92034a7b26e4500',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': 'a801cb9e7c191ddece727f4f4960fa31a195c5eb6931d643c63c8426b64d916d',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/OutboxSafetyDao.kt': '700886984acbc5e350e35554583486ed1edf0e1c8584534d3bdddde7e634ad4f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDao.kt': 'be0d0fd5120ca068b7237c856179de92c35900c56471759cfb4aae1cf80a901e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/AppHealthMetrics.kt': '3579919ed46e02be7409b401a79081e66601e389fb4c0e0fce184f620df01287',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/AppHealthRecorder.kt': 'c407ca12aac3d66d092807210f2e5a69406d5bf75789b2f90c1ceb888240701c',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': '24821025d1db709db620dbca7cda0eb9cd68ca11156c8d7a43d01c3d85fd8f1a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt': '9545bf611bc68d768f6477e4331fcad44b6f624dd5dd39c7851dd5c1dae4c818',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '5e96f56a73c95fd4cbee4ccb082e8d940f763abcf09f772ea1be749783b2b1ae',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': '3899fa3a2e92643ba3f8c16eff83db1dab4df3b23841c3ac03456d50f668ac2f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsScreen.kt': '3928c11fefc4fc950d939b42c44e5fe0684434f084d15eae083e0f7b6ac4ba2b',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'e4b068e965e63f5514cfa9f35df79509d21574d878b060e0ba6f4244ed231b9d',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/auth/CacheScopeTest.kt': '29bb2c48a0628ebfc2ff965f432a58cbc6eac3926e7b9c307b93205fa637a8f6',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/diagnostics/AppHealthMetricsTest.kt': 'e1d03cff0300fbd9351c17aa2d67679336621287cb45b091404451e874099d58',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/BoundedGamingPullTest.kt': 'b535e22b1c5342e39a1bfd32f1bcf51ebd0d5a9568b0bef9272771b041d3e7f8',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/GamingPackageExtensionReplayPolicyTest.kt': '5e1cf9a48763e9dd7d5174d5e792b76cab17bc0f1762e17e3c9973e58ed10d85',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/OutboxSchedulingCoverageTest.kt': 'f1d0e890ac0a8c85d96ae57cb03939eed16ff62ca9cad064c644081e3c1e344a',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingApiContractTest.kt': '10853f97449a09772daec286815e19587f5c3b129014ccece1ea454bf99730c9',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt': '089abdcbe9f080d1cd0313087d4b3eb7372ae258127143dea157c3818ece2dd9',
    'backend/alembic/versions/0083_gaming_session_participants.py': '0271c8cc6141d6bc8355549886d2e82db9a496c823203456c6a80ca845248b20',
    'backend/alembic/versions/0084_guard_gaming_participant_revision.py': 'd848ba475b750a6515b24de97218e98f389943d6f53342f7caca8161abb33c67',
    'backend/alembic/versions/0085_gaming_package_amendments.py': '00bcce0d520c6f76c1380e428f8cd5957d94dfa273723f10cb7ca25cac4cb8ba',
    'backend/app/__init__.py': 'cb070ea71366606d9dda7e5c21cb9e046dd391025c9e9392916e1522590be1a3',
    'backend/app/api/v1/customers/router.py': 'aa6f74a294713250f3441d566eba7971cf0254e632c6ed9b858dff9ec20ee68b',
    'backend/app/api/v1/gaming/router.py': '346d4385f6093f49bceee7a7037acc9eca96946e94c41bfaa19d39f7dfced224',
    'backend/app/api/v1/pos/router.py': '3c66a676615aba73af8fb298969c7501520726ba1478c016dfd69a1eaeb8e8a8',
    'backend/app/models/__init__.py': 'd5270d7c9673bab020a8d48d0b350a6729a877d80ea2191325ef6b6a6c9e0660',
    'backend/app/models/gaming.py': 'f86ee229a06e7d46d3035e818aa556f22ea9ff29eb25d7be701c59a881ecae1f',
    'backend/app/services/audit/recorder.py': '03a9f7a53ed17702025d6e5d0e9efe9c67c4e0a9fea7844186648949dcd35d80',
    'backend/app/services/customers/playtime.py': '963c6b32397299584aa8ab99d51223d003d88dbd9113e2f7e2616a0a24f28e55',
    'backend/app/services/gaming/pause_clock.py': '55d1daa8cbf2fbb4cf7f52171569164ceee70de8c886b20a14541b360b429cd6',
    'backend/app/services/gaming/tariff_catalog.py': '0267a707d9184329d9f40f4c4403d974488ee25055863467bd7f1d93b338cc32',
    'backend/pyproject.toml': 'b9c74eebd093efa7739878c44fa15f1f23d079adaf29c8ba9ec72155588f79a9',
    'backend/scripts/physical_audit_fixture.py': 'c1eeedb902d95c4538cf944d009734858f69ec9a44572ac86aade2439a4b9b1f',
    'backend/tests/integration/test_gaming_package_amendments.py': '01e142316348fcf43f2085a96c846260ee4c81640a166520b71d011e4c5d3fd9',
    'backend/tests/integration/test_gaming_session_participants.py': 'f57ced695a54e08b72dbb47d4e8d90efa4738c823b00a159b7e550e8652f3038',
    'backend/tests/integration/test_gaming_tariff_pos_e2e.py': '682f62f111f3419fc8e7301111d2f2b979f149bc45005272f16db800a69ccf6e',
    'backend/tests/integration/test_pos_split_payment_bundle.py': 'e94a2b59deaca284ee3c382ffbb62a18dadaf6591639966333d5026ff51820c0',
    'backend/tests/unit/test_gaming_reconciliation.py': '8d418206d67a2d3c37197a2c091d8c2c4090ae16e6ffc30fc72beb06c66923ea',
    'backend/tests/unit/test_gaming_tariff_catalog.py': 'a7fc0ff2f4b74667e49731e2d827f5ee0936a4d1aa3706f3d02932eb651cf7d7',
    'backend/tests/unit/test_gaming_timer.py': '78a282c4a8e9d6ded564449eff7a0455758095b72317fe06f4e0f78f9e69f267',
    'backend/tests/unit/test_operational_route_integrity.py': 'c201cb29e356a0e3d9c984009c696833441a2e3bf6eef77356441bc0e87f8576',
    'backend/tests/unit/test_release_contracts.py': '749cf7929ccf5190f4059ca735c72eac8ed04d85a97dbea7a541276f99246411',
    'backend/tests/unit/test_remote_assistance_contract.py': '3a937ecfe375c2f8a2b53e14d7011d00b613fdd000df012439217bba96ea352a',
    'docker-compose.prod.yml': '2d64621ad3d3e950f617e4ac24bd43f88671cac72c68afefad45560afc23d2cc',
    'docs/CODE30_4_APP_HEALTH.md': '645c536db40b7d0fb99b8e775df469f7f0708435dd7f4aa43915ec2820f191ea',
    'docs/CODE30_4_GAMING_EXTENSION_PATCH.md': '8354ca356b743f6878ecb316e217113cb1f527ab5a8456d88271915d6f3856f4',
    'docs/CODE30_4_GAMING_PARTICIPANTS_PATCH.md': 'f0df2cd09c7d07634ee263f04721b1a79513af2b991958b348744177273707be',
    'docs/CODE30_4_RELEASE_RUNBOOK.md': '86be95a5f8a11c77e452810a33d1298da15024b74d2e97b25bcf6da9f0fd21eb',
    'frontend/.env.example': '82cbbcfa636d45210fc8e22f6493865dc1cd39fd8d2ed163e3dd5c8b47a3bda7',
    'frontend/package-lock.json': '8ec1bc2a329ba4905933d1ae03ef635bed0387a833013e326f3293b6459be6ad',
    'frontend/package.json': '9d8de114b6f8c6322bf94e5a8841fabaf9bf8290a81f9e658daf9e83a5850f21',
    'frontend/src/lib/erp-api-gaming.test.ts': 'ecf3fe77aea4fa444a06e6136692eb378f1df09e8b95fd9e5ca925168219a9e1',
    'frontend/src/lib/erp-api.ts': 'c7f3a1d842ca8ed1e6aa801420016b6a9abf4b9592064edfdc61fabf814502d0',
    'frontend/src/modules/gaming/GamingCustomerPicker.tsx': 'e1db1bef4a69b6730954a6fcea456b3fa227d676ac83738d33ffa22b05de6c3f',
    'frontend/src/modules/gaming/GamingScreen.tsx': '5b2b99384ed4f97ba62ad7a95613d8b5a0c880c92c6e730c46b284e82fbef9cd',
    'frontend/src/modules/gaming/GamingStopConfirmation.test.tsx': 'a0289c0da73a54161fc3337a2286517179e47f05d342f2905602c1574b58008d',
    'frontend/src/modules/gaming/GamingStopConfirmation.tsx': 'b53f34ccb77e5d294f2f77b22ecfe8cfd9513e6fbd8403f7730f7d146f849830',
    'frontend/src/modules/gaming/gaming-session-action.test.ts': 'a41aa85fa24c8123a052674782445c55368294fcddb44167dd7b5850f5cfdf4f',
    'frontend/src/modules/gaming/gaming-session-action.ts': '0d2fc517a51ac2e070cfabdc7c818fe0ca4b0e0016db43b43852dd439cbd8d43',
    'frontend/src/modules/gaming/gaming-tariff.test.ts': 'e2781a997cdb8f0199ae218f5f12804a9d1cbafc7f9044e38edce3a9be0e0f3b',
    'frontend/src/modules/gaming/gaming-write-access.test.tsx': '07458241182c610f95325203e8fd3984f15bb9f17c44f473c4dcdf435069a03c',
    'frontend/src/modules/gaming/gaming-write-controls.tsx': 'f662630c540dd455a26f5990c1ed741ca2d1ee3195579d255482d1927b03296c',
    'frontend/src/modules/gaming/paid-extension-attempt.test.ts': '250384017f4be56b8516ab55cce8dff45ce8b98c05789d70eebc571810e5afa8',
    'frontend/src/modules/gaming/paid-extension-attempt.ts': '99adef48e6956b41af07018adf460db13fd88e6f4be1646dd06fe9aa68335fe2',
    'frontend/src/modules/gaming/session-pause.test.ts': '0aba5c844cc0b739f73e5aee71ff62dfcfa289e87cbb231811371b0138e095e1',
    'frontend/src/modules/gaming/session-pause.ts': '124b12534cf63201072375a625a19fa7d4b733c699d14042c3406a1c3a614332',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.test.tsx': 'e4bfe67954a9c9b2a3262cface34a8f1343953c9970181086a1b6f84809a2d7a',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '71e528ada5ca63ea3b75f4221f4f3c3ed46aab511166596587b43247186b8f3e',
    'infra/scripts/install-on-vm.sh': 'e95052a91f36827f98603b22f6c6429baf173243dd08da788e0403c8546ad4ee',
    'scripts/analyze_code26_physical_evidence.py': '8d76e405a955dfa396860fad489d7f82c74ad4052feceb27162642d853417776',
    'tests/test_code26_physical_audit_lane.py': 'fa41a4c3b56595ea95fa8df33c3a9f22653cf1586f5c25e6642bc860cf844baa',
    'tests/test_production_installer_safety.py': 'e381fdc8d5f4c6f8995391823862902f7631689c3046047f1f492c7ff100e7af',
}
# Only the exact corrective v3.1.32 / build-40 changes belong here. The
# signed v3.1.31 bytes above remain immutable and are checked at CODE30_4_BASE.
REVIEWED_CODE30_4_HOTFIX_SHA256 = {
    '.env.production.example': 'f05447a5b3efc87ef9272741e1eeb5c8c3ad2eb9cd42e6ef5f1322e35a67456c',
    'android-native/app/build.gradle.kts': 'ea96303198d7156fa6f24dc14654f02b2a453379d73d509eb39d818785aa2d42',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'c84e000fae07d02b638a4b8e5dae59d71e1a9e66a2c684ad6d3514db23e2031a',
    'backend/app/__init__.py': 'a51866a1dec711af47ba97015b9a7e7087544adc045b2a3a2148cc8501ba8a17',
    'backend/app/api/v1/gaming/router.py': 'c252e3bdb83b71c993245b55043822a5dafdb8ab4b34c86ba76ef988b1a28481',
    'backend/pyproject.toml': 'ad3150a51c64c0a0a2760fd4bc0cb65a51be35875284d5093f92cd99cbcb6d12',
    'backend/tests/integration/test_gaming_phase2_contracts.py': 'f35833a8a504930e53e790f20fbc6bf5a3a48315b99be7994eb2c01b6ddcc767',
    'backend/tests/unit/test_release_contracts.py': 'bf13cd9dac8d8c0baac70b2bd0f144ed6dd3cc85d0dfb65cfbbec765086d42cf',
    'backend/tests/unit/test_remote_assistance_contract.py': 'ed89e8f9526bca6c551b7e57927b9b088d471cace334a44664905cd1002d7e81',
    'docker-compose.prod.yml': 'e4005e66fc60864e7a41ac5f2d80e562013b3c24d833d4df88357fb86f9f23ab',
    'docs/CODE30_4_RELEASE_RUNBOOK.md': '91fccea37f9428cbc12e62ae4a7b97b2525637c25b504f7dbf11c8a4b514b5ae',
    'frontend/.env.example': '898d3e84f10e26bb35693b6b7dd10c48c5e137a7001d187705c2e3ceb15a92b1',
    'frontend/package-lock.json': '4c1e8798fd3e3214e61ae49451f310c9b49bb4baf00176018788544954863212',
    'frontend/package.json': '7aeb3d78f46dfa42dde0b0c2f8dcf2428cc0eb68d933d97860c15dc2824ca9c0',
    'scripts/analyze_code26_physical_evidence.py': '90a4dbafa924c905b77c9e816040fb70d0ceacd10c22e5a0952d49883e4a0c0e',
    'tests/test_code26_physical_audit_lane.py': '03fc2280153696bad5898916d1ee6b6d63a045b413b300fd80389392c8a0ad33',
}
# The v3.1.33 / build-41 control-deck UI and coordinated identity are a
# separate exact-byte overlay. The CI AVD correction sets the physical
# 1280x800 framebuffer before boot after three hosted-emulator losses;
# changing Android's logical display after boot did not shrink the underlying
# Pixel C buffer. This changes no application runtime code or earlier release.
REVIEWED_CODE30_4_BUILD41_SHA256 = {
    '.env.production.example': 'f27985296627c02601b59cdb8af541fa43f5a3f12a75ed781ad095b534200ffd',
    '.github/workflows/ci.yml': '778829761e31de5da3729a13aa90bcc57de24019e1097ad88ccc3bda8cb95e62',
    '.github/workflows/release.yml': '1e5d6b8aa34cd993de7a9e71850c68b965bffd54dda391fa5e15bc549c13c16c',
    'android-native/app/build.gradle.kts': '6ae336925ebfbe7321f717dbe2eff8ebeef6c5b476ad5d3af48efa6d5388baad',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/GamingCentreNavigationUiTest.kt': 'f399e7d8e24c52cded9b9401e5e50331559b9d7111538da6eaee3b4f4ea6c2d4',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': 'd1acd617346b9c7323963e61e7b442089a4abc8318453883dedadc9fe9ad87e1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': 'a6bf2c8d0a1f9ccb35bd40696132dfbe38ffc34b061ee4cec4c3c90329e0437a',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/customers/CustomersTableUiTest.kt': 'cf3ee71c3cfaf1aac684c0b104516fc256b789654677486c77becbe9a843d61f',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '75b88c1f0b17b95342a1c6a8510ea1f24c56d161c419530d80a38716c91378e8',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': '0e07ed4fbe0d078eeaaba62181d8b4515806e787de9939e0c84910915a82ba10',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/inventory/InventoryAdjustmentImeUiTest.kt': 'a9906287710fc69daa4d2db829198eb778c24788f19cb9a47749477725a546c1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftCompactUiTest.kt': 'f0c66462b3b0b1a3f3bfa66a02f49b72c8271350d0a2284cab8d2b0b7b518db2',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': '6e1c5e074d2d1deff5a72baae63885ee5fa83222ea2c02197a3b690f4c7e7f58',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': '4d919d3019ac0291839344c983a187d844831f76dc8783032287634d4b9c2b5a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/GoldAtmosphere.kt': '22820204c0a9f493437ea135595a2622010782ef12de4159b9ddf6892b07075e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '5bb05d64d6db5eddb45438e8fa67807ff3ee8c39dd30386040eb9699de03de87',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomerPlaytimeViewModel.kt': '255f68ae0ffa884cb843605459355a7f56a07b4502bca9dd33c189a3fc421f09',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersApi.kt': '416d0966db5bba917fb91454929a6f581927875b5b8ffb9ae1e915d7fa7f4c17',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersModels.kt': 'aaf04196fbb2ef548634ab4e806787035ac5ecdefcc7066c64cdcb28757869a9',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt': 'd4e927f643237f61dccfa0696107777f47d148d4cd6a38b23638d519a12ed341',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': 'e837b28082e3ae959bd54fbb85f6baf595e726e66124fded491d084c66a5c337',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'd61f4ef5e58a07a0118ec979a75fa403c35eeb1c96ea131bde1c2ef6ae48664f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '03b585c84deed079b21e40df64fd3f0aa45d594c112b22fa1ce5fcb26f127faa',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': 'af8ae871add96e618922389178925c1136c0782a46865ab9f5ab210bbf0a35ce',
    'android-native/app/src/main/res/drawable-nodpi/station_console.webp': 'e3a5e30a55fe4f8c03556fc946d477ce0e4f8a2b3c9c482c4433a28d6cff9eba',
    'android-native/app/src/main/res/drawable-nodpi/station_racing.webp': 'a744c38ee35fec4bbd005a7306a608e814baeac34398e6c1bc32e9929869df7b',
    'android-native/app/src/main/res/drawable-nodpi/station_shisha.webp': 'd681f2c11280efcc348ba03508f0bb0d4889c2c891b1c78f35c2a7e4de624105',
    'android-native/app/src/main/res/drawable-nodpi/station_streaming.webp': 'ae83b4f74ae0053bedb3756ed447b175ec3438f00afa33c00a195eb89c198906',
    'android-native/app/src/main/res/drawable-nodpi/station_vr.webp': '115cd5adb7dc76351501a5a3e895d5580e9325d6a05aceedde7b59d084fc271e',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '5282eab883d1cc8f28d6a01cafe89fcd07c3bce70675f7d9cd6c5ed6f999c68e',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/AndroidPerformanceOwnershipContractTest.kt': 'ee837c5112c22d1b66c727933fc1989f93b180a88c0762e1906196a31e5a9b9e',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/PremiumFoundationContractTest.kt': 'ed712bb26b9068b7037d64d98dab27cbda42261265f91fea0a295a06193b33d0',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosViewportPolicyTest.kt': '75416913e65d5d486c96182227e74580e426436ec24bd9d2e6c90e7c916747f1',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/customers/CustomerPlaytimePagingTest.kt': 'a9654780a88fddca1b045bf36d552645d394237680d49b2dafe89d343d99dfef',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDialHitTest.kt': 'f86006bcacd7aca7165f81f5e4d1128ee45434013a0490569b11edf154b46be1',
    'backend/app/__init__.py': 'b8289bd6045515e0efa056d7d33d9b5e54b3b97d44735bc895985c6a9f6afd0b',
    'backend/app/api/v1/customers/router.py': 'a4d0d967b74d8c6099772f8ef96c2bae443de7702f3a9b011b5b0df3ffa70747',
    'backend/app/services/customers/playtime.py': '990e94f289905adecc49d9d7ca46da148613798e9dd042a39eeb5b69d5061d1a',
    'backend/pyproject.toml': '8fbf7cec9126400ae4750ba7f0275e542490c919e726676ac2863eeaab8af177',
    'backend/tests/integration/test_customer_playtime_draft.py': 'ecd27f14d7a1b384733fb611949bfee8dd3c699b8c2ed2c70efebce5e6b320d4',
    'backend/tests/unit/test_release_contracts.py': '906704e7e7d886e6dee2413ed2136a2af361c1d18017e5f69dbc4d97bff6796d',
    'backend/tests/unit/test_remote_assistance_contract.py': 'b2c6a7e705640deca8b62a8ff76de76be74554abd8cd38095a11f7855d5fe340',
    'docker-compose.prod.yml': '907d7e29a7765117dc8c4c547b52a28e437ad06dd351e71561754e19f2bed299',
    'docs/CODE30_4_CONTROL_DECK_UI.md': '47cc2c82b6001cddcbf92190c4bb557df5e4c7e7bca325ed216af4db54f9cd1c',
    'docs/design/code30-4-gaming-eight-stations.png': 'f5deec69d789118f17c9a46204a32a62730b4fd3c183a45df2728f6ed2976417',
    'docs/design/code30-4-pos-shift-customers.png': '87b4c5a903ce4147e216fced5cd25aa9009d128ea22bb161048f8dce0ad3618d',
    'docs/design/code30-4-same-screen-stations-slider-final-mock.png': 'e1b06485662100930ade36151fec8d992a51c8170d9a48ae7a88718f22d57ed3',
    'docs/design/code30-4-same-screen-stations-slider-preview.png': 'e60bc7ed9464f98730f76ea8ee5cca6eb97bad3ffedbe6ef5f854f5f99175794',
    'docs/design/code30-4-session-payment.png': 'c5f307d1d508cae2e91ba0673903552e4169be97f9f56f832c84c4cb474b9860',
    'frontend/.env.example': 'e9990a4d5b45f85c777ffe1ecd2687195159b296bb98af3042141784cf0c7772',
    'frontend/package-lock.json': '033e9c8b6d8a67786c6bab571976284a875618e1b1943e5acb8b840b95562f09',
    'frontend/package.json': '228100da3f0223e9ccd082bf668c88876eba3b12dc10ca408b4a7f4fecbb4b52',
    'infra/docker/zlib/build-patched-zlib.sh': 'ec2109d2d0cf9183b40f1a2ff07db5880f99f8557accf94578ed1b937da51b21',
    'scripts/analyze_code26_physical_evidence.py': '7dca0ce2bb16ba6f1bb0b58a004501131309b4cef6b8753747394aa0947de336',
    'scripts/configure_ci_android_avd.py': '89e4b4316cc5d0b959fbf9e6c72d4b3ba8db34fff0eb9add97db97631fbdeb8a',
    'scripts/run_android_instrumentation_ci.sh': 'd78ad3a289623c249014737555ff5414ddc62be6c3c450e2a285d37e0cbfc4ff',
    'scripts/verify_android_instrumentation_shards.py': 'c5c6371bf3897aa2a7548dda716a7930894e17e6ef917e2d787d1b41fad826c0',
    'tests/test_android_instrumentation_shards.py': '1b323085241fc5a1c623f0dd52fbe78aa77983dc8c2931e056acd1df344210dc',
    'scripts/run_code26_physical_business_audit.sh': 'cf833c24cfbc69b5717a77823395635d72eea3e4297521a49481d8e9fed0e9f5',
    'tests/test_android_release_pipeline.py': 'e1e194de0ace91a17847254effc74ba884534098980ab9467f623b651c630f93',
    'tests/test_code26_physical_audit_lane.py': 'b3ef51afcbb482bf7402e5340f9e6094687b5e2970c8a6210686cb6fb359f0ff',
    'tests/test_code29_installer_correction.py': 'f77d22ad26f2f400f51768d0d8c30c4b169e3d9a308af7fdda2deca051686a0c',
    'tests/test_zlib_security_remediation.py': '29a673305e0d18159b95bf987ac1603e987037446d109a4f0905e467830f2cc4',
}
# Build 42 changes only these exact reviewed bytes relative to signed build 41.
# Freeze-control files are enumerated separately to avoid self-referential hashes.
REVIEWED_CODE30_4_BUILD42_SHA256 = {
    'infra/scripts/install-on-vm.sh': '043da9a875429c5613fad0b4416427220b582655f07ecb063061f308cb6188c7',
    'infra/scripts/verify-build42-pending-compatibility.py': '2cf7387757d2ddf550c36edebf22121112f1f5b005674c6fd8686674bcaf3af6',
    'tests/test_build42_pending_compatibility.py': 'e2b49d76cb5a10d3354b5eed9f366755753662bb3a0b5c0cc0a4e40dd453fea0',
    '.github/workflows/ci.yml': '8b69ebd08e837747fccfeca98937e0581934263536d2a6d9cb54d5b4e6a15fe5',
    '.github/workflows/release.yml': '4a109c790435d1b4be25c8f9e4a90d11b65059af9b18031b9cd56886c03e5e81',
    '.env.production.example': 'e28e66ad6f21f31866de67a9e8ddcc4d5bd15db6c5e7ea1ef80191050792735c',
    'android-native/app/build.gradle.kts': 'bd67f512b4550707066fde8a3c3ae377d5509c0296c64aef2940acecf330e80b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDaoTest.kt': '45f729632aa9ecaa85861c0c87c1041c4b2ec2ce9849e06fdf7588a6e30c4e29',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/update/UpdatePersistenceTest.kt': '39205128e17d65aef0da04861aa158b421608acd50b112f15bc9733525441d2e',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': '26cf5f27218a77864c8529604410896509a50a15a4c39a688e1a73f9da335e99',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/customers/CustomersTableUiTest.kt': '4e28d00f69441fa07a7799c21d89e7d5a63ded4a25c9302026c0ba554e80f35a',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': 'fd0eccaa2ad8a77903f8a38a87f3cf2efa513524767aabead88d8bf2b1e53cf2',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': '13814dc8f7ac58e70631d1161f9875bef2d67fb3f234ae85d815c418b33e4b4b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftCloseOriginFeedbackUiTest.kt': '37b3786be3d9871c2721b12351c2ed21c8e73b62d4635e03b65a9cfbe7aed5f4',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftCompactUiTest.kt': 'efdb01edca6b86d2464e60c0777f323dc3b088c8dfa7e4dc06e5433b2e21ffe9',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': '43cd53cceddddb6f2c417a3021262072a6805ce0e90b0c58395fd1022c4866ce',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftDao.kt': '58e49a729f5cff87f2f25facc451ef0586aaff891f721d8b312fdf54c756e35d',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/update/UpdateTelemetry.kt': '6ebc9b1358f8f0e1967a3c64258b7a63e3c8a6a084d5a7e12977d830463487e3',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/OperationalComponents.kt': 'ccbd4092310bbef883ca9f6642af1f1dcbfbb63bfd45b3cb6a7f464593e334c4',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '3c2587cea88a49b2df1a0cfd4273e0c218b4d8dc1c2f5f4bae8b310c839e1422',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomerPlaytimeViewModel.kt': '94355c52236ed15603c883e35a0b4bb699f0593dcdbea8f9c056bd10b0a6dafd',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt': '046dc59952864c9e1eec2211c925cef598b6452a9dd8b4820cb6f2ecc0df2b12',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingAlarmPermissionCard.kt': 'cb3eb882099b964f02aab313b529d62a5fbbf119c2f536b9963880e9b652d7a9',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': 'e5da9406b6b3c03b9910e00a09acaaf2961991b0cc90bd64296982fb02ceef84',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '622b2d772dc18da7c1c5ecf306c361f92bf9d287d7e7e7166a539127b578c6c7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftCloseOriginPolicy.kt': '2fff1263f375be2e85c753dc371221cc1a89c9ed46c8249f14c4864ead0b4798',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': 'a4b2a8344019d1e134c8ee649fe597adbe4d7c8ac8dabaf7eb607925cfac6900',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt': 'ab87661e4adc86a7a8a172df0e6138edabcb90bcb857eee5d9f9b6c83467f1c2',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/ControlDeckBackdrop.kt': '8f76f05cc07235a0ac2d1b231fcdf4468da76cf565571b454446450b46a8b6b3',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'c0d608109228ecf4e8f2b7bc0d8b11e3b401c2dd10288e7e73be016ce453764a',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDialHitTest.kt': '529fc593ba9a89f75503f4dfbc26ccc2edff8f17557089bf15517d47d6711ba1',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftCloseOriginPolicyTest.kt': '07f8550c0b952f53d8c70a839daf48405c3c746991f58b17d143e84d43c7c3b7',
    'backend/app/__init__.py': '73b4bb40fc02638a698c129f4468e4da076070a192c671865a0e2daf1d21a609',
    'backend/app/api/v1/pos/router.py': '834ffb264be9c95167be9f0a034f45f305de69d6596a6da3bf5151c1b15b20ab',
    'backend/pyproject.toml': '1ba13b735c70e7d834a1128e01d648dc70a87d1880206f96d217d5f3e5690d1d',
    'backend/requirements-ci.lock': '4cb457d7f8910a8f4c594c6185c97bc7db59355d44b33d56fddbd510b35fe89d',
    'backend/requirements.lock': 'a797cf23e682ad5af7cd5ce7a280be5eee67ba967cc92f905d8b91a9913f4fe5',
    'backend/requirements.txt': 'ca3949448edd2e018141675d38a154a89ecb74f6e80f24e805c57bf35f00476d',
    'backend/tests/integration/test_captured_shift_opening.py': 'c7f84593127066b0c88aa230b3a9db56d50161ead83a2e5e5a5d3971c37cb06b',
    'backend/tests/unit/test_release_contracts.py': '7192b7183954c20996826f8d7ae8f53b0329c2a2c9c55cf8e583490dc2370a33',
    'backend/tests/unit/test_remote_assistance_contract.py': '3ea070ed11f63cd7bca8401013cf39e605d86c6afa4e5d22c0238c560929c674',
    'backend/tests/unit/test_shift_recovery_scope.py': '0d21960e1996b24055788086b51e37352fc2195df971d06f34ef83c59b537f59',
    'docker-compose.prod.yml': 'c9b473a4ca5ee91b2a7ffea3c459dc55940dfdf818b226418367b17ed9296908',
    'docs/CODE30_4_CONTROL_DECK_UI.md': 'dc81511e154e0c027cbc516c1d0fc06861fd653e174d5350ce4ace0da37f63d9',
    'frontend/.env.example': '51d391e35b13bfc009b70bff0ddd134d50bd038f603184f25de025e5a59ee349',
    'frontend/package-lock.json': '33d258c0d93e5d5b18fe96f8fdddc95f98f28b834f47016dac38fd7c31a99fa1',
    'frontend/package.json': 'b37d5393ba4686ae3fb251fc2debff48b8b1f80ef0f0b93dd6b3a2b3ab2b5309',
    'scripts/analyze_code26_physical_evidence.py': 'fa764129bc898a9f7ecbd1f4e5240d5985d57cb84f0510b2031b52b1194471fa',
    'scripts/capture_android_startup_diagnostics.py': 'baccdb179d1c15424bfda9a4179836b4e307c4f49232fa975a910836a2ece7e6',
    'scripts/run_android_instrumentation_ci.sh': '53ac300a9767602a2196f3a56de58a3ad521eac5b920eff87f399032a9c975b4',
    'scripts/run_code26_physical_business_audit.sh': 'f95f0e3c02d54ac7d025be934c81d8ac6a5a0058036a049f678c14e0e6d76280',
    'tests/test_android_startup_diagnostics.py': '0bd0b9fbbf22bbc9eed14bbe91aa9f36645f25a5446f022a7f3e97d4f3214a37',
    'tests/test_android_release_pipeline.py': '9952dab31fb34a71553259bb90ec46b4b8538e06843d1d44b54bd974ed9b9492',
    'tests/test_code26_physical_audit_lane.py': '0952d83ff073b196307544aa3b51ffedeb095a48f1057f5a3f519976d0e930b6',
}
# Build 43 changes only the security pins, coordinated identity and exact
# compatibility proof; all prior reviewed inventories remain immutable.
REVIEWED_CODE30_4_BUILD43_SHA256 = {'.env.production.example': 'aefbf2484379764568b5179b274e8cb988f283e76d6706c09aeede6a5bb37adb',
 'android-native/app/build.gradle.kts': '363d86c3ee75fe4f4fc411fa7041f060447b61303db4daa6faabdfbe688e8413',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '0560c67ae0b8ad1e5028e5e0a9f983970565228b9901b13de5ebec7689a8c12e',
 'backend/app/__init__.py': '462c804e97e4567886bcef7f440af5dc5d5e9d8753b9b395436595dcd49e2b93',
 'backend/pyproject.toml': '21747a63c4870b6030c41e6b8b64d22a5b713e7c398012f41331e600d348bc35',
 'backend/tests/unit/test_release_contracts.py': '497c08e080ba515b7b1b83035ecfe7ba8d3050f8c677401f9e8af5678a0593a5',
 'backend/tests/unit/test_remote_assistance_contract.py': 'ecf7daa09a498782e1ec756035f886cc7e1199865a6247fec95f4729f412d0a7',
 'docker-compose.prod.yml': '448cb60434417cccc51d5529b31a86d032f30de2c84b23e66a63d3c2e6608681',
 'docs/CODE30_4_CONTROL_DECK_UI.md': '81d894d29426d92f44616275cbe61e0454fee91850e2ff7db11ec9158e4d6f92',
 'frontend/.env.example': '52f0b42763ef71e3174fedfec2ec75a74c8683f032717e86088b833012f545f2',
 'frontend/package-lock.json': '839bde54b97f6c702949758f62c1091e7902de47f12496ad23dbffe20b02f9ab',
 'frontend/package.json': 'f3ce6ee9c5762ee44afb1737e2b0f23c94d5738c0a4213b4d80cf8da998f1f6f',
 'infra/docker/caddy.Dockerfile': '5fe8c0adce4b2f69404fcf9462c58383e7f9015528be08fe5cd465da3ed4cde8',
 'infra/docker/postgres.Dockerfile': 'd7f13eb61d042f9227af43f7e446b5f5f7b9f5160a59ff21e13f62725d5d971e',
 'infra/scripts/install-on-vm.sh': 'e5336268acbadf35db6413393fc3774d2e5a79387c22ae85e9ed95d7c8d7dc9d',
 'infra/scripts/verify-build42-pending-compatibility.py': '349e37bfa13da9c289560ebeda3aec859aa52899d339f503055815ff0e7bfdf3',
 'scripts/analyze_code26_physical_evidence.py': '4e64d6c271b8a9c16b3113a39cb10059edf83c274a4161dbade7500fe613e20f',
 'scripts/run_code26_physical_business_audit.sh': '98faee84b814af5fecb522f60a76e38c2ec4b4798baa398fa65ffd52d3c3aafa',
 'tests/test_build42_pending_compatibility.py': '8a6d68af176a2a36e9af624728dbcb98e6bc9a38fdce7b92d708c2171ab85473',
 'tests/test_caddy_dependency_security.py': '3985e08b45e71c124ebf69d9ca94bfe0f6fd1d25239f72716801434eff38fe87',
 'tests/test_code26_physical_audit_lane.py': 'f1fb068246f291a15d97962adb6f3d916e0f88a36f727c6a346491b4e1de6e85'}
REVIEWED_CODE30_4_BUILD44_SHA256 = {'.env.production.example': '0ae533abb6d8e815894ce1faad9d7931333f0c53f857495e0690ae12765918b2',
 'android-native/app/build.gradle.kts': 'b40cf6a658ec06a2cbd5a6c38e201edb2f8d2814486747e018ef8620ceec6612',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '0b49f00b5e44ec80983cebffe9534af4c3f5afc7a03368bba9ce1b50eda8dbc2',
 'backend/app/__init__.py': '2f617d2094a97d4a631689803a90c604d904fdafbb2710401793bb4495af1b8e',
 'backend/pyproject.toml': '812c0509f3a5c6814b2292244d11791999dfbd283386cc96bfe1fc74d94fdccd',
 'backend/tests/unit/test_release_contracts.py': '9f79452c5892e32310b0d3390c32557cec71d372048fc24bf61546498681da10',
 'backend/tests/unit/test_remote_assistance_contract.py': 'ffd60daaf5e9cdd0bacf666cbd93c671a7380fefcf83c092dd686ae416d8d3ba',
 'docker-compose.prod.yml': '70dfd8854ec352dd5730a290794a4dcb1d3af69eb27dc865b7e1a59e3743d601',
 'docs/CODE30_4_CONTROL_DECK_UI.md': '2762a25df5318e1aded0f0e77897ac91ee0c3a19c5b2c9335948519ad72563a7',
 'frontend/.env.example': 'b8392686cf34e9220ecb2c14a138bede3958d6312f1f330438cf7be917bdacfa',
 'frontend/package-lock.json': 'f1f280bb40d37725939e5cf5dd044b195588186351cfed9f8b7274c54a2ef85b',
 'frontend/package.json': 'f9bec3e3acbe0965d8de4f0c370ec6043d166a56358cd4039ac046393f11291e',
 'infra/docker/backend.Dockerfile': 'a293cc747ea6b600465fd4d9207e6a6ecf901456b308e0297f051ec8dccca490',
 'infra/docker/frontend.Dockerfile': '03a58d90e273e684d26793c23adce116ef9cd256f9b948cd6b023a5de199f0e6',
 'infra/scripts/install-on-vm.sh': '35928a4a081be5220e813cb1b293c1ebfe174844774f91367ee07b17e6de821b',
 'infra/scripts/verify-build42-pending-compatibility.py': 'bdeeb01d20a27d21230554ccedee5c6cd1fa6617f761a4f44e0e9033c15cc7b4',
 'scripts/analyze_code26_physical_evidence.py': '023ede3e43ab697053ff775b30787fc6d941e68cfb2a1585adedd8aae56be91d',
 'scripts/run_code26_physical_business_audit.sh': 'd387a801e45137768fffa99d4cb34cad59f6f71937300cad064e6e1f6097b5e5',
 'tests/test_build42_pending_compatibility.py': '7a433d007aeb9c77dfae48f25522610caf9eb6f235406766d4d0f927d0dc775c',
 'tests/test_caddy_dependency_security.py': 'a9e103ab73957337d91af06b20abf1c95c465ef8a544a021c4540fbfdbe1658c',
 'tests/test_code26_physical_audit_lane.py': 'ca5a3244b9d1ae376b93bcb59ea6388eeac3a8d00d1b80d74e97942aa9659609'}
# v3.1.37 / build 45 immutable overlay. The three freeze controls remain
# outside the map and are checked from its Git object.
REVIEWED_CODE30_4_BUILD45_SHA256 = {
    '.env.production.example': 'e7c0181f0c08afb8b51e720f893517b583e2c4485da33e68950f475bee453225',
    '.github/actions/scan-production-images/action.yml': '5e2d9a223681f10a70b62e2dc0424915760cc885de8fee18b75839d8bb7d4cf1',
    '.github/workflows/ci.yml': '6664ba0afe510fdf0f42d806678d6f5c83f1c39ea4028113ceb62656bf42fde3',
    '.github/workflows/release.yml': '17e8ee7961fd629ac91f32f5cb40618b179ecbb2fd0b39ab7922cca43687535e',
    'PROJECT_STATE.md': 'c35269b6d537067d02bfac364f7f663119bc59deafb833007574e60163cbc54c',
    'android-native/app/build.gradle.kts': 'ab45fd0caf781298fe2bf143c12913c3fc1eb254d8f39b6a8a41c1e505fcabf7',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '03602f784f5214918831d45403ff933f0ed0f760420b2c9fd95cb989e8e90e06',
    'backend/alembic/versions/0086_google_sheets_daily_collections.py': '9c9705b0e0f7d5b5d46071b959fffe2b3dc30433287f8c5cf2a553291ff54976',
    'backend/app/__init__.py': '2c72f9e68ac9e6c8c08e2c42fd7cd3ddd0875d091d0c5b478b1acdef95e88d64',
    'backend/app/api/v1/pos/router.py': '8d5e2932bd8ec9973d42257de243467757c40767a5d4e27a1925797b4990f907',
    'backend/app/api/v1/settings/google_sheets.py': 'b6b1329a6581249f89c74ae76df2f2f2732bbcc15d0fb019777c8062e9df4149',
    'backend/app/models/tenant.py': 'ba20d20a545584f1354bce8465586b6a9bfb92056b7bd2e155a704d238988ffb',
    'backend/app/services/auth/retention.py': '54ddb7a7658633c52ce5beb9d7c26297ab6570f38ba1fe0e54a901d0ccbfb1b2',
    'backend/app/services/integrations/google_sheets_collection_summary.py': 'c7c0d98795453b0b31e4eec94073ab9784d2c646d254553ffaf38a02e48da521',
    'backend/app/services/integrations/google_sheets_collections.py': 'ef5149007ce434bbba36dd9694a0a11e0e3ea8f9fcc7d7245b14dcdc553f3a46',
    'backend/app/services/integrations/google_sheets_mirror.py': '6eb49a28eb55371475db48b905ce5397cf2aba29e810c950339f7003599daaef',
    'backend/app/services/integrations/google_sheets_runtime.py': '7637dc3eb4d505ab606dad40e299ab9713b49a6399cb8917a9b683fa53a751d5',
    'backend/app/workers/support_attachments.py': '387c8ee71b7afba0ef78981a5e144231f95321e7b9972bc504c7484f0ad3c566',
    'backend/pyproject.toml': '59cd0704990c4d89832fb2578756bcc9304cd4355f43b0c9a23406a876addc54',
    'backend/requirements-ci.lock': 'f221f5f1ccf3fcc654699b0f7f14fef563403676c125cb0f35063fab3ef90ccd',
    'backend/requirements.lock': 'b09c0fbb7d7e21490baeeb9c97a76fa92d4579a2e96a8b2a64f04761cffcdd7c',
    'backend/requirements.txt': '7fb347e8806e2f320f11f20921160af817ffbf1360fe25f745461d7607df64e1',
    'backend/tests/integration/test_auth_refresh_retention.py': 'a29b93c4b638621f3b5c9fdb74564233a8106e6689a52220c0fbd5eec8a02dda',
    'backend/tests/integration/test_gaming_cleanup_migration_0079.py': '2b788f674218e689f7c81ecac6f550843f7ccfd9ebc7bdde9bdd80bbf698ab92',
    'backend/tests/integration/test_google_sheets_collections.py': '5be1dac362c8b0823630062c3350b3baaa4be1959fc9d839ccc273cf7eb9d065',
    'backend/tests/integration/test_google_sheets_daily_collection_settings.py': '0f2f7fed9b1b6ba1dfddd809bd5f08d7f3b823fed9a37572ed83ea666c32ba08',
    'backend/tests/integration/test_google_sheets_daily_collection_summary.py': 'e62dc08bd493492b0e3d947c5affe3d8a1e7e6a0a04a12c9bca3f69b903f9249',
    'backend/tests/integration/test_pos_tenant_lock_scope.py': 'c9475a3d151459a13290d335083560718204d4ec4cc31c5e98dc4ececedbc44c',
    'backend/tests/unit/test_google_sheets_mirror.py': '8249ce81e4073b0838e7be05a93ed9710bdef93a759301cbec93332c495a8c77',
    'backend/tests/unit/test_release_contracts.py': '5db99562b3084de52931017cd2b947b0dfe4949966f1668fc770e2d1ec2b7df4',
    'backend/tests/unit/test_remote_assistance_contract.py': '3910a435cd581e89f2a9e2b9f3540e63bacb598f236fc57dbe67cbfbe2019073',
    'backend/tests/unit/test_support_retention_auth_worker.py': '0378985d258d92d4a8143f7d4189b537bfa5d1ffbb7964eb9bab855b1e0c7303',
    'docker-compose.prod.yml': '325efdc85c95e7409e2f23d4ae565be0993fa575a582e694144948d363e42ee6',
    'docs/GOOGLE_SHEETS.md': '588ca9163a6d5fdc51df93459fcf6d2e48d19dc7a698bae6c3ea355086cff5a1',
    'docs/SUPPORT_REPORTING.md': 'ed9544629cdbe4b13ab2fc102f4a302dde5a0329de3237ba39d7da7cd8d94dd6',
    'docs/V3_1_37_RELEASE_CANDIDATE.md': '96946757d7b85edd516ec043b68ae2be9cddf46fdce5b6ceb5a3e3dbc1f1ff9d',
    'frontend/.env.example': '19d955d551c8d4a32040c0b6a405d390ca267c431f2d642e86ea9cc12629bc32',
    'frontend/braces-compat/LICENSE': '4ccd8f1107089316c85cd61bd99b43b25341d4ad8f4d480ea8c1e14a14755d90',
    'frontend/braces-compat/index.cjs': 'bb48b516be4dfdba4e3800fd430a733c90e4cda44e82482246cd63e9a65bbc07',
    'frontend/braces-compat/package.json': '4542de40a7df013648388ad57d3b96b6b1fcb65557150ce04a7d853b3eef478d',
    'frontend/package-lock.json': '3fc23b4ae42fad5ee6c9bc53a8fb9c6e7666a6422a91de4a4e1ce8252e274204',
    'frontend/package.json': 'cb6cb1015267804b63cf405d8a0625f7bd759ac76b119411f5efa988f909f1a7',
    'frontend/pnpm-lock.yaml': '6d3949e41368ccd2d461cf46c9896ee9b1271076266039ee689d682f1ac429d2',
    'frontend/scripts/verify-braces-depth-guard.mjs': '58de72b05c22aac9b03e57216f070e73cd53637d35135025f809fc2a0a423403',
    'frontend/src/lib/api-session-renewal.test.ts': '5fc8a7186962b0643871fa765075411091a899bdcc0c961563cf150e324be327',
    'frontend/src/lib/erp-api.ts': '3f4943dfbbfc8ca9b4d40613d563724416f27b1cc7d7db6d6af6d38a6cb6ca11',
    'frontend/src/lib/google-sheets-daily-receiver.test.ts': '3ff2f084f0f1418ca3e3bfe10439a30cd9f36fdc6b1ae2f7091ae0fb2ca1f56f',
    'frontend/src/lib/google-sheets-report-contract.test.ts': '2aaefb0730e877f6df95abd2f44866c31835984ba006b6ff5e319c5839b2db97',
    'frontend/src/modules/gaming/GamingCleanupRecoveryPanel.tsx': '81b798585a4747a842246e298da4c3ffcf77ccd0fa67b5ce5c4d11e416fa4bc0',
    'frontend/src/modules/gaming/GamingCleanupRecoveryPresentation.test.ts': 'cebd542c3ace60283d09efca0b4449f10a74eb4ed67a583be8df160b157a2740',
    'frontend/src/modules/gaming/GamingScreen.tsx': 'eea3c74f2c2e25b13eaa8ac015bab4b48b05f45397c5b420d37a3374d0d8c3c0',
    'frontend/src/modules/gaming/GamingSecondPulse.test.tsx': 'a7bdb47e8ac0dd01498ec1da8367b2e8b9e5e2948f0c502d5cc07e8fa710aa17',
    'frontend/src/modules/gaming/GamingSecondPulse.tsx': '3ca42755c1329e5cd479b7ed4e5f156cd3d93a904dafe1476cc8303891dd3ef3',
    'frontend/src/modules/gaming/GamingShiftContextFreshness.test.ts': 'c7dd59c9b39f62bb35dd969e76d6c5c9f59e71e999a14581558a291125dab1ab',
    'frontend/src/modules/gaming/LegacyPauseResolution.test.tsx': '039904c204c088954eb143f2c4a1fcad10739f8f7b4ea514ef1303f726de1009',
    'frontend/src/modules/gaming/gaming-board-freshness.test.ts': 'd6666b819c9034aaa7fc5e60c2cc744135f89fa884e2688331984a4c4152d6ae',
    'frontend/src/modules/gaming/gaming-board-freshness.ts': 'c0a27fd30b8c0deee9a82b68c8b24eaf264fcd4a885f79569d69ba81eb83431f',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '6ee060e220d5cdb3911511c79b676aeac11d88568b41c0f75d9acd48c620aa19',
    'frontend/src/modules/pos/ShiftBusinessTimezonePresentation.test.tsx': '0c866e683e662ef93bbd4a9f378dc77e4c58c63ee788f2c7b0561dcee919fc35',
    'frontend/src/modules/settings/apps-script.txt': 'ce7a5b390b4b47deac709579f588ae8f9d5ae87922eb61c2c03b5579c3d5f9b6',
    'frontend/src/modules/settings/tabs/SheetsTab.test.tsx': 'bc76fca21de268173e59befd76cf2361e6d788dfdff19ae1492ae31082be2985',
    'frontend/src/modules/settings/tabs/SheetsTab.tsx': 'da78a6c9823754b67ae5b294d3ea7e0cc2d73f300826e63930cce84d616240fd',
    'frontend/vendor/dcompany-braces-depth-guard/LICENSE': '35bdd8a44339719441900fb50fbefc5e2dca1ca662cbaed7a687de842c8b70f2',
    'frontend/vendor/dcompany-braces-depth-guard/NOTICE.md': '1829a9d696cd094d23485143d0c8b7dd2cdcd4eca2eaf007f48cf8809adf6e87',
    'frontend/vendor/dcompany-braces-depth-guard/PROVENANCE.json': 'a5d7bf2afe1c976f2c1b5203e5be46629a531a03310eec15c4dea7fb65e7e492',
    'frontend/vendor/dcompany-braces-depth-guard/UPSTREAM_README.md': 'f06ecffb78d40201813ecf840cd06b280a5a56ee85a7f9a6224df3bc1453c53d',
    'frontend/vendor/dcompany-braces-depth-guard/index.js': '332ea07c7b006361aad12aa994ca75dc1db8e8382b884909e2f38f10b85c88a4',
    'frontend/vendor/dcompany-braces-depth-guard/lib/compile.js': '20ea98b7f04c8969ca478db458e3e08e0f3b47cc9f810a75336370bfedbf9436',
    'frontend/vendor/dcompany-braces-depth-guard/lib/constants.js': 'f9fb688959232eee3e6ad7906a5b0e3234815db49ee857ef86983d65b917dc7c',
    'frontend/vendor/dcompany-braces-depth-guard/lib/expand.js': '447c6ef5dc95088ae0e40e759a4d50c6b8f6aa7f46e09e7dcede5ea397faba3f',
    'frontend/vendor/dcompany-braces-depth-guard/lib/parse.js': '43d983a546dce1ed446dbe8535438a717de9e85040ab701edae3a5a50acdc1d4',
    'frontend/vendor/dcompany-braces-depth-guard/lib/stringify.js': 'dd47ae5c9ac1f1a0e65de7160e25500a9dd724279a65fe96011c7f1b7b7ed36c',
    'frontend/vendor/dcompany-braces-depth-guard/lib/utils.js': '34b39e1b7d634c5460c30b1fe271dd337cfc383709b3659c31e5d84b12e92e61',
    'frontend/vendor/dcompany-braces-depth-guard/package.json': 'e534865b77df5d26f16acc3e95153cb0d41081f4e4760d1a5c299656e19fca5c',
    'frontend/vendor/dcompany-braces-depth-guard/patches/dcompany-ancestor-depth-guard-v1.patch': '2e775aca3719326fdc772d2a835484fe874415b6a810a145cab2b89d4c20f208',
    'infra/cron/dcompany-erp-alerts': 'f295d5b563d6acd5849348269195f13920d93c98c4659497e639ddd8601a18d4',
    'infra/docker/backend.Dockerfile': '56c28b83ce357924919b58413a6569fe95ed34dfb5dd2584ca158319e0977561',
    'infra/docker/caddy-build/go.mod': '039f8288d60e807cec75b0e9e24674befd8a07ffa1a1b36ea40fcb263a5a350e',
    'infra/docker/caddy-build/go.sum': 'a99b9d50e840864e9a746ba7d1c8afb66da4d96cbd024d18e3dabd795eb05083',
    'infra/docker/caddy.Dockerfile': 'd9aa16cfa9ec0da96b31f15481b8d4cf50a4caf2e8048f8b300f75fc4c2659f3',
    'infra/docker/frontend.Dockerfile': '2bbabcb5d448b73b8a71a619ca8ab53b3eb5cdc2421725024e916bd04072cebf',
    'infra/docker/postgres.Dockerfile': 'b7cc0f0a33b0292a746e57b79760c9534ac64f0aef4b34e99d13d18f8278aa8d',
    'infra/docker/redis.Dockerfile': 'e0286e4955b981e8155a4a188b8b4261bf8b5fa2ce477b835f41768303490945',
    'infra/scripts/install-on-vm.sh': 'b0cdc19b6e8dde2c52c08e9f78e286a0b13db73e0ee10973b75fa9ab97d49ffd',
    'infra/scripts/run-hardened-image-scanners.sh': 'a2169c9cd0f68b87b2b036a8444ea9ddea8f876b0eb519331839c6d7cf8c4d5e',
    'infra/scripts/verify-build45-pending-compatibility.py': 'bf42dacc6c8f4eb92c9c65646b8ac0210490d0b78779bca8731245047f7fb51b',
    'infra/scripts/verify-build45-pending-state.sql': '18571143f9355d75702d57a3c5616a9feffc6288c42d12d9969201225615dfda',
    'infra/scripts/verify-postgres16-image-compatibility.sh': '2ec4e93e08d9d08e4f56d464814eb6bc75dba72b5bb7e3776ce6440317d51449',
    'infra/scripts/verify-zlib-vex.py': '898a472c9c5da9c231a1ee98022ce6b55d574b0cb951c058b9c3d7a45e6064a6',
    'integrations/google-sheets/Code.gs': 'ce7a5b390b4b47deac709579f588ae8f9d5ae87922eb61c2c03b5579c3d5f9b6',
    'ops/backup-requirements.lock': '302371a2a06d97adea0f01f3beb0cc5ef09dee408a4194b12eef2eeb93a745bd',
    'tests/test_android_release_pipeline.py': 'da43787780d9813417669514fb14ff7dc0414807cff159ed04358159128e0062',
    'tests/test_build42_pending_compatibility.py': 'e1b1875978c75d0c4e670204e3375cb00ed9407d45362e5aa086a3a5d4f21f92',
    'tests/test_build45_pending_compatibility.py': '11292d8763a618f608f1bbaefe0fa8751c17992d2024c5b62652e7a6df51f423',
    'tests/test_caddy_dependency_security.py': 'b1452951bac634182dc532d7af2a4133834b882e593c70a44adfc9cc9da98305',
    'tests/test_ci_docker_connection.py': 'a3bd96ff82ad9072d4aaec9f010ae8ba02bd25ebfa3ffb988ff3858fcfaa3706',
    'tests/test_code26_physical_audit_lane.py': '5972f637eee17072d7ba5220cc276cab5f1668f69fe37a95bbb0bf773a133cef',
    'tests/test_docker_context_safety.py': 'd7313564073232132a04b3950b01b7c0adb331c24bf3036ec83606ac2f1415e5',
    'tests/test_hardened_scanner_runtime.py': 'b1b0c5bea3362cc3808f462a2d32be01b38c42aff35011ad17527cde3eb71f21',
    'tests/test_production_installer_safety.py': 'c9f49a641fd36e72c1aa985438ae83d0b40afcef5c4b9b3de7e006a656693d30',
    'tests/test_zlib_security_remediation.py': '11429c56d36f9763810ab1ad6f5d66c3d729cfb115edaec79412caf1ca7c1184',
}
# v3.1.38 / build 46 current-tree overlay. The three freeze controls remain
# unhashed by their own map to avoid a self-referential digest cycle.
REVIEWED_CODE30_4_BUILD46_SHA256 = {
    '.env.production.example': 'a38f3083f713917f7e3874e81b5ba759454d105b227406771df549d247d60988',
    'android-native/app/build.gradle.kts': '78349f2db2d350d0899616953afa2194c4882043b30175e9c4675c0d908184b8',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/54.json': 'afc89eab7d769766611438f2bc5eb92165e15baffdaf431215eb0b3e20e997a3',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/LoyaltyActionRecoveryDaoTest.kt': '2295cc71fa787cf07ce3bc114b9eee104166eaa61445dcab942222beb1f4f936',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '5cd1eadcf1078a92bc36aa952f60a40caa8773c4d13cf689923575e3ca983991',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/GamingCentreNavigationUiTest.kt': '88e9166f19774ee43823ed7996c776048b95d293338aef63136d332dd3f9757f',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/PhysicalSmoothnessUiTest.kt': 'fce979980c082473ce109c95c719aaac3a6d4d06c5ba03cc6fb76e6ae93bac46',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptHistoryDialogUiTest.kt': '7a560f6ea74bbfd0c6b92a7708fa5c3a60d77b6dbe1ca229cfc49cb173e8db90',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': '37dbd5ea57afddd1d8c6afc111f2cb84be4a9859862d5f1f1db550bb028ca838',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '29c4afed33727246fdea8632efc7a37994bbf6fdd6e558d9d2c92ec1dad459d3',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': 'a3485abe520e10e2863e6992c1c460d0b680d274896ff52384dc6a6017a27d4d',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': 'b839870c3db249e43c1feafc9a862c852aec841bb73cdc165872442013a5edb8',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/inventory/InventoryAdjustmentImeUiTest.kt': 'de7c05fbd4d83cca505322bce7dd4ad15004f546d55f670022fd931e7a3e36e2',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '3ed37c673c87972dff855ea79bbc8d32ed14c41e16cb8386a5ee0165bc1ecb0c',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt': 'edbdf3c3bc51b05ebb4a0afee2b5c414cf2140b45b465f9ee8d452bc3d2513d3',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/CustomerDao.kt': 'efa3bae5af8b30a311377d18648bbf5acf2eaa39f017db6f092a06ebb5652907',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/CustomerEntities.kt': '409c00c91c275523c8533228b629de64a67c5025c1e8f441fe1c1878d738f7a4',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': '701c829a3b2c75f461750179e223497dd4246eb6fc6faccc6359367527b48c1e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/LoyaltyEntities.kt': 'dd682fc18e550780c78a267ca617903d38709629e1146e84ebed2797f2a2ad15',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': '8ddb7b79f4e84f9ce698a3c6d2af5a736f72b2eccc6ad84c6eebdfbfcb41da33',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/OutboxSafetyDao.kt': 'c238f2cb46e3eee2de5437e99ba425b50043edf9f4f3802dda63e013bd2f8dad',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDao.kt': '595e645a41219edadb0afd7f838b0f08582e317bc3565c02d12126bd09118d82',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ErpApi.kt': 'c638e3099762b90ed049230af43463a006177b079cfc3e56afc9e7c904e0fc65',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt': '951d60dbe54c04c44caff719102f5fd67e31ee23df056dad86769880f095440e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ReceiptHistoryModels.kt': '0713b569ddd6d3f01fabbee4571b0f983ebdea81db2069a6d1518f80276e708e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': '8f322b3503ef4f0760b7e1b7e6765c419ce449e8aef90be152e602ec16698e7b',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': 'bde673c127be9371b6db7d4239aa68b74b09a743043075a7f150e450a8c58455',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/OperationalComponents.kt': 'e5ba4f2bb36843041afeabca0857b223cc0a5de8c302825943182711013559c8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PremiumComponents.kt': '7c0388e1200035aafca3a66315a72bd14377540dc623c7e5113c08be63061548',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PricingUnlockDialog.kt': '06773d5a0ec307f5e0c7382cc4134104e0d24f2af311e472b804003477b2c22a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/Primitives.kt': 'b8fe543d8974ad731b1c446647681261774d352ae73b7846e4e6176c1488c2a0',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/ViewOnlyNotice.kt': '3128ae2d1bea430cbdf4169ee0b534e220e404fe436b63c37b67821e3d358990',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/VoidReasonInput.kt': '6b178276ce3ed7ac08a18f44c22860ef416208fdba3ce1be9ec4dd764f198475',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/remote/RemoteAssistanceUi.kt': 'a7bb9f03c406c34179353424c7fce5aced9b33056ee77c3d45a44c7678edb5c4',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptHistoryDialog.kt': '70e16ac11d5ad1cd49c2815588fbd2315dcfe5860d1bb688c95893f323961094',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt': '5cb7e43038a9c97ced2437dd6ba8223777e88644b4f677a4cd3cf744d6970797',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PasswordRecoveryDialog.kt': '910edf156503778bd74323342fa8fb9efca1d6fec2c25e63e774158c2d9da069',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PointsActionReplay.kt': 'aa4ce3caf05a41b999c2f217c17e70a2e565bffdbce22b00ac5c9977ad2a5373',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '27438786302032e3f2f78867c22a548864140f948e325f4d6b5ea9ee70f2f7a5',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '1440feaa267991da115684b25279a936b6c1b2f386991bb5952d5fef9e7c9068',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/RewardEligibilityPolicy.kt': '8a2d6c7e5286801927dec3a8ad82e861b6ad8faf98e6cb584cab00ba8b503608',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/TerminalSelectionScreen.kt': '01817c388b450463c9d062467aa683ff046fd2e084922818a7b59e664ffac6c4',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlScreen.kt': 'babc6ea2ad4743592defd409c3680fa559df6d0e7c1683cfc28a93f572e6c651',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/analytics/AnalyticsScreen.kt': '69176a34be850af30a26f4e5be63bcc8bdff33c77abde8682d220506823b04b6',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogScreen.kt': '683106415fcc1f3d30fdc297b5993493455cc078218aff08d1ed0f5603389030',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersModels.kt': '78cda732fcd8b252422dc61595c5ff2a560984e38a881c62472ad29dfa2eae1f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt': '94142c8b31c44eb65901595aa7522c71555553490980ce53e387605f9d203af8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersViewModel.kt': '347011ba8e720894361e93705b475ed0a0d02d1e7dd962e845855d91362f81d4',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/events/EventsScreen.kt': 'decffa1863d8bed3caa87f211c0c2659e59a4231722ae518cdb18ea11ecb3575',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt': 'a904b8c306fb1de63c17c8ced074def7d243f29cb25b710937046b0ab4e9659d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': 'd105fd9c5f9e5dc9cd16b85194836595c75c57e4c4ee4f31263ace22e950776c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '9fc613a7873aeca27f1c0cd0128cd14f74bc7a1a0c7255b2e4211ff8f1518b24',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': '207e67253219d09e56dedb66183c30ac32ab20b826b6ec8e7e5f97c738be19a8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/PauseSessionDialog.kt': '0cbc6e06cb696e23694387a8866816822e84787519a48894fd521a954f1eb0ea',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/inventory/InventoryScreen.kt': '293dfa15cac61236e23a670137f5f012186ad74797da2619744bd3de172b2586',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/kitchen/KitchenScreen.kt': '3f0a470399258e5e70e7c6f1cec0277a8bd533d3102ce9eba80959e323fe9283',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/memberships/MembershipsScreen.kt': '9d98473ffb7d03f71b4fda2953368bf167acc4d3f7bb4feb256ac3a195d849ab',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/menu/MenuScreen.kt': '76aaf1412e6db3fbbdec57048a92deaed71bac98d887862349f3b734cee39e74',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsScreen.kt': 'ee527769a487f821beda5d383aab6aaaac4950ae6f9a3e06c7b48f30d6047062',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsViewModel.kt': '941081ac9f0c087cdc7297e83cec13128e00e750a6310d9f972a144bef50316c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsScreen.kt': '086fd40947d2ed4412492457c88d26db30c4528d36e5ffda60f8e4c29a31b0ad',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reservations/ReservationsScreen.kt': 'c7dd1d7a1f5aaa07b702ec45786ed151ec520752344d9e3e993737c60a3e0028',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportDialog.kt': 'b66b1f09bb1cafda54870348d94cc4970fe0fd423ef2d726c41b5bbd8928d070',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/HelpScreen.kt': '25ae4b873bd1633367ce574835835c85199536ba85ef2a7a7a0dea5ce59e3fd0',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsApi.kt': '6c5cc6c7f1404afc884e8365fa1445391eea93b4893f876e879e7e5a9a15a375',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsModels.kt': '20052d2ddd195067fdccd771d79406c778d21155a0bb4abd5c56e0116b0225cc',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsScreen.kt': 'd5d042eddfae34d53281a0145ea619f1a9957d11039921e17081ea62db52f89c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsViewModel.kt': '78500fc12db4c49d0e46c20940e3a92a92d983352780e4a2198c525246253bb5',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SupportInboxScreen.kt': 'e39bf2afaecee9ba0c971932d42a9081be3149ddc96e7ef910c8f782f1cb83ed',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '33cb2c25c125cb39bc4b3b5b06acaf05c8ba2a38ab2a83aff48fb29b33a8be98',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffScreen.kt': 'a18418cf4b8ef01d1f78962e00a3af0a48a1d992301a0bbcab41c93f611fadd7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/tables/TablesScreen.kt': 'd136e69b2b0a857f9401c613b9931dfc74405e5f0d11d5e52a11d0b361966ba6',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/AppearanceStore.kt': 'fbea0d06d70b304da0efe4514e74e82b78e84d335ea6e09462062a86aa321444',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': 'bd2ce71654cd8e047929aece3bf6edb9e8e9093614effb74edc0e7ca6d612326',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '9aad07e0f500e7f879107f20085ee029ac1df169c3ee63563ba5def7c696c240',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/auth/CacheScopeTest.kt': 'dd7bcdb4e32c24140f332975fb5c514157c4707afb39236faca7fd1847436ac5',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/db/CanonicalReceiptMappingTest.kt': '0f5cdc5b2e54ead9bb9b71808568912a03f04d66660cab10dd132ca059e1b003',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/AndroidInteractionContractTest.kt': '3e706146bd4f875685526c39f523d7d82e2617bf9123279a37c95b3d8db43ca7',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/LoyaltyProgramContractTest.kt': 'ddb893e6038ce08e1ac0510f0b0535d3a0b855f23b929214edd28ef5503d7f47',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDialHitTest.kt': 'ea43c32926d3adc3862b0da6a6edb32b19b911bb60fe139667f79eb3dae4c2b5',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt': '36e5d78025149db3d95b11fe9dc04ea88e19b3dc5be6c92ebf538db99ff9e313',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/refunds/RefundRailPolicyTest.kt': '25a04bb7fcf0a0a5c42c52ad34f9d99c8b2ac07fdaf23f3ca58b349cf7f5e24b',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/AppearancePreferenceTest.kt': 'fcb32378f7985d353d7780ccede9b5eac91012316d50cdd1d9b7d723fb04bad4',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/ThemeContrastTest.kt': '6bb6ba6313eb777c0151686a11df6b94d9651b51464109637b5fd55592fef931',
    'backend/alembic/versions/0087_versioned_loyalty_program.py': '68c77313226ad21166c9e0c5ad4fa7346bc53298bdf00a507df9fc77c66d0182',
    'backend/app/__init__.py': '43d8580bf3b3f2e8b7c3c4a1fe6e7daaf33ed37a13dd48b8f18655b7f1eb8fdb',
    'backend/app/api/v1/customers/router.py': 'bf3e7f194c09bc0c77fb0bfba5c1e1b09778425337efdee670850a7b823d26d7',
    'backend/app/api/v1/gaming/router.py': '41810dd8033c217c73e74274219e7a8f2cc8df698edd37e111a947cfa8e79d97',
    'backend/app/api/v1/pos/router.py': 'd40869c7f846894841aef36e2b9d6e2712303c4e6034a914dcee9ee3f163f36f',
    'backend/app/api/v1/settings/router.py': 'd00bcb6eed339387cc9eca2d321cd68b1ff053344cff03fcae18fc42a0b020fc',
    'backend/app/models/__init__.py': '3815112b63d4a7295857b5b3bbe5c7b6efc107ea06d716162c1778b5c3e0eeed',
    'backend/app/models/customer.py': '12da87050a96bedd95e98f01aed0153bf2d9ad619c59a7dd9601f34bb066e17f',
    'backend/app/services/customers/identity.py': 'bf94c62726f429f136ceacc18cb435092401dc98c3a38b17285eaf9a2bdb4d95',
    'backend/app/services/pos/loyalty_program.py': '56fdf4ca1fc8830bbff31f226240ec1739bd8a41ac6c39969f86170cc4de0fdf',
    'backend/app/services/pos/points.py': '4e0307afe27b6823c2f338e8057cd4890ac599cff48a8075b5a2e98c208cd368',
    'backend/pyproject.toml': 'ef6911dd308f38126ae2f678831f805c2e2dc90580f700acbd8a398c782a418b',
    'backend/scripts/seed.py': 'f2d756d9fdc6f0d71cc2e55d0dadd04f097199d1b042454ba875b70dbff469bb',
    'backend/tests/conftest.py': '3cf97d5ab5833567e55b93c37d32864aef04e205a7fe7f912363a7f5df8f8f0a',
    'backend/tests/integration/test_cafe_workflow_postgres.py': 'b455ce18c06df1b0534f20c9dc96be62d2bee25ac44dc765ad7c280a45c3f1ce',
    'backend/tests/integration/test_customer_playtime_draft.py': '934da2a41ba40b8e5643c36c731935fffeb51fec1c39eae3d274fcdd48edc92a',
    'backend/tests/integration/test_gaming_session_participants.py': '266cd8ff870cd8fca9acb945a018900573aeca80f1dda763608b70bb6b63ec35',
    'backend/tests/integration/test_loyalty_program_settings.py': 'c3016d9ad97466199103432e4480d55aabb5f6fcd6464e6d61d16ec0706bffce',
    'backend/tests/integration/test_points_reservation_balance.py': '688810d6ffc526e9ad2693f3f593b33a6f80948a665744c9c6b137adbdf9e588',
    'backend/tests/integration/test_pos_receipt_history.py': 'fe7d02fdd964803baa875e650f6a20e5ad31963434048cec1e3449964efa7bef',
    'backend/tests/integration/test_pos_refund_settlement.py': 'bfa4f8225606d8228a7561f9bc92e33a5470cb1c30d8b400ff45edc037cdf100',
    'backend/tests/integration/test_pos_split_payment_bundle.py': '7946e3f46c33b80a8789f1c2abd106b459749ab55ed6f308f210ed6e797b4f01',
    'backend/tests/integration/test_production_seed_acceptance.py': '5c5baee4767c847eedf5c1e6573f24f91a9f343a3e17986e5eada96d36ab8307',
    'backend/tests/unit/test_checkout_claims.py': 'f94a75d5e3c470fdd17ff027de9855d9641c3b7093e4f9a3b005525f4c551a76',
    'backend/tests/unit/test_customers_router_upsert_race.py': '59db7762897c384d22a374bd820b23e671481858aba3f4d79a8209a2251a3e1a',
    'backend/tests/unit/test_loyalty_program.py': 'f661ee5d9c88ea1aa8f77e2b4e078a1f2f2a3c98fdf0e765aca923af122a1220',
    'backend/tests/unit/test_membership_benefits.py': 'd35dfb6de753f841da9d2f1eb4160183326a366d31dd8e3b390bb531f8bb9578',
    'backend/tests/unit/test_operational_route_integrity.py': '78f1ff4b43aa396a9af829a2884240b48f8f75cf531a80d48c57fd2683fe3b93',
    'backend/tests/unit/test_release_contracts.py': 'c851496b1f8c5796d33603e2ddaf0b9522f68d1569fdbc3a3c294b25df90129f',
    'backend/tests/unit/test_remote_assistance_contract.py': '39412e833b03c77e296e54d91601816eee91fccf10f38d7aa12dc36d4debb9fa',
    'docker-compose.prod.yml': '9d074fbcefdcce0192ae837515f91c681bbb2fbf874cfc16f65bf13e36e4ce97',
    'docs/V3_1_38_RELEASE_CANDIDATE.md': '0481a1026b566fdd1765a4999a11a40b0b70f4415c26de4dbe9855f00a58ebe6',
    'frontend/.env.example': 'd8274e0a58ea6a1d2675fdbac4d08f96070deda4f9fc705e74034435b7082968',
    'frontend/package-lock.json': '1b7108e6cc42c625ca201bcc2698efd76d785c0f88f8c3279e292613e97a681e',
    'frontend/package.json': 'd306ed32dbc2d6dd3b39f722b4d72f83df5747e07fa18e3d72a9fa40a513609f',
    'frontend/public/brand/dcompany-app-mark.png': '40ae02d5f61217704a15805b50b1e11a8322a7c2ae600a0eed8183e42fc16639',
    'frontend/src/components/brand/DCompanyBrandMark.test.tsx': 'b781388b71f1a0df8199a936a8b3cb94270e2270006b4f7ecefa5031043a7bde',
    'frontend/src/components/brand/DCompanyBrandMark.tsx': '261c34fbe34c157b539d3b7ffddde295f1a30d68dfbf2c59574013be1987492f',
    'frontend/src/components/layout/AppShell.navigation.test.tsx': 'f4a836585a6020a85a573065b6877d5282b73931779293fe7aa28ea5d43989cd',
    'frontend/src/components/layout/AppShell.tsx': 'f071141e19d2b7f166362e4119698b84e1e7dcfb33c4fc35ac71198eb6751c79',
    'frontend/src/lib/appearance.test.ts': 'f195a0b6fcd34704e0181873b185dfa9bdcb2efbf3fc672ce5d62f96127a248e',
    'frontend/src/lib/appearance.ts': '6e18aec258d983d4a0346bb034064a4a277f3e7a7be17de9ff81023ecfd7dd36',
    'frontend/src/lib/erp-api-gaming.test.ts': 'c6c01036821d47ac61da0e3855d98ce2ad8fd752a163e547bc38814a59c5ff53',
    'frontend/src/lib/erp-api-receipt-history.test.ts': 'dabcae4501ed139ded12cb72c77fe068b48dabfd15afb1e0c9eb059cc85a8ce3',
    'frontend/src/lib/erp-api.ts': '1ba6c16bfa0b52e698ad1e669171de9cbe93a2a6993fcdc778c2ef154ef14751',
    'frontend/src/lib/money-input.test.ts': '92cdcd2cfcd023c245a70f3bcedb2b95720a766f9986b82dea561db7c02b6645',
    'frontend/src/lib/money-input.ts': '5d3ecf35202c88fe274c95752a0b2b33de63262581b6bc28ee7ad82325515791',
    'frontend/src/lib/product-profile.ts': '48772a016d59686f0cc2b34b402f9ec1afb4ac6b9a788c74dd58a15511449b4d',
    'frontend/src/lib/retry-drafts.test.ts': '8383e0a600ef90c91be4176a834dd82bc5bf7f0e8fab5e06e82934be3c7403e5',
    'frontend/src/lib/retry-drafts.ts': 'b13d495d08141b419395a494a0b651c5cadc1e387e05b4dcbe80d7d518872e3a',
    'frontend/src/modules/auth/Login.tsx': '179e605d9c4a99661b41b6dc1ee7ea7a9300e72cafa55e074e3fe3d2c1c8a578',
    'frontend/src/modules/customers/CustomersScreen.tsx': '506cefbcd2df98535cffa558623ae023c020853c51951c90b9acb70215d49098',
    'frontend/src/modules/customers/customer-points-program.test.ts': '2b464eee5e8e5800a59ab4dd41a5aa22a1029c17b6676065f933041a202faee1',
    'frontend/src/modules/customers/customer-points-program.ts': '6510a3098ec550904f40514f1a2b379f6b68bd80b6af2f5d2566737da5bdd13c',
    'frontend/src/modules/gaming/GamingAddonControls.test.tsx': '5480c048aed1cb6b034b5971d14fadd91e8fda977740bf34a48d5fa4c84e0cbe',
    'frontend/src/modules/gaming/GamingAddonControls.tsx': 'd6606736b6011637256328b886624d67930a7b8fbd50fa18b801a922be40a083',
    'frontend/src/modules/gaming/GamingCleanupRecoveryPanel.tsx': '72c75ceb970ccee69ed85606d2613788bce625bb771a2f7fd03d31d3c033b094',
    'frontend/src/modules/gaming/GamingCustomerPicker.tsx': 'e0b2dae544dbae7502100544f436516fcc656f313e327f3ce05f4b94aa7108e7',
    'frontend/src/modules/gaming/GamingScreen.tsx': 'b1189c245bb2e58e1fa93f1cb2e93f36843b8bf6ee479d3b7ec8df9300bc7e9f',
    'frontend/src/modules/gaming/gaming-pos-navigation.test.ts': 'f89cb624cb8dd67faecd3e6b31cd10f0007b077355332a943ac1ba0e5de5b5d2',
    'frontend/src/modules/gaming/gaming-pos-navigation.ts': '5e6a06706e47e520d6c17f6ee320d1730ffc217b28fe2a7b19d44d8ca0a0cb44',
    'frontend/src/modules/gaming/gaming-session-action.test.ts': '81b7019203e9a8c3ad96559cdea129cfad564f7dbc977a470d13c73f009ec970',
    'frontend/src/modules/gaming/gaming-session-action.ts': '3cde17b7a30138a01c21688bf29ed497d26d3d8e2981e49e1706e600e235effe',
    'frontend/src/modules/gaming/gaming-tariff.test.ts': 'b44bcef3d241022a5602217983d54d0b16afbdbfaf22e8ba820c2e982248cd1f',
    'frontend/src/modules/gaming/gaming-write-access.test.tsx': '3c1fc0aff167c58dca69c2ed36ff970c2fdd71d1681addb9f4d4f4ac3b17b481',
    'frontend/src/modules/pos/LivePOSScreen.tsx': '840374f365ea08abff046f396bdf928fc5d3bddd942d2e74a307bc1e84f84f01',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.test.tsx': 'afcfc9158f4ca00cdcdb05e55a5850f5592a8e385a25c3b7827d4c8baad45b92',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '7f698179ed9137433ab3094d7015fdf8f71c82f165483e96fbaf31e9b358919e',
    'frontend/src/modules/pos/incoming-gaming-bill.test.ts': 'b9dc5027758e37e633aa7217de078540ae21f9e02ed477d6b1a0beb9e55c4663',
    'frontend/src/modules/pos/incoming-gaming-bill.ts': '7174f434b583065a42024cbdcf3142519939c73c2141ceaf95704e099733213c',
    'frontend/src/modules/pos/reward-review-policy.test.ts': '5b4797970a697eb0559273da3fba00b426df9ccac05f4000deadbd283ad1a3be',
    'frontend/src/modules/pos/reward-review-policy.ts': '077fb3465e2cf620fb3dda574a2202a1c4f8476a086177cc1a620f46e3b9f37a',
    'frontend/src/modules/pos/shift-business-days.test.ts': '4c8132c719a8017e8d29a0e6d69d37867f50dbd3d999c8479eea4e56bcf9ada7',
    'frontend/src/modules/public/PublicMenuScreen.tsx': '6b96b1803bf02a7fa203d0c573fea2c330988de3deeef85fc66f6fa1de557c7f',
    'frontend/src/modules/refunds/RefundsScreen.tsx': '557734a05d31f8c14c7035f3cc8f82b147b12fb10aee573510151c8abc9a6f48',
    'frontend/src/modules/refunds/receipt-refund-handoff.test.ts': 'c6db656f7067f598b976f1ef5d10ff1a384eff316657592105f9a22d72775f32',
    'frontend/src/modules/settings/SettingsScreen.tsx': 'bd4e784aa09a03abdba4fe0e272d7b1ced1e3701b16e468ee4f79cf583ae4aa8',
    'frontend/src/modules/settings/tabs/LoyaltyProgramTab.test.ts': 'd7516ca54d528ae08b07a98b5e30ac16d6a4056dc7d46152465dd3d71b2432b6',
    'frontend/src/modules/settings/tabs/LoyaltyProgramTab.tsx': '60721062ad9930b197aea14ab18d0cb15c0db21ee05ca270db95e2dc3f40bc3a',
    'frontend/src/styles/index.css': 'baad0c5d205c13d5413464825150541955e7e9d3eb0cfb8db0c87f6ad65299c9',
    'frontend/tailwind.config.ts': '310b14e43611db4a5f0b334fd989732da553d19c01c5426abb1f49984f9ab74d',
    'infra/scripts/install-on-vm.sh': 'db0e152890909c81591404f609d5196b418ba4d848ce76f8404d07ac81cdcfe8',
    'infra/scripts/verify-build46-pending-compatibility.py': 'bbeedb3e26f72aac290588ecef5c2ae69a559f81774220bf91dcc1d567b5adf4',
    'tests/test_build45_pending_compatibility.py': 'f4188c244be2cb70c7af04522b59d9a3eb19616f322148070aba4c39341ca4ae',
    'tests/test_build46_pending_compatibility.py': '8725f17627ce6ca74da08465cb2fe7ff8c8d9da560ef0ba961d2114361505a73',
    'tests/test_code26_physical_audit_lane.py': 'b8f9c9609e81c6a6e22306d1e30b48a757e7e8a198e009476b98f939ff244fdb',
}
# v3.1.39 / build 47 immutable published overlay. Reviewed delta from
# immutable build 46 after all release-only controls are frozen.
REVIEWED_CODE30_4_BUILD47_SHA256 = {
    '.env.production.example': '9929b2add6a0b4f812fc0ecb8b3ffee15678de011744f465a0eb05177838f1ef',
    'android-native/app/build.gradle.kts': 'e552ec3c7aa546aa5d8c0586762df8da7089c1eef718d82641d02b38da1364a1',
    'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/55.json': '3b92dc210319110452bd3870fd0073191a49a926229c947fae7ce2f4124b2bbe',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '6293198e894fb5cf7506363ae7cd6d50255773cb7731d601c7188c016e7e3b11',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/GamingCentreNavigationUiTest.kt': '1ff7206ccad2c2d14aaa74b351ef35bc5dea1e7c33bf542411b01f82cdc7d3ea',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': '098419f9dddfb9a5fe558f7c338af55b8ceb03ef0fa0f8a1206dd8041e3b83c6',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '69f541df2e4d76950931f89d15b13f137bb53d10c8d24a8a8f65bf78f2c11659',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '750009abf5aea8e14a1c00ad83a1a4c59c2127b0eabc50d6e562d85b7015c2b3',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': '2a85f7a7dab9f574852b3e74b7acd435c81128683e7ccfe61c3e3bbe74718d9b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': '6d734a95f1428ddc5e25212722502cd84c3c9e372b846ab5199e5761a4e17c9b',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/checkout/HeldOrderClaimPolicy.kt': '53784f221c6962dbec68141b59b010fdcde1a76ad5f65d2c6c07243b909db054',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': 'e1ba06e1c2c7424e0ecc3d176604841addf5856d0341caefd225920c01c03ca8',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt': '2ad4e6c116abba81232b06f2648c49dea010680cbe96628cc136259447842934',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': 'd20593cabc6c7b3b79ce29aa3f5de59f2e2e8530afee08e77d5608293968caa7',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': '9990cd7904ef065cdb8029a0c3a650b4b7b78222c39d206025592e179dc72c98',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': '12e90a426d4a0141a6240fb8d97430da323de5e0727bd4299198af45e2845ffb',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PremiumComponents.kt': '70cab183962b61f897c3c0603381583389044a1bcf6c035e6cff1b3bc18da425',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '8d5468282a654dbf6269f1a07d822c09f2c60018b3f16a546978fef2a2e55e75',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': 'c6d31d91c57c592f89c23c4a1f442b24d79e204da8ab66b1f100c2b46a173f86',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt': '0890ef7e9d0abd810a21ae4b3935d72c395c89de0edc8030c7c05c9e32042a5d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersViewModel.kt': 'd6c3ee86136174418877cc86c6c41b4690e1fbeecea267637e13cead8e3896e7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt': '84ba28522fceaf2153938e787c02faaa95ec28152f5b7760cadbf2c6eadc3bbb',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': '97e41a79366e41bd2b33d2e50cdbf548a7e7ce479fdad082ec2e313cf51d587e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'd506db0a9e5da4a4545f12ee343196be32f2af282c8da55cd491ca6b2d2e6430',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': 'ab5aae07576ef0b990c91e3926c0ab1a560fb600beb334c59db90d3864c8bef2',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': 'f826ea2fecb696974a9cb872981d44d91a53e2c16f018cea0ef3dc74752555db',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt': '454736a427be72d70a33c91e65a357e316e95351c423c430bb041de6cd4bd7ac',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': '17a3fd5c2945275ba833b05c505fd5dcc830c51aeda277c2abded75d3357690f',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'e8225e7e7b89da3061e872c54b72c84b9eb9547450c0da6edae23408eae61070',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/HeldCheckoutInteractionPolicyTest.kt': '437a847dcd77758178dc7071c7862711e14abd9ae9b60a1d64ba6e7eaec45b56',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/PremiumFoundationContractTest.kt': 'c72259a80d2025314ed0418b3f97908044071df8449399d3ccf8fadf3b9b33c5',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosViewportPolicyTest.kt': 'a775d6f9f3b40cec986c17b1ba3b7426e241c6bcdbfbaa0bf74ad83f14212f8b',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/customers/CustomerEditorLifecyclePolicyTest.kt': 'edcc096c982aad0cf13a57945e3c1f42728d914514148da63dba77481f1f8778',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt': '860a748e3b7f53d754ff99b6dffe03d34099437290e70eeda2438efa2274f3d0',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/ThemeContrastTest.kt': '5c2282334ed1219a3b60897615a823e26a322b351aa1b626ca776be73f05eeff',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftBusinessDayPresentationTest.kt': '7ad1043223d512edd657d689f686de51e11255d9fba825111e2445e502d44846',
    'backend/alembic/versions/0088_anonymous_gaming_participants.py': '706caac623cda77097ed60c94e3296b2ec4369640ece09188f17dbec3ad8a063',
    'backend/app/__init__.py': '0179a24d9ffac910922004640232557a581a1c2cc5267129de4c190cb9a12638',
    'backend/app/api/v1/gaming/router.py': 'e4553c4eddf5efc8e788ac408b2e8943ee62eab532269db4248365c2e15b23e0',
    'backend/app/core/errors.py': '714892695c55622b8649caf539b53ba787c7c719d501ca9e28c3c85679a93e54',
    'backend/app/models/gaming.py': '0e3c34516ff5847bddb32e23cb415d9b4e7190c982427ffdaa61659696b865c5',
    'backend/pyproject.toml': '7353a5886bfebdee842b1456c158eee64289d544e90c89d15904380a2dd1b070',
    'backend/tests/integration/test_gaming_session_participants.py': 'd2b178661e831a4be3c967fbe4015a655df9e1f509aafa4d4dbe6542b0d23859',
    'backend/tests/unit/test_release_contracts.py': '06374e9fce50563f73ab59189dbc5174e0d4e8fde8b1268ebba6e422f3cb3944',
    'backend/tests/unit/test_remote_assistance_contract.py': '381573d32b0f2d1a16658e27b3eec5e848513cb6b9a1890f6551aaadff112345',
    'docker-compose.prod.yml': '3233dbcb271691a88d411e1ee49fd28a8b3de1b1a32578f7b159fbc75f17ead7',
    'docs/V3_1_39_RELEASE_CANDIDATE.md': '85e5b741469a204a801c21f34388841270f13e9995a8fc8908e16c40fa8beb3a',
    'frontend/.env.example': '34d330628f0a57da3e67dfdbf09f2bdd4d27ec0c7990d252c022e2eb5055c64a',
    'frontend/package-lock.json': '1975397a294754b38316bc61576a3bbbe8f11e8550d72ffd931ff1e8ccd8b507',
    'frontend/package.json': '8286f8b3a0e6b49cb6b03a43d41cd885d851e56a2c6b3151e48c405f2fb235a0',
    'frontend/src/components/layout/AppShell.tsx': 'c9dc17ce41d33bc616a8f12498695c9e9e50a29a003ef38249eb70cc43960c0b',
    'frontend/src/components/ui/Modal.tsx': 'ef1dc6d246e74ca3415504d653dd58fca6a0a306f990c7fd1143d5096c613b18',
    'frontend/src/components/ui/Notifications.tsx': '14739c1d602311fb5199e744b3e45b261ca6016a9182ecc78be8fa1545e02340',
    'frontend/src/lib/erp-api.ts': '24971e7a4c1128df9c5d0ae340948637aa0685c63134f3c1a943fd43ca248f84',
    'frontend/src/modules/customers/CustomersScreen.tsx': '49274bd292f2a1b470454e61d5db4cf589b4d719d57cb7de3d0c0afde5cfe2af',
    'frontend/src/modules/gaming/GamingAddonControls.tsx': 'd27720297859000e386990c3480daab04627ae3c0e26bb355c91b22aa5262b35',
    'frontend/src/modules/gaming/GamingCustomerPicker.tsx': '32b532233d01c3eb218f03810cf9e9d3a7a791431ef74e23f2ff78e66e78ef0b',
    'frontend/src/modules/gaming/GamingScreen.tsx': '215e2eff9edd32c5fd8af8f76277973ed0fc264fd4780a7fdf1a02e0bd26f4d6',
    'frontend/src/modules/gaming/gaming-session-action.test.ts': '9c258227754649362d9defe683e8317f9adacd28acdac7ac19a1c857693007d6',
    'frontend/src/modules/gaming/gaming-session-action.ts': '1796003b3af7c9fca7b62b2975a410bdfea0bfb236d08e5f93b007d6387ef0e3',
    'frontend/src/modules/gaming/gaming-tariff.test.ts': '3ba56c3fdc8a7db447815953972eff478798a9c447b360b414fc79e3feb52084',
    'frontend/src/modules/pos/LivePOSScreen.tsx': 'ea39cb8d97ad4f4aaafc8968bfda03198f16b797db41845e0dd549059a7732e7',
    'frontend/src/modules/pos/pos-draft-policy.test.ts': '4017fb29b32e15dcd790f34aec79cb8e52549b5dba609e8eef044317800162dc',
    'frontend/src/modules/pos/pos-draft-policy.ts': '5cb6be707f597f0fcf1bb9909fa2c08b244b1db910a8d3aa67b9cfb7b15848be',
    'frontend/src/styles/index.css': '0ffa8c2083c0f1b9eba5d800109779029ea3845571c201e5f9d98cb3d25b7638',
    'infra/scripts/install-on-vm.sh': '0fac1424b01246881ce1ba9c0c1feb88d2afeed0537907ef75f12c1044cd9b60',
    'infra/scripts/verify-build47-pending-compatibility.py': 'bdadff290dccda6fb6c2fbdbc0a6a4ce47746f27650e72f859bf8dd5d40a9e1f',
    'tests/test_build46_pending_compatibility.py': '99d739c4ec431da18cd2020efc69b8a4a09cc9b6adb050f3b3e2bb2132016a99',
    'tests/test_build47_pending_compatibility.py': '285042e99812b737b09e61c0bd044d51c651d2f0bb9453904dbf5edd26f2905e',
    'tests/test_code26_physical_audit_lane.py': '30a67a0e7d8fc2bb57ffd1024981cbb69f5e6b3c322a8ed86f32b33c4d7065d7',
}

# v3.1.40 / build 48 current-tree overlay from immutable published build47.
REVIEWED_CODE30_4_BUILD48_SHA256 = {
    '.env.production.example': 'a88add6adeaf382d82a4d37fb5dfefaa9261a1d1b9b87c6cf5546bb441464136',
    'android-native/app/build.gradle.kts': 'd14c842fc2cc2f3af504aeaac5a70c6a8ab88c71a5da9256656670948648265f',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'c8f0fb32810b786a9d22bf443bd188fa4601b8106e2b30118e5e5187c32d2123',
    'backend/app/__init__.py': '2efdc80135802c98c4e719d64998763f936c3dda20ec3a1b1fe306a3f5099f5f',
    'backend/pyproject.toml': '7df5af14d95342b97f41de1c817e9c6389c33db8612f31c169118860d1444f69',
    'backend/tests/unit/test_release_contracts.py': '0b34a572ed5fe40e0bc8994f9de04b1ce3144da8160b8fb87c09cc6f5f093b33',
    'backend/tests/unit/test_remote_assistance_contract.py': '133f8025f376c0a016b4f6ac3f851f61bd355da37a088214fd6dca3525e0352d',
    'docker-compose.prod.yml': '8f00c97f3d31a67f886371cce0d82e31f1d010e02a2acf1fe8989fd2e66fa64f',
    'docs/V3_1_40_RELEASE_CANDIDATE.md': 'b57ed09aabd1e88ab7bc9f3611521d76162d3fda55e442a942c7bb49fab2aa58',
    'frontend/.env.example': 'eca0c37e41d4e72ac544804d899857f84723d7d2152c1043ba1b7e65d1221045',
    'frontend/package-lock.json': '122d6fd26b6f076cd6d6cb5bf23fcbb866e2ce01a0112157944583dd5a22059e',
    'frontend/package.json': '614a93c7e539a98c5e025e6585fb5c33964c4c09917fa024a4ce48ede157a2ca',
    'frontend/scripts/verify-web-build.mjs': '0d9cef48010a9b375185d5e03f69bc31ba76c080f1866129865f0c2fafee1a2e',
    'frontend/src/modules/gaming/GamingCustomerDisclosure.test.tsx': 'eed21c581f36bbd7732f8bb98a925c7109ab6900006f48cdfe0c114c51bea96b',
    'frontend/src/modules/gaming/GamingCustomerPicker.tsx': 'c93311cc5f63c564e2c63ebb1eb8e124ec264fd33e8fd182c4adb3a2fd8877f1',
    'frontend/src/modules/gaming/GamingScreen.tsx': '2a8de53fcac4a322adfba114adf0fd49dda3409017b244c7388ed380ae5aeb6e',
    'frontend/src/modules/gaming/gaming-station-presentation.test.ts': '2b535517896ac59e878550e215869e6c731ec3eff1132155484ab3109f9e9a0e',
    'frontend/src/modules/gaming/gaming-station-presentation.ts': 'bc4b0ecce3d14bcb7879c9a91f61bad4443f0772c8abbda3083346fbc37351ac',
    'infra/docker/frontend.Dockerfile': 'e7ff195698694d7bd026042d4306cd94c156f52ae22ed97598e88fb3a0efa89a',
    'infra/nginx/frontend.conf': '1e935a53ce1fa472187018781000a9b3c079d5141a273ad376fbb0f02ca9fabb',
    'infra/scripts/install-on-vm.sh': 'd86d1210e213668bd370fcde9607de45f705b40c9c2c3762b4fbee3e1a25260c',
    'infra/scripts/verify-build48-pending-compatibility.py': '54aac713f88da7084e243004570357bbb96785fc1d5e29cf50d79d38308f6e0f',
    'infra/scripts/verify-production-runtime-images.sh': 'af3496868680e15fb52ec012d9314a2693111e500a7cd84b7eae521e64445dde',
    'ops/verify_web_public_assets.py': 'cd5f2d5978f438b54d019075535ac670cf4d34ad9c94d56ee33c0d78d6661b69',
    'tests/test_build47_pending_compatibility.py': 'faf2838474253d7046b987c022f091d7f75249bbf71ab70e01c4367774053b88',
    'tests/test_build48_pending_compatibility.py': '3212599b1da850dbff4b1f5b09d5d221a1e770e9b5ee08e5cc5fd9ab3ba97c6f',
    'tests/test_caddy_dependency_security.py': '9628ffb3e33e6b332da719219362c9c8a738ab69108a7751c88afe10dd3d642a',
    'tests/test_code26_physical_audit_lane.py': 'bb151192dad3193bd4abdb55f1565aa6ee3d7af0cb170b505a0feb4e3ce4bcab',
    'tests/test_web_public_assets.py': '0441694c90094fb7920dd580f6450a34c3d76841cb5b28715520d530bb3faf13',
}

# v3.1.41 / build 49 current-tree overlay from immutable build48. Historical
# maps above are release records and must never be regenerated from this tree.
REVIEWED_CODE30_4_BUILD49_SHA256 = {
    '.env.production.example': '2413bffac46a6df2fb8773f62354f28151620fd44a4152c99423f63beac563cd',
    'android-native/app/build.gradle.kts': '62e88f925f7e00c66a92b595414d9de821d9780a2e04ad92dc88473123296024',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': 'a641a3658d710c91b4ea21e68abe2641c2f33d240f2d62627bd91a722bdf0a55',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '794c25551cae42a3d5693a4e675b9da5858c3f14722262490bea02930d4ed994',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/customers/CustomersTableUiTest.kt': '58f5f3a603c43de9059b48b71d9921ffd2fdf70183dc2bfe86d5f0d237766361',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': 'c9861778d8b27d82e56dc05a36d34bfc8b0c8d0108ec5280822e9833886876c7',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': 'b79fb1603a6b94399b6c94fdc9d517966db8337a3d83d73491768c2228f3b115',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/DiagnosticNormalization.kt': '199012608f7a0980d0ea7d038924fff556a9087d147f084e8facbfc43e795ef1',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': 'b127227423a446060e5106c05c9fd015284be46793e58d50e98d41ee1afc05dd',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt': '9b3e334b98f7bb99f787e57605cd1bffca849bf275450cb55731ecbcff06b3fa',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt': '9cb09602f71c1bb6a0101f61eadcd237591a2704ea4194977e11778db84513c9',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': 'a8022b298f88515101fd2ec776ce08e89bfab8ef174269612ab30a193e79c99c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'e31d273eae8f9740318644319c736e1e56e84b73e155daa5e0af6ca49355aa9e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '63eff091800e3327d4d991af2b4da27e0cce5953f1d3d9b99c816b8966311526',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '30e86afff1f549c02b8a5e10b98b757ec4a70e671fa7ceab2dd5ef42fe00f836',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/diagnostics/DiagnosticNormalizationTest.kt': '03a2ba3b63ec4363a06890b7f39f5ccd5fa55599439692ee09113fbe90dea48f',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt': 'd3fe17fcb19cd24d663c12c96b6de50bed23bda7dfc7801183b66e1bdb49b7a7',
    'backend/app/__init__.py': '5119c15a2366648ebac4b8fd4bcf6d972a263e451388bf218285691908f96e81',
    'backend/pyproject.toml': '8d6eb01615a266f3d5bc09285381926836e0eeb096b2e389cc7fd3c38f59b3f9',
    'backend/tests/unit/test_release_contracts.py': '33f75898c646aab8ecf07e15cea2c22cec6f00a4e8919246e01799ee436051c7',
    'backend/tests/unit/test_remote_assistance_contract.py': '34ab23ad96ae2fc4ffcc8a3e045fd8593c26ceec7c7fc3e87be5280a27fc622d',
    'docker-compose.prod.yml': '7dfd9362177d89f1711de847c52c8aa6cda75c0207d4df2e16a878b2c8acb529',
    'docs/V3_1_41_RELEASE_CANDIDATE.md': 'fda906597974f2333b4dbe8872af197d552d0bfb75e997c87a9050d4764e7320',
    'frontend/.env.example': 'a16192f5d67b9bea58512fbb39a028596107cd6d50e7613ddc78f516e4bd4372',
    'frontend/package-lock.json': '15c389c2600ea13f3f3dc19ee0ca37abe3685334f3054cf0aba526a4a02ed5dc',
    'frontend/package.json': '4d5e5dfe4b80ba7d79e5d00a6d97af8811c8eced6c31548cecdc1050deaf076a',
    'frontend/src/components/ui/Modal.test.tsx': '57c2222bbb6837c830b6a5954df8cc11ce3726b0edccc8711192a0e9e2cbcef1',
    'frontend/src/components/ui/Modal.tsx': 'bf7ceed5316c3efffeab5efa336fe49db0e8147cca947d43731532f806b0bbf2',
    'frontend/src/lib/erp-api-customer-directory.test.ts': '7e66ef97c69c656cbe8f4a43053d55e93d5decac58a06569483811d474db702f',
    'frontend/src/lib/erp-api.ts': 'e88b63995a105591d32db02cb81482b3e0be0b6762914302dfa77eb5dc91f280',
    'frontend/src/modules/customers/CustomerPlaytimePanel.tsx': '2d77508a4a495a1e251c7cff1949fdbf67552d42504f040849215ffc7283c51e',
    'frontend/src/modules/customers/CustomersScreen.tsx': '357eab579143f42e515cf28820accb79ed9dad57a072e94cb6449d84bc22a2b1',
    'frontend/src/modules/gaming/GamingAddonControls.test.tsx': '1723bc7b092a9bbfde27a64434c90d676892ef8b670b7fc3c7e04891c6a7d72b',
    'frontend/src/modules/gaming/GamingScreen.tsx': '70f0553c48710e1803d958c99add2b88b8b3627e061a6f824ea8ec9e3e8e7b31',
    'frontend/src/modules/gaming/GamingSecondPulse.test.tsx': '46258fc67c8259ace2c5a4394640a97e5dd525f57409f0a1518bce4972351845',
    'frontend/src/modules/gaming/GamingSecondPulse.tsx': 'a32b3e36d1852e0b2ff1220deff78c87fb317e30f0597aae80d94c53d0f73eaa',
    'frontend/src/modules/inventory/InventoryScreen.tsx': 'bf67b18db149bff97eb013c821551db6056781c59eb3b52508178337af52fa39',
    'frontend/src/modules/pos/LivePOSScreen.tsx': 'ac261d352313c5c230e7af492cf8657c6d936c9e1e2bb24158d76d0c0e8f067d',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '1f86e5334cfa36dff97ef9e586a5b532c67980ea18008bb912d005f441ba94cf',
    'frontend/src/modules/pos/receipt-history.test.ts': 'aaf84b411ceb61089b03c7e4fd989f04ce3c613dc0be252161b60f628ad6142f',
    'frontend/src/modules/pos/receipt-history.ts': 'da7b493ed6f927e4e3032b03b6e9fb6767047993e996c76773cd768fe8e90830',
    'frontend/src/modules/reports/ReportsScreen.tsx': '86ad2c192baa8680df74810caf9bbd54282a78d461d9f0feb15a8bd1d92351f5',
    'frontend/src/modules/settings/SettingsScreen.tsx': '6ad155ec2c5871a39e0d078e5bbf39f431240819a4cf72b7b6d5be72f998b8d9',
    'frontend/src/styles/index.css': '39b653435769c46b606676b985ee7cd3b7e29f6bf52a5edd32ea3ab7232c158b',
    'infra/scripts/install-on-vm.sh': '3ee444429f46b5ca9e397dce6b46a07307d2e8192a8662baa1be4c6652494db3',
    'infra/scripts/verify-build49-pending-compatibility.py': 'ba2a1b8158efa667977910fd259b08a55fad0f950ac69ddf99f46c47a5b61f1c',
    'tests/test_build48_pending_compatibility.py': '3bd40cd9ea64486ff66987b87e3d994ea03fd2dce31d87d08662150a52201f31',
    'tests/test_build49_pending_compatibility.py': '091d1ec9f42cec1aacd8006a046509bac2b5f6a0de2110a8e089e576c0beff73',
    'tests/test_code26_physical_audit_lane.py': '79601a9f2f6685b4f6665978fe96d6392d4a55a21e2d3b8fd23494ab84452c5d',
}

# v3.1.42 / build 50 current-tree overlay from immutable build49. Historical
# maps above are release records and must never be regenerated from this tree.
REVIEWED_CODE30_4_BUILD50_SHA256 = {'.env.production.example': 'bb3067963b7b927a67f90a26f5d69ff5a4d704e907c2bb953482206ab1660084',
 'android-native/app/build.gradle.kts': 'bf7f779d78ddde6c7c5425e86c902d043289e50a2d439e4273fe50e0b9e70304',
 'android-native/app/gradle.lockfile': '2250fddebcb8a0e4ab45b8dd08a927fdb2f43f0002eb267459d00d9cefdad546',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '5f4ecfc3700e33fc9bc86a21f37f4a54cef2f1a838bb94c22d7a620e1cd8a2ba',
 'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '7e9ade895857bbda1af55045df2cf2f654affdfbc97d4bad510cbbdbd4736b20',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/RealtimeClient.kt': 'e07dde267b1715810478205ca2c1f843a60400452a47cf4e67b78d2b2146691e',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/update/AppUpdate.kt': 'a9e67fb0a22000dff10bc6cb97ada0c2505e6da3c5d61ea2902c83e92b3235b0',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PasswordRecoveryDialog.kt': '39e7e36e4280f9ea2b6f04d1b70c738c9ba7154c94e592fbdf091a33967b83b3',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': 'b4aeeefd13a53e96a8965cce0c4c574e4c7bdc6672a27132bdba1db5fded6cf6',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'bd4d8ca2867378c1730df5a79d3cc1621552a35dff358d14bd2ee2c787e142a3',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '6952e5dbd778c355a8978db1ca890166ac4230c908e17c19ae434209037aa034',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/RealtimeSilenceTrackerTest.kt': '63774bff783489e22a2180fdc32b551c4fa7677210adc950dbc45c7e84825f8e',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/update/VerifiedApkDownloaderTest.kt': '4caa50960f0709d5d08cfebdc0314cac17bac1f62f149dd98772cd52526b68ae',
 'android-native/gradle/verification-metadata.xml': 'cb8ed35219d49d241b25ae103f0f32587057a7a82f1ffb072c151da0c4af57b7',
 'backend/alembic/env.py': '2057d252d99bbcc3563ec3278eaf8a80d4ade7feba514e00ba325b755813e822',
 'backend/alembic/versions/0089_expand_client_installation_user_capacity.py': '1a30f663f4efc2d9287183318051be9227147793341335cc9806961e90fd7cb5',
 'backend/app/__init__.py': 'ebb4297c434e9c80fe8200cb069d6a93dfc41e11ffde0dededa812ef77615cf4',
 'backend/app/models/client_update.py': '127d46013a5054d4904017a4edc07634171eb603037f0634f93aa5c296964f15',
 'backend/pyproject.toml': 'eac4e43769ce61a5e3897f424a8585e3a9542bd77e071e0ac86e2a791a3f6d76',
 'backend/tests/integration/test_client_installation_capacity_migration.py': 'b15b6e66cc6b9eb0ad8779c8a8878b07646c6eba11e1da90d7024dcbece85816',
 'backend/tests/integration/test_code30_post_cleanup_state_query.py': 'b9e799e54161cf1bebcc212763415a26eebcb99caadd5218a4c96cbe9b3c80e5',
 'backend/tests/unit/test_alembic_env.py': 'f8f95981ea5984da9027f0e05956018b9473d24c6efb478aafc366ef419be271',
 'backend/tests/unit/test_release_contracts.py': '2978cfad70a5a6e9b4d1c511ed0044ed07a36bf09d3fd317b153930b716a6258',
 'backend/tests/unit/test_remote_assistance_contract.py': '880a143e80bbcc4f1e382f0b3e1fdd1632f4acea677ac702fdaae95c8cdc75fe',
 'docker-compose.prod.yml': '71431f5ceb9831fce34e216381da17b025792f91758bcbcad73491890fb1cfc1',
 'docs/V3_1_42_RELEASE_CANDIDATE.md': '3c16751909876f6bbec0be60204df0c72bb0e2dcec897a53d22f9fff15e0bb4b',
 'frontend/.env.example': '84f13d803b5c46ca1795d9e8aad62e6f5e2b7dd1573a54661c2c19c02faf9698',
 'frontend/package-lock.json': '81328db01b7cb462ef5cecc1ca077d3a165a198798333478ecf4da116772ff5c',
 'frontend/package.json': '3077691b3a06731ffeacafac239afd374c185b1110fec7062abf6a3064bf1a1f',
 'frontend/src/modules/auth/Login.tsx': '5b04083b2ed1de635181971af5144758b70f1dbabde3ec1d82ed0162af6d6949',
 'frontend/src/modules/staff/StaffScreen.tsx': '10e883b640dd8fc4b256cb34c7ac548603335c84fd520a3c1c643340c0d0daaa',
 'infra/scripts/install-on-vm.sh': 'cddccacf0e484f23b8ddab7695dc832d241e7667b48cc07187244a20795c6e70',
 'infra/scripts/verify-build50-pending-compatibility.py': 'af7ad6b43fe579a497b68ea09443bb8f38513d1bd014819b97f452f38ab1973b',
 'infra/scripts/verify-build50-post-migration-state.py': '0d393c31824d3595b3f8cec7666e06fb7acc2f2d7fbe412eb1d56ef98d122e81',
 'tests/test_build49_pending_compatibility.py': 'ac8b4a4b096e6cd4a05cf8141ed3211a250fc892daf832f36414ef462c049521',
 'tests/test_build50_pending_compatibility.py': 'a61fcfba7a65c4c00171c9a504f4a82bb5b518f4f8a95d7cd1f510df6e7ab621',
 'tests/test_build50_post_migration_state.py': '67849774d5e2413e8758a88f608ed456acee0285fd34db649b8ed2073311c618',
 'tests/test_code26_physical_audit_lane.py': '3c13a10df7cae661b653a27b1cba222686955e64a569b1372fbb3490c3b50ade'}

# v3.1.43 / build 51: separately reviewed, additive overlay from immutable build50.
# Historical maps above remain byte-for-byte release records.
REVIEWED_CODE30_4_BUILD51_SHA256 = {'.env.production.example': 'bc7f3fd80d9072e9ee2518c950bd7f7fac42ee2495fdde7114fb635cbaaaac22',
 'android-native/BUILD51_CLIENT_CONTRACT.md': 'fa2808bf87ff0fb01147959a651d276bbcf3d7a4fbaa1213cd104fd9175f4554',
 'android-native/app/build.gradle.kts': '331950afd56051b5cd2974adf7cd1a900888fdb7ce5b61f7102de0b94bd2dd1b',
 'android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/56.json': 'e478b64882aa43fd69b058a30b5a543033a07e65f65ec0eff4e805915b32b03e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt': '3cdb0b8551666196e74c44f95c4a4ee37ec8e4ae8eca9e8ca1430ffec2dc9b1e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/GamingCentreNavigationUiTest.kt': 'b53da69dcb021126210bf13de36b43135036c17871328ab680d72c37567b0143',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptHistoryDialogUiTest.kt': 'dd699b47975ffa95905e7080c36c43dc7b83fb4b274fcba468a010b9b4284278',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginNativeResponsivenessUiTest.kt': 'b4d8325fe0d4e2ae533e42bf4ebd4a5165b41086464a3cdbd964806077e77f56',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt': 'c04ef97d63d3958d46dd540acd1d2d6cbd1c3dec02b39a9b3581f4d06cb0289e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/finance/FinanceStatusViewportUiTest.kt': '23dda1f720367a1207f8af66c8692df890bbc838b696b91c40cf4c26fb9709c8',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/finance/TenderJournalPersistenceTest.kt': 'f66e52e6ddf50eea5abb77ba7a5b5513c21faed952c69522392987583d2f6933',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': 'c398ee2d526f1ae68bec42d898074139b731939e1dc28f1c3abb443c0843ff20',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': '20598d5585d56e786906dde07ec07a8ec26b1fb6690dbba5b322d5846f7e2a1e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDraftRecreationUiTest.kt': '8393efaf448fe14abf8eae5348fe64e0c36a16971a5b68fc97add3c1c13a0df4',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt': 'd2d9cde08d1440a2e61324c6a873bf1ba0c32ff90ed55d401cfd70961e2d93f5',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingNextActionUiTest.kt': '1e27e47514d5f7d6afc368dec0157ecaff440478d4dfb04c7552b6845fee4e2b',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthPanelUiTest.kt': 'ec64242e5db6d3b917e40f9cc76c630bbda3ebf7086937b58a3982b3178d3f9c',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningUiTest.kt': 'e485a2207097ccbadbfcfe7d553c6f07647c6bbccc97d30dee0fbfa7f651b8f5',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': '0de68e963c1f0a7553298134f1b7e9ab730f409740e4420e01ca1ccdb1978d7e',
 'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '4687f35cb2edc36c16aee99d0ee5095e52e714cc1bef488fac5d64eb92794af6',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt': 'da040a1d9d58cd2d9adb99dac0f1c393c304dc39f7642e01397e4be437b11875',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt': '447265ce3066be26453df5786537d087abdae3689554a1bb137953c2d9234987',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftEntities.kt': '8aba4414d7e9a6b96553c41dcc01db7b7a3efc4b7bb660818f49c7d1ee413afb',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftHistory.kt': '01b4e2cd7cf2bcf8c3bb76ddde6f6e45ab50c9f8a16435d94c720ec63adf59f8',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ApiClient.kt': '005c05d5f11c0de6b1d68c8df474d7369e2bf660efecfc1b6d0af4c5e48fa74d',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Dtos.kt': '3dbd31696ae074fe63743c5e5c4f2404d21a02eeeb6b44ce7f8874f1302c873a',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ErpApi.kt': '548701442c89abdae046298cdc741824387a1b9749ee10e99cd2a38637210e6e',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt': '81a8f47602a240036405f9ca9305b8df528bcf2809b7ae808654e6b759eb3a07',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ReceiptHistoryModels.kt': '004a4c6e133b3606dfc4628e7d739e7df3d634e429823237dc37eb35b2fec251',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ReceiptInvestigationModels.kt': 'd913cdf8fd66a251362f3c6f135a857169d30c2e772400f4a69a8d114f902c01',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/OutboxWorkStatus.kt': '228770fc8175175d575c833da70144ee25f1ff5e2cbd3a2ffd3ca6f0bc509596',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/ShiftMapping.kt': '842ab317edf9f14968446695e1abc9b998b10eb3a8f13bd57f5d13d0861ecf8e',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': '72013637276103298dd709beabb824b4af84dcee4fdabb5c819680110f046b3b',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/AppearanceControl.kt': '95126194de6cf34cd73a43f8574d14e7d1fa255236d19d3c3fca0769d2a15ccf',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/OwnerVerificationInput.kt': '9af2100e9e35d7618102f76da0edebc76f261f8641a3c47ad887fe4f96d572f5',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptHistoryDialog.kt': 'edf1bc2c6cc3ba1f6eed60f28f2ac3277230d73285fd44509c85cd4c69fac71c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt': '4737afbb6f0e7d8f159b94972761c647a83a73df53fad758f4c40f2d4e5bc229',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '10d12bba65b994b035f93ced915d2cac6627dfc2f522faa16d0a0105d6970bb8',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '1367710cfe40c191fc950ad967f70f5395e0b463fd5eefd36817e14b479b9c03',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptFilterControls.kt': 'fb1060473ed252126c1c72b0277eeca7336ba1910c4fbb9256f76813330b94ff',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptHistorySearch.kt': 'ee2370f6f521556a8e0d6b6f649aee26a4ce0d0804da3be2292837087b3c58c2',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptInvestigationPanel.kt': '87e8c0637433ec838a0636d70017fad7a1c16779fad69d99575713baecbd6085',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogApi.kt': '9b0ae3fcabe1da3806ba38fb7d6ad0451d7d09e15bf4146fc5bf181b36c5202d',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogPresentation.kt': '95916b1cfd61b30fc01f15d17942392a2e0d1ec280213f5b4afdbb4c93bac88d',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogScreen.kt': '25fd7a4defbfe8694ee97fa9b60b8a5dd89af7381b5b2ac0c3b385f97a96ce6d',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogViewModel.kt': '916f115daf77ab172fa95b892e7b2adafd40067b9dd68d1880341461fc231215',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FileTenderJournalStorage.kt': '25e319f534d356e908b4cc71563c7848a72a16efd59d2128493384dc59988396',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceApi.kt': 'da95a9ee59f3af1bc0604dfdf34af14c5d55e06e39c2f42274dc561eeb5c1b58',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt': '2975e4130772c62b2eb3d8642bf5e85b256c5e2aede7bab5f772fcafd559e120',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/TenderCorrectionRefresh.kt': 'dd829da31e65861d8e0b716784c8eb3a727ad7fe8679916f8d81d81218e7791e',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/TenderJournal.kt': 'a04d911ea68f2632f1f547702449c11c6295f0b9215d5087470dff41c6830618',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/TenderModels.kt': 'cb2d0e6e2a5d66811076c4d169b34a31ac6398413356ede188bf47d154929921',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/TenderWorkspace.kt': '214f00041a370f537e35c179cc7ab439778bba8785857e07237a02cec79ac5f9',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/TenderWorkspaceViewModel.kt': 'b6fa868aeb0f0e40db5dd879369fbbbf3793f951e9229a64f066690e4e17177c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '033d04338cd9382c91e13312601d356e8a14bb11db8d9da51ed3221625b00807',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': '4e7566f543d6edc37de2319df806a2573d2fd29ad0c57f074066e03cbdcefa45',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/menu/MenuScreen.kt': '3b8bc213bfa8708472e30fdf884b52466e99421d99895ab748f1285a16aba1f3',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsScreen.kt': '70ec430fe07b2de520876703d75a234887ede4aac3a7e752c6da6e72c6a283d3',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsViewModel.kt': 'a700b7de053e9996854556b9f5cad2b30226dd3c21f07142c7c51894a59e2931',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsModels.kt': '93dba7ddb1a85acc471d1ba337642911a188c2cda35f3e9306058012646254e0',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsScreen.kt': '85078523395fcdd0be860b96368f2fb6d17deaf565f5f60d818bb177677dee34',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsViewModel.kt': '5131b164f638ae56628e1e8f870e20bcdaf1058a9a55d2ddf7c37b55b4e8d730',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/TenderReclassification.kt': 'b5334aa2fc56bdb372ac8defa45073cbd23493b5203182aa2b5975eac5ed760c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthApi.kt': '3b1c9646edb8ebbef95df9537b18b3c1162fe3460146fa40b36584cc827b1f8b',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthPanel.kt': '129ef9a44bf5a624c190c9c54b2abac9c32775308eef536d9c24728b60a0c408',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthViewModel.kt': 'b20376327efad81a651d5e87e86e20293178e8a719c19f0e7cf9432ed787f33b',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsScreen.kt': '89047c4f2d9440ffdda2efc5b9ad76200ebcf3f68a8008bc2183b1fc1a2ea53c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsViewModel.kt': 'd989cbb9385054fe96c777528fafb318d1cd5b282bc399ea78b9fcb4f35abff6',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningWorkspace.kt': '9dfd43f5a12b80acc2886abf49e60d875258b7e0b34ca616b6040a1d59ca5a51',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftApi.kt': 'a3a4340953695fcf0b677ec14e2c98e8cc25e1c09e933a0eb4137ea62f8cc479',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '2c5e25087b3b81690705c5fc009aa603323a2683991c2cda0c7f4f4200dd30e4',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt': '0ca4c97c75c216458700da21810ba79fc1644b71753e6845c77b834e16229012',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/LaunchAppearance.kt': '10d2b718caf0a277c8b957187adb5372c8b386970d3ebac6b2314526b9a40033',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': 'a921693a91d07e00832e097a382f188295746ebf1294f7b175a32dd03f1f17e0',
 'android-native/app/src/main/res/values-night/colors.xml': 'aa0545f1e112788c46fe15ea24ea21ce41e7204d9312281f6ec62657cc1e7c7a',
 'android-native/app/src/main/res/values-v27/themes.xml': 'd562dbc3092eb4f15cd735277e196abbc532cab819a3ff7b0bfb4e4b90c5266b',
 'android-native/app/src/main/res/values-v31/launch_themes.xml': 'e604e930df239865e61a31c059b9b0a5db00918781ae0061b1a50dac6f82603e',
 'android-native/app/src/main/res/values/colors.xml': 'f58bb62c43e94b9bb78a0395791ccb998b2d850f2027ecb80a8ae38d3c376248',
 'android-native/app/src/main/res/values/themes.xml': '3f82d5f99f7e680a449e77804948e85df132b2578bf9e401a86983d0d37cbb12',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '602fc16bbc420d4f387dffadb6ff0d35a2c96380b3195e2478aa73295c096ecd',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/db/CanonicalReceiptMappingTest.kt': '2723a7e3bfbcdc9790000dc7a9b1fdaf3373d53410624b492fdd5ed302599191',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/OutboxWorkStatusTest.kt': 'e72ea4278a031b2fe9a1d35cb948d4cf5bf0066ba9c7bfcf1942bb2fc42b2b57',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/TenderReconstructionContractTest.kt': 'fcfc74ff605d4936acee05d3bc346cd37c245118d261270d7cea4a0ecc5be6ed',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/PremiumFoundationContractTest.kt': '5d7541530c959ee9b7e06c4537666698ee1ed5df6abbc5b919c57dbdd647254d',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLeaseFeedbackContractTest.kt': 'ea9a8e5d0620fc9381bd78b27d9b19b8f2e55baacae2bfcec162236c3874165c',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/components/OwnerVerificationInputTest.kt': '23123f337ca831d53c276c2c6798ee5a2e1cd779b5c8e5797e369bc3b15e0fae',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptPresentationTest.kt': '06efaf809b073ea03b49cd837fa528fa5a45c6c1a549eb5be621f2ace4fb8111',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/ReceiptHistorySearchTest.kt': '536ca8363ffa1701cd3b1274c289c1b269301c4344c7c609fbbd02f4bae5a055',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/AuditEventsApiContractTest.kt': 'a03f3e698c21da01722aea4021b8aa8c10151e781098dba2f92ade8c8bcc058c',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/AuditLogPresentationTest.kt': 'df53f7e4bfaceecf67d76c39cabb689afc0ddfa90a715bee022062cae9e36194',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/AuditSnapshotStateTest.kt': '9a0cc942194970437d2b651a040a966518c3e7a00bedaa8a7329106cacd75239',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/SemanticAuditPresentationTest.kt': '5ada7bc81fcc16691fe1fc6af9eb81452f3f3a8d87ff189642af0e209c524962',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FileTenderJournalStorageTest.kt': 'ac700aba54aa744875be8ff13e20a4082816e2c1a24001eb5ab1c2c5c6a54706',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/TenderApiContractTest.kt': '699b1dafb88eb4f2d31fd1b885ae63d8afb2179832adf547cde938ce486c93e7',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/TenderJournalTest.kt': 'ab1053145759adaf3e7f509f79bb5b6097b43e6f7d7ce6eedc54e5ea8a946740',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/TenderWorkspaceStateTest.kt': 'f1f532e1894322142d77b94bbcf0eb966b59058ce182f3af29d59e1a4ae2e0b3',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingCustomerDraftLifetimeTest.kt': 'cffd28ddc54812b71eef9f0989207257bab440d5a4bafae6fe1d77bb3783c4b5',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDraftAuthorityTest.kt': '30f728c520656817775ba568a0503776ea9b011be757398b2e1bace0d378481f',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt': 'c0f46ba10f9a1c6e0022e6703d04ff02bccbfa181052c6dca40559c9e0289b71',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt': '5872c926fe17f49f861787411ee2535c48472381d70b6a287afab3bc915e4c91',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/reports/ReportsPresentationPolicyTest.kt': '67593e2d8dfb978ad0d2d945c111cb3820057927d17402accaff3a10b84cc9d6',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthApiTest.kt': '3cddf556177bf293822141da87c30ace91d2c1ac8a6998394acfef71a47ed88f',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthViewModelTest.kt': '30428dbe706121ce72e46953457e0687adba6775e4076bace0dcce97f50cec91',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningStatusTest.kt': '219ea9b55861ef5872870ff9b0742bbf5ed90d0b713f53d35f8de8dc69145780',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftClosePresentationTest.kt': 'd09cc052f95d14377bc293ae4a32e06846dee4712e8fc6b96f6cc1f325fb4977',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftOpeningCaptureTest.kt': '1585b8f6d1ac2d57a0adb583d8e19037f5fc313aa140c48d6fabc2afd89580a2',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftOpeningNoticeTest.kt': 'd57c4b6801b2f7a051398e936af694295dea284fdb7d882a6f0278c48fc17cc6',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftResultContextTest.kt': '0ecb4828d4081da7d42762ebf78284ffa007b1900872da5ad0c9b9bbd3be5ef5',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/LaunchAppearanceTest.kt': 'ae4b89a62c19df8a2bd999527c970597a7032650226acd458f6482c8211fffe6',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/ThemeContrastTest.kt': '3085851d7e9ba2f98bd1d7d7233eda4f69eccc47187893008a2bcc71958db06e',
 'backend/alembic/versions/0090_semantic_audit_events.py': '6fad3d990aeaeebcf9d616921f0c762e353c5fe1074e57f0351a60ffa6163ff3',
 'backend/alembic/versions/0091_tender_correction_receipts.py': '8b23a568c099588d1edc5e8e7af84a475963382892e69e6e7a48ed6ca08dfbfb',
 'backend/app/__init__.py': 'a08cbabfae1a4c07ef076750edd4228bf76bb8a356ed565491720a59039dc3a1',
 'backend/app/api/v1/admin/router.py': 'c2a144f84725f9e64fc155e3fe6d3dd0fd8419f0eb5af020cf1fa1b0343a13a0',
 'backend/app/api/v1/auth/router.py': '43a0554f99387b7344f582bc635e58822b4eaeaf5d0dff8a485453eaceb6b35d',
 'backend/app/api/v1/customers/router.py': '69ccdddba04f3c97ab9a375e1312fa639df1fb2633e6e271a3f7788fd3c3e6a9',
 'backend/app/api/v1/finance/tender_corrections.py': 'd93f4d6feef660c6ecb799c2ba62f7d145fa69583ba17163a677f18c736d64f0',
 'backend/app/api/v1/gaming/router.py': '6370e869dc566c140e97b2b0f15fcd6f005aa076f25d8a76cf469c7910d439ca',
 'backend/app/api/v1/pos/router.py': 'ae37e45fbef1e79d17ee422a29ba45656e1a920096c8da21fa0d99a4bdbc6044',
 'backend/app/api/v1/reports/router.py': '14225f1196aa42c9a1a199ffd5fb1dc8273b4c52c7390d99f4a4ab52e7128a95',
 'backend/app/api/v1/router.py': '00697462823579ec5f79809f3d9c5e4d7a0c811a28390680f73ac61a5fb53eb5',
 'backend/app/api/v1/staff/router.py': '42f160341f5d1be9ce30fc36260922e9192a58e36f7027969ee3ceb3a049219d',
 'backend/app/core/middleware.py': 'ee5f16a96b8dad07f7ccb7d56624239c233fbf2d62bbf34b131341fd4098beb1',
 'backend/app/core/permissions.py': '279fe66f878b0d62a79eb244081d7cf5e84abeddd0731776d18f18510ed18ff0',
 'backend/app/core/security.py': '095885b4ec6fc0aed0c3d1a0067c666c52e44d41599c47f9c16ce0ec4a9c5394',
 'backend/app/models/__init__.py': 'fca3c888a9c600372a39ae548cb0dc91c1361d996f8e38353a659c8ae44a868d',
 'backend/app/models/audit.py': 'e4a8e71920fc6508ea0f1d3fa22b5f231e2da860cd105bff34bd0c4fb3cc33e0',
 'backend/app/models/tender_correction.py': '868b1be32367d24bb7a254d985f1e09d66499a84782cc53576cba4c0547f405d',
 'backend/app/services/accounting/ledger.py': '3bc959d7c81173cc91fbad624b2bf9c4ec705e04269085b41e892cdaff24b37b',
 'backend/app/services/audit/catalogue.py': 'b7deff49f73d5b7756331bd019f8d3f42e339244757e8b17dec15e71c724b340',
 'backend/app/services/audit/events.py': '7fe579e26aa81115caaff18821b947630db92b51166747cb00bfe758dfef656a',
 'backend/app/services/audit/query.py': 'a348ad1f66cd24cbc1342adf8ec633c9b96518c57acce41b2dad9430cd3f4dd7',
 'backend/app/services/audit/recorder.py': 'b9be6e463434b02acc2427787898ddaa531826e19433c2bff59a80702297ff25',
 'backend/app/services/audit/snapshots.py': '87a66a1474b6ec81282c0b01bb5b11d05582cc115ab5d6d27753b55a7ad63224',
 'backend/app/services/auth/otp.py': '6ad97beef7f116b5b5fcddae6baf71dd0451d73b81d641ca73c81fe42d05f93e',
 'backend/app/services/finance/tender_corrections.py': 'd07d64faa160c82669a75bd66050cc937b3321e4c82353156a3f01209afdf314',
 'backend/app/services/integrations/google_sheets_collection_summary.py': 'ccbd812def11976d697792801ce6c6393c79ace0fe37decae55826d2e5605bba',
 'backend/app/services/integrations/google_sheets_collections.py': '6d9b4c272efb8186c8fa306fab8609bc9d3e56b0f21fbe5169f4bbbed26fdf79',
 'backend/app/services/realtime.py': 'be20050fed4744c6b0e4ec5a5be437e1bc8a746cbf180d4a29a976c9e350a63a',
 'backend/app/services/reports/aggregator.py': '66224b8765e5fc3a773e41250ee692cb72f860d0e04588f563476c85cd419cb1',
 'backend/docs/AUDIT_EVENTS_API.md': '6fed8162998d5a5d31d1fb1758bd7ff442dc7d680fcc557189a0b23ebf0c8ee1',
 'backend/docs/TENDER_CORRECTIONS_API.md': '55b5e5f1cdb193af5ba5488f3c64ded27e8d0b83e74991615d26b675379d49d8',
 'backend/pyproject.toml': 'cb27f9cf458f53517eb5026854fc96768b18ec95ec0218cfd45b0bcc193fe84d',
 'backend/tests/integration/historical_seed.py': 'edf6a5fcc128db540260a2a45292fd578a2307d45996407488587a8491210abf',
 'backend/tests/integration/test_audit_business_events.py': '12e9bdcadca4d63e8fabf0b03ffb9e4bad2203dde4a873ff475a1b14f52c2e67',
 'backend/tests/integration/test_audit_semantic_downgrade.py': '967a8be64031f32a99a29b2c0810398e7d64df40c1185d593ad57a18e66c20be',
 'backend/tests/integration/test_auth_otp.py': '0a5be81203e8c813609737ca4fa54f2aae3d24764c65c92bb759d58f77d6a947',
 'backend/tests/integration/test_build51_history_bridge.py': 'c6c7e572fbdcd53b120789769f7accd83ef2306ce6c077731dcb21264d00d97b',
 'backend/tests/integration/test_checkout_claim_contention.py': '1a517efee95b819deb3c794cca49d32a284903a4f75cf1b088cf37723938cb3f',
 'backend/tests/integration/test_gaming_cleanup_migration_0079.py': 'd7efc8e3d6472a83b7f68ba75c22116918233665727bbe1bb752398849cef8ee',
 'backend/tests/integration/test_gaming_package_amendments.py': '928638d824dd51705e451a2533b500bb7ed5c5fe8609024d72a2b3fe75a062fe',
 'backend/tests/integration/test_gaming_phase2_contracts.py': 'a57ccc461a7fd969f1ac44d86fcfdc7fe401c8688ba66335e8c6e83e3dc54081',
 'backend/tests/integration/test_gaming_session_participants.py': '298794f23f014051a6b39fee7a3c744cae39bae6523bc368e4b1443d3b51b9b0',
 'backend/tests/integration/test_google_sheets_settings.py': 'e871eca08a6f854812df822c803b13dc5ab53f931f0fa09ae27651870b50be7d',
 'backend/tests/integration/test_membership_migration_downgrade.py': '6cb781232d9516a7982f6a0e10fb45807a189e67f64b759e36eca7bb7be68a93',
 'backend/tests/integration/test_membership_subscribe_concurrency.py': '405dc124655f9b576dd7c6bb8410d3c3e413d71530932a587a61080613323c9f',
 'backend/tests/integration/test_pos_refund_migration_downgrade.py': 'fe43523cce9fb2e67e7a813625ffd53d83b6479e27632b68a75d98835902bd07',
 'backend/tests/integration/test_pos_refund_settlement.py': '6cffc1ce8b194fb120d738d58bf58d41f69be894e620867cf94f5e63d18a6186',
 'backend/tests/integration/test_pos_tenant_lock_scope.py': '1591823b2c620e1aca5127c75a20a9cfbef23f87b8bb6efbc43faf7fa46bae74',
 'backend/tests/integration/test_shift_close_count_validation.py': 'b80fafcdd8b3297e1cf37809d3f76f2492990a1822f93b446e7f0c85ab5ecaa6',
 'backend/tests/integration/test_tender_correction_edges.py': '7440991869d9da3753415a491edb23756bd9a0d4dd47116c884d4c8233b71a98',
 'backend/tests/integration/test_tender_correction_migration.py': '878025211250e037e7444f645ad839ca71165b966c0048eef90e7ca7a7f7c8c7',
 'backend/tests/integration/test_tender_corrections.py': 'a178534838a526d12e9fd887223127e8a17b5470328e1fdd408625d4cd73f88e',
 'backend/tests/unit/test_accounting_provenance.py': '49b17c491c4cc43a2c8be183ba6938c4305e68eefca5f71ad3655907e9769983',
 'backend/tests/unit/test_audit_business_catalogue.py': '4f73f4ae44217aa89804efe62bd806a77b90d4ff3cc1d9cf4dc538247834994b',
 'backend/tests/unit/test_audit_request_context.py': '2a9063fb7de3e148b0e7a90b42627d6636c0a655873e2b17a3ab68e94216ef7a',
 'backend/tests/unit/test_depreciation.py': '07b03e613e65c2e8af7b7d7af138995c2b5ea08c3940ff4b8e3914a3882d1017',
 'backend/tests/unit/test_event_ticket_report_integrity.py': '7af76470d90c31a9b423a16efd2d54c4c9e04bb6e3e3afe744c6ffa1824dc8a2',
 'backend/tests/unit/test_manual_collections.py': '43d94e86178e4a22b7eaedd700859ddf932a3629212847122ca954ee91cb9f3a',
 'backend/tests/unit/test_operational_route_integrity.py': '27881e5caf71eb15c21b59e1abf0f0d6f4e58fd09c420fb53a07f23bfce63f1b',
 'backend/tests/unit/test_permissions.py': '72c71c6a291a669998325f1418362d97c79d9150be8903785ff9353e50bc06f2',
 'backend/tests/unit/test_realtime_resource_map.py': 'bbc7361ef3bcd0466f6fb7736774689d585f966b2674075c53187daf60832321',
 'backend/tests/unit/test_release_contracts.py': 'b203bb755055de37099d8f730a0589f907d306db31b0270e3e921f109ca47749',
 'backend/tests/unit/test_remote_assistance_contract.py': '2f67075945cd1ddf6903cae5ea353a01f2624c3341794254b1fd7635e89d8cf9',
 'backend/tests/unit/test_report_roundoff_reconciliation.py': 'ce33a26278832e2857b675ed1206b2acb7927a80369295c67fa5fac4eb859c4f',
 'backend/tests/unit/test_shift_open_terminal_locking.py': 'febc35e22bde2415c718510a0ded65e3fcb1c97853e6658f1d9091b94ad4c0b4',
 'backend/tests/unit/test_staff_role_security.py': '23dd8fe95e76985c8611748c0aca3c44c56dc0411de911ee550a1d93a5edfbc5',
 'backend/tests/unit/test_tip_payouts.py': '5d3576362ec59de498a3006402380b4cf0a686ec3574974f2f80e7f1d3c7ad64',
 'backend/tests/unit/test_tip_refund_ledger.py': '174027721cf0d868cb88e8ba3dc2b6f964c41b1ff4a8b2902132fdd1981bb006',
 'docker-compose.prod.yml': '12a1b839608cc8cba4f13bc9fce3df6b5d773341560ded6716fd1e284f6f8111',
 'docs/V3_1_43_RELEASE_FREEZE_REVIEW.md': '13fc6b02139e3a0c8d2049c34a156eed605a95ae7fe0d05801d08f1cba98c245',
 'frontend/.env.example': 'f946c9a44f9c62235b45e41aea4756d25816c5e0a8590581a3ffb75ce376da5a',
 'frontend/BUILD51_OWNER_WORKSPACES.md': '262754c983aa3d508fbdceb7cd608232d33b48c5fc1ec5028b7d7742d3d7a89b',
 'frontend/package-lock.json': '6a8c94399172a1f54c1985ab1e5179cd771530567dee4a68ce9f8198bcd008a3',
 'frontend/package.json': '5f00cb764a62b50fdacba3441e7c8df579613ff9b00a1217220ea09abcb5ca15',
 'frontend/src/components/layout/AppShell.appearance.test.tsx': 'ab07f4d3e3867f2319bc25d0ec22e756d5315677e8e9fc8a0eb5ef166e003d18',
 'frontend/src/components/layout/AppShell.tsx': 'edfd7211cc95fda1aa1625f0a44eea37e9c681366a7ea5caf6cd1c65778b3670',
 'frontend/src/components/ui/Modal.tsx': 'c6e7721597addd4b0100f18d82126284b7068add0771e4bfb77fae049ff5f57c',
 'frontend/src/lib/api.ts': '1526f20b262b6586a8202dc1c3d50b7b7d370a318659f4d2ee0df4151f19a97e',
 'frontend/src/lib/client-report-evidence.test.ts': '71090b9a0e9bfd8c2a60ac2cb06897914bb326b8d5067f8550e57d3b8724ae71',
 'frontend/src/lib/client-report-evidence.ts': '6028a691f6b34eb2a2078b3038f318c508d304f9c80645155cb0abf6c0141c0f',
 'frontend/src/lib/erp-api.ts': 'f6ce3e2a3226d13e0aa86572d0932dcd13af28ef8dfc60d272c8be9aaf4b806c',
 'frontend/src/lib/owner-workspace.ts': '771b15dda2df82b8975ed5b79ec8a771ab6fd7a483e01bdea0ea4fd3988cf6d1',
 'frontend/src/modules/audit/AuditScreen.test.tsx': 'a117d7baf5b0a316c0d3f462c15f7b2a102e61cc3a4c64db0f817dd3d5f29925',
 'frontend/src/modules/audit/AuditScreen.tsx': '4d3fd4ef35eef10216e6e8be760c616f646344322b4ae55aece5ce201a1994c6',
 'frontend/src/modules/audit/audit-presentation.test.ts': '5ccbc82d01aafd393666c8700d93a45c01fcf3ff61fcf5fe02906e46d8c645c4',
 'frontend/src/modules/audit/audit-presentation.ts': '0fa80d3050778bedb5ff843153492ec418c17edc5e4de6f36586b76eb4b83336',
 'frontend/src/modules/auth/AuthContext.tsx': '8cdbcd3c94281755bfbe0737f7bcd4cc9cf7adf1e004ed4effce6d3519cea782',
 'frontend/src/modules/finance/FinanceScreen.tsx': 'b595b6e3ea263d3a2017c48914f15bd540452e3cd7558abec25511eb73a27031',
 'frontend/src/modules/finance/TenderAdjustments.tsx': 'ec7005dbda587c27c2518e30e5b6bc9a71b45d124eb8ad01fefe2d2e90c82012',
 'frontend/src/modules/finance/TenderCorrections.test.tsx': '1144e84b4e35b5cc5725269e9e786e99f2e7ecb65e2b983cddf5b20bbfd55100',
 'frontend/src/modules/finance/TenderCorrections.tsx': '6ecb28c7ab8a172e188b2be25f996b9117c74519db1af72cdadea433e183e364',
 'frontend/src/modules/finance/tender-journal.test.ts': '843f3f337e9f19bff0dea0b6159b6672c1bfdb9374cc63a818a2add63ec1a82a',
 'frontend/src/modules/finance/tender-journal.ts': 'b03cb79efddc091fb19b5a70529a4407563d67b3ecbd6a95482fc4f952697f01',
 'frontend/src/modules/gaming/GamingInlineShift.test.tsx': '6300abf8601bc97231f0ba36d2df0c0f523ddd74b0e59beed164e1d098eb203e',
 'frontend/src/modules/gaming/GamingPlayerLabels.test.ts': 'a3f941a52dc6dc7822b1a34ff49ab00548a5b53365afc69ab4d8e4abd3fada34',
 'frontend/src/modules/gaming/GamingScreen.tsx': '04707ff630adf19018b8fd512dd36098af7201409fcc666888e46eb1bcb11fa8',
 'frontend/src/modules/menu/ItemFormTax.test.tsx': 'c5570674fbc3366b48548bd87323d8bc20cdd2b1eefbe7d8ae9278ee355b480a',
 'frontend/src/modules/menu/MenuScreen.tsx': 'a414ad681e9a349db956189b8da7d947c6a7fe2048a627ae7e37c3e77d111739',
 'frontend/src/modules/pos/CloseShiftWorkspace.test.tsx': '3b8191769d7c6dec9be1465911b45449d2a223845d2e201205dfd16105296cec',
 'frontend/src/modules/pos/LivePOSScreen.tsx': '6320f2c3fada5d2836eafc85e6de6d7157b7969e0692eca9aca84f38a4d6a69c',
 'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '878377b1f34a77562408db94a083abf90bc54e78045aacbe68faf443aaa23114',
 'frontend/src/modules/pos/ShiftAmbiguity.test.tsx': 'f812fa186270070f5b238ace0f338a67cabd1db9912f04a25e25014a196aad42',
 'frontend/src/modules/pos/receipt-search.test.ts': '3a9c8e9eb8b11ae3bbf11091e25b2f2d8e4fa42e2b520b9c63466330a6bb32c2',
 'frontend/src/modules/pos/receipt-search.ts': '39c057223c6b27144e2f0f6b821a16e723732e5b6f75efaa8f0de70bf4360983',
 'frontend/src/modules/refunds/RefundsScreen.tsx': 'dff60a6a90b40b39a5e3b4c6d73e83b43c1879d9bf6c70d8411ac93d32861f86',
 'frontend/src/modules/reports/ReportsScreen.tsx': 'fa67753d8d18e7cfdce12b80add640f60858e01d9d4df6b19bb9fe7858e1c81b',
 'frontend/src/modules/settings/tabs/DevicesUpdatesTab.tsx': 'aaacfa34f6e308529c5710db3ea972da8e5db170295d6f7885afcb113cacb576',
 'frontend/src/modules/settings/tabs/IncidentReports.test.tsx': 'eab732c5ad6ba4fc726d00f02f6478cd2ef7947e1366f0501dee83e8be77b263',
 'frontend/src/modules/settings/tabs/IncidentReports.tsx': '2440697a212f117f1cf7738faab3ab287cf66c79e53c976ae72d80569aa90ebf',
 'frontend/src/modules/settings/tabs/ReportedQueueSummary.test.tsx': 'd29bc8e9169cd56c0c507ce2df50a47703cecaf8d656ae9e6b25a0e8dd44114b',
 'frontend/src/modules/settings/tabs/SystemHealthTab.test.tsx': '491057e6775fac4a9dc241daaf8d3723961d8a5a7fb0869e198ffa8fe244c3ff',
 'frontend/src/modules/settings/tabs/SystemHealthTab.tsx': '9997d58a048a0477c26fd71808f637bd4fec304d1438dfc48fc90e15613761c5',
 'frontend/src/modules/settings/tabs/build51-evidence.test.tsx': 'b6bdf58ed0d2f277f75213af542862e9e8d342eb97aeb4c02f6534ba02988417',
 'frontend/src/styles/index.css': 'd8723e968309303e6d8868699ffd42799e92528ca87192eb2262670132940538',
 'infra/scripts/BUILD51_HISTORY_BRIDGE.md': 'c87fa3697e5ec11c06f604528941924e7e8dfe13cb3fb075408394574bb4b752',
 'infra/scripts/install-on-vm.sh': 'ab066d510d8cac2f4df581e6ed50c30c16bd2840ed7a762b136f18440b9d2471',
 'infra/scripts/verify-build51-post-migration-state.py': 'de464d28e260233e7f8f4869363538635dac846ac57b7e96d1c1d2de16a88696',
 'infra/scripts/verify-build51-post-migration-state.sql': '7ba32fb5fef8eda83866835a57b087b6ec54836f0bcb7991de65da18912f686f',
 'tests/test_build50_pending_compatibility.py': '2f26b80c5f14a7453eb1b32dfdacfc91f3b75af3bd0fb4d643a0140e9a82aacc',
 'tests/test_build51_post_migration_state.py': 'c9ce78ec1c99c95cd94e65d68e7429cdce47c085f8f6ea6c7f33a31eadde45ba',
 'tests/test_code26_physical_audit_lane.py': '545806cbbde2a8c25cce55ab21dbd33e5792a0758345fb393a5dcdbbbfdaa4a4'}

# Additive successor only. Every earlier literal map remains immutable.
REVIEWED_CODE30_4_BUILD52_SHA256 = {'.env.production.example': 'b01a5dd8e17ae2d1eea9f78bb19466b2075e95612d34f137182d6f839d246044',
 'android-native/app/build.gradle.kts': '6bdf0947cab9f5b3488d8596eebe9627f3df997d136a36a1c5ea258783336a44',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '1bffb4347f6ad04c9c0246e173d3279f2154a38c6aee4459ae23489c7f4d9a0a',
 'backend/app/__init__.py': '152c3bb48ac84d04b3cb7202e6f451b8a99647d1ece8488aa70bff2d51c69fb6',
 'backend/pyproject.toml': '0d250462254880d814900abd9e53a9f4e292594f199d37ba9b8bf41ffeff225c',
 'backend/tests/integration/test_build52_transition_state_query.py': 'd14d54bac4c7b6526213f5a0570bbc2a48d11eb527ef87e10111966a9b71fc35',
 'backend/tests/unit/test_release_contracts.py': '074f97ec92ff093a17f9c20a5dcbb7730d37f20de34bbd141ca0e5ddee506a8c',
 'backend/tests/unit/test_remote_assistance_contract.py': '70f8877e0580a7233b2e4a07b84a7d36021bbfd77c116bc5ce9fe24d82f41a02',
 'docker-compose.prod.yml': '19363d1a1e9da82600be65e6bf0ba2f9e534cf58a942f2e037df06debde75b16',
 'docs/V3_1_44_RELEASE_CANDIDATE.md': '7d56fd3d74bbac7ccac56d5840fc23ed4ec328aebaec632b2ae01786b5bbdded',
 'frontend/.env.example': '203678e582dddae696e774e4132e745e183cc5d4ebe0bba7280beb495cefa605',
 'frontend/package-lock.json': '598c1b51752d009a66b0298940df8c038b7ca3c1e02680929da582a5206a4972',
 'frontend/package.json': 'c1a7e086e73d4506039e0f80ae2a05012ba133adbd143e53805ef6c890b0ebfe',
 'infra/scripts/install-on-vm.sh': 'f430fc504287a615e79d3e63567bbf5f29e57ec90e4d7266482534f2af94c4d8',
 'infra/scripts/verify-build52-pending-compatibility.py': 'fd850d3d08341c93166dbf89ead46f57c93c5f12670221afe2fee8f2a5b69dd2',
 'infra/scripts/verify-build52-transition-state.sql': '92b28d16bbafb83a7b6cba3cae0f6d89caefd6f5fd4b5403c789ec474205b349',
 'infra/scripts/verify-production-runtime-images.sh': '22e444d780b18d81335cc95f202e5e2ab357aa2abd9bdc3fc71d7468893b9fb3',
 'tests/test_build52_pending_compatibility.py': '319482a81bee66824eb75d1fb3c03a88990a8ad7b054558976f4e896a9f59b99',
 'tests/test_code26_physical_audit_lane.py': '95e34c30816dabd8a8b8b3af7f0ba37671440c876485761ac0d35d084fb9ec33'}

# Build53 combines the reviewed product correction with coordinated release
# identity and its exact Build50 compatibility profile. Older maps never move.
REVIEWED_CODE30_4_BUILD53_SHA256 = {
 '.env.production.example': 'e0ed5765b365743f2419af0af1ebcfe0c4231fdc11b5dcc0717fb94e2e1c168f',
 'android-native/app/build.gradle.kts': '3b73a6ead5044d34f9fdc572d0667b33b32b7dcd46e5e80fab9ee5dd20337b52',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '05107a6c00d80994e108e0ccd6b220b42f93aa55e227e776f2d12c17f5df58d6',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '3421b119761fd86662d8c6c0eb3c795bb98e02b1c08275f2a8b4ad0d33fa05c3',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingRejectedSessionAttentionUiTest.kt': '3f3d5ac543b17815a7422aaf8f935ad23b227d0a7df5b48c746da0d9ea195929',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftCompactUiTest.kt': '9bc9bee8185584684ec20fd0674319bc5dc0066c580f285b919440a3be8986ed',
 'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '00865fabf5ce52fb7ff441c20974a9494e1968267e555e8bbe1c0896641e49a9',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': 'caa10835975e8b7bdbae88a51a494368933f122fcae410f46d7dfb4ef66cb9ac',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '5c0af5eeaf7dba5b35cb18ca8ea1fd8bdf38d25ef3d221f63313a0c3ff5a07f5',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogApi.kt': '2b292421d7672fffb751a0d8a6e0da6fe6ba8df76f708f0fd161d34dbf597e39',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogPresentation.kt': '5a1c7db72d2977d666e8243dd123442cadda4a71e1defde277874dcbf45f3a82',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogScreen.kt': 'e2fda3b0b3ddc6319875cab49f8b251e0ac36b43f06a28658ba487b99d49c617',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingAlarmPermissionCard.kt': '65e3992eb482b859cab86424372b96ac1955982c620f74bc49288840a4343281',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'c749be1623383dced8f64fa3d60a4c8543b3311cf06af93ffa40bf32db822594',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': 'cb591f86fc89fe802bf238d076937858aa94b42fbaf65b9427f4e71eac0b8c8b',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '6fb0adf30500f653609ce87c198d0ddded9e888cefc12ec30ba99d22aeab8007',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/OptionalUpdateInteractionContractTest.kt': 'e2cd0b86dc8eba3fd7b79490a551dc4148a7d2ac5e02e6cb7db606838417fa06',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/HeldPaymentFeedbackTest.kt': '153cb59bfe5902890942b7654d22ef2dd2a33d3fb0862e98e064c62335602990',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/AuditLogPresentationTest.kt': '0a091e402f3d26b554a2572af0d96772ef270643657587b4cd2285ba02a77f51',
 'backend/app/__init__.py': '93e54ab9aac7da107787fe11dfd2e79566c070cec2759b5bdf1ecf6981cea014',
 'backend/app/api/v1/admin/router.py': '38ce58d44e3e36d9a6ec7166a36ec74e753e3a727a3fc2140e549a9c88505c77',
 'backend/app/api/v1/pos/router.py': '2ee913f90c9cf59d013cff7f7451e4839aca22af2368fbe2376be311aa92a669',
 'backend/app/services/audit/catalogue.py': 'dc6574973a63d4d498ed5376b7408be8d1a5f52b43ac8cbe2c2a5f5a772a5536',
 'backend/app/services/audit/query.py': '7763f7d1925c7c5047e582f775490896fdbc21390ee2d99c765df52d4e3539f1',
 'backend/app/services/audit/recorder.py': 'f9140def155ae7a7f12f656b44ec08cef9abf167db2e41bf2a7939b3156b0d01',
 'backend/pyproject.toml': '92aa6a20966de3709f3f3b8c66e301aad876ae9668f39809b38701cc53cccce0',
 'backend/tests/integration/test_audit_business_events.py': '3d2ed06a3d9030b7947772d75794ddc38c61b96e7825b157cb415fa89a70e71a',
 'backend/tests/integration/test_pos_split_payment_bundle.py': 'd91113a119bf01afeb052e53b830dad8fdce3177fb97cbae06d245360f18b94e',
 'backend/tests/unit/test_audit_business_catalogue.py': 'e90b7015ab5745eb39805e38a3fb7464466465e53bd3d850dc13d9f4755040af',
 'backend/tests/unit/test_checkout_claims.py': '8439967c3b562d166ee145e2fefdae048af11b4acce98474ea4ebf21535f640c',
 'backend/tests/unit/test_operational_route_integrity.py': 'e76c122b77aa1e2081e6f917d78db944a3dcec6b30d96a906bdc78aa5a63e15c',
 'backend/tests/unit/test_release_contracts.py': '2a4726bff2b9121b666e4e7eabef89012ace8742698914814ca04188a7e452b4',
 'backend/tests/unit/test_remote_assistance_contract.py': 'ad8a5acb917097a92916cc5cea11b830e1d3bc37556e6439baf2e92250aaa8db',
 'docker-compose.prod.yml': '6caa0ff6099e50e050cae397bbefb34e9122636eacde6d861f526115a2d835ac',
 'docs/V3_1_45_RELEASE_CANDIDATE.md': '91fe6c021a71388207a2335138ed2838c72761294780c6eeb0930008d024173b',
 'frontend/.env.example': '13dc223d2d80cb9869f0ef498b59fbfb69deb33a345e2d95c8a25724c8dc306e',
 'frontend/package-lock.json': 'c62dab972dc2ce1278c272abeef6917de24dfb38b19751cb018d5b6a1a2c7c3d',
 'frontend/package.json': 'ebe8fa8912ab82783378b24f2db10e3d33ee5cede619852f7354b393cf174e1b',
 'frontend/src/components/support/SupportLauncher.tsx': '433afd403ff97d412215ae357ddbde8a64de72228e2d3b34e78618f790bdabbe',
 'frontend/src/lib/erp-api.ts': 'c8ffd5cff9784628e4a02bd639c4fcea3969dda057b8fbe678c4100a8b56dfc0',
 'frontend/src/modules/audit/AuditScreen.tsx': '58b599cf252ad5b9628af9970618c1f644a02dff10c19950dd1b6f303be0975c',
 'frontend/src/modules/audit/audit-presentation.test.ts': 'fe60f0399a088c7d0ec4450815508618e50d714fde9ede5fb8acb585498176d8',
 'frontend/src/modules/audit/audit-presentation.ts': '35b42cdff8bfd69070153c5a96a46cd8522c31cba92cb354cc69b4452c3fe2f3',
 'infra/scripts/install-on-vm.sh': 'edc29d2c0f6624796ad6bdc850f4298f1dfc011dd0c51939db5423bd4b84e0d8',
 'infra/scripts/verify-build53-pending-compatibility.py': 'b0cfe1462ba0684b4668040a4113a49997920ea7efec2f1284dcb6cc23930adf',
 'infra/scripts/verify-production-runtime-images.sh': '2ec5c2efc4c33e5468e10b472506e3776065fb4d1c9d12486dca6a18091c5946',
 'tests/test_build52_pending_compatibility.py': '50fdbd09d3cf5b197491c73edb8a5524111ab5397d3f14fcd9f2845dd8f8c688',
 'tests/test_build53_pending_compatibility.py': '9b6075f56b8e133133890abeda3ee60a19d04d5f11755098a1e57cddf0296f43',
 'tests/test_code26_physical_audit_lane.py': '99ae6845d349169ca3bd56d65dd01ec4466e4793633b68ace20ecd706af3ed8d',
}

# Build54 is an installer-profile repair with coordinated release identity.
REVIEWED_CODE30_4_BUILD54_SHA256 = {
 '.env.production.example': '2904d9f1a2ab292b70fad4d5286b2541a8b2ab8d8ad1f6981f8aabacb50d1fac',
 'android-native/app/build.gradle.kts': '14382ee56e66f0ce3ced7abd5595c9ed0771a655296a0094719004b6e63fb0f6',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '1dbb7ce4c86416a969bd006bc6772d7c1956428eb0d20a3de332d384eeb0b60a',
 'backend/app/__init__.py': '2be8c46099859888fdde962f7eb7364592a5222aeb40a4f975480c311731dae9',
 'backend/pyproject.toml': '96a0ab2f6513fc039c92c3d7b1a35ff8328e7e93296668d17303304d425e595f',
 'backend/tests/unit/test_release_contracts.py': '2e72266566cdbfdcd372ea701ff19c70eaeacdce371bd360a8be94e2d16af4c3',
 'backend/tests/unit/test_remote_assistance_contract.py': 'a2a2f941fbc27d40a50a5e6b1cc47a291dd1259d579d9b9bff883581a9180e7a',
 'docker-compose.prod.yml': '4f999db66a4acbbf2306fbecc7640794f600ee85055923dca2ca0eabbb7d9bc9',
 'docs/V3_1_46_RELEASE_CANDIDATE.md': '90d1b82267d37c69650528894eb565ca52ad18474ce317d6cbba2b7e6a34a775',
 'frontend/.env.example': 'e9f379a4306dcd6f5c2384aff1ea25ff635dab21ac0f7eba7f9cca1c09001571',
 'frontend/package-lock.json': '06e7d3764cde095e2b1f43090727e2ed00ae69d010e10b532f159d4a33e35feb',
 'frontend/package.json': 'bb3111f7495ed1e576aa6d66fe41cb19d89385d6ffd4ef6c192e9ce16dea731a',
 'infra/scripts/install-on-vm.sh': '2d5e4ca6ad96f5f3cef201f49939b30868627fc27fbc4c8ad02c16f6b1dd9482',
 'infra/scripts/verify-build54-pending-compatibility.py': '2bb6be2095aa961e672fb67461d5c204b3d6e222a0af3dc1af9546fd5c67129c',
 'infra/scripts/verify-production-runtime-images.sh': '6b49c2529396c1a493fefdef4ff8e2375b9e4a28b567de98293d8a48954bcd28',
 'tests/test_build53_pending_compatibility.py': 'aac6a7dc3570d94d725dc9e9579d8bbbe537267e8478dd5fe58232a142ba5e2a',
 'tests/test_build54_pending_compatibility.py': 'ad680cd5bc678982b28d1ed596ac7089e924f40cde74cf916ab81960cea24c7f',
 'tests/test_code26_physical_audit_lane.py': '65998d03ee6f60e6744f2d1ec719cfe951864a0c2a32cd86c99b06fc40ef5665',
}

# Build55 is a separate reviewed candidate overlay. This does not admit a
# deployment or replace any historical map/signing/physical-tablet evidence.
REVIEWED_CODE30_4_BUILD55_SHA256 = {
    ".env.production.example": "f4a716d5f496fedbf73214fce73572ea69cc6248e3b59988299f61b2c87cdae4",
    ".github/actions/scan-production-images/action.yml": "8677c8a4a1d5b7bce9b1a45ee8203b08ab3250be03e3b689c4d81ddb93d71d5e",
    ".github/workflows/ci.yml": "676e61b5517244c213f4f2a417a836ec407914caffc84bc075e6eb7ef7db369e",
    ".github/workflows/release.yml": "99a47201d5cde2a54336576f749ff802844ad7c3b9bdd0890beb49d26fe2845c",
    "PROJECT_STATE.md": "db534e40a5ee8a37167276de58be318a238ac9a536307705d6dee5b344b6b187",
    "README.md": "117706e935cf3b14659b6752afd0938d13c6289cc8343e5c64f416823e3334ea",
    "android-native/app/build.gradle.kts": "52f95621fc5468fda4fbcee437985874ba8e8f3989f6950528a5976658f3aeea",
    "android-native/app/gradle.lockfile": "bf4beeeb542ad8891382a13ea9c2b9d536549fdbfe3a96c6965487ef04a86748",
    "android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/57.json": "c83214f809c28b4cf8283519e7c7b0fd39c4b172ec4f6ed70a8a5b0c142af4a7",
    "android-native/app/schemas/cloud.dcompany.erp.core.db.ErpDatabase/58.json": "16644028f4002e37960c32ddfbb383e99cf7a494f27004fe5d37930b698cbba8",
    "android-native/app/src/androidTest/AndroidManifest.xml": "d85e51ca070f153a67a7ec8205990cb7ff11abdc4135e8d9bb4b5c550e0908f3",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/GamingSessionAddonDaoTest.kt": "f31f845f8f8136da4efc50fdae0aecbc06380eb687b7ec66f3243dded2b785ec",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/HomeReportSnapshotDaoTest.kt": "cb8e680949536780021628ae0f7ad74c65acb2db8297e835936fd94efffce621",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/MigrationTest.kt": "ed90bccc4b03a78c8278af0cec45c98c2394b38f6c3f297ca1636784d2d86d0c",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDaoTest.kt": "3817213d1be5f1b070049ed040f10db6477b5661a669009a48d20a4f1a0335c1",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/net/ClientPolicyPersistenceTest.kt": "72943cb3f42f9b70ffcc15281e16bfd0c584820a7ab38bfb5e09cec9315c314a",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/core/sync/RealtimeAuthRecoveryTest.kt": "f1a956fa871f566814f1fefd321927dfdf1eadd69769678b82b9b8a0c46ac13e",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/GamingCentreNavigationUiTest.kt": "8bc092dd3200e51c459fd00aac62aaed8c038f99a7ce2803559d923f364dea27",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/OptionalUpdateBannerUiTest.kt": "9152e694860c9b887c65fee69a7e25fef7acc85f56fced40d0c8dee64602eae2",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt": "f1fc663043969387299cdec35235b21854c48d15ec8f1027f435526b4f0199c4",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/components/LiquidSharedComponentsUiTest.kt": "e555a20c921ff83df3dc5c9f6d3fa817f66523f02ec271ad36bfd72cc5c1c2fe",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt": "c9686809be74083884d2a9fbfe6fba61033cca02aa703fe3a1a38bbfcecd5be4",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationUiTest.kt": "965bacfe33a565590ac75d1e7d42e11167a5fa1a6b0a8dfe318106e4968b1e8e",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginNativeResponsivenessUiTest.kt": "8678f44cfb28782fc2c348dfff77d0ec9ed47784638ac8f7d7fa4fb51d436e1d",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt": "e963b10a89b23108a13437c35cf964fa0c09069ce671e8f3337200dcd8e22736",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt": "92d12606f9d2e18f4a4ba2335ecbbabf66ea2276131db0bcc772ffd8d5b67550",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosGlassUiTest.kt": "f0a65d58333e4dc5b4b5aa031c0f17569cea4e22399fcd0b4470c079e5f06574",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/TerminalSelectionUiTest.kt": "fbdf91c65034865d21e1a51d71b51a5785f42ff48c9c8883c45bed57edef7736",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt": "327466b3822f0994bba96f4e93365bac91e491308df4356ddabc32a35aa1144f",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt": "0adfd4cc01bbbec0933871896f5546465df757ca4492f18481e3213a7418bf60",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDraftRecreationUiTest.kt": "365cd259c10874022a8b5a083f5f15ee6854646b2d554454b713099fc05af135",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingGlassUiTest.kt": "7815d3327bc8efc056b0fd5723bd5ee5f28b78ae4fec5d391daa355dbd509f4f",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt": "875dd7dc566fea0a1590105ab2e15148c41478a504332dac2c0cff95f991eeba",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingRejectedSessionAttentionUiTest.kt": "d5ada9ee7af16b5b0f805e8189d0c6de60f64bf046dc7fe65139a115b618878d",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingVoidImeUiTest.kt": "11352b51d5cc485b2896365d99cb2600b7b7b4d562c7aa0bc5a744d1c5542247",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationUiTest.kt": "8080e0553bacc75ca17cdf122fe50b85ec5e391a3c53c811896bb442ff8e029a",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewExportUiTest.kt": "a5578e8119153ed7cd13deeaa670aa6dcc2a0af7931b09c722985eb87d7a9730",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewUiTest.kt": "d91e93adc8757facf80cc230bc9a9b8a34510a33536939afc945e58a761b15fa",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/settings/SettingsAccountScrollUiTest.kt": "17502762c7e35bee163d09b53c399ee10d55a4cb26b74bf0e9e4dfc2fdb5556c",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt": "f7537b87185f6aae42a7a9356ab01fbcc20608a812b5b3029babb49edd33ae19",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundFixtureProvider.java": "381bc667d379023f3df80f2b5bd10dcaa1e074d1755df271cbc7df4dec0c8fad",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundFixtureProvider.kt": "00df3d93ecbbfc96eaa61f8c31a012057ca580c72f6bacafc0c4b0297de5b69e",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPersistenceUiTest.kt": "958b9072a2b1d426ce1250dce7d066c0734ebcfea246a39960e4a81682e7a715",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundUiTest.kt": "368443e49e142856ae388b964a0735a0c27f24838af02a02611cfa57ed8dd874",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassUiTest.kt": "20fa42bbe5110854ae7b908ea3d3cb48944bea57d9331fef92b08af46be56880",
    "android-native/app/src/executiveReview/AndroidManifest.xml": "bca75ab0123193a75c3941b643631e4e90813f4cbebe0507814b44c4de39a5a6",
    "android-native/app/src/executiveReview/java/cloud/dcompany/erp/review/ExecutiveReviewActivity.kt": "bbfdcfaa3fd2cac30c909e923c35932d12f679accbb48c904ac628c31064762a",
    "android-native/app/src/executiveReview/java/cloud/dcompany/erp/review/ExecutiveReviewApplication.kt": "35c356c67eaefc5bd799c86b89c31dc94c0847eafbe27cec978e85478f1badd8",
    "android-native/app/src/main/java/cloud/dcompany/erp/DCompanyApp.kt": "cf983855629ef350fd595a8eb43be7b8c6cecef94ab3f0caaa416936eac0a238",
    "android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt": "6ab5ae0b7d1344fc9edf1df5ec36124cb31359022b1614af51065094d8720ae1",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt": "7311f86f24dd56f7cc7b15c4f237bba4401dcf1cd0d8415a9c80a92d834988a8",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/auth/EffectivePermissions.kt": "584d8ade8c614b72af95077776295d44f8bbccf63862648b8bec004ab53c12e5",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt": "af71d22d237f23efc7571cd3224d92e07fa137cad99f73eabd8534d68fbd7e4c",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingDao.kt": "f466ab3ccffe9c30fd5d2c695e0c84bcccf943f1db674983876d90936a3f26b7",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt": "3f7ba21840a7bac05cf1e86783f4118109ccea8cf2cd7f7b44653b922fa36372",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/HeldOrderDao.kt": "5529fd1e01f4d7354fdc447ccb001a3af958eb9625d05fedda9636086ca251ab",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt": "825b5bd176edf366afb91652b27797bde09d956d4a966cb920b5b7728c9aca5b",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/ReportSnapshots.kt": "d585d0323a2d07725e8764b5dea72f1574c9dd71e54d5eb76801c5ec5111ed83",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftCloseSafetyDao.kt": "fcc97e2daef5249c2406765ce4128a1543933ea54687c24c0ed0fa5b5d4e5e87",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ApiClient.kt": "99f9b83a5fb2f011db282fa890e522c3bf194ce567bdf960da969f1f911dc7c7",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ClientCompatibility.kt": "4be5aece9d7c4871be27b38cb6479147f30ff390e93e095f0b8feb2fce8727ac",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ClientUpdateRequirementStore.kt": "bac6e8db48564d844ced608074578aec7ee937fd8cff31be29dcd1704eefa5a6",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/Dtos.kt": "7a464d2baf20453e137abcc3e931f5312d53b7ebbced3b94c1b7a4f118663bb0",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ForegroundCompatibilityPoller.kt": "89ce867d330ff7aa64f5b31f588590c88276d8f473180c37d47f2e6449383ffa",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ManualBackendRequestAdmission.kt": "7e46a56024fb6addec0cd23ea138fc5d09e6ce20d0ab6c446b023d36cc197d75",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt": "7f20f16f753ee807cf6f56029a6d8ef91800804e4994db9f324f69c2edd112cd",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/sync/RealtimeClient.kt": "e933aa75d51c47ee5283d029770ede11b574b49ec834687ad0fcf8d5ea76c816",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt": "300ee9281debed9a15275bd7cbdcb1be1756b788e233593d762f2f21f8e37a69",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncResourceAccess.kt": "4c46e3526d0ab8f57336c0e3da7fcd1ca8a062e24256c43ff88fdff927f9a5c9",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailScrub.kt": "0147f62c30763c9f975c90c316d28cb1fa6c4c313817e1f67ad94605f0cb261d",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailVisibility.kt": "57b0ebca8e058e8c7b406fbcd1058cbd82f5ed4476b77008f7e86abe8d58eecc",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/FreshLoginHandoff.kt": "1e7399a85e2bfc350e78908516088d053fef95aee9eb85190feeab022406f066",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt": "4efd9373aedf540bb6750671bcc57d5cf9ec9d9d622ea503e53455352e356c53",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/NavigationAccess.kt": "68c8994184a3c07f4a176107f749b72671a406b91aef32fbb625736bd5f7e2f6",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionAuthorityRefresh.kt": "1ac53a27dca6fe64954223f36fa1fd50ddd1405d22b440f7befbb3ae2b4adc04",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt": "5c01ed7f421f11cc501844643e588d35a311f453c9aa8bb86ad525734abac159",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/WorkspaceRouteAuthority.kt": "6f737a74a8571a71d4d90167054b23189687f86231a58b4b3d056783fae4173a",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/AppearanceControl.kt": "744b6869a82947b825feb9bdc565afa2351213d5f99704f378d3fda37e333f0e",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/LiquidDialogs.kt": "120a5682abbbc822751a10447e9b50b80057239245f0b5d94283dd404ae15f47",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/LiquidDropdownMenu.kt": "7d25985015389743249909521bd2f83dc168e02df7b500e8ab241d846133ecdf",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/LiquidSurfaces.kt": "9a11226406806a9ebff7e5ce3460787d2270c9c7ea65716b9e9235b10dd5f394",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/OperationalComponents.kt": "6bcfe0b34606c355c7d1d29acbeae7675250924a6c6279b6ca24969721399946",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PremiumComponents.kt": "9d832b9b72930e932c827cf76b954c2f8378812e32e1a9a680f20ffe2ac2c9ba",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PricingUnlockDialog.kt": "741ba34da3ef40d57997788149eb8a21bd2e01b7f3dfb91f56ed7a8640e9a597",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/Primitives.kt": "9d37dfa47853c48e63d62541e8f982bb91923a7feb56c98c217a294c454c8aa6",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/VoidReasonInput.kt": "2a0725084004131b32d08bbffbb94eef97473920b077ba8a8326de64de79d374",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/remote/RemoteAssistanceUi.kt": "715727a9c3330339be8dfc9c30f8356c4d3093323b70c28ea68f4f2d7735dfa8",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptHistoryDialog.kt": "98a1b50d68ad5b9fbb2ade656743a5e8d929cee03d17251cf8eec5352ba4ca5c",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentation.kt": "385142686490a2f4530a9241935367075881cdcbb86e7f73be057de8251d662f",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt": "8e3b5fadd55cece4767808285fa437370e6cf30a7e6f3f486febabf158d5d97b",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PasswordRecoveryDialog.kt": "ed297d746b2b328b41ce9ea375b55cad2cf693dde09cd7698d9affe7435da3e9",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt": "0bae2a5511ab6e87b5ca9656336bd55d447fe13fe23043ae608add16e0b0831d",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptFilterControls.kt": "944db7ddd45ab4d1b5ddea5a0ad7a7a847a2c3ad6f13ef5b5eb1d24b79619eda",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/TerminalSelectionScreen.kt": "9919aca9f2af314190af57292150287c9122d5176d22896b8ad6ec8ddd50f872",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlScreen.kt": "d8ed4f0ca04cf85b2b17c7d2aadc2de27ad25e2db3ba0c26a2f9580c8579d596",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/analytics/AnalyticsScreen.kt": "06064684f719c495da92cada5971d75e769d5d74edeedadb7cbfadb631a46401",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/analytics/AnalyticsViewModel.kt": "c5c47b791a30730ddc7c6f35a7c673ed0dbc565dedf659d464aa403273c79c43",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogPresentation.kt": "0b0610cdbeabc42c1f00f135e5d079b34ac483c1ba96e11eb00ea7f85df9e353",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogScreen.kt": "9785d205b57e49457cc6c22e8ae272ead29031497c86a8d7c31812690b8a0ae1",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt": "66d826dfb4dc07ad2fc3703d6a98ebc5b44ec47f4752b75c9d1e520ed245f5f6",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/events/EventsScreen.kt": "aad8fe6996f74098c51053f71d232330915d281019f60392b9d6d79101afd05b",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt": "8cebcdbb171eb511367d590f8760546ef9e25509bde4600e8ba00e64724009d5",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingAlarmPermissionCard.kt": "de591895301f034c3536778b20ba08d0e2bc8c2198308e6ac34651e7e82f8f05",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt": "a7fbb38183d928c97ca13120067ffa2677cc91d71967e3d04db0aadf3f8d7dd2",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt": "6c46e9fa71d17d9875e663ca86b6faaf4e33613bb70e54f9e367495205f40ec8",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingPausePolicy.kt": "098d44a46ecfe50c4d24f556729e1ac7fc6f40413846ec20ce14f4b061f97fa4",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt": "c626b41b4d162d5269a5bea3642d3d952b7044ff867c0f3c34a18843947a09d9",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt": "f5e342c8f1e0ac6c4b64592d42dbf21cd6944d18b077e2d262718ac898f493d1",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/PauseSessionDialog.kt": "8b7009a22baa2fa00fa8e4f345a59b420c3aa726332e3093f46915add416b36e",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeFinish.kt": "7d83cb1b4854a31d82598b61d437ee19bb005b80239f85d75889ca3c368154d7",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt": "78d091dc0a802dc5410f48b34f0ea9047cdd702cbd48319c9cd0754a885a47a3",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/HomeApi.kt": "b3b8bac9c560b350e680a15243ec94b063252f5a668639763150108fbda4dbba",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/HomeRepository.kt": "33f283ad40e58fa17954271b5c22a131ef3ec45541e4a9862e80ea5ef451160f",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/HomeViewModel.kt": "2daef8418b2e94920b2e90965971f20ac8d90c7b71b9f1b937a01d7f123820d4",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/inventory/InventoryScreen.kt": "355548f33b376c80875d63601496d9e8180a63a4823a014d91cd6fa6a13e2a74",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/kitchen/KitchenScreen.kt": "d487b148fd2906e0e73795ef37022f480ad4750fd9775427eab56e75c757075d",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/memberships/MembershipsScreen.kt": "48da5ef646da03a753e55d9837697472a44804bf0dc3bf4d8d3ac9f44e5e9e24",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/menu/MenuScreen.kt": "d86cc4957fa38e8289503a9f5eafe89e75016af9aa6c558e902d87307fe7492c",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsScreen.kt": "a6a6d9299bead9cd89cf701e6cd4bc103466ffc7c1e547a9e7623686feb4a06c",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsApi.kt": "552b2ca96c7f6b22339e6a88ad46fcf8ddaf78e304382dd997334a173f288070",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsCsvDocumentPicker.kt": "49a36e411f2b513e6b53a072b553d3a9de040cc1e26affe5c8eb5d8f98c041ec",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsInventoryModels.kt": "63822f9fa995807defb4f361f469384f0e64b0a5b9b0ddf4019f3fae97229945",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsLoadExecutor.kt": "e3fb9ef65f90913cf6d22e738fbf3524386f62f92a0933b1a416ca5c0c3704db",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOperationalContent.kt": "c1e45595117695cd0696b66cca111f770c73b0d6b2913ccd79a78b45b00fc80d",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOperationalTabs.kt": "1e10227b24dc846967c94c41057571ca611872e26a92a3ba148343597b58edcb",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewContent.kt": "5edd1faf13fa11aff8d2235220886b8d974d761b93ca42fb4b9af386e7052b73",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewExport.kt": "30f51d53d80ef9bce01377e44e46bc10378ee5c8e2cf005355fd5e70435f90ca",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewModels.kt": "bc96d45015ac60004b7e4db2fe30e97c85d783d6423c5a09872169d93b190f88",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsRepository.kt": "5e33581dd89a10297d6202a19f024ee7dbbe8fad39faafcf8d0652dfe6a852f0",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsScreen.kt": "787c69b21b6f971154a6b3b2c7d8c4c5bb9aea51509ff592ba4107729d5df195",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsViewModel.kt": "3a581445d84a43cd62db169cb7e00623c14e82be660b42a6a63284e6aa169f0b",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reservations/ReservationsScreen.kt": "a8280bfa166f30417a55079803ae266a4f58f4d6246ae65595aa83ef67f27c67",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/AndroidUpdatePolicy.kt": "d2bf5a4fc449146579272791b87170445d642b757f2db4c8a3db86d921339ab2",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportDialog.kt": "e4f144735fae954b5235528cc80f7f4fb99c3f680c6042ad78a53b9de4a8943f",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/DeviceHealthPanel.kt": "8efb513d8de5e18ff404b59e370d0c8583d25065040e669e27f08a37fc574130",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/HelpScreen.kt": "091835cc42f8a40dc87feafbaa83c4cdd1381090b04c47a4319bf0328db4e867",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsScreen.kt": "b8eafec5ec5fa41fdb1278cb613de6b32551f6163a0d9d16eddf773588aded48",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsViewModel.kt": "ecf88a98cfc5e7feafe5ef72a9b00a60e1a593fde5cc49a8fcc0003cbec55e87",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SupportInboxScreen.kt": "7106cf743d0a746107934e880cd2da8635b98c8283461d222092cdbc202c69b3",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/WorkspaceBackgroundPresetPreview.kt": "68e4a930c1f5bbbef2d904aee82d1cce513fc2227ed5b1f5e225bab20f2f5497",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/WorkspaceBackgroundSettingsCard.kt": "190708827851455d0203970c77db636f5529af26dda3caf3abdfc1bb2d0f9c04",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningWorkspace.kt": "6d5e324d5173f3a64371bbefa392be23e3e5f80d775d7d93f71b4fa834a67472",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftCloseReviewPresentation.kt": "aa9eb9353b4094c63e38ef1cb9640b75cac0ae330ff7823fdbe567f4dabedd25",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt": "5caace45f75cc5c11a0df7e5d90ee4f927098e491f534c3018c7258c6489cd01",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt": "f4548849e626b493bb0658485d465a2fb689b4b9e2ef6ae3ec60cd7864a26a5d",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffScreen.kt": "e375c5a66e728869c4af99c521ffe6e76708bcd0916cf4f4055651acb854b4da",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/tables/TablesScreen.kt": "66050a2a8aa5b67dae89ec69f9012aa923b2f863b915b70e9aa6a7cebdbc4017",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/AppearanceStore.kt": "32addad3f7355292f18cf5b75a5eca4a61fc2675a9e6a4e193b8fb4715409c18",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt": "9cfc1f4d6e4301bbfbd6da75c95f42ca1cfa2e6d094ad22ffb40fcd3af69f1c1",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackground.kt": "58ae8212ead1169c465815cc8cce857e70ebb268caa9a6fdb4727da528cd3eb2",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPresets.kt": "185e51e3afe035653e435e7a4a71f8537d79c5d282315b6279278c98af6f7ac2",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundRenderer.kt": "d320caa03094530c4004d8c7dec0e7dac2dd77fee3632af8a37e1e17d7eaee19",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceGlass.kt": "b4b639b29bb01a46644368b13a83050bb8fab59256dd6bef940b4936aab8422b",
    "android-native/app/src/main/res/drawable-nodpi/authorized_lounge_original.png": "3a87906eca80feba8a22f051e383d3aa582dd6e34586e32d5cb7e2320c56a572",
    "android-native/app/src/main/res/drawable-nodpi/gaming_lounge_hd_r1.png": "c58000ae2596a31fb2e4b230d08e3dd67e4305dcef26ae1680198f385f269d8e",
    "android-native/app/src/main/res/drawable-nodpi/home_lounge_hd_r1.png": "b1dfa002e84fe40756636921ad0e10f353b74037e749dbe8082b8865fc965f38",
    "android-native/app/src/main/res/drawable-nodpi/login_reference_original.png": "679707186d15f553b719ec0313a906f3ce2ce49303ea3ddf2b9a19a59930d49a",
    "android-native/app/src/main/res/drawable-nodpi/login_scene_hd_r1.png": "13aa59b3860110f143b0b0a0bba6e84a6847667bacc2e01ae0b3b5990cef2844",
    "android-native/app/src/main/res/drawable-nodpi/splash_lounge_hd_r1.png": "1a27f92dd5d921b290c9c430e8a1a100cc0a49a5fe4e7cd9bd56d62da0177684",
    "android-native/app/src/main/res/drawable-nodpi/workspace_home_default.jpg": "ce0f12e8b46011eaa69161c031d23d10e545f9b89f2f49a6effb11f34640dcfe",
    "android-native/app/src/main/res/drawable-nodpi/workspace_preset_assassins_creed.jpg": "96564ae5a3b0add567a06e9f319c13e4754e02613fdc1ad8846453f67dd50790",
    "android-native/app/src/main/res/drawable-nodpi/workspace_preset_call_of_duty.jpg": "9ae6c50c9097a0e48c1c7850a029cddad1bedaa1f42b97851d0cb92508315ef3",
    "android-native/app/src/main/res/drawable-nodpi/workspace_preset_fc27.jpg": "ab51cde3444c1081e615a84a4305cdb56104d7cbd7d0422389f5bd363036cdd1",
    "android-native/app/src/main/res/drawable-nodpi/workspace_preset_ghost_of_tsushima.png": "6ae5b41dfdd4ab381f9a4bd69f5fc121116819552c5561bbfe48d43ea3751bc7",
    "android-native/app/src/main/res/drawable-nodpi/workspace_preset_wukong.jpg": "464620be4c5f5a50a69ef9261666d2c1e1ae274c50863da76a7caddbc539455e",
    "android-native/app/src/main/res/drawable-nodpi/workspace_shared_default.jpg": "1cb71c65397fb9337887a052ae3b8ca513878d67157bf911941f586ab8288b60",
    "android-native/app/src/main/res/drawable/login_logo_d.xml": "94adb2de76f0b76ba72684718bf88d87890f79ef9f7ce6e14900525ee4bc4148",
    "android-native/app/src/main/res/values-night/colors.xml": "6a4b32e78987397b8ec48948a6ee8552e5d142f3633ffb0d1e339c327a7b6c78",
    "android-native/app/src/main/res/values-v31/launch_themes.xml": "d79de1778c7c0872d360a4287b231ff14954e12e2839846225e1c48974373127",
    "android-native/app/src/main/res/values/colors.xml": "69b8d2499e49710410e33ee358cf07ae5a30c94f31a22972a087d80dc9c9fc2b",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "0a4b14467ee9371814bdc67c061b8e6cb6c46a34505b8282caebb67ac8a190c1",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/auth/BackgroundCacheAdoptionContractTest.kt": "fa6290de602a5435c1330760c6054642a1eef4734b199906b232e6170e309cb0",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/auth/CacheScopeTest.kt": "c3d493dbeedfadfb2657c00df73ac4c3cdd9be68583cdb48592ce6821ceec6f8",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/auth/GamingCashierAccessTest.kt": "b85e01395bda215f56b0f3175460f32455cc06b90416ac7188df1476017002fc",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/auth/OperationalAccessTest.kt": "142d0ac4426f6f5c14cdba4f4b2e2f7e17e50df5316e5dfefff0a136627b69fe",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/net/ClientCompatibilityTest.kt": "a7197144e4c0fddc500b195ae8c657b4eb9b32b60d6f0eef654f6a19d290ab20",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/net/ClientPolicyMonotonicTest.kt": "d820f1ad1d362c9a6e75fff1070d590e490ee8b6fa84d4b8030f9cebcf4c1033",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/net/ForegroundCompatibilityPollerTest.kt": "a47f7e9aec7cb7309fa85959527e3f7913d787136a05cfe23fb62b65c84dbf66",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/net/ManualBackendRequestAdmissionTest.kt": "88d5510fff40337d5e1c7f9be38a5b6bdc3fab3169117346958d2ad4cac32e26",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteAssistanceSecurityContractTest.kt": "4a2c91b62915b7204bc76939bd3c159e9ac3fffc1cf0ca62fa0dba2e14ae037b",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/sync/GamingSessionAddonReplayPolicyTest.kt": "7518b1f9c53dbaf73593c1b231864dc4470b36493792007706e024efc6ec6f8e",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/AndroidPerformanceOwnershipContractTest.kt": "c07e0a4d33394059fca4b02465f10a9b7a130e5f47509074dc778d9180572954",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/ExecutiveRailScrubTest.kt": "96e4e82b9f50bb0eaa03e1995801eb16233d6f1000afca5c062d1e09729986ba",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/ExecutiveRailVisibilityTest.kt": "5990ac4f60fb42eb16b487e5f36124e222a380ca049a56d1a5914227c71acf27",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/FreshLoginHandoffTest.kt": "64e3da40ef5267e24499e116e9b58f06a84d0a329f82ec1e8022590f8ff62db8",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/GamingCentreFeatureProfileTest.kt": "a2785fad3b125525d0b9f6b9df2e03e661013a076bd7bb3321fd3b503d3e9648",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/OptionalUpdateInteractionContractTest.kt": "e4b0e5ff19a86b5602ae81163fd28b33d37928b5110e8f697e650be610544fe8",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/PremiumFoundationContractTest.kt": "9441e8d68bb7b7414b9be3084d5668305fada2e2fab68e0959ec7e04c7484751",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/SessionAuthorityRefreshTest.kt": "58c2720510a2a163823ae8355ff5363b7482b78deb7cf3bf999c2bfe13c68ed2",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLeaseFeedbackContractTest.kt": "d8dcd7bc9597b8b99a8f17ddb1f03b13c1f9c5b7714f33c78076ad43b482af4e",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceRouteAuthorityTest.kt": "699277e644a594cba66eebe850af41eb0623e6b4aa3263a45f1729f609dd96f3",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceShellPolicyTest.kt": "4219999b7ad581003e1c9fd9a3fc6990e6b7b1ed0c76bdb4e603138b38892423",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationTest.kt": "664be5b31d038e40aebe87476d4e28454e377daf70d560fa852a03f86f6f69a0",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosReceiptPrintTest.kt": "e331836b2effdf4e151240d34d0c18e115bdb72aa7189672bc27b427fe503056",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosViewportPolicyTest.kt": "54f853712f03e7a9da25a7a82e804652bf69c2c8fd3d692c923823232bc58a4f",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/analytics/AnalyticsPresentationPolicyTest.kt": "6dc8ddee2532759bad87d8f7a723eafa6620e51d84edec174ce953961af52d0f",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/SemanticAuditPresentationTest.kt": "35ff2d4af1853af9f870bbafb23cda5fdcdd58144f6d7a9d76c58f325f2062da",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingApiContractTest.kt": "a50004187b3cd31ea23669f4a2d75e43dd93d5c6613dc6c00142b7116cfb5a74",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDialHitTest.kt": "814398f6e1dd49e878359ba94c1f1327b5481a7b54dfe59c088433440391862d",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingParticipantAmendmentPolicyTest.kt": "05516bae8d1c686d3876a3b3c58f052701ab437c8950122938bdc7c31864d14d",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingPausePolicyTest.kt": "52761a33729b9d201a2541fad71fc44499174c3243a5ddc7419b27adaafbd59b",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingRejectedSessionAttentionTest.kt": "466a92c620d4063c029fa95f92a210b935c31199decbf024514149219bf93739",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt": "23e8f6b3533edb03f7685c022c2da41dfb7e6fa2434eef2fa26696b4107805d5",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModelRecoveryTest.kt": "7e13b6c700b4e40d5ab618c9cf6720257ac243b0594797cb69b85a0a9f21fd76",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingVoidV2ContractTest.kt": "14c5b81d3be40a099d223d27471f5b4b047d7e09c57c14d103911a3880807091",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/LegacyRecoveryDialogGeometryTest.kt": "19c50da7bebf8ada1c161f0be86110ee895c6a2206601473d83f018042c1adc0",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationTest.kt": "451c29d66091a4d65eb7d8f48c86d7dd0969b17f550b4fa13414e6d0b1c74693",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/home/HomeRepositoryTest.kt": "18ea35327e83571103415ce67e947e51210bdfd10171e9581f7c11cc424b26ca",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/reports/ReportsOperationalTabsTest.kt": "882ef90c312f9d9bb91d38c2541120d9ed662d9691607dd1ef1cf42c195a2ebd",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewContractTest.kt": "68faed549957b15f7f779581701c88bb06710f2f813de35e2ddb40d83f2f8068",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewExportTest.kt": "d91c681670c05fc1e689a9f848c92b000bb401213739f227666778775cfde0c6",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/AndroidUpdatePolicyViewModelTest.kt": "a6ab543eb40183b47a90e9f556687dd9b2084c635a632757346edc62132196e1",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/SettingsPresentationPolicyTest.kt": "ae0a58199da2f0711bddc2745e47f310be51ab0a957caf8a03268f5942abd5c2",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftCloseReviewPresentationTest.kt": "a62bbda88daa9f7f39352fe45e23f3e2f3513c3bc485267c7230e17fe42af9dc",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/AppearancePreferenceTest.kt": "7697cab7a3e555deded182d2bd306ed9c261770fd2bf16095ec72018d5b6bffd",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/LaunchAppearanceTest.kt": "f2afaa43ce823c448dff9b2552d66cc83c49d1e178d5f9da733153538820234a",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/ThemeContrastTest.kt": "91081058ce50418dbbcdf1b1ef244a6f67706e27b4fdb2b00375fc79073b34a8",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPolicyTest.kt": "c52afc8a09c23f20444bc6b4644487f50de96f4f382af643bdb4bb692d10d561",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassPolicyTest.kt": "ab9d0fdf78fe9e7b6307f3b01f48f20c9082a4ad12f0efc19b2cb8b8111790f0",
    "backend/alembic/versions/0092_android_update_policy.py": "788375ba2354f1f4ad5c9cacfe696022e7ffb7e2e7b7ca9e31cd41e48e7ae477",
    "backend/alembic/versions/0093_gaming_void_retained_addons.py": "cfc55577f34e57973f6fe47c82869a5752ca4330d96dcee9c8c6f5ecc334955a",
    "backend/app/__init__.py": "1ceb956d9c4de03b8ec6ea332c3123dacf5e77596c214a9402674aa9f9fd7f6a",
    "backend/app/api/v1/analytics/router.py": "bcfdf507a724a1772294e1c794a345cc0a0c1a5cb2862b4aa041cb98351f2f53",
    "backend/app/api/v1/client_updates/router.py": "ef875b833be5af3a7a8726518a4fb78cac15bcad4dd46a9a53168ec7189ac721",
    "backend/app/api/v1/gaming/router.py": "7d9400b8166dafcccf34b7e08879d8f7d0d40ca574768e6b33d1370c7970b7d2",
    "backend/app/api/v1/pos/router.py": "f1f7032d57e711cdb5eeade0909a45615004b535f30b0e9441c1f7d386fa496c",
    "backend/app/api/v1/public/router.py": "af2331e48f7ab202140579d71921519d72e72f6a3734467f3863a90b6916cbd8",
    "backend/app/api/v1/reports/router.py": "e302269357a51972eeadea0c44333eff636f6b3bc65326b9890a712c98a11230",
    "backend/app/core/middleware.py": "945ba916e341be6f6bfe4814c48ae0d816191e9070c4f3d60d9b66629bf9255e",
    "backend/app/core/permissions.py": "d6dcaf86c8427411901456d9ce87dafb8ff79e4fea1ff284804a9042615058d5",
    "backend/app/core/roles.py": "d4b2d0ebc193f946dbf5e696bec5de038fc99f5101162665a9d212d3aeead49c",
    "backend/app/main.py": "9f72611cf14ffe149de53493f61f1140d58ed0b4a9db427d327df70fa91f9fa2",
    "backend/app/models/__init__.py": "8e6df2a9bd03083bef5787abc77d7d64f95b81631e145ef99d32d152daee1da1",
    "backend/app/models/client_update.py": "30e4dc949f33261b3d097834db7a6a0fc6cc13d1e8d015a1d5175ce936082c0a",
    "backend/app/models/gaming.py": "281e1b8ed1d3a219fd719c08e435b4f595f7e74511fbbbfd9abcc6ac21eaac70",
    "backend/app/services/analytics/home_read_model.py": "b541a4b251ac1eb22c5ea916faa88263f8720e3c426c8d39120f23656e30e069",
    "backend/app/services/audit/catalogue.py": "47d6685342ace7f64f5eba1d72702593daac2bea8ae9a2a9c792ad01af9f0e3d",
    "backend/app/services/client_updates/policy.py": "0862e7f44a6c04f70af5078093ce8e85a05a62e7f18dfe835cce86f51cf4fdb2",
    "backend/app/services/gaming/void.py": "47732d5b847647d1defeee3ce11074185ea012c702c3cf8a8e28d1ffef3ec86d",
    "backend/app/services/pos/pricing.py": "d0c725b61121426e32213deed5c7eeabfc3111d74ca18af150de6eea935de4ca",
    "backend/app/services/reports/overview.py": "b5174fe60bb57562052301b89577cc8e64176c67531fccf1287bb037712bfb76",
    "backend/app/services/reports/overview_csv.py": "9200e259c6650358d7e0cce803bb2090274794985e170a8d56839b52beade2cc",
    "backend/pyproject.toml": "64413b202733c8e2efa2329ab98cc66b92d35e6e95b2151d124ff6e01dab5a0d",
    "backend/requirements-ci.in": "c9196bc6f6f1d7c4ca3503237a64aa056687302d75e9c1bdeaad69e8656c6344",
    "backend/requirements-ci.lock": "1e68ec022c3964049c0da8762c9d5ece92bd5f07e79cf06f90278f89bc6469ca",
    "backend/requirements.lock": "795f13e253df5673170f51c633afa2d4c4c01b3a2a4016f9b432bdb91fc851e0",
    "backend/requirements.txt": "63cbe880344f5fca993c195cdb62035ed1f32c5e172c61c4e1055f51fc8d62a5",
    "backend/scripts/ensure_roles.py": "dc2c9ff87fbca68107eacdb7deefdf677854d788e40ce8aa1e5a78717ea67d9e",
    "backend/scripts/seed.py": "e33dc10f1961b079df12b6055fab7358272ecd73267dbf23fff6ff4225010b75",
    "backend/tests/conftest.py": "2119595f2c9db051b6c5cf93f180eed949e0567d0bd3baf03c7543fd7ba2bac4",
    "backend/tests/integration/test_analytics_dashboard_permissions.py": "afc7598a9f61f917bad420cd83b0dc92608c92acbfc77b8e8e247ecbc96c1ac9",
    "backend/tests/integration/test_android_update_policy.py": "fe4cc44ddad198ebfacbb848b8d230f0f209ffe8417291bcebb707043065e3e2",
    "backend/tests/integration/test_android_update_policy_migration.py": "127429bbfd0138246024d8bcd06f75662d906e7d4b533ce757a8ececd75d039c",
    "backend/tests/integration/test_audit_business_events.py": "5724ada0510314695d0c844e81ee7748118487f1a696154c3a968fc5ebc23a09",
    "backend/tests/integration/test_auth_otp.py": "ed4e04aa323e78860572c5b31e7c2d119fa4ff4bd3fcf125d807b0520dc63071",
    "backend/tests/integration/test_build51_history_bridge.py": "97c504d3eae07ee7e457b68eccc5bf309b9c5cbe5b672ce66e133d2b3d9e7b73",
    "backend/tests/integration/test_build52_transition_state_query.py": "8ed39e673fb07bde740fc579b33c5bc8a60682e0d6a0f08d1b1cf2cd76ec5c6b",
    "backend/tests/integration/test_build55_transition_state_query.py": "3be69a6449efd44f6234e8f8d5a26623b7168af9c42ef1673230f968e2bbaf59",
    "backend/tests/integration/test_gaming_cashier_provisioning.py": "74afeb98a25a56b93289bf7578ef2e90b161510b16dc459b1d63b6ea081b29f3",
    "backend/tests/integration/test_gaming_package_amendments.py": "ff7fa250e16269098cd4dea13bafd95434eeee0c3f94a6bc98a41ea35a1363a0",
    "backend/tests/integration/test_gaming_participant_void.py": "d21e9960bbcaa7ca6779d5ebfaff199d406d3a99ecedac7e3de2134f6eee2e0a",
    "backend/tests/integration/test_gaming_pause_lifecycle.py": "5ded7c5bfb1167d604ea59c19f5378dae23fa17e6a01d3ef9d14e90d799b2ada",
    "backend/tests/integration/test_gaming_phase2_contracts.py": "99e8a21c6dc5152b68993c90b53d8c0986e6c05b0a48562878169a724901ea3b",
    "backend/tests/integration/test_gaming_session_addons.py": "4b16ebdf617e37affa4a9b4fffd48411ecef3e63bafa318c108922b2dd4ab324",
    "backend/tests/integration/test_gaming_session_participants.py": "a97e8f4f9c5f71f13f656c8df75bb00444542346110d4ad841e930bf900f70c9",
    "backend/tests/integration/test_gaming_void_retention_migration.py": "7c8ba45cd2f91dc506992c249b05942def3ee99d06ab5ca1edd47eaf642275e9",
    "backend/tests/integration/test_home_analytics.py": "652867c560d8a2e94871917206eb06b5ceb8a15f50a269514937463add0a5de7",
    "backend/tests/integration/test_image_encoder_upgrade_replay.py": "9c2859c203e498631f8c1d5bea3cb341fd5704a02b93bfe0182987fadb15bf71",
    "backend/tests/integration/test_remote_assistance.py": "f1330deb387a4aef042c6a5dfaabe387041848e27591603da7a76a8cc9729838",
    "backend/tests/integration/test_reports_overview.py": "898286178be6cb746796965240055e869c1786ab314887da88dd33784c8409e6",
    "backend/tests/integration/test_tender_correction_migration.py": "3568620720787d92e71455daef2ac22879c6f51600b6fa8e88b8f06124aeb3ee",
    "backend/tests/unit/test_android_update_policy.py": "0d9c0ca03789e6e1efc333c31f3e755d0721e154419bfa6f57bebef46f171fc0",
    "backend/tests/unit/test_audit_business_catalogue.py": "9b93d156415ad44f1a49aba0a900ff4f3e1f95f73d5e2d3483e3ad0276021a94",
    "backend/tests/unit/test_client_compatibility.py": "9710b9136c58bf962814a9b2f7b03b53ab596bb888104844eff686379eeca70c",
    "backend/tests/unit/test_gaming_cashier_access.py": "93bdb5bfbec7041edc295720320bfb4b1121ddbe4f66700487f84a843e53722a",
    "backend/tests/unit/test_gaming_reconciliation.py": "8c9689204dddcc36118a3d021fd5bba171ad0258b8c0f85876beb3c19b6b6d03",
    "backend/tests/unit/test_gaming_void_policy.py": "7bfd02627ec7a7ca515d21c27e69026e1187cdba5de8b4b158b38ca7fc95786c",
    "backend/tests/unit/test_gaming_void_retention.py": "822bfa3d692824bf155e2eac6d878f4b3f4dcdd97f7e8ab58d83e784c8493fe6",
    "backend/tests/unit/test_home_analytics_policy.py": "168fbc48f21c23c4002d95d683dbe4b19dbf4e9f3b5b32af3f4261612b099a4e",
    "backend/tests/unit/test_operational_route_integrity.py": "1b2e2a18a2f899bf283990736204c0c78b10fc9d322ab0e7caa65a4f169e26bc",
    "backend/tests/unit/test_release_contracts.py": "cbf16a64ed815c40ba5bc8731464a43e73511e889d8e4f71f363e3f47456de13",
    "backend/tests/unit/test_remote_assistance_contract.py": "99ef8628a1c1496d8322f3293de6878a63af9c686acf91d8aa866d7a17f4c7dc",
    "backend/tests/unit/test_runtime_release_parity.py": "dce44ab147f28bd95da7fe2ba8380abef9214c3340a07190acbc2dbaaf866e28",
    "docker-compose.prod.yml": "54d8ac6fee14d7b4c74b8009522f1a7c88ada59d32c2b6b4e478cfb4bd15659f",
    "docs/BUILD55_ACCEPTANCE.md": "7f67b167c32bbb60c6ffc71ef79756c09a97befd383cf11a340249d308e3525e",
    "docs/BUILD55_GUARDED_DEPLOYMENT.md": "dac3857d695e39689966d9fc458faccd7fa2fbc28596a49f921bbd1c3af5e08d",
    "docs/SERVER_DRIVEN_ANDROID_UPDATES.md": "fdb3e3c577d2e687a9f72bc1a9b306a529937b21e5c6bea8e089a596a777fa17",
    "docs/V3_1_47_RELEASE_CANDIDATE.md": "d616a15e70d11a202d5c2bc68820f53bf4f016875491a936beee4831520a6248",
    "docs/V3_1_48_RELEASE_CANDIDATE.md": "76412192087746d4dbbea1f3ed584e2dc5b2cdc9611257aae16bf12aaf7cf487",
    "frontend/.env.example": "fcab37dfd26f9ee11c7e2d6e62db226b8b129a4c461716247db698a1f1c4e0e4",
    "frontend/ios/App/App/DCompanyNativeApp.swift": "1ff860f07a89a29d144a9dc31a5e40bb3bb1277858a445c42d507447ebd95bae",
    "frontend/package-lock.json": "82c5fa6633648b4c298a57f1102b2629da6d139a6b09d326712f36583ae855ff",
    "frontend/package.json": "3d9a84f1381984f73ace5ec0d36f4d70beb36209df61a2f8beb7ae94f9ae13ba",
    "frontend/pnpm-lock.yaml": "86b358b24ec59cab658312690edc280a85e571a44aa4f2edf5d95bacaf69660c",
    "frontend/src/lib/erp-api-gaming.test.ts": "e2a872ffa7362c054145c4e07b4b9bfc2ac96f31d7fb3c2494ad4c3a63c69749",
    "frontend/src/lib/erp-api.ts": "517de5bafc4edb2bfff7f7ce56e6dcc853b9f9220482255b22fadac70ee7a6c8",
    "frontend/src/lib/ios-financial-admission-contract.test.ts": "cf37db1be2628bba2d1c7e1dd51ad019d57b6bd19fb75a2210ed7abcb5877a5f",
    "frontend/src/lib/roles.test.ts": "cb5baa397b2162135ab144a7e569df291bf8e5fff5646fb356794095dadd323e",
    "frontend/src/lib/roles.ts": "0e3e1bac3add03e0acdb0995f58711070fbc6863162c1a816c1bb5c9aee42ba9",
    "frontend/src/modules/analytics/AnalyticsScreen.test.tsx": "3a2b8104bdf045a6a449aef684a6b7af9067dc763c8a7f57c5aaed2edef89c08",
    "frontend/src/modules/analytics/AnalyticsScreen.tsx": "2bff86a5b12d0035a967a677c3c0ab0993cd1bc51187782f87b126a5fd173fff",
    "frontend/src/modules/audit/audit-presentation.test.ts": "4066609b294c7535b63e6e76e335ad5f7b8b317c4618b86fe8c8506c7c9133de",
    "frontend/src/modules/audit/audit-presentation.ts": "a77f388154268f1e863aa1e94b3fdbcf9b897ca78ff4a0fae64e13886fb75918",
    "frontend/src/modules/gaming/GamingCancellation.test.ts": "c21fbb4836d6a27d68c94c86893d552ad37570363960c0a7204f014196d9b5bd",
    "frontend/src/modules/gaming/GamingCancellation.ts": "76aa33118a5b5a4b60ff0446a6860d52b3d17154afd4a72be63b58ad54f9a3bc",
    "frontend/src/modules/gaming/GamingInlineShift.test.tsx": "21a5febd46209e70a2a16ba60a171592b78e57d326e64e50f7c841e401a0cd6c",
    "frontend/src/modules/gaming/GamingScreen.tsx": "e41ee4a9bdcf832100994b5eecceb0b4c6b4fff6f654e5cd6132d121854e0841",
    "frontend/src/modules/settings/tabs/AndroidUpdatePolicyPanel.test.tsx": "4e030444b5bd4e9db67a0b57216a6b6a6dfc83fa29c160ac8e6138b9e7fed20f",
    "frontend/src/modules/settings/tabs/AndroidUpdatePolicyPanel.tsx": "f8270db937469511028c3e3de05eca5dbb45a7416b38f770baa65a8ed49882bc",
    "frontend/src/modules/settings/tabs/DevicesUpdatesTab.tsx": "3219df29ac30de2ae5fdf18fe1b073d20b3e2ad4a25e271ba8190c0dbbd3f547",
    "frontend/src/modules/staff/StaffScreen.tsx": "693b8b8f27374fb015366294303fb42ebad45630bdb9e6e7c7144ea8d6c7c345",
    "frontend/src/modules/staff/staff-edit-policy.test.ts": "483517575b79a732daf445394806e37ed8d6ae03c7e59a3cb01f9f9c0cf9bfd5",
    "infra/docker/backend.Dockerfile": "af9d733cee2845755427b9922238f74c219b1496a501db142c00cc16cbaec5e4",
    "infra/docker/caddy-build/go.mod": "d778f1fefe2c1064f272e7eb9ec10c18bdf23d1fe3b802283e9e7effe1e3dcdf",
    "infra/docker/caddy-build/go.sum": "e9250556e367ef6323b8b4af354aad558d358bf6537c6eb8423b0f40f9ec9e0b",
    "infra/docker/caddy-build/verify-system-ca/main.go": "1c95c147abc496e15ac6b64820e14272f2e4a6d4eedb6f9b6071bec67a59025a",
    "infra/docker/caddy-build/verify-system-ca/main_test.go": "6bceeb70512ce5c5604463d438c0ab447e64861a04e59937b3c2f459e5d5f9a1",
    "infra/docker/caddy.Dockerfile": "3c7c485bb564c1e70e017e655c77e7f7fe74c5d00e4d35cd91e6a5fffb933f7b",
    "infra/docker/frontend.Dockerfile": "b9041a5ca722ebd21ba9046f3607534ff536e5c735b4258896097856d7f4d18b",
    "infra/docker/zlib/build-patched-zlib.sh": "351149e34f3a202e3ac9bbc1c8abae50cf596f42d6599b6ae1b5e046388a66cf",
    "infra/scripts/bootstrap-verified-pip.py": "f38c2113bb2d7c35eea49d55585d60f01b43f2662dc28a6a22fbce2037984dc2",
    "infra/scripts/capture-build55-runtime.py": "0dd1b4474229b5a57ab640a8399f9231bc0ff90f03cb6780823e61016e07a00a",
    "infra/scripts/install-on-vm.sh": "edf75a002c0846797b77371f014d8b1c49c1396e68ba681611c3417ade05f6d0",
    "infra/scripts/install-operations-monitor.sh": "278c106ee30f34cfabf7209d20827b893a309fb251b0d6dded8c4afc6d50281c",
    "infra/scripts/run-hardened-image-scanners.sh": "b2333526501fe5987ec839f193ce8c6bc56c6ef6935fe40343e19c8480096e3c",
    "infra/scripts/select-ci-postgres16-client.sh": "df7ac8dfe2fbb70e2936587b610b75bcbc1debc16b81a9e6ee6f4fa6b14d02cd",
    "infra/scripts/verify-build55-authenticated-acceptance.py": "f4d59c7f967b6cc7cc4176bf3f6729fbd70f321007185697dd9fcea84401b417",
    "infra/scripts/verify-build55-pending-compatibility.py": "1027469d8b7ac505e9b6d393fe6a962bb227c409a56860419dbda0e4a1649131",
    "infra/scripts/verify-build55-transition-state.sql": "7658c7f07cd64994530b892a2902b83e243236a7eb0a89ff63ac7a4c5a6fc844",
    "infra/scripts/verify-production-runtime-images.sh": "11febaf10f77c05677d61ac773ca68d9b3de7ec7f18b68d335fcc0a98004e144",
    "infra/scripts/verify-zlib-vex.py": "a1f06247ad91cc0744c5a4a4a470e49b2fb2460b437f425c3afb835c6b20f41f",
    "ops/stage_android_release.py": "46c3988f28bf66cd8291202ea4f48de2ac9753a1b60be9370bf93e0a933e1938",
    "scripts/android_instrumentation_provenance.py": "18e39e9635ad073c543776fa672ce485610cbfa40676e59daf1c8c63b8f0892d",
    "scripts/configure_ci_android_avd.py": "7522cff72722b6c50cfb237fa8a5aeb4927be2bd999b4af3ec217061126beb85",
    "scripts/run_android_instrumentation_ci.sh": "f99fc33cbc5d8f5948d2037628a60ac47d74fa73feb594c301caeba5029ba6cb",
    "scripts/verify_android_instrumentation_shards.py": "18222ddf59ea929c7efd2db5f323e3226768685b7a0dd2814d5d9911dee9fd9f",
    "tests/test_android_instrumentation_provenance.py": "cd2f217862729f1fa55b3287d4fdd773aa8d58afb6f82aad31f3971784abd43b",
    "tests/test_android_instrumentation_shards.py": "25254c7a8520691fb6445e0c89031748088c4cf463a18a69a20968c888a7a53b",
    "tests/test_android_release_pipeline.py": "3bd31d872696efb891b0cd617b25d0288ed34650d2548b8a737ea062009ff516",
    "tests/test_android_release_staging.py": "27fe32342178c02084d0a692db69307309d272411d47e9ea938f322ed84593b7",
    "tests/test_build53_pending_compatibility.py": "68301cf1e8eafe8b3c3258f956c41022a53edf00296f169d98c5383d438e182f",
    "tests/test_build54_pending_compatibility.py": "7e80fa9dc3d27f9975af59856b33bfce944f88720fb2e9661384cdf6ba45cab2",
    "tests/test_build55_authenticated_acceptance.py": "8d8e8239ac42d019e9b2c9b919dfae20ebb77e14c89a4952fa4134837f824923",
    "tests/test_build55_pending_compatibility.py": "64bdbeef60510a3eec593c2d6d6131aa9a25562aca190b97ba98da02b36b5306",
    "tests/test_caddy_dependency_security.py": "42419a9f82d17342fb9996aa29a24c4ed278001915bcf2eb2a4ee5163ca0e898",
    "tests/test_ci_docker_connection.py": "413146841877d130bafebde5bce31102a9cf92bf269e9e24f1a576c7a9705929",
    "tests/test_ci_postgres16_client.py": "88f11dd7e3252381f220b3aa93512cbbe0b20448f13823e21a304b581fe86378",
    "tests/test_code26_physical_audit_lane.py": "d810f3c0df97e33ce32c93f4bc42552fd0d8d23b0e9ff1b61164e6285b647329",
    "tests/test_docker_context_safety.py": "0c5c7fb5e5e7e4ff9ad69a1f6c7eb8ce2f9a41ba35730a436a2717b9a596a05c",
    "tests/test_hardened_scanner_runtime.py": "8b5621586135358f4d9e9f8ddd975c0643bad4d849f2a0e18ef8ab0926fb288f",
    "tests/test_verified_pip_bootstrap.py": "d2f7cd4755f9a40fd16a828f22fa04dcde85882164176d87239fc6ea5ec57ced",
    "tests/test_zlib_security_remediation.py": "02ae9d5fe1126918a94547c808765e3328807fa2db7bd2ced218cd478991dab1"
}

# Successor overlay only; historical signed maps above must never be rewritten.
REVIEWED_CODE30_4_BUILD56_SHA256 = {
    ".env.production.example": "e679e92d4ab668480adef9bc03bf7744bd0989dae702fb9ca6f3f0bd6815d863",
    "README.md": "294c5cdfb799b64f8299521b28d4e0be3ad0133aab793a90a6156019aa8c1b86",
    "android-native/app/build.gradle.kts": "22e602f20d841350ec11ed8a4069858f803575f3a28e990a4b2f1956b2b8adae",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/components/LiquidSharedComponentsUiTest.kt": "1148d214436d6df34d9c6d75ccd57abfa633a313d6a45c29b9118fe238e699f0",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "1dfa7eedbccc49b2d4b40ea989001a18692c3d27d9c607d261cd8fa7a7d88d67",
    "backend/app/__init__.py": "177a13493124885cf3ff5b25b88e0e68e893a5faa69141501aaef7cf63102947",
    "backend/pyproject.toml": "a9a24126537d809bc88aafdf734806e80367ec9586d053c0759e62be72cea8b5",
    "backend/tests/integration/test_build55_transition_state_query.py": "c335981f073254fb7c3c73f6e342bb077763fe9dd72da09aef519f94a0cfc3a2",
    "backend/tests/unit/test_release_contracts.py": "a50b0e1e63811631d4a0115b5b991bd3479458f32f59800307b4b6b43a39b075",
    "backend/tests/unit/test_remote_assistance_contract.py": "e6ceb12b4144153737ad870acfec96a3195f9cb7def617b8c6906b72425039e8",
    "docker-compose.prod.yml": "fc962514155b11b84acfc7d81f0b8a1f92618e3884c88f06a4b2746a40b105a4",
    "docs/BUILD56_GUARDED_DEPLOYMENT.md": "757f1e97c411f46d54ea0e55e8f568be8731f34a355cfa1c1e8c68da197eb426",
    "docs/V3_1_49_RELEASE_CANDIDATE.md": "696eabdf8eb7151b4da0b3869c75465e39cecfdf5d7ec9bded777433b94b70e4",
    "frontend/.env.example": "1e083eda3e904f51af8d4d1fb680ac1dac02245e2a00fd32f91df4a3db0000d5",
    "frontend/package-lock.json": "822ed772e128a325e08f5a436399b661642134734e4a0f2e6b6e5b667b5ad83a",
    "frontend/package.json": "4dce90b088fb33dc0dfc2da94942ac14b69f353779c438e30a35d1e5859eee88",
    "infra/scripts/install-on-vm.sh": "df21bf0e602b55dfef3af0e46f77ae30ddd7960693210a925624223cf4dc2b5b",
    "infra/scripts/verify-build55-pending-compatibility.py": "818ad5d8243a309efa36383f29c77e7eda08f3058f275d3b85e8f3907cd48bc3",
    "infra/scripts/verify-build55-transition-state.sql": "ad748be879ab2814c7f7326679f74b1aefe1d0ad72446e612894ba6c59231ac6",
    "infra/scripts/verify-production-runtime-images.sh": "814ff6f4d2c866faad45d4eb1fc25eb76f4a4452a80a3d0763bec340e2864241",
    "tests/test_android_release_staging.py": "fe0c2162ceb0cddbb6187e5f1ff6a0fcf7b9e23978e6be9448bb260592ed47bd",
    "tests/test_build55_pending_compatibility.py": "ca791c1939cbde2a438203a8538dc8d5c7f336fabd25552a82b1f0169fa0c82e",
    "tests/test_code26_physical_audit_lane.py": "7f108a6e4083e2b25fbb416622282dd0145e87688ac75b8cacfd8b960433252b",
    "tests/test_verified_pip_bootstrap.py": "367fee9da14cbc8ba5bac99a778d3823440be6dd7c38716387ee2832bc641dd1",
}

REVIEWED_CODE30_4_BUILD57_SHA256 = {
    ".env.production.example": "b06155c1969cf687492b1e05d2a20c630465347a5d8675de98a00d7b17317ef2",
    "README.md": "a9de3403538e198c80470265370458f749e6b8099773c8e2a9bf40c4e26d02a9",
    "android-native/app/build.gradle.kts": "0d323fc104b0094f9b2753c976b8f2e683aa504dfe0565abc3d98c610411df2a",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "39ab9053e0968951e7b630f034dcdb6050e99ac9e56304aebaa728ad5511f2c2",
    "backend/app/__init__.py": "929ecc7e1bf65f96947410d9f3c05536753fdb553ddf99346df84b30e361ebba",
    "backend/pyproject.toml": "1d5551429d60f626bbd285fb56afdd792419e1eabd38e5a1373d0a24fc68ef68",
    "backend/tests/unit/test_release_contracts.py": "0e22b79462965ed7ae721bd010db1b9990522e0e669b74598554348ad887aa5c",
    "backend/tests/unit/test_remote_assistance_contract.py": "77126fc1b6ad7accc61e6deae1b899c545a7f63b201c5b25619745829a4eda29",
    "docker-compose.prod.yml": "1f8a62c37af8054ff76c654239424fd6f15eb5e2b6913c88c0b00dfd16bec4e7",
    "docs/BUILD57_GUARDED_DEPLOYMENT.md": "890676760b98246a8f8e9d92cda20a36a8e2c7dabd5401a00ac1953da08229c5",
    "docs/V3_1_50_RELEASE_CANDIDATE.md": "15d677fd45ed5fc70de64b8439bdcb971ba9dd4b8437f205d5848a6cab218b6a",
    "frontend/.env.example": "4d532a350ba3fcaae00b0bbc13418aae523d5912d16dabb31fe7c347a88119d4",
    "frontend/package-lock.json": "a03f077642dc47d2bbab94fc1e28b7fda2f5c309b43f17866134ea45ca09c608",
    "frontend/package.json": "431a59f83aeb4aa9ca06ca43d428538fe6be46b3415b0383db49e4c15a24c01c",
    "infra/scripts/install-on-vm.sh": "0b3a711321c277daa7cbabd33ebb26e3d42442bd5fca8ebae591df0858683b0e",
    "infra/scripts/verify-build55-pending-compatibility.py": "8ef16103b1d963f973ed16f15eb39a5f7b73105b3ca40191df1bf1d343188739",
    "infra/scripts/verify-production-runtime-images.sh": "ac7e9f5e81c335e1f930883dd1863b178c42bc4297daf01fcd7ed4342e74dd95",
    "tests/fixtures/build57-compose-daemon-oracle.json": "fa1632f334bc3c7625289da0c71fefcf2129e392029bdaab29c8497ff8c4c1bd",
    "tests/test_build55_pending_compatibility.py": "cab2213c6bd1bb6102bf4001abdeafaaa22e3de9b284e06b6f4bcf8c4a017fe8",
    "tests/test_code26_physical_audit_lane.py": "34976e31992d5738dc18e38e75a7e965e9c1155246a5336a5d80277f9057e7cb",
    "tests/test_verified_pip_bootstrap.py": "960bfe4739913d2bc7d233169e8b8fa4a3cf4f6585156e3f93923d7f7dcc1dc9",
}

REVIEWED_CODE30_4_BUILD58_SHA256 = {
    ".env.production.example": "2ba9585c39e27c2bda81c76b24894ec0af4388b9dc15b5a9c96df14ef4692251",
    "README.md": "8d419d268b55abc615d28f302ab396427a48ced8c1bcfdbdacd6a5275f66ff64",
    "android-native/app/build.gradle.kts": "8327d7f3b76b49ad92c52100b06568e5feb8369354951554a4a2e1cda90dcdd1",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt": "478717d983159132a7f2527dea60fe5c1cfeed8a2c6059c51181ada2990888ab",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "f5b8d13035e38bd4969ba04d719ca109a513304755ae7a2088a0c527af5ed184",
    "backend/app/__init__.py": "a4e09c9bf09d826c3f6c46b184216b973975a94dc116befdf49ea237fb679924",
    "backend/pyproject.toml": "fd02645af81eee1e44b61b2e3ad7901b06abb001e8c8918a439a948fd56ef748",
    "backend/tests/integration/test_remote_assistance.py": "6064ac3c1b0452e5eaa2fb0fc36e621d50deb8e4e3ddb0db2d8da5a01932aad3",
    "backend/tests/unit/test_release_contracts.py": "3619b049c63a00a45782a389d8644252cd7ad14c3f573f5411b515c5b45265f8",
    "backend/tests/unit/test_remote_assistance_contract.py": "760c4c521f7bd601acf33140bbd975ae8e6407df9dcf6fb96adef9c4e9e7549b",
    "docker-compose.prod.yml": "4ca0abcf1b22fe35d7569b4b4cc1553ba1b3620c0bcd6b2a586da9d4897f7c5f",
    "docs/BUILD58_GUARDED_DEPLOYMENT.md": "0b511f02e347a519cf6221f749a39873afd67f656777a8f3809382caea47711d",
    "docs/V3_1_51_RELEASE_CANDIDATE.md": "705f2990bf448ee17e4345136557e07f5ccfbb1928d1ecaf06db735051b033ce",
    "frontend/.env.example": "30495317e42cebc2e526b14c376e00c410d67ad170bb79c73443613349ce0856",
    "frontend/package-lock.json": "59f2b43e2301571922be32b5323ccfdfc684476767c7d0426efa52df23ec3b37",
    "frontend/package.json": "e275f51d02a04ab9a38701f4154a5f7f1eabc6ebdb416e5ced3eb9d9355c4851",
    "infra/scripts/install-on-vm.sh": "5383cc3f948cd1c502270cf18659901d0db6afe865a04b7795d7a24043992943",
    "infra/scripts/verify-build55-pending-compatibility.py": "99e752d4f1e8edf4be81b4732dd6878ff48874c5d8e6613c2c67d86f5dfdb34f",
    "infra/scripts/verify-production-runtime-images.sh": "f5aa615f0d5e120329861aeb28f899858e7acf61075f5ce9283bcb1f7673687a",
    "tests/test_build55_pending_compatibility.py": "7625446959c00226c595e4494288e2f2aa112f4393685088758595571f1fd5d6",
    "tests/test_code26_physical_audit_lane.py": "a7d3264f68ccb6cf539d21f522693495ec4b26902c4b66f0f9acf503327c77c5",
    "tests/test_verified_pip_bootstrap.py": "cfd3f795a326741af78267c26a9f4f890e6539b7e04601b5896c6c79db3176c7",
}

REVIEWED_CODE30_4_BUILD59_SHA256 = {
    ".env.production.example": "29545376d7fac111145bf232e8c5bbfbc11b4392af405e6faf510edc30a467a5",
    "README.md": "853cf05a030fc66d551e010e862eadba0310ed696b04085e9fc026c221cf2314",
    "android-native/app/build.gradle.kts": "eeaaa64fd3618a31f9c85c57667774ededa196561725d81fe0a59b85c7a8b832",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt": "8d0e97a84740f0c05a04d28305130d94797155ebe5a9bb086ab005406656ebaf",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationUiTest.kt": "3d9cff76ed6ba838c3f09bdd1e2d6f396082435e2eae7c6add0f855556fe2f5a",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt": "21274943121a6a4b7e66ff85af01a3954e72254dd561bc9f498b0c7bdef96928",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginZeroViewportFocusUiTest.kt": "4e2921fdd72c08807a6eaa9653682d89f682d963a9d06c493178cca0cdecc161",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt": "e26ec825d56c05f2c0ac8acf2a0d75a9d47fc49494350e895d123aebd6444619",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosGlassUiTest.kt": "121634069bf61376b4ad7435bafd03522878b4ed60df5a5b52371ed2359d0b6c",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt": "c97d96f53e4f8d4538f4ed9b75fc2fae3e7c93bfe0695c0e13509fd1c2e84c46",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt": "f7bc846135345194f936a94deaef05fde78590961f5861a5a9611199f0af055e",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDraftRecreationUiTest.kt": "56746cf1952ba2f05b3f39b4e6b1bc7a0cee4c0ce1a341771b95d140c0aa6ac0",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt": "a595b6dea736b4c619a9bb567bef2a1e6e1dacfa667b5274214b282ea63155fb",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingNextActionUiTest.kt": "d6fb6edfc77672bde0836f49b0134e72a018937d74b71409c804104173a3b7bd",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationUiTest.kt": "cfcbfab5ecad2b06f051e6a3170122433f05ea5956acdff73bf8aebf5e89ee6c",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/inventory/InventoryLoadedWorkspaceUiTest.kt": "6029620681c945fc3d20d54b67560c836aa898f188a2a441a2f21fad08c6801f",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewUiTest.kt": "f5d303849abb95a7d2204aa813775d297d364b94897805f28e84bb0292d9a8ef",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningUiTest.kt": "e018894a753ccff1f7ef43ec95a6ace526ac0b7646b44b2cdc13abbfef1fbb2d",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftCompactUiTest.kt": "284fe5be36101f799b1245ffcc6c106dcc48dfad0050e82fb1bae840c4974d67",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt": "e105f3e8f103de39af708788e1837974e5a0c6b3828ee9212e1e9b7ccf9d4927",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePendingStoreUiTest.kt": "2adcb3029b6753a8a7a4d866bd4cc2e7cbddfe10a0f6408f8e84e0e408833f8e",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreenUiTest.kt": "7e9a57bb2ae0d80438ebf0b3fce2b0a426b233773e1f7ad19c534fb95bff8af7",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundFixtureProvider.java": "9b2e6e62106928ee26dee007208797001737359e7aa369b4789fee86f20d376c",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundFixtureProvider.kt": "52eef493e0d1c020a4cc87347ba0d098a885752de8a410e92252b714a08ffb4d",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundUiTest.kt": "5384f58ff8c832bda83f6310225882b695025bda39d02ed4929cb779e4f197a0",
    "android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt": "847c88122681af5dbb2a5b56b2037db59c9e0d8d6064dfc5d02e15ef306e6091",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/auth/EffectivePermissions.kt": "51168531dbca3a140f6fe68e9dd9ff61efd9c0741da3dcb32f239918e1215eaa",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/checkout/SplitPaymentPlan.kt": "9ec1490e6f9cbb65ef1097742f5e5e0b4087db970b7af7b13ad7acc5fd3c7529",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ApiClient.kt": "da4cf2a5a71b0652bcf934af84b1a8e73e48fc67562f790dd0ceac60c9e81625",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt": "dccb275b5d538fcba5730ea3f39adb32c1dd3c7bc224a6d0bd2ca2b99d8ebb3e",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt": "92ff625378b84fb84d01fc8189fc4e8e0a4fc9ae52bcddd29994fac5ae4ac435",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/NavigationAccess.kt": "48f2415595e4ea0c39c90a405ea7e13316320aa2f72d53d6c274012391f7ac0e",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt": "05d996fd4661896aa443eb179706afd5318c1f1b8d5e0678894e945257f6ccb1",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt": "551bc9c62d064199d912dedac90de8bf8f7242e0f94986c4f8d628834173a232",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt": "86abc0162c3880beb3be12957510eb2ca196b084ef0b6fe2edbdc699775d6d7c",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptFilterControls.kt": "b1e7584049297c6dea3966e075621bcaac01c134a0e50a76dbc1af46c7d7c403",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/events/EventsScreen.kt": "87654526304fb698e0fd80ec32c2786ca0a8c6a74472869c33c92f1e8c0a94a0",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt": "4949e5c7a4ed270abacebd62203fce15d236712a018d4a1ce7f7490e88625eb4",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceViewModel.kt": "69c55ff756d5447e495d2ce9278719179e73f7dcb3a39e93ad6906e17692170e",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt": "0101e0d2dbb475968f9f669b62964dc83acc78ca274043570488043b16328457",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt": "83f417c21294476d5355579e12249def15b370c1a5a1d04075ced3c9b429b1a5",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt": "3e4a1f76167607caac9243cff99c8b66b5155dc5b542e5b994f080a9afaa7f33",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/inventory/InventoryScreen.kt": "248e4e6092cfbe11ac3f819b50fd3576068838e15489df15b81c03272e213386",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/menu/MenuScreen.kt": "5c09123d237c0b950d40cf183efcf612377f210ceb3d087bb9f2c17bdfc3a7bc",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsScreen.kt": "07051f6c776776b63f3c8cafdf3552b5aba219631aa3ecc94b4ce2c60d2960e1",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/refunds/RefundsViewModel.kt": "1e69d2c98b723ea47acc191bb1106ef07f7f1b9b1f211461762d28522d548f21",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewContent.kt": "8c3ec88ec92ff91c535c6cc79af11e6675c77796eafdd502be3234c214e393d4",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsScreen.kt": "3c68e38fe53cdf543bb27e19ea77af17c6d2f0f9c6954259079023d3e5d91351",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reservations/ReservationsScreen.kt": "82379677af9df1e0018f9049daaae35dd7f5d0d6ade1c404631ee79190df899a",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsScreen.kt": "0de92e8569010a11733ae0a3b65e404da347d1bb9ab874b146e25b561e46c2d8",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsViewModel.kt": "d3aad2b852c2eb48295ffb6ea27674e03bf079bf9dc4f169e7298661e081e510",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt": "63e05d28c3e8974362b7a78a1d0e9d081990625ecc198ef14d21c7a608ceb9b8",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffScreen.kt": "b27150a37c753e17fda4cb9d1655a1304c46bf93a2b14297826ee3dbbce609cc",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeApi.kt": "004e7de2f476b7509f2fb7d10dc957796b578572df603009263f63b4b6caa5a3",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeController.kt": "62674568a6c7beaa2b9b09250cd8a6f454ab67fec9797e070b20751e3d9acea4",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePendingStore.kt": "c1b93d19afa2a1681420f1092ad348234269450b2a5ede843086bcd32896ed76",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePolicy.kt": "a67f38f6b91254b0b3751b0829a442cf47674ae44ea0d6a0864c5d55345a3d72",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreen.kt": "c205c786441a1569d84f055679544d96d668e828561573873858860c0b00d991",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeViewModel.kt": "692334dc520b4919a942fe2e5b45e1bec313ab41c2f25f3d1735fad29b99b3f6",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "bbc80ede8a6c33c8ed5c30220d9f887365c692c7f699a737d8614b6a616de9a5",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/SplitPaymentPlanTest.kt": "687628c7606b1fd7d607c1f015331b67d32355e3b0ec8eef2d21f0f86c1f3b46",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/money/MoneyDisplayTest.kt": "bc1fa52c335152721f1a940601f70048bc87ee562ffc87e4cdc133a380399fcf",
    "android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteAssistanceSecurityContractTest.kt": "f92e8e67ea90680e0dfdec35fa54cbcfd1d0f4bd2f24cb9213de434a79ef9b20",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/OptionalUpdateInteractionContractTest.kt": "dc50d2eea3074b6de9b4ec1b040eb5535152ca0674c901d404a656cb7cac8840",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationTest.kt": "324eaad5edfa13820ed8faad83ca7b4fc8af7fb986e972ffb495a80c1ae7e810",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/HeldPaymentFeedbackTest.kt": "cbc4721d78821c08d18bec5d26d164900dfd07bb0588f45e6a097159933f16c0",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/LoyaltyProgramContractTest.kt": "1a81937f4ec7113f6bf73eec9fe829ae2194f4299c9ab470c6e237917cec31ec",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosDirectSaleFeedbackTest.kt": "96cadb154a93d9fb9547e220cc6a4ec5657de61d483cb71b4bd8ac66a6d1c07e",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosReceiptPrintTest.kt": "38d2a4891673fa994de4d4b7534e9675116baa3a6354bdb3e201049b98284df8",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/AuditLogPresentationTest.kt": "a54d8527edbfe8fcf79ed728a1d8c42a26e2253b4df81ac51d7058d6f1616b4f",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/SemanticAuditPresentationTest.kt": "1b2340f7616fbe235e64b8048351fff208bd39c2be9aa2ed916dcbc03d4bc86f",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinancePresentationPolicyTest.kt": "461dec29c196971a8afcf8d9ecb8a8853c76110c4e4c470c4a306a0bb531f62a",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt": "661b825da9b62311d7e32abca5d819f9a62be1594789c4715e654f909a1b5812",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationTest.kt": "745b4c5123ec8a806a4370b2bf7748e4518b3ae6ece26831d7e20be976077eac",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewContractTest.kt": "4ad96efec1dcfc5e800246860917cfa874971dfa1a89a8f85997576a55f8ff82",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftClosePresentationTest.kt": "0d92172173e6891714afa6584ae8a7928f71a0f18b75df67a76f828acd51145b",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/ShiftResultContextTest.kt": "f9b0df81f4a7912ffc4b70a5d44a2bce54a9761a85c10fee65c0db2120158bbc",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeControllerTest.kt": "77bc1362b524b702efd06b6ee5ddc36dd717e1241d8f85503100d1c4fbe6004c",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeNavigationTest.kt": "c125152e4f813b34571ba7e47f2759ea805648cc8dc80d6b4c2c439f694e940a",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePolicyTest.kt": "39281ff6fdbf79e126761c4262262f624bf1fc91e1341888d00b458ad0766bf7",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeWireFenceTest.kt": "9c092c26b6bc197e5cb254e7ac160ce2d1181b503a028ff4dde20f0a3202e057",
    "backend/alembic/versions/0094_staff_work_policy.py": "a3de0175e70f3924ff39c6a9f26b4e581e4c6f17bb364404e1aa3de80765c55a",
    "backend/app/__init__.py": "9ab646a6a4ecda2668b7b67feb325cd71f553751ca4764edaf9ea92f2c624908",
    "backend/app/api/v1/finance/router.py": "9b5b4bf25d654ecc3da216f42478cabbb1789a9476b4a2a89c33c156f29c3b5f",
    "backend/app/api/v1/pos/router.py": "efe21a02cb34da692b88c24f3159e73bc6c38a97739d3ec9e722a90ca885920b",
    "backend/app/api/v1/reports/router.py": "790ef6e4e0e97acaff316f3dce6a8b4647fe5a040a6d6e40461ad631265f11de",
    "backend/app/api/v1/router.py": "ebb07d7d529c663e02c9655c67936cd8d178d720ff9f934f2dc48a43a4428703",
    "backend/app/api/v1/settings/google_sheets.py": "962b7cebab11af3b6250f4be12882d946fc65a4d5aefa0d9235da8c5aaaa62d7",
    "backend/app/api/v1/staff/router.py": "550502f0f5dce86b7d65babfc76636e538c66e66d22bbe63565590d3231b176a",
    "backend/app/api/v1/staff/work_time.py": "e83187eb7ef27a245567301f814acf53ce40f5ce037ce28395bcefa95fc106ba",
    "backend/app/core/db.py": "f1aab1f800e4c617d11d1b96beeab16ef011137420ece2efb057f18ad7237531",
    "backend/app/models/__init__.py": "2e9fc366ccf221bfadcbf93a4be212426742b9266c212043f043053f23527a3c",
    "backend/app/models/staff_work.py": "ec531b2fc6be03ab574f0e3254f83c1ca4f8691795ad7459dcb3bfb52557fdec",
    "backend/app/services/alerts/business.py": "b6eaf59eba9da3ce18ce1527d28c74913110536be3887a7ea4e71071979db7f1",
    "backend/app/services/audit/catalogue.py": "fc7b152d456d6360c74dd210e7832931df2c6ff4da5b8256bcf251fdefb7013f",
    "backend/app/services/audit/recorder.py": "f1c534436cf14a5dc1cb4a496c0803a2ddc54f5fa58ff328eefd09dd77fc6844",
    "backend/app/services/client_updates/policy.py": "84e2393c2f390dee483a890c3c71aa511378763ee710157c6de14b3c33a564f3",
    "backend/app/services/email/mailer.py": "803b99e95dbb2913d90b4560f77e330bcc93f4e8ac2c79f203b07bd8efc7101c",
    "backend/app/services/integrations/google_sheets_mirror.py": "a14a263a0e9f39a359788f06e26b25326317089c8e3fec2da1ac25e9e622d778",
    "backend/app/services/integrations/google_sheets_staff.py": "0752bd58eaede5b1ba1345eb1744b28328a53d15f5e8bf90af4a2e7a2561f4e5",
    "backend/app/services/pos/points.py": "b276c915bb9a48b0a37a04f8aa86357a5dfcf5661fdbf8a8a0d715d583974eb7",
    "backend/app/services/staff_time.py": "64bae035799a240d6793b3f0518f887c7ee15839bfcd4bfe5a9583cd250a0ebc",
    "backend/pyproject.toml": "5e9c1abe47d6accd8dc2b3b8842c4333050884304b987a201b8da55b7928b1aa",
    "backend/tests/integration/test_build55_transition_state_query.py": "63e986bd01b6fbbed54144836f313030ca435fd790276e440edd5160014c556c",
    "backend/tests/integration/test_google_sheets_staff.py": "98b8ba225603f7d74026e37d03aefb3f7516b49cce0b4962d01247a0d998e030",
    "backend/tests/integration/test_remote_assistance.py": "3f1522efd8665df9f6fcdf4428ee607a2bac94a44371af2f8204d5344d665d98",
    "backend/tests/integration/test_staff_work_policy_migration.py": "a78d76729a6afb1bc6bf153688d77018ed877d11fc7e9924d2793620d9bcc4ff",
    "backend/tests/integration/test_staff_work_time_api.py": "78cb8525adccf2cd6763ce79f28f718d3f5114ca4c8e7bcc44fe5d1a45a80d9c",
    "backend/tests/unit/test_android_update_policy.py": "cc35097a007ce43bd25a97b718d5fb922adaaf8899c4e5a1d09970e795a37a95",
    "backend/tests/unit/test_attendance.py": "b5b38940fc8d6e35636729e07c57072ed15da8612e91807fabdf902d47f2552c",
    "backend/tests/unit/test_google_sheets_staff.py": "384dbe26cdd975d0c45b86894b4e0408f3dde1bcc83a25fc7e39ee317131c12f",
    "backend/tests/unit/test_release_contracts.py": "773c6e6b6772781b777a2b958f85e7e8c4b3dbfcb2e2561673dba0f871d66c3b",
    "backend/tests/unit/test_remote_assistance_contract.py": "48fb5a2307afd82c107120227098f4aab223e951a7e88d4c452caaba0430dca1",
    "backend/tests/unit/test_staff_time.py": "ef37aef0339c75c9c97a689f57e0817dcce158a043c565694d06c68958292765",
    "docker-compose.prod.yml": "cde41d3d45e1f6480d14beee8a9f7175398966d3b329ffadde6032fac85f7875",
    "docs/BUILD59_GUARDED_DEPLOYMENT.md": "8febc660ed4d47e4fb3b25d88287bd14603e10ad0d07035d7e597c54674b79f7",
    "docs/GOOGLE_SHEETS.md": "3099d89cfa1068d1bbc6591192178231fc3e93b1569bc652e2b6b2241d0d0139",
    "docs/STAFF_HOURS_SHEETS.md": "d56c92392863cf8e9717edef440418053133175378e12102c69b062507408504",
    "docs/V3_1_52_RELEASE_CANDIDATE.md": "2fe2ff825badae8134498997a8f9a9bf45a7d3384b687fdd0678203d72cfbf34",
    "frontend/.env.example": "6879a952ba1f25992c7217f89c94e58829bef18a1dbf64074c2c91e5c3619ed1",
    "frontend/package-lock.json": "0287b883666ac731f0784d3917b05866ea6360860b7d6978b71c81253d64dcee",
    "frontend/package.json": "dbed7030cba26bc48f5bc4ef92708330541fd008bbca0fd82a8a932813ee6d6e",
    "frontend/src/app/App.tsx": "799320fcc8b7185aa017e38d2c0b33a50cd76c00e75f638280d6c221003a2963",
    "frontend/src/app/staff-time-route.test.tsx": "a6164b20d2d9c0f75f445f14ec38d867cb4f2ad45b19948b664a0e90815325f0",
    "frontend/src/components/layout/AppShell.tsx": "bc9ab88984d7c0547029950c7e44c1213125c134dbbbe88898f298d261d76a09",
    "frontend/src/lib/demo-data.ts": "6bdd5aac3639877eb38e1863e6b7fe888056cd5ab8faa0911223e4e2e41086d3",
    "frontend/src/lib/google-sheets-daily-receiver.test.ts": "af65b3e4eaad74084400a945d04648e83f4864a9a42b0c3e58ad7819799de375",
    "frontend/src/lib/inr.test.ts": "a54acc2be5773e1bca1f3d9422a3570ae5036077aea464cca15c51aadee47275",
    "frontend/src/lib/inr.ts": "f863e75ce3a543d110318b489146b5ef3166ff4a3e6aaf96632ef6ff96ee24ab",
    "frontend/src/lib/product-profile.ts": "419e6650f10ba501280e20553d8afd8b88502817bad8c524c9c8ec4ba73fd331",
    "frontend/src/lib/staff-time-api.test.ts": "8bc0ee2cf73084f8c2e059a419e18a9d819e73e15ed35d209ade8fb10174cb14",
    "frontend/src/lib/staff-time-api.ts": "2aed802ddf6c192624d148a515065bb900a84f7d3906aedc7224c4d41e37d133",
    "frontend/src/modules/analytics/AnalyticsScreen.tsx": "fd0a570cfe321a2381a5d0ce0320905648ba30c215578c71492a4f62d255a4f9",
    "frontend/src/modules/audit/AuditScreen.test.tsx": "f7ae9e86e08c8fd43312ce7c119438d36260a0ab7f254d03cbfa4e864db2c675",
    "frontend/src/modules/audit/audit-presentation.test.ts": "cfee5f2525dd6b5ef4febaf34696c726c7b202bbca783e13910a6b3e8b9b0c51",
    "frontend/src/modules/customers/customer-points-program.test.ts": "b57c06489683ee30c30bedaf8a084150cc6d3ed5439c9cde1506c91da86c3591",
    "frontend/src/modules/events/EventsScreen.tsx": "d5cfdd0a98b1cef7c4e529e9ab5ccb90fe2aa74a7fa4d77724e58a81e2c02c2b",
    "frontend/src/modules/finance/AssetsTab.tsx": "925d3e63c8090fa4be905ef1f423e47e197514a0740aa32f225c756822fd4652",
    "frontend/src/modules/finance/FinanceScreen.tsx": "c925a3fc6963fd6594c179cce729af81c2e606d1cd4d75896047eec1eeb465e5",
    "frontend/src/modules/finance/ManualCollectionsTab.tsx": "9891eb5ffa7be15c6f74153b236b5f8af2dc741b2aefc083e92891e32f9025b1",
    "frontend/src/modules/finance/TenderCorrections.test.tsx": "7cee6fd321bfb11aa3a5e59a6b4995ce068847f1df6d385ab446029a499934a9",
    "frontend/src/modules/finance/TenderCorrections.tsx": "6ce333ce518b4b6da06f5e69d8d01d49fa37e59f77d38254bf645b1ace83e701",
    "frontend/src/modules/finance/TipPayoutsTab.tsx": "6b059aacf720781b5b277b847ee18bfb520bd23aec7cc272ce6351a5d295478d",
    "frontend/src/modules/gaming/GamingAddonControls.test.tsx": "da3db2f396b8b4b7919bc0b78310c837cba0d548bcd73f5fa5d541ca2bd2e6ed",
    "frontend/src/modules/gaming/GamingCleanupRecoveryPanel.test.ts": "2126e50a6931d6a424c24ca9bdc3c51e09a1f1274876588a60dead9e861b334c",
    "frontend/src/modules/gaming/GamingInlineShift.test.tsx": "bf026f1fe9a04584e772b43d8d2f70a07f247a022a5edbd0c821da5776a6eb67",
    "frontend/src/modules/gaming/GamingScreen.tsx": "97eb91ee73c72393e87826a4dc404823ccbabea40e47acd35d829f6c22123de6",
    "frontend/src/modules/gaming/GamingStopConfirmation.test.tsx": "e219b257b5b87f645c952d7c5984dcfcfb293eda6dd37ed0b8c5221390f55a97",
    "frontend/src/modules/insights/InsightsScreen.tsx": "0cf0b058a62bb92547e5e6549c1853bff72c5930d90a22b97622c10f27fc3633",
    "frontend/src/modules/inventory/InventoryScreen.tsx": "534971088f559797d0f24b4a49b590fb450a6f5edc886f82b4430ef5e062f2db",
    "frontend/src/modules/menu/MenuScreen.tsx": "eaa816cf38f9496175d64aeac7b612c6f51519eea0d02dc97782a32410269f99",
    "frontend/src/modules/pos/CloseShiftWorkspace.test.tsx": "f54817402b59487be04a4a9b838ae6c9e9103dac15f2cc0cf111ea1ea4f77538",
    "frontend/src/modules/pos/LivePOSScreen.tsx": "75ff26bfa258a76f23f03c73b76b40bd6e33b6d5f0a82b0883c82f1dce713cf9",
    "frontend/src/modules/pos/LiveReceipt.test.tsx": "e238e60aa58143ec1aa2cad9f35507ab9ad64a30202e42b8c1facfed226fb460",
    "frontend/src/modules/pos/OrdersAndShiftsScreen.test.tsx": "34d436aeabcd3f108fe8b0621e91153b3ca1b474ac0156f8b6ff1820f9d13e12",
    "frontend/src/modules/pos/OrdersAndShiftsScreen.tsx": "df9cdcff3eff6aa73915e06ddca03bbc1ae13285c0172fbd2cbaa7a6c44f490a",
    "frontend/src/modules/pos/ShiftAmbiguity.test.tsx": "f20e51b079830d194fb0ae726cb63d97f1a9a80547fffc261b8191577137fe4c",
    "frontend/src/modules/pos/ShiftRecoveryCandidates.test.tsx": "e669f5dca66e6c497485be4a4710c5bb21609770ff350b5035fbab1d337d09a4",
    "frontend/src/modules/refunds/RefundsScreen.tsx": "5c68b504031e6cd24b19bbab39fd2d7945289672ba4356e15b6349caca687180",
    "frontend/src/modules/reservations/ReservationsScreen.tsx": "bd3f680d1021bc333671d61e012e35977bc615047b31d98ad492af1393ef92c1",
    "frontend/src/modules/settings/apps-script.txt": "66696e81a71d714621023e4ed614ad8ead73fcba0c9999011664a8b060800130",
    "frontend/src/modules/settings/tabs/LoyaltyProgramTab.test.ts": "ea89249403b80c47c4140c180c411c0074f11668533d6e8c89a5f7a59fffa1fe",
    "frontend/src/modules/settings/tabs/LoyaltyProgramTab.tsx": "a631bf9916e5f796b36f8009baceece9c66d6b937b3f0c823d2424eb5a0a0408",
    "frontend/src/modules/settings/tabs/MembershipsTab.tsx": "5a2e15d2b92fc252fc82d9ada98fab839296dee7b9a64a56301bba5264fef5ae",
    "frontend/src/modules/settings/tabs/SheetsTab.test.tsx": "067ecb31ce9eaa121ce29689dc0f22c798e45a3aba75f5c4b036fdb2444290d1",
    "frontend/src/modules/settings/tabs/SheetsTab.tsx": "8d6e0ea53912fe6ffb8d1f689a0413ad7ee9818c49fe4500d9e60b1c31916fa5",
    "frontend/src/modules/settings/tabs/build51-evidence.test.tsx": "f1e0839ce4fd7c343d4116363288de61a6f2d43d229b88a4cb2e628bcd5e1ba5",
    "frontend/src/modules/staff/StaffScreen.tsx": "b8a511efac8ce5472c83489cf96eca20e9350350d26d54efe8b56671ec734771",
    "frontend/src/modules/staff/StaffTimeScreen.test.tsx": "5c65c6ddd809db28af5dd8f2daf6c334eca73d06f96877488c0964d56da47c3b",
    "frontend/src/modules/staff/StaffTimeScreen.tsx": "4c95e5911ffb79c351ba3e645963b6d87037f5a4c47a9dc8ac331cb61040287b",
    "frontend/src/modules/staff/staff-time-policy.test.ts": "cea7403e73f1a02e4f30fc3588ea0a57ca02e9d6be07ff5ff84f7d1341bb9061",
    "frontend/src/modules/staff/staff-time-policy.ts": "545cd2b24e08f99bf72b0f38c8657f6ec6be7b61f385891c6ba0ccc018609f57",
    "frontend/src/modules/staff/staff-time.css": "a4f56b026f7c1f9f278ee3c7044f1fdbc3c53a47027e5df6e01759060220ff1d",
    "infra/scripts/install-on-vm.sh": "5358fe8a9b97818712ddaf42f730671713b43529f5b0fccaf82a15f6c0e64f64",
    "infra/scripts/verify-build55-pending-compatibility.py": "fb563655ab2348c1754b6e68c9e655f61c3128051306f8911734634a32602684",
    "infra/scripts/verify-production-runtime-images.sh": "bc3d7f0fef1d356e5822520035f86018bc2698aba8357a98ef1f0e7e5f1789fa",
    "integrations/google-sheets/Code.gs": "66696e81a71d714621023e4ed614ad8ead73fcba0c9999011664a8b060800130",
    "tests/fixtures/build59-nginx-metadata-transition.json": "dc120b9abe8ada390c2a7f1f14bb1c14676eb5744a2dec3a44032a1f8778ffcc",
    "tests/test_build55_pending_compatibility.py": "5d028bfb9660fb916a5c802d3234835752b58bc9cf534b461c659bde9f04307c",
    "tests/test_code26_physical_audit_lane.py": "fef48da96b69c7ecc5206c8b50c19118a1ce2151a54ec93fb40af706260a4ee4",
    "tests/test_verified_pip_bootstrap.py": "45f425f81317a05f105d7ea9d5bbaefbde2e14ad527e87240ac0aebc73ce109b"
}

REVIEWED_CODE30_4_BUILD60_SHA256 = {
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/components/LiquidSharedComponentsUiTest.kt": "6349d071eb6ce9d04046187112edd32134bbcc9d92c7a5ecf4e515bb73c1fa2b",
    ".env.production.example": "f17ba6ff32762be37c803c205dce2ba9a09b2a5cd54698cb865ce1c9c30b516b",
    "README.md": "95c06b3a142ca8cef6a4d550305dc62485b39b630b379333ddbb1b7c9dd55b43",
    "android-native/app/build.gradle.kts": "262b6ba7b3036637c01cb82b1cb17b88b0a20e2c8d619682c8c102eb205d911d",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreenUiTest.kt": "b2729a0907bf163c540cc3a4dd5affd4e10021c5f632b0b81d50a4ed3c659340",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffPayEstimateCard.kt": "655df4910954f7f062db0f82f1943702a664e3782a16cd1439073c12b9d44445",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeApi.kt": "5b9211dbfa7384c280117d6b245bed9a0150b6dc72c61d1c043f5516f4d995ff",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeController.kt": "fb481988d2c9641c354ce3dd27f3a0b35561b687588a62e757524393ee0b3629",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePolicy.kt": "504016420c2063ca3214a17ea5248564b356b0c5b60fdefaba42f0c1532b9046",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreen.kt": "2fbb6af2a35ad96478a38068790ef08ead9e2435c86a03608ffa6c78dcc42845",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "203dd442e9422fda19c6fd450d134326406cbdf780bde0f2a589f1f94e1dacf4",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffPayEstimatePolicyTest.kt": "c3b7ff18defa04a73f2128cea68ad98cc22260c844eae4041e82933a92e367aa",
    "android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeControllerTest.kt": "5fa4360527afd605cc9eebb6e260b1510ea13715b6118129b531d29ee7b5e159",
    "backend/app/__init__.py": "e7fda6ca2e1e5a65ac190f99021e44df22bfa6d381bd54fa818401e4ce3605e8",
    "backend/app/api/v1/staff/work_time.py": "71a94acec7580c8b679fa415745060bb6866d2838bfc95958c77625ca8566154",
    "backend/app/services/staff_pay_estimate.py": "f1ad52132192fc9499b3a096809f05a09c65f98aa9e2e1361a99dbd5aae15921",
    "backend/pyproject.toml": "4ebbd0df5ff7d122e6f349603e630f319ef81a83135b5331a893ff5f98fed0ac",
    "backend/tests/integration/test_staff_work_time_api.py": "a0c98e77f6a4b7230d190502a1020c631adb3b5755c3808d86c6bb53e7b43b7d",
    "backend/tests/unit/test_release_contracts.py": "b440cbeb383382db1d9c18d6beae5a7346a892fd14d9c00d27d63ac6d677ee6a",
    "backend/tests/unit/test_remote_assistance_contract.py": "a6c990f3057b1d5091789d8b1999253f257dbe089d4bf9c71470c5c6a477d2e5",
    "backend/tests/unit/test_runtime_release_parity.py": "27a0dc21ca0877d31909c694e1403b0e6d03bd124ea0aa954d6094982f51c0d6",
    "backend/tests/unit/test_staff_pay_estimate.py": "bda7aaac69bc00807d9d720dd4ae09c04a612e7fd09cd3918c8270418f0128c0",
    "docker-compose.prod.yml": "4285ae89a1b589fffa920bf2d96b1ded373af3f2267c4e1e3d9a909f439b49d2",
    "docs/BUILD60_GUARDED_DEPLOYMENT.md": "dd21787351934deabc0588c243cc27e64056a5465a4dba50d3b462d0fd1bcfad",
    "docs/V3_1_53_RELEASE_CANDIDATE.md": "05e68f9c182f35ab0316434ae214e0a28569502cdf8b76f292a62885d140066b",
    "docs/modules/staff.md": "bc0cba25e8fbae198f65a8cb9bfad4bf6ee826c6632873b25f3bf1db32faf889",
    "frontend/.env.example": "2bb40ede827f9d9b064a5626e31c23c914963ba925f91be48e780cc9bfb66fdd",
    "frontend/package-lock.json": "9341b5e501da753157a16375dfc250d2710642a8edfdab3f949041068aee9759",
    "frontend/package.json": "1a0ac33d942dca0cd969f1f17dcbe22b4d09c7977e3e99dd4b86152a9e747600",
    "frontend/src/lib/staff-time-api.ts": "c4f9c324638bd5ab60f56bd9f1f1bb99368b00bde54f6a5d2fbbee25779947ac",
    "frontend/src/modules/staff/StaffPayEstimateCard.tsx": "2eaad7b0964ce0e5b25072029b63c189429fdff8db080a1cddebbc7663d43b36",
    "frontend/src/modules/staff/StaffTimeScreen.test.tsx": "779cb50685a88a34f5e8900480b9081bdb3a00e62226ffe1bdb9cb828dd9d3d5",
    "frontend/src/modules/staff/StaffTimeScreen.tsx": "0239cdab6b96e76cc9a8ff811791eaafc525df8ebdeeea4111bde1438d2c58fc",
    "frontend/src/modules/staff/staff-pay-estimate.test.ts": "310f7f1bdbccb54b39c76184578024af03b31aacbfc14a050ed3dbe96ac1c80a",
    "frontend/src/modules/staff/staff-pay-estimate.ts": "6ed2905c2ce110c9b7ba175456e5b8e624938632a1367f01129e707c1191fe98",
    "infra/scripts/install-on-vm.sh": "908a87a3b4f5b6023e856306ffa185d0d74f562c3a47d42c87ff142d32d3ef55",
    "infra/scripts/verify-build55-pending-compatibility.py": "70b6d16e2c2aafc128cba62ced8daf8489fd5625b3ce05a87cd7e61b41223ee0",
    "infra/scripts/verify-production-runtime-images.sh": "b67e5f8f535cf100ac457aa2fb2d873a6c37f6c582bb93041821a69aedc92f21",
    "tests/test_build55_pending_compatibility.py": "387390bc82f19a9bad95f824e93cd8b0880cc36083089db13c3c1950227c0186",
    "tests/test_code26_physical_audit_lane.py": "ae08428f1b8764f483ef5d0d0bdbcc1b6880d60055b992b79c91f7ef36a7e278",
    "tests/test_verified_pip_bootstrap.py": "10f0a1642c1699e9ce730d0548f3f9c5164add1273c27462f90bc2a512882de4"
}

# Successor 61: only this reviewed overlay may override immutable build 60.
REVIEWED_CODE30_4_BUILD61_SHA256 = {
    '.env.production.example': '359e9577894dd1a9505093e1046d4a5991b5e50d0c5a6753721fcb2b2ec9cb2d',
    '.github/workflows/ci.yml': 'd77d0d8afc1f438883eae9599f3019a51b7cc1b8fc81bc07c2275cc2b4d0e59e',
    '.github/workflows/release.yml': '314eded306683a6dfe21a370e4559e1f3d4b0d99184b687b394277ebfe970c67',
    'README.md': '8bd8f3d1517ce09240419aa300120fae096f98abb7fbf47641e8a99d92b2c223',
    'android-native/app/build.gradle.kts': '4dc9e3577aa7e18f093d36de302f4e7892fb1580cc1fe5adb8d87b8bc47f9db1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginZeroViewportFocusUiTest.kt': '72fb41acc963a0b32c5ec9c68982253f2ba98d27526c7152da19f5b4b17a0263',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': 'c05b58d81ce31c8fa76102257d871d8c24b3dd660f939021aac459378e30a89d',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '0566beb8ef34ca92b272962fd9292df1c33fbf75fd2a154b35b0d7a9007b6a22',
    'backend/app/__init__.py': '28d25afbc88456150f4ba6f51aa6613de638419303d4c880ba6d69328566f043',
    'backend/pyproject.toml': 'f34518b5848d30cce5817e74b8ad647eb6496a84beae9d9a0fb1709a3fbe0556',
    'backend/tests/unit/test_release_contracts.py': '8bd6b94817940835ad5be1d39734476ba42658d995824c02efb21fcd6f7febf8',
    'backend/tests/unit/test_remote_assistance_contract.py': '52b0565c368c850482b97587354200a8e42973f448f531f57620f5f07794b5f5',
    'docker-compose.prod.yml': '5564c4dbbb47ba76ff3f4c6fc89283bb33e57e3e4c23fac790c22b623d8754a9',
    'docs/BUILD61_GUARDED_DEPLOYMENT.md': '68f77a6fd13eb0d7ff712c91b098c63b788b8364a7f32385575e4f440d44f437',
    'docs/V3_1_54_RELEASE_CANDIDATE.md': '6fb0d532230e9317ca67b987cc9eb612773209022b9f746739aa7150e8df8d70',
    'frontend/.env.example': '5d228826536c760a48a2a961f5b08e2289475d040e7573f9272a47514257cf5e',
    'frontend/package-lock.json': '5f6325ca5a1d1a73b48d9ad735a6cce02d559100a360d3852ce7eae644d83c32',
    'frontend/package.json': '5a1cc1581bbcbed377d2632475a66fcebe8e131c1ab30bd7ecd8e8280ecbbb89',
    'infra/scripts/install-on-vm.sh': 'cdf3615601d066f729a01698be508da313e30ae1b613d4f34672318623e5a91b',
    'infra/scripts/verify-build55-pending-compatibility.py': '54349fd4df7003c0fd00d51876a1b72d994b989b4dc320bb329afc1029d16aa9',
    'infra/scripts/verify-production-runtime-images.sh': '309d0572c4b7f863b0dba1c59beeafe7c438d98c09aa99fbdc69538018334f78',
    'tests/test_android_release_pipeline.py': '44bed8e77bb8923618c17c3e95fd66167f7f512e3d1f13a68337017cb864f36b',
    'tests/test_build55_pending_compatibility.py': 'a66f0f5867d76e4bc110fcd3ce0fe66bcaa9cb4d16f1fe4ec1626ee97222ff54',
    'tests/test_code26_physical_audit_lane.py': '1fa260cade99a8cfecc48a94dfa74213e90bc77a32e5e818f3b9b778900455b0',
    'tests/test_verified_pip_bootstrap.py': '5a08079df51791900f786de1e0d1edb4aa89fad528b08b51f1ce2a695e45acac',
}

# Successor 62: packaging correction; inherited literal maps remain immutable.
REVIEWED_CODE30_4_BUILD62_SHA256 = {
    '.env.production.example': '909ae6138bc35acdbdd0a42f5ee2ea3872e81ef6dc12ce5746df9285e5b879da',
    '.github/workflows/ci.yml': 'a4af1e5d36896e2748e972fcdb95a1359e2c9e09eebcbc350bb2ae7503b5ac67',
    '.github/workflows/release.yml': '89546de637934250caa883e75c5d929d0b5c60d17eeacfaa5cd731746ffd90ec',
    'README.md': '5494c4dfa8843b68a95ec97aec2cbd8d6233b31d7f97f21ee12604ed81e7a207',
    'android-native/app/build.gradle.kts': 'a08e7c5817540c5618d96ac89010c74f083caa8b14fea6e45c159ccf5d837cba',
    'android-native/app/gradle.lockfile': 'a342609acd330e0127f28b2d3db762b396b354a848a15ff5618300a4d94ea880',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '441503c7fe7c1d40b69c699b1be41f910d3b964c50731bd2a3ead7c962fcf832',
    'android-native/buildSrc/build.gradle.kts': '1fd148e0fb55839265d42d613747a0a7d5cc3f2120b9e7817e8964e844350f68',
    'android-native/buildSrc/gradle.lockfile': '1aea8f04aac1d387f673aaf9ae1cbf46d577bf93bbb8beaa62dd08c6bd37932c',
    'android-native/buildSrc/src/main/java/cloud/dcompany/packaging/CanonicalBundle.java': '71a7034cb82712f62d6f9529542e2de0d5a955ed797016d5d06cdf31d9739038',
    'android-native/buildSrc/src/main/java/cloud/dcompany/packaging/CanonicalBundleTask.java': 'd756d9e2a5cbe4e77fa673afb89b0432e92096c49cd80f19c90aece1bd0fa5d1',
    'android-native/buildSrc/src/main/java/cloud/dcompany/packaging/CanonicalBundleWork.java': '95e8f2a6c8d10ef6df43451c98a5d37ce1825978a0730ffa52e56ce0b01001d5',
    'android-native/buildSrc/src/test/java/cloud/dcompany/packaging/CanonicalBundleTest.java': 'b0214275fa3f19f48330cb54632764dba5ad35db0bc445cb7bd4360e4abb792b',
    'android-native/gradle/verification-metadata.xml': '9f457be4d5e499f8b5e80be16277645d989a3c1380df0ae504c21bbf54a0d593',
    'backend/app/__init__.py': 'd6a80c779fb9e6d055d07d837ab22b2de1fa53571e64ce92046fd2cbff7510b1',
    'backend/pyproject.toml': 'b2c260408ebbbb8c6475efc27ecd7a5a6a0f48bfbeb1c736fe4518ca79cb9e86',
    'backend/tests/unit/test_release_contracts.py': '00156a078dbb110f652e53f7eae78e837daa0cd955c2c8b7547bf4b33f58b663',
    'backend/tests/unit/test_remote_assistance_contract.py': 'c225ae5fe523a08e46df14108d9efd3c9e8d0e045cba21a0bfa051d1fd1ee8e5',
    'docker-compose.prod.yml': '39cd2d8f4bce03213059c989e135677dd1d803e0d4c91e12603079b9c328ea36',
    'docs/BUILD62_GUARDED_DEPLOYMENT.md': 'b735720e0a23ef30d004cecd92be68c2576595d3b46194fb0a9db22535c5f839',
    'docs/V3_1_55_RELEASE_CANDIDATE.md': 'dbcbdb8174457ef3c0f976327949aa69d4d06dc79e1a4ec18e6a6fc8d35d0d7b',
    'frontend/.env.example': '83f3225c1795f19ef015dcffe3f05893d5f45de34268cf963054e8e3cf2cf5a1',
    'frontend/package-lock.json': '24732e3874569e42b1d10683be1225e58f77548e65fdf6c841cc14149eeb1801',
    'frontend/package.json': 'e3c094f7445358b59cc43fdc4e2ce4e34f7bab77649437057a51fcd9c6acbe0b',
    'infra/scripts/install-on-vm.sh': 'ab2db438e0961639389e30a98ffa8cb28330eaf4a3f537b137d224523199fbe3',
    'infra/scripts/verify-build55-pending-compatibility.py': '94a5298fb053dc230d5489d34f5989a5b7e781e005c1d2c26ecb5ade772a9249',
    'infra/scripts/verify-production-runtime-images.sh': '5f10606264b2a13b71cfcddd8d399a6904ad89050da5bbbda854e92342213a02',
    'scripts/collect_android_unsigned_evidence.py': 'd0dd9f41bd6b4425253f3e98a5016828bbb1707783fcbbf8d6f8d4ace223e998',
    'tests/test_android_release_pipeline.py': 'd2fc8b6de708e21efe46a55fbc8de813a7ee7bbea15e1c6eea998e2ea678340a',
    'tests/test_android_unsigned_evidence.py': '77f0ff1040e2f379cae6f954c7367c3af3819d98680e315dbe6e810004209949',
    'tests/test_build55_pending_compatibility.py': '7357c5c1daceeecdf24ff70926dcaf9204a47b243a9e6d2142649e166eca9426',
    'tests/test_code26_physical_audit_lane.py': '15444a1479937fd1999309a9f42ceae104220fa8d81b5113d40df72359e1b249',
    'tests/test_verified_pip_bootstrap.py': '806742c2cf5c844b660379e084478981716322a5fb7bf77136bca68c1114921e',
}

# Successor 63: bounded coordinated-gate job budget and release identity only.
REVIEWED_CODE30_4_BUILD63_SHA256 = {
    '.env.production.example': '515bc099e1abba6ee8221007972397432a4fbafbb41e3dc2fb71a89d2f1b9a15',
    '.github/workflows/release.yml': 'd96513382fc932b4bc4798ae70d2d455ea8af035211cbc12406762134adbe9b5',
    'README.md': '88079b4e749571925a1de9534ed2d798a80e73c143652595a87ad127cbc5a2db',
    'android-native/app/build.gradle.kts': 'c9b88a01edd87a82964d8ed6c6ef0922aa22c9cf7e2ac025afdb7d8707d9a6db',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '2d9d3387b4ff666fc4f0075d866c03f0cb39610001cfdc4c72958d8955007351',
    'backend/app/__init__.py': '0e3fb3a003705051b19bb837a5be069e1e3a95c92c244cfc005b25303350b99d',
    'backend/pyproject.toml': '824f2982140c08eae23fc83cbe456745f3c8e1e47abee11cf0b219953ec90339',
    'backend/tests/unit/test_release_contracts.py': '602a0706c07137b6975e5c5140cac6a2c167f975c8e4df43a824813c6c92b020',
    'backend/tests/unit/test_remote_assistance_contract.py': 'f95c381a3619be92ce36e12e990fc043956479424e4b79bf97fac82ea81a0adb',
    'docker-compose.prod.yml': 'd328c676a235b04d9ed3499d988fb07466174fc8aa75e9f0a184fe17283e2cf3',
    'docs/BUILD63_GUARDED_DEPLOYMENT.md': 'b64d19d2be48e88e317cd2d728c4bb45916460679db8e6beb5bc77616929dc51',
    'docs/V3_1_56_RELEASE_CANDIDATE.md': '4aceccc44253a6cc387fc6781df4c9c4bd5c29cd7c872b5c50cef6ea03cd2a40',
    'frontend/.env.example': 'b7423cba6c496aea1f220aa98fae7548be89adceae78df72545e1bc7fd3015f0',
    'frontend/package-lock.json': 'defbab24ec2ce63a90a412029e70d2a4b0fc5047e0c556da4559ff8a03df6496',
    'frontend/package.json': '648ef385a2c2b49aa5866e98df4b8857c60ee7692940a93b699d33db6e5e611c',
    'infra/scripts/install-on-vm.sh': '655100855a443c0c495dd9ec88d4501fff4c98aecea320c48b7573b0f06395c0',
    'infra/scripts/verify-build55-pending-compatibility.py': 'b1d828736f4d3d0f1ecc58859f5fc2bf42815f14e0cfd18c055d574a452c681d',
    'infra/scripts/verify-production-runtime-images.sh': '79ec1e5d057d110c3b17cfd5193b41968f253c0fa3b7d647a071209187eeb624',
    'tests/test_android_release_pipeline.py': 'be592d4fc6cab80cdaf8d3cbe53155b83ebe8a1cd30623f2ade4d052e68df88f',
    'tests/test_build55_pending_compatibility.py': '340fe7957d53c3d2c9a57873ef6f478afb7f11d983dd8ed9ad0bb38ae6576de5',
    'tests/test_code26_physical_audit_lane.py': '288a076f9f9a409dd4a420612ee648f98e20d836afb33bafdcb453dae783a40b',
    'tests/test_verified_pip_bootstrap.py': '7e1d1356f0ffd2568f327335b2984dfe9c0717008c2bb57901f9730a3de6ffc0',
}

# Successor64: reviewed SQLite-free runtime, idempotent firewall and identity.
REVIEWED_CODE30_4_BUILD64_SHA256 = {
    '.env.production.example': 'acf284e2cd501c1ba2ec50828b2a8f28bdd97ca957fa7aa300334d742b8d51e8',
    'README.md': 'c423677470872bd9c58679d326410810d8b952c85e58be3b25f020c59f378d3f',
    'android-native/app/build.gradle.kts': 'f044bc10191c85068ee66fc4d4e4abc385e0f0ceac4db707e60c2058a47777e2',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '538ae9c64ce222925ec358c9692bf504c388d083e13477cbad7643e140ba8554',
    'backend/app/__init__.py': '51805bdaa4bb23d845212839c1a4a3b0a465401c55bd2bd0cf4217d26d2dbce4',
    'backend/pyproject.toml': '05bfe1be00ab7d3e8bc75c82476223f85ac8f058d52e8d74d5281225e1691950',
    'backend/tests/unit/test_release_contracts.py': '690c197e5d07a22aae067b27eba0dce06a38a8f5e347731a3668e71f59079206',
    'backend/tests/unit/test_remote_assistance_contract.py': '3229f9cc90a3e4e520d2e928c5e2a006046bcdc476b3916225a86f4b4ba2e303',
    'docker-compose.prod.yml': 'cb04762472af0a11f18ab4af133f2fc7b22a7870fce4f4aeded48791b2d2ce6a',
    'docs/BUILD64_GUARDED_DEPLOYMENT.md': '20b3dff7bd21ae5cf39749ca97fd89592dc1aac12b4ac8fa51b5a5d77f1f8eb9',
    'docs/V3_1_57_RELEASE_CANDIDATE.md': 'e47946d81bb94149f28ec50cedbe1244bc6624d3b6513c33b560427f3b717a0d',
    'frontend/.env.example': '7a72a00a44b2e0698004ec12c5c8d5554c8a5ae4e742e3ce5becc0542b52b101',
    'frontend/package-lock.json': '2aedcf67917b76d8b9d7fbeec16675486dd2828e03eb764b6f100260d09e4d02',
    'frontend/package.json': '374a8a8477c351cdef81329798f2f45a637a5537365d1c7539b698b643cb3c05',
    'infra/docker/backend.Dockerfile': '424d1b25f3a63e0e84e0e9822712abc2eeb0858c3406ba51d3b5e99ddf37d0b7',
    'infra/docker/prune-python-sqlite.sh': 'aae6e01db626a8eb12b91ef495a208180530d52558f13879d3b7783633c865bf',
    'infra/docker/verify-backend-runtime-profile.py': '18e55979aa80b67180550391c0a6527645486ece725a0df5f0ec8ffb6d9ff724',
    'infra/scripts/install-on-vm.sh': 'c3e5af88026689eafab1560c44b6ef4fecc6e641186892cf2a86b030b2ebafd8',
    'infra/scripts/verify-build55-pending-compatibility.py': '5278bf25710306115061ca71b05a4c22e188d021b98531685ddb00565b99acf2',
    'infra/scripts/verify-production-runtime-images.sh': 'ade81cf237c77d235d35d7e42541c72da4c3fd9ab786c78f4c51e0e1e2265641',
    'tests/test_backend_runtime_profile.py': '84557ed9e243f6b394fbd359096b84102b4692c8cfc0cd72b957f6d8f2f7ccf6',
    'tests/test_build55_pending_compatibility.py': 'ef3ca4c6f43249d0d90a0708b2c28f7fb3a9836440866b39c897141e2c1668b2',
    'tests/test_caddy_dependency_security.py': '1ec5a240fc6c9c1d91ed31d9cf527d413711b32eb378492744806efc3b2c119a',
    'tests/test_code26_physical_audit_lane.py': 'b99066ef391441f8a9d8064e03f2bc8c6902c293752d0489a87cc08d02bc558f',
    'tests/test_installer_firewall_idempotence.py': '429bcc1553a166dee0ad4e7c419e08de250ec66f2924317587a7f3bbb7e2deae',
    'tests/test_verified_pip_bootstrap.py': 'ba90e83ca4f27a4c0dc12f16cc6006121ec2484f91eb0c8afe1ae7b1f18aec3f',
}

REVIEWED_CODE30_4_BUILD65_SHA256 = {
    '.env.production.example': 'feb5b22176d5e260304c8f939c414d42dc9b41e7c7b60bf7b75c03fa90fd39c6',
    'README.md': 'cea41c8c4868b73997593bfad4546ad6d4a1586ac8b0138cb7e8820e5617b05c',
    'android-native/app/build.gradle.kts': 'e8c2f2f05261a0b9c75a2a3cd44b7b57ed93e1bf2935e64eac9f2b8e85e6f584',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '8314a925e888c4673ce941c935a6866fc695d1cadbe83d35c3b3426cde60b9ff',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': 'b964a19959d06ac0102106f829d9434e7106affb55565666192e49ab7f42cd41',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'd4c5f55df9c428caea241b62d77bba32ac962b519a383c1a8e1d6d4a80841178',
    'backend/app/__init__.py': '026437ab96ed99c5ef02f972fbdd034f4fbde1fe91c8972edf25ec6ebc4d7bd4',
    'backend/pyproject.toml': 'c81912dacff92b95a83a142a799df6314c6fc13e54a98c5c4e13c4a33156c2ac',
    'backend/tests/unit/test_release_contracts.py': 'fd884988b55e1e00e41d7eec156bc2b713a3d04963af8c2fb98bf21dd025a646',
    'backend/tests/unit/test_remote_assistance_contract.py': '7eff4116fd6aa8224a152ff469f7bcd356c42f7e51cb50c29476a72ca75c9277',
    'docker-compose.prod.yml': '91a4cf647a33bf8987e9fbd949ba66b31a8639a1466bad73b8c7bf352c8641b7',
    'docs/BUILD65_GUARDED_DEPLOYMENT.md': '01318148bee7debbbaecf0fdebbe7adeea3c1dc0615c1e1f5e5483b64f4387b3',
    'docs/V3_1_58_RELEASE_CANDIDATE.md': 'b626ade4f3a15fc38d94422df8caff5c65e6b41ae12dbe03bd19ad95bf743c80',
    'frontend/.env.example': 'ea16954f71d80f859b9841fb9918962625f843c9284dd1651933c6b2e3992822',
    'frontend/package-lock.json': '191a410e5f8ab189329228408596390b27409c8f34c2b16748c5b962ae0572fc',
    'frontend/package.json': '6a4a296bd71a9e5f634aa35ec9aab7a91e4031537cb4ef0525faaf065aa76d51',
    'infra/scripts/install-on-vm.sh': '24cbcac553f66490b9798c80470837247f12277aa189e45239b34298e7f96aaa',
    'infra/scripts/verify-build55-pending-compatibility.py': 'c4a3a6e26e45761f8af9c8be22e8370ac509e3441e02bc08daf91f0ae1fc1486',
    'infra/scripts/verify-production-runtime-images.sh': 'fcc3907ade8bb47b90ef522e5f8c7d03580e34ac148d179d5749093b224c0b5b',
    'tests/test_backend_runtime_profile.py': 'f71a022739a6c1eb2b314cec21aac546d50c4558a7f76f3abb4487d0d87f857e',
    'tests/test_build55_pending_compatibility.py': '86a67d3cb7f8cb399c971d8291ab9cb6b62dee0d99b7b55c339d6d336625d093',
    'tests/test_code26_physical_audit_lane.py': 'cf718862c3cc04d76978421913c084df2638bbbe6581f88327f6c6b2caf3ec63',
    'tests/test_verified_pip_bootstrap.py': 'f2ba21264516e14dea3bb7ce7408d88d74ad1581d2739cf344420957db8f8351',
}

REVIEWED_CODE30_4_BUILD66_SHA256 = {
    '.env.production.example': '1c4504d2c9464612b8bd4baea84b426b99dc6e9f3a79233201f317ed46a0f5ee',
    'README.md': '2b21b89c3741b7d2d8b18a13dd64c7297b2a2eae5c02decbce0832e9b1c2f08e',
    'android-native/app/build.gradle.kts': '09337e2d2831b5c446283e366670d28e2cd496e6be23272bb0d3ace9a399a55f',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/auth/WorkspaceLogoutStoreUiTest.kt': 'baef9f4060946479837fc71ec9ea366e72ddbd205999513c500fd48585232945',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/handover/AtomicHandoverIntentStoreUiTest.kt': 'da9404ab6d82556205a8030e85fe5f7e9292dbf845cc1f4bfc4287616fe92bd9',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/remote/RemoteAssistanceStoreDeviceTest.kt': '7d6946ca89055d84d58b160a7f755c1a87853e234e195cb20a252cc6a5101056',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/remote/RemoteDeviceIdentityStoreDeviceTest.kt': '16b3f727884ae2e08b216c47fab03400ef884d2e9aae29082dfee07ab2ce84ec',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/remote/RemotePendingCheckpointDeviceTest.kt': '3cdaee61fe6429073bea1a5f9135ef5fc7ef7c6af680f25d099c084a6f299b71',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/remote/RemoteAssistanceDeviceUiTest.kt': 'cbebb0b0d2e83cce78980eefe4cccb5b24951e961cc60d452c55eb12ff153cce',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/finance/FinanceRecoveryStoreUiTest.kt': '33f5eb9e4c9a9614746a0615b5665defb7c44e6a25322ba863a14515ffc0ef4f',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/settings/BugReportDeliveryRunnerTest.kt': '56cf41d2ab19b29c1f81cd47c730324dd45f360c9de6353100b3b64331e29e42',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceUiTest.kt': '47de41df9853a40242445edbe72bf9ef6bdf61e98259aa6ef421be5c477bafca',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePendingStoreUiTest.kt': '383ca6f921c512df3d09212d747065a85cd6c4d36e68bff9ee46089d18a52d70',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreenUiTest.kt': '20f37d2b6ec06d5a599773616d057cb966ccf59fea45a20ef94b547c75eeab18',
    'android-native/app/src/main/java/cloud/dcompany/erp/DCompanyApp.kt': 'c05342ead71207edbc55b3445f64ece050d921f5a9f625e175873b3b6af99c2e',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '3f548a704f28c6c0403929d58fd294c383ed7d63154cdff70affbbea04722574',
    'android-native/app/src/main/java/cloud/dcompany/erp/PersistedStartupState.kt': '66ecc0b6e48f475f9526b6d94976ebc03ee72aa8bc81791922f18d091e16c112',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt': '0067da564bff7ba3cfcd8f023d7fcc7c8f4beec00c89abbf84ada436e4c37992',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/ShiftCache.kt': 'b4cad088957245d96db6e62f6e257cb9de4d1b6b62bfa170d13c41a2ea9aa184',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/TokenStore.kt': '3889901a4f7dcf2aa6256c4599cedab43531915e7b52073c5a92c4fab97a1f2f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/DiagnosticOutbox.kt': 'ec35bb8a11356929116f672378d353ab227eb1460c25ecfab673b888f7e0e347',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/AcceptedTillReads.kt': '0449957ebf2f94d41dd0f361b11e440c8f2efdc7944fd3301972141651bc33a7',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/AtomicHandoverIntentStore.kt': '1694195f43a0349ead3db4c77d8ee99bf4a526711c776d67d7348006539f6f45',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/CallerOperations.kt': '64bfccfb46d4facd89afc589d72fd3ca053c9bf240d5046748aeeb0fc2ea5207',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverCoordinator.kt': '1943c478db0479728e72165ad08e7a526b6e88cd4125c72d7e3097596838c435',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverIntent.kt': 'c3aa73be24936c622c0adbe7feba2e4c9fcb9c6b6c76ec4963a0580df307375b',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverOperations.kt': '1f181d3dd959d1cbb4914b3b617c7ad7cac19bce6e5c9e22efc8f2163abe3712',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverStartupFence.kt': '3fa24f3f3a11649979f131f35836e5156828fbff1ede8e10d165efd2ed09235e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverStateApi.kt': 'e533ac1095ade8992f49e456a1d3ea17c8f0ad120fc0899670aeecbfcdaadb11',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/IdleCheckoutClaims.kt': 'fdd51f79d8a587c8bb05101288c1119705a845f41d6ee3ea0898a4492b22b94f',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/KnownJournalAttempt.kt': 'a5572cafc7c20a677916c8192f71b30d24b3ed217d78a2777a84c62992a972a9',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/LocalHandoverWork.kt': '274727cdc2e3fff02b19b933ba046494b22c44155c1bf82e2ac38955baee9922',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/OperationDispatch.kt': 'c589ec4129bf0e7609d2697df1994e02113baac81cb89aa29608f49c8f7f8267',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/OriginalHandoverDomains.kt': '4c5b4531a6b0943bbe46d20e250752414ea1a9237094c7d6648a27f0a53f26dd',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/OriginalOperationBinding.kt': 'e2813b36fc6d9999ed5ff9dbc51c1aa747bd581f2d6a408917542a103b1a3e30',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/OwnerSupportDelivery.kt': '65cc6ca9d0c6a2b38db66b1fc7fd8a58dda8a2f4763e47ba33d55ed03757d927',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/TillHandoverTransport.kt': '2868877370859db2d875e2476351569edad44f7f6a0e5cb2a8b2d5cfc6b44043',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/TillPreparationTrace.kt': '6686d5cd12bdd5f02f44dc66dd0e61602322a8a243e812bb85d49a0665a2b35a',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/WorkspaceExit.kt': 'cb184d5d4da0018071e7ed3913b5f9ee595205a1f9a952d81ecfcb8212861ba4',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/WorkspaceSelector.kt': 'e72aac715fbd6003c0a50a9188949282506747b94ef6b3e1e70b9fd54caa10c2',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/AnonymousPasswordRecoveryApi.kt': 'ebff0d879dc556a7df3011035b5c0d04506dd6593e6c8c3261502abff2badd41',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ApiClient.kt': '39568a2dd804ff76dbfa35f34bdb2c2a123815adbaaf6bf475e9d56fcb2c5bb4',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteActionTargets.kt': '795927d5156a3251ae3dab73ea2e58fa0de0493e46dada9f4d08e80a0080746c',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteAssistanceApi.kt': '81ce325a18ff84671c46d1b01c0de772dff098048999f8383fa9a77e42a53605',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteAssistanceCoordinator.kt': '7d999982607ea157412ceaf554aec230e254a5e7c1a0a696d03fe8ef4ba9be5e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteAssistanceNotification.kt': '5f264de8bd7df83cebbbfdb6dc26defca6034d5992b872d8ea50f42c8cda6cd8',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteAssistanceStore.kt': '8ddab8d5d618f609a29b5d2bf5e5fe21a6681a24b7729ec6fb0a25dd6a3af710',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteDeviceIdentityStore.kt': '064afb0de2aeec8fe021a7b495fcb5b168e72679a1e13750487a7217fc609fb0',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteEnrollmentAttempt.kt': '2e49c42a30fbce8b6dea3ff5c5af455212a05e8bcae3c203b24ac39566e02b13',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteJobSlot.kt': 'e5d67388a231b7ac2fca98f4b2417315aa89d602a06533a3f828f3bb567656c3',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteLocalSharingGuard.kt': '99fc66e1ada0307357c507ca1f0f0289a643b9c5e1dab902f68f8e29883942a0',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteOriginalCommit.kt': 'ec2a39cefaa16bbe902afe54d9e8db0d0f82391ed149e6293dfc8339ad240185',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemotePendingRecovery.kt': '674821c8441d9113207b7b0b8383d2b1ddfe54fec5dc9be800c81361c5229677',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteUiCommandGateway.kt': 'cc2fa6ada0c76533270cd488bbeb96e3b86285ea0bd242e4e1f35db984219b8c',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/OriginalSyncWorkerJoin.kt': '515652a8def7a7b679c1a89e9a739b5880e1f3a4732e585797dd038d1caeee41',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/RealtimeClient.kt': '3b705267db067e1af80db63e287a4fa44e0545a8053ac21e41c0f889f5aba34d',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': 'cdedad5de53e2a7135a6e9c4307cf283f43e9c32dbc121f7a2fc9a97cb70b834',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/update/UpdateTelemetry.kt': 'e59996b0a0106a5b0c183fdfb5b5b71a6f685f3b44c3247b672bef70c100736b',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': '5faf312bb1f1d58cc5a8d1d05914a99c6b26ddd881e971acda780c8467fadd23',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt': '57b1f81aa7e674572031c70a68b337c0f1e630a2decbf19557324fccec6a0973',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/TerminalReassignmentPolicy.kt': '28cfc2fec8da1848a9d6152d1c8fe2e7af1bfb9c62d20dd3bf6a7701b70c9675',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/TillTakeoverUi.kt': '5e12d726506ed2c74e2571b7abb7934a423c4e74f7c4ea8e9cc0d3ab164b5431',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PricingUnlockDialog.kt': '1beffba23fa20aa44cde043c204285bc930d19e9a1cf51aa25446ee8eabf084b',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/remote/RemoteAssistanceUi.kt': '5e4ff235f8b4824d8391c329eaef6c31503b81dd8d34018d48b05dda3d189a20',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PasswordRecoveryViewModel.kt': '5879434b1d9f9147494aa3ef42c231fcedc64ff3d1984bf167cf58dcc933a48e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '6f18f1b2d6efc7bfaf24acb4402d7e9dbc22610d0a013f83cfec6da2ac64bd3c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlViewModel.kt': '751d3213594c39ac0fa1ba14c3aeeeef95ee0905cd1e5cf85d4987941805b7a0',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/audit/AuditLogViewModel.kt': 'ff1f9019fcc46ac017cf63047d7509978473447d0c5f0d357d199c4bc5bc5a52',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersViewModel.kt': 'f495b93c569cb8bcaa3a408e8b0e5262af06bdaf11ab558d607c029ff3b3b73a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/events/EventsViewModel.kt': 'b09ebaacc1e764cc2162d6645450b314a85b1a22f4e402ef18f1a4d7dd28d643',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceOnlineWrites.kt': '6672325de5d73045f79540ac1a49879c99792e872baa8b39029f6c29b0f2db02',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceViewModel.kt': 'f070c6d3019a5702dfbed7d2bc7ab2bc6f109accd276e064cf69ce64e9b4c362',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/TenderWorkspaceViewModel.kt': 'ef06e6620e60005eee48721478b80cd0b9c1c4027eb50f1f590054c252cf0105',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': '55048a1d9171f7c8f2b78ffe532f005404356d44a41a4566abb97e66cbf2f3b7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/inventory/InventoryViewModel.kt': 'c1ee9eadb71053edab6e517fa73e75bffee86578b663cfa6665b8d6f9b1d52a7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/kitchen/KitchenViewModel.kt': '430fd2c408f67a94a4f1e1fc81c1b0e35846facec16f268847964efd41f238e0',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/memberships/MembershipsViewModel.kt': '5be4f667c8398937bb99c72facc318089c69b07780e791a9cbf4ca67a5cea50c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/menu/MenuViewModel.kt': 'cbd8c2456590fd5a7f5ff440a998d1582cf662c358d9adb21fbb73efed05ffab',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reservations/ReservationsViewModel.kt': 'ed395c7692bd5fcc433a196a4a09440768e8e07e91251236661a2425ecd6bdf1',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/AndroidUpdatePolicy.kt': '4edaf36e854a6383c265a48dbc0a6928eaa6d48f173882c40ff7334b0da9abc7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportDialog.kt': '5e51ec8656c539fd3443f3093473e4f24b845fd4e95dbe4ccec34a196ec69f8d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportOutbox.kt': '9bba7f93ad46735ef1672d9c828ecb3f37a5f0172b2aba4c9f770587fa53c6fb',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportOwnerHistory.kt': '69e4821198025c620247fabaef832ac6c8aecdb6b40321fe7a677233fbddd12d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportViewModel.kt': 'df65549378e974cee09051541fbb135c5bedb39e515ed410832b7488d99a7041',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsViewModel.kt': 'e0739ca6300878e2b03cdc962665c89a44c9ec48c7d39c043ed133c660c8a8e8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': 'da40e5b25f0655e29fc2235fdc716350b3edf314a85ca7711c2a8f825b9a998f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt': 'a7d1e33f9bdf739b884750bccd2090f2c4fe072047cc665bd1659986b232b0ba',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffScreen.kt': '13d1c5aa395f40c15bd94b34bdbf636643bc7ba08b0494d8d50299f5d605156e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffViewModel.kt': 'b7b31a992c54f9ef08927d6fa88af9b1fef49c49e0ab5d08ee48b91a0ddf848f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/AttendanceCards.kt': 'ac6074d8425c19fee00776282abf2fd5d0eb25ed9226ea8270df618dd9adc74c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceApi.kt': 'ca67148e29ae87385708a1b26d8631fe59aa24ec1be22fff9ec17365a3b08aba',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceCard.kt': '6532863fce55b4c8b29c525756b29867f75c46b66c9dee8ddf9121a530e2004f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceController.kt': '2168d097959f5f447323d517374999ce83acdf16746e3db254eefa21f8ba5105',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeApi.kt': '898e2ae309f4e5ce8a638b34e8362cf0481a3d5e41fdfc565f7e211409884eea',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeController.kt': '44bf281afcfa4d9e1f9ad0a5e4bb004bdf696becdba4c7a7e5b29942cbce8b4e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePendingStore.kt': '09fdd326c30994d105fb7efd3f96efb3488fc751eb2e6b38358f6979d9a07f99',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePolicy.kt': 'f3e9db6700e22440187ce6396bf81549c9a87e5aacb15d3f93924343683d2851',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreen.kt': '965d8307dac57f86a77d93fc69badd49a243cf8a0c516fd5d7ff8185b3a336cf',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeViewModel.kt': '7615b431f0a4042dda9cfcfa8da39b3898197a7da055e153044f4d9f61c56f58',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/tables/TablesViewModel.kt': 'c401ac6a32a108ede2673d4faabea9c770ebc47e5d020e317e3841b1d1d1cf97',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'e0aadef5e25811e2daa880c5918066fc17aac2e93c5685afcf38824b0d2a5b85',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/auth/CacheScopeTest.kt': '3004e76a94ed6fe2b90a3e61796fb16fac1f93724da8dfc0827413c1097048d4',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/CallerOperationsTest.kt': 'c1d75935bd3683471833001cd432993caab3e4f161968b1ea1f6d36be4f7ee44',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverAttemptLinkageTest.kt': '3dbb3a93dd36a7e7c8fb688d59bdbede14c0e814bb00a00cbd65a90cb28ec5ac',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverCoordinatorTest.kt': 'f33b7fefa8e1e7970b8c4abc3f7c193f9796c52b49445bb89e2155b2a74a8f33',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverObservationTest.kt': 'dea8467cedd82a08401eb1e07ccbd5c594104f51cf526fbe3f3ada918420397c',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverOperationsTest.kt': '3964b0a5e89fd135e703097e740c24911b9673a8edf910b55e1062ff3461959e',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverPreparationTest.kt': 'ba0f2538f20255187a77a39ae6f2957580f90ae5f6fdb1f37e451601c46a6476',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverStartupFenceTest.kt': '5f21325f695e354469f1ed59e7f431f9e2119b2fb78f58bd751b7b6f8fe6164b',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/KnownJournalAttemptTest.kt': 'a4448f6f3419742dbe08fec1281587df27eb3294ff1076f69f84d7a5d6910c48',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OperationDispatchTest.kt': 'dc2e6c00fafa40a5273798949d295e19e0d31bded3a6053972c4a90973388757',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OperationScopeTest.kt': '28a66547ef266395fa872b1cfabb5e4bb3ea8cfc4e1e0639a610440db002a8a3',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OriginalHandoverDomainsTest.kt': '0b8b0a7e26a7987fe3d086fef5f5b1fc0d946f3c08d44be05b631e5140e5b06d',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OriginalOperationRoomFenceTest.kt': '41094f31c38310edad00ef678fe47b34a3f39a6f964ed1a954f1fec1b244c5e5',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OwnerSupportDeliveryTest.kt': '05c5105c829e1ca70d0c9425bc2089179a40cad6357094e48a83e1518044445b',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/PriorMutationUncertaintyTest.kt': 'b99c737d0994dd979e72cc25a1c0c4a1b47bd620435852d7b3d5a6e3e78b8c69',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/RemoteHeartbeatLifetimeTest.kt': '6d6d7d55ff3ed39804230708cf0e8e5febfca5adcfd811491549b7a52ec875aa',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/StandaloneOperationCaller.kt': 'e7cef037d40e3efcb5c9ac3840e8031a7dd2d9b60bd73d96e1781d3c0f56db0e',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/TillHandoverTransportTest.kt': '4eb88297644d74149a919a23f4f9fdb19cd60537e3f59c1fbf6871a470eec75b',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/WorkspaceExitTest.kt': '0b18666d4a3bf2f3b56b118b1d321a15a8e3662b45f11af1f4f4317f6f2ab4f5',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/WorkspaceSelectorTest.kt': 'ed17e58a2118a54bc612a9cabd89c5efd8988bc49ffb5f89020f28742e0ff67d',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteActionTargetsTest.kt': '52f6b66dbeea9ff01d2af60acca11f2bfb1bf9c0e536081f6d54d777300377e3',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteAssistanceApiContractTest.kt': 'bba6b2d4c69c3448dc524c343a9af53dadbc9860fccc5e44b1d552a04757e4f7',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteAssistanceSecurityContractTest.kt': 'aff84f8358e9d9baa709a1c51f1a68a8238f161ce3b0d7bc37e5fa9d4acdf7e2',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteEnrollmentAttemptTest.kt': '09f4add322221680df1a19207f214afa930861b77936c9560685d5cb2e692840',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteEnrollmentTransportTest.kt': 'c17397f5903597cac6712302fe3fb30427f6472119c1df7b6277a31dbf3f7048',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteHandoverReadinessTest.kt': '18f5827d622ad105ac8f673c3cf27bc24465ad2abc054b5f7d5cb9fb3ec1b115',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteIdentityCheckpointTest.kt': '4d971e167cfe1dcfe60b6b9b20c219ad0a06ad54fa44e8d068cee5c6464db233',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteJobSlotTest.kt': '1a86f712ef4db42fb044ef3481e2e66e446ad14b5a77d1682c8d673a4862f8c5',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteLocalSharingGuardTest.kt': '3c114a95f4f9a6c59c2a75d6612090ce3fc3ae83de202ab646578662b2969a8f',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemotePendingRecoveryTest.kt': '890a2256a06e1d685904dd07842f549a484fb8ebcb85f666b408bca97cb535d4',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemotePendingStoreDurabilityTest.kt': '478551e7bf570f3d61c854014e16d18674177bb2041c838aaf40d17449a71fea',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteSharingLockOrderTest.kt': '464b4a946a82a3c114780fff4aeced5fc1575e660352778e21297219bf0e373b',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteUiCommandGatewayTest.kt': '7188f6c2a1438778df91a7c8e861fa3ef6346f73f0a39b9d78f9bee8899e7f07',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/OriginalSyncWorkerJoinTest.kt': 'e4aabde85ee777eea52b4327fd4e3006ebab9792af7abd03d585297324c50bfd',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/RegisteredSessionWorkerTest.kt': 'd63da79ebae979893d4d1fa0d85bb77264b7663ab4efae489a133eff488b2e86',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/SyncWorkerAdmissionTest.kt': '9b36ca5af058b3e7a21b65b22dabb63f9eb02038f3321037516c029293c89ca0',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/StaffNavigationCaptionTest.kt': '2070c507620a960d8757dc34455ffa0add723feca7361a3f938de7043279e7e7',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/TerminalReassignmentPolicyTest.kt': '5b8290e034d640916d9095a0484a58ec61156c653ff5dfb67d2cf9ccf9585d25',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/TerminalReassignmentResumeTest.kt': '8f44b83d687dc2c483cae84a31039c108bc1d818067640a7fc18855ef5a6f52f',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/audit/AuditSnapshotStateTest.kt': '4ff4afbd6758111631a59e8f61e354171980d0f078c86192f4ef5a0d74e69d3f',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinanceRetainedExecutorTest.kt': 'ca59668fcc3f6268ad3a2e5b56c28f56ce0fd097083cb1a134869184221dfd83',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/FinanceSingleAttemptTransportTest.kt': '94fe52e1681caddc11a0abf97132e655d91b7d5cc3c0a50a903eae2448085ebf',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/finance/TenderWorkspaceStateTest.kt': 'a821fe2c152e8581cf9a17714cb5dbf999860d51b7fe1de5b4e81f04f7355ce3',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/AndroidUpdatePolicyViewModelTest.kt': '781fea51e5e2197958f74d431a945c9937e1ff09436e695a48f4e6d83d5b8fc3',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/BugReportOwnerHistoryTest.kt': 'ce17c82cfa79b32efd7a801d480e5f32ed4ed786e3fd5f93ff5a5b27916b512f',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/settings/BugReportViewModelTest.kt': '61588f548e7a3b7d08cc4039d36a6e92e6f4e64435394635fa11224d93dc187e',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/AttendanceCardsApiTest.kt': '90ca328b963d381f9760a820123959487b07d3437bc1934bd9754ebb4e87cbb5',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/AttendanceCardsTest.kt': 'd64702e598e7d8a2e4725f37ff3ffd6e39f640306aa1fe9f69175d78764c5206',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceApiTest.kt': '6f04f17893ae0668a2fdf413e4d3cd0d89b153232506760336c2e56ebed81c30',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceControllerTest.kt': 'a4e6610fbc19d6a7499ff139ca689a3e4e8a9fa34e73eee885438a427fcef2fe',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeControllerTest.kt': '39f568148c04e2be141be171af2234ff39c9e4414b2bc733b7f4e875294f5a7a',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeHistoryReadinessTest.kt': 'd6b5c687945ce004c65c087c4af1a740cee58957ce19368d1e79d77d7ddeb494',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeWireFenceTest.kt': 'b362d287f561f6083b91ee91dc92159217582e3f1df1fdd6a4c55d225ffc7049',
    'backend/alembic/versions/0095_shift_operator_handovers.py': '80c40a150a23969c04814c89344908a143f9480bffe73db24d7b93b699a85fee',
    'backend/app/__init__.py': '80889895a3a3283e8d27d2f85ea3d6d3d49ae2ea8649578fe6152f213be722d0',
    'backend/app/api/v1/auth/router.py': '5e900e44875044d54cd7401715ea238ca6321f4a7ce5141e2a987fa64b075be5',
    'backend/app/api/v1/gaming/router.py': '4ab18b60c82d8f13f32cca6ee4c28cebd2eb0cf9b9a618a09682ad2b46e7d86e',
    'backend/app/api/v1/pos/operator_handover.py': '72a0e54a1c5ff621ddb7fff0b04e54e8b682525f31bf10fcfc881b4860f5c8c1',
    'backend/app/api/v1/remote_assistance/router.py': '3054e440d724b4e2cd72416fbc12e72358200d2e46fa771d5c2a3bd424f209d6',
    'backend/app/api/v1/router.py': '0ca0f560481fc5e154a99149b4412ede88f27a5bfca67606da157c575da9d22d',
    'backend/app/api/v1/staff/attendance_cards.py': '8802295970e93b914cdb5c089f833b5f2d2b51f8217bc5d9af076df4833fba23',
    'backend/app/api/v1/staff/shared_attendance.py': 'f34bd4dd59f42827b6c7bd830d312672c87911f79a0ccdfeecd23052acf6ad44',
    'backend/app/api/v1/staff/work_time.py': '0d0f42154a86cffbdab13827e1ea13eb1434c5cd4165460c59a05eeae7f24843',
    'backend/app/core/permissions.py': '308e96834345901f3850bd751af62e739dccea4908848b7dfa157b103c601301',
    'backend/app/models/__init__.py': '7f12ddfa88660a132737707adc90690655f6f72d707a99e65d153359b4ed73d8',
    'backend/app/models/pos.py': '3e16648ef94530fc589d2696c2682dd9d45b8f2262f795e9412613fa99f77486',
    'backend/app/models/shift_operator.py': 'f845e3d578cfc63712255c214441bc54fcb834d8b4ca7e45602ddc6fffa06b9b',
    'backend/app/services/audit/recorder.py': '7cb58ace507e41428fb18e04794f439fb62a6a7b03d31ab2f6960dce3b725c32',
    'backend/app/services/auth/credentials.py': '74088a392a3c2a47e4abbb2b9a381f4bedaa8f3409b8567b1ee57f61eaf905ba',
    'backend/pyproject.toml': '7bc8936065d76484ea426ebe8e2e991bdd9b41ae0716d8424decce9743806769',
    'backend/tests/integration/test_build51_history_bridge.py': 'a04a4f279b405e900bb47610d1d9469338842e54d22cecb4b513820ff6c36fdd',
    'backend/tests/integration/test_build55_transition_state_query.py': '2afb1ac02a5238f6659687c00055e42ede54f1d787c3338d193f8125fa212d57',
    'backend/tests/integration/test_gaming_handover_void.py': '00299bd7cf3cb542a5a7a7e42f02c43f43f7cb5c024a3c82e787fd19cffcdb56',
    'backend/tests/integration/test_gaming_pause_lifecycle.py': '105b794e268d7c99a3f58432b62b4ddd7e5a60d6a1fbf1a09ccbb002bd2e995d',
    'backend/tests/integration/test_gaming_session_addons.py': '2b5544211f1afe50dde1f2c7a3b271b728e981aa2e639858fdb521b9aaea8d93',
    'backend/tests/integration/test_remote_device_terminal_status.py': 'b9bd10d263c77e3f28107db2cc1a985fac37fe38b2159fc96f439e136e9bceaf',
    'backend/tests/integration/test_shared_terminal_attendance.py': 'e69e7d161f2f672a06a89be5ee35cccaeb7f0897e86e37c6e8c781d0ff471590',
    'backend/tests/integration/test_shift_operator_handover.py': '61da2fc2b8578594a31246dca599d09501025a565b49153be03803e8dc73913a',
    'backend/tests/integration/test_staff_attendance_cards.py': 'f5c70c680dd783fe007ca9281e0986cdeac69fcb1c0f3c98767acdd971cd1d48',
    'backend/tests/integration/test_staff_work_time_api.py': '230d25adfd68c70d8fb3aac13e42f791bb3551aee459bc8d024b265305037f38',
    'backend/tests/unit/test_gaming_reconciliation.py': 'fcdbe7549cadea48bbf7f4911661c5dbf20d77956708e85c5fbafcf1e9a39e0f',
    'backend/tests/unit/test_gaming_void_policy.py': '9b23ce8a8e750e991c3f9c9073b29d6bf9208aec88b0b6cee26f39c6054fc0eb',
    'backend/tests/unit/test_operational_route_integrity.py': 'df15c2a72faae374e256939387fc6fb4ad936f40f113097a1864e3f695340d57',
    'backend/tests/unit/test_operator_recovery_permissions.py': 'ee9fe13712a9dd3f3f2c057850fdfca228cbd88ffb24dabe3e632b6c07bd5868',
    'backend/tests/unit/test_permissions.py': '5f17462503e4233eab090bdbbf9748f32e4955e51094c4b1daf6e1ca3f12ef2b',
    'backend/tests/unit/test_release_contracts.py': '0390f4967d49d4469d1022745490e128efe71593c2f7ae64378d6c5382c5978f',
    'backend/tests/unit/test_remote_assistance_contract.py': '85e9dbd816d22c193d9d836f8ff8dadf718e930f721be2831303f13e189dd51d',
    'backend/tests/unit/test_shared_attendance.py': 'ada2ca29fff4313fbb87b57598948832522f679b8441243e3ad1dc04d7c4d444',
    'docker-compose.prod.yml': '310f2b72f00a16f5988b364728e96b1d8cd394ab0477365be296a82ade2d2b9e',
    'docs/BUILD66_GUARDED_DEPLOYMENT.md': '48284ad96a9386b1d4fca935981e526828be2e6f7488bf10527e51b9aaa7968d',
    'docs/V3_1_59_RELEASE_CANDIDATE.md': 'd38d1308711d42a559d8e23bb020165f78f526c48c728b9fa0f7a0f3a49aeb6f',
    'frontend/.env.example': 'ac22b23cd782c1cffa6d7d962ea29d04ddbb00b57a7b66c628c1c4ecc0a8a4a1',
    'frontend/package-lock.json': '7135f2ec2e98824dfd0cfdeeecf3241d3e6e1cc9a630652356635bfbdcaee365',
    'frontend/package.json': 'fe208bd05e3dd7d847e4a9c58324c14b4bc70c3b26b7ce1a8368bab66dc7f3e6',
    'frontend/src/app/App.tsx': 'c5f07ee359bbaf9f253ebdd83a664e26c804e3340bb346e1dda62d1c8dd4b952',
    'frontend/src/lib/operator-recovery-api.test.ts': 'd79da6830aa5bb7c787f87848c3406e202924a0be8b0156576c5de7b07e1c0c8',
    'frontend/src/lib/operator-recovery-api.ts': 'a2617662d5ce975299613c7ddbaf7681d6345a6bd593e3c7dd356fcec3138361',
    'frontend/src/lib/staff-time-api.test.ts': '9b77472c1315501c9f77ed45515755cc32000a4adea1a16e6598e6e6c1894053',
    'frontend/src/lib/staff-time-api.ts': '32eaf8ab8fa6bad42339146cba66235e842b02e030d2df9b58ee50d77f2f84ac',
    'frontend/src/modules/pos/OperatorRecoveryScreen.tsx': '367544f39747ead46b9eed039f6bc0c8925f1efc121d1b414e391aa812de1d9a',
    'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '2f3a0720a608c655fd8d69e99a82e80326d6d93c33a85da739d5b7907990a35e',
    'frontend/src/modules/staff/StaffTimeScreen.test.tsx': '9fab693cd1c2851f46c0e82d7b6ccc64626c42fd65b035896a9f8499de3f8443',
    'frontend/src/modules/staff/StaffTimeScreen.tsx': '84b0660dcc2df55a5be0850477b2c07a7dbb212d0daa7e7dbcc998119f52f79b',
    'frontend/src/modules/staff/attendance-cards.test.ts': '40cb84b4833b611e5c8243859d670cd246ffdc8f80d2aedd4ec693528536e927',
    'frontend/src/modules/staff/attendance-cards.ts': '0da3cd8e23b8fca876453c2c3c7a500839f263557577ebc3e2295f8e3cf8ff1b',
    'infra/docker/verify-backend-runtime-profile.py': '161be5940e67050007ebfe6e5185f9d53adea8139d580bbee4f2914ae63adc6a',
    'infra/scripts/install-on-vm.sh': 'd4a54cc02e479b2609d6693cdb1d6afdcb9e8876e34909ad5676c027610c259c',
    'infra/scripts/verify-build55-authenticated-acceptance.py': '5dc03888d4cf5884d857ff0ed5aeeb6b237bdcaf8225a8443aa1e45d35df8901',
    'infra/scripts/verify-build66-shift-projection.sql': 'f0e71e1dc557df740d1ae06aa1b9ba40eea63038c82ba54787fd44b10c9fc4f7',
    'infra/scripts/verify-build66-transition.py': '141296169f0a15886b45195f62af85eab0b55e54119b29dde5d2f26c8a214d87',
    'infra/scripts/verify-production-runtime-images.sh': 'c8857bb365176c2ded6c0b4ec01f415eab078ded8f5a16a49e72da6b02af4912',
    'tests/test_backend_runtime_profile.py': 'e9dd8cc91e7c32a8e55b70a4a060b3873292d589835313d106ab700d58ef945f',
    'tests/test_build55_authenticated_acceptance.py': '4cbb38e154cd085cdf656ca7ac50bf9c4dfc6b574492fa2ef2b1cc76c356ba6c',
    'tests/test_build55_pending_compatibility.py': '0eb973ad6ff93cb66d85ccfe3e9b665f0cfbff6fba6d7299a5746c4032f5a5c9',
    'tests/test_build66_transition.py': 'edd7fe9eed360d8f106f9d75a99fc0a128d81fa2228b12bda364d8cf14ec4c0f',
    'tests/test_code26_physical_audit_lane.py': 'c1b74fa137b580a6fcbfc1de9adf9ccaf743213d128cb9f17a4155ee1607ee51',
    'tests/test_verified_pip_bootstrap.py': '34ba32ba469521f3f699ed24bb80f8c7340751f73bcdc3900e727be55262761f',
}

REVIEWED_CODE30_4_BUILD67_SHA256 = {
    '.env.production.example': '5c750d09f3b93a891349eb4bf20146faa0194ea128a2c74e0d89e7ece0c12edd',
    'README.md': 'e5a1187196bfbc4e6f6e26f5715ab9333e0ba3d038c0f611d7507619bcb9dbcd',
    'android-native/app/build.gradle.kts': 'bd7ae7ac707316cd2c77aee7ab4b1757eb533ff6c940bb3aa30a675ec17d964a',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '14e80fa61310e4c4458220494d40ac9dad2188ac661e4a00e3c580d41cbd9695',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverOperations.kt': '7ebaca5be33b388e425d9a25875574fe870ae85c218ce0f49400f7621021fe6e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': '09279a1a87969c587d01d921bb963e09c5599598c5077914aa04039c17804fb1',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt': '9bb9cd228c24af1361a217f1f8e6b796ce2238bc53a74bf364e3a75e1521709b',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '70f02b9413d5f624b32d790e3d2dc33a9660720620bdf581eb0fb0d2f9bbc4cc',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '36982a758554c910155e974a8ff3de822e550cc9cbde2bbc8194ce3af37dba5c',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '0f8722f5bb13e2b1c1c6adad913890381b66ac314f470c6e3d74e6b1f1e52822',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverOperationsTest.kt': 'f0b2ead734eefad5787ab8f0e2c248540c6f257b985274dd4eee71099ea2503e',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/SyncResourceLockCoverageTest.kt': '28c5ece7a6afcc2764445f35318f277f9168c3c8bcab12fbf23e6107c88dc293',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/SessionLoginErrorTest.kt': '79d3b3914eba36b70d222ec7e7aea5aed93e0199cae22c180c07f6aed3cd7956',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLeaseFeedbackContractTest.kt': '40663bac363aed43a7db69baf78291e80e8e9961f03f2014424d221730574999',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosHeldOrderReviewTest.kt': '5fc1466020a49e05a6a4f836ed688eccd0a9d45bd8cef54bb35c194e7419fd73',
    'backend/app/__init__.py': 'd752e77b85e4c20d9483c50588dfc3fc70602a84ca53e9ad7816a8b2eb1201a2',
    'backend/pyproject.toml': 'cfba5e18456685e723557e69eb48d6f0ec1c61b91d7d3341375ab26b4b7c2f6e',
    'backend/tests/unit/test_release_contracts.py': '8ade6bf4c57c28320fe56d1e60338f308d9ce91d6687b0484d8d18b6fc775024',
    'backend/tests/unit/test_remote_assistance_contract.py': '599ac18f9d480f5749f23aef9c05b3803328d2250bd2820ecd3f9d15b05c023e',
    'docker-compose.prod.yml': '4eaade44e457a3e476ef28917e8e446c4061e9dfbf16744096f86fce9f49ddf5',
    'docs/V3_1_60_RELEASE_CANDIDATE.md': '9b7e0b7914d54a88302aaf266de1bf6d342c55914da9e2a125fbecee311e9aad',
    'frontend/.env.example': 'e787a35dd0efc72230ed260a82d1fc254a9c0e2827526b6f4a0dc7fd13bdd178',
    'frontend/package-lock.json': 'eb2fa1f69ea592f71a36ad5dbebcc0968f5f65b09ec9bf7587907afbc275694b',
    'frontend/package.json': 'fb2a46203d92a3497e4d0b344e09f01db3aefcf50675ac5e8ec92ed24cb565c8',
    'infra/docker/verify-backend-runtime-profile.py': '53361397e862cdb1a206b9528e3a3acff4515985b19cf2c5aadf9a5c65bb6103',
    'infra/scripts/install-on-vm.sh': '8c01a41abca6630ff98b3abc15f68f7494ac46a78e64a2dea00af98052ffdea4',
    'infra/scripts/verify-build66-transition.py': '76089264e4a6435426333186d835f0fadd639f587964dfa68ebdc17459cd5831',
    'infra/scripts/verify-production-runtime-images.sh': 'fa4e8f74bcd78c1465aef3b4907eb770e08b3839bcbb47b7c539745c15e265b3',
    'tests/test_backend_runtime_profile.py': '3c89b8ce57e6bfc391ed8934f2c06f0496653db0398df8c543aff38ca699fae1',
    'tests/test_build55_pending_compatibility.py': '788697148b89780714da0481fc7cce134f18180d95da7dd882e75a9dd2f172a9',
    'tests/test_build66_transition.py': '94f30752ee36905df6017a61cef37af3ab1b37a0422a9067a7a00de41a438f56',
    'tests/test_code26_physical_audit_lane.py': '30b58c02a13dbdfb45029d573294a5df731284db309504bf7475170b8031fcfb',
    'tests/test_code26_shared_refresh_wiring.py': 'a7777c18de5e5004c64841e521df3f57b7b7230220a49741fe24f1d8f1e172d3',
    'tests/test_verified_pip_bootstrap.py': 'a440e057875a8e3f61ab06eb7650d39567bc72376364c1a98b0f2db62e8c839e',
}

REVIEWED_CODE30_4_BUILD68_SHA256 = {
    '.env.production.example': 'd486aa7c9528978291bb874a8aefc663550cfe4d246a2ad03cf914f33c66c0cd',
    '.github/workflows/ci.yml': '8c1491c9a09af72bd89bd740153d06d158af580a183551c8788fdee0532d1132',
    '.github/workflows/release.yml': 'a59669ae08ebd1f227fbff6b0cc12ea7db2a305a8b69cbb70468eb1368b30b85',
    'README.md': 'f35f7a184258d33fdfa28caa504d8cf58aea68f5350b444c8bbc4cfd92a44668',
    'android-native/app/build.gradle.kts': '70612fe0bc43d65c6c71dd2be58897f208ae0ae557da462630f4133ef458aa87',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '82479ca778ab062ccc30e3aad62857a8e9619b902e10cf5fb0fdd090e422514f',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '393a4804d5fa766f3997b778f19232faf74de759f2d3e0d8544b83d922292090',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/DirectOrderPublishContractTest.kt': 'a167188c514123c6c120862f9905cf70126de58785ad62edd93be3f816df2aa5',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/FreshLoginHandoffTest.kt': 'a799e4f6b7159dbba4819dc23bec0a8b37c02b6d6db7ead15f5de543e364792b',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLeaseFeedbackContractTest.kt': '2a36c79e3b9d047115efab6c4ea527549ea396dc82365e382107b4316d206f4d',
    'backend/app/__init__.py': 'b765b6ce1a30aa323547b91c260cf51e6c74941a8b8c998f9751c8ee6219c8cd',
    'backend/pyproject.toml': '46efc0118ca251dd70d3242444c13f5588459e0a36308ee60d2efe81637ffed5',
    'backend/tests/unit/test_release_contracts.py': 'be1566c320b2da140cab40cfc0b41366d1473a86bb68b3361cebb538563d0e5d',
    'backend/tests/unit/test_remote_assistance_contract.py': '371062286d28fda55ce978101f856ddc4efb260d6d8c890c9b72200b041dea1d',
    'docker-compose.prod.yml': 'a34b74d1fc9b11cadadd2673aa11dfbe52823a95fa7cc1d357a774c2178b7dc1',
    'docs/V3_1_61_RELEASE_CANDIDATE.md': '40fc24de8bb3eaa9dc19d95ea2b5ab8dd3c428916a9acf92dd555ce39ffb867b',
    'frontend/.env.example': '1b4a2741ac17b6d83ec7fded366bbe2105a9343ee0fc491a21d0ba217e4965ff',
    'frontend/package-lock.json': '04069f3bcd505a126892989cbe51eef00a6cef782444f07690d0a084cba175e9',
    'frontend/package.json': '13bc4355baea0fb7780f5309c59d596d06aad244b77bdf32fe5f9d85af036522',
    'infra/docker/caddy-build/go.mod': '56e9e63be818a205bb4a80f8513a43a8c516588519e67a44a7fa35ede87ee13e',
    'infra/docker/caddy-build/go.sum': '90b4209652f489837d88c617ec110e4a214d60c3f875693fa840be38929b03f1',
    'infra/docker/caddy.Dockerfile': '1be4f2d0b587300467846c3d17be3050066c2eb7d75d74bc861050eafa9aba49',
    'infra/docker/verify-backend-runtime-profile.py': 'fba8d33340e736abd76dfc97c3a92adbdc83cca4a426bccd60fe35b36d8f3e7b',
    'infra/scripts/install-on-vm.sh': '89c3df6a4db8dcfc4e6fe7b33a9983ebdd32522e64f75349f3ab2186f2ffd7ad',
    'infra/scripts/verify-build66-transition.py': '7fe31b43f69c8186f048badfd724620e00458b17bdd9769b6f1d95f2ed2f6522',
    'infra/scripts/verify-production-runtime-images.sh': '0222002c3c89b6afaf1545175e6e94af95e12a807b82cd192f44be51150d7ed2',
    'tests/test_backend_runtime_profile.py': '690ea1cd8b75d872ccc7f4b18db2e9efec74ebda9784bd91c72d76e29b29ce3c',
    'tests/test_build55_pending_compatibility.py': '97995f079cee10588d6b18978120b1e1d9f2a01fbdf7c16796b12a786d4db48b',
    'tests/test_build66_transition.py': '3db046912d3cdd30789b87ac724f5de835dc85840c257ad7814530b837b2dfc9',
    'tests/test_caddy_dependency_security.py': '51648f7ed169d816a87108cd89cdd7a0d651c00c574b3a0a82b3a40ff387c916',
    'tests/test_code26_physical_audit_lane.py': '8d5bde8becf17b6ec639dd7018cd96e684f7825db147b9d562b3a0ec6c3618b2',
    'tests/test_verified_pip_bootstrap.py': 'c274148e026c0b86eaad4bbf333c838921b9e66b971c307604039b0d442faa91',
}

REVIEWED_CODE30_4_BUILD69_SHA256 = {
    '.env.production.example': '336cfa94d5c971f66604f6828c5488accb14ed36a6f8c15f9126d4f80776ad69',
    'README.md': 'a1ffd8a9dc8a7560e2ecb8ebcc5133e6d8b529c00392440047f5f66556b5c2d8',
    'android-native/app/build.gradle.kts': '8c330d208233a73ee0efbfec6ec2d4ab4de6898a7c115c460966fec6e41907a3',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationUiTest.kt': '8d8a5571ef7eb4b1d80df09a1f6059ba384ae7850e2342294e2cd5afdc6678e4',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': 'c759fa504bd2474328dd445977a2e8ea5d63bbc98f7414a1685c5929a026eb45',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/NavigationAccess.kt': 'b543461dd05c1db7f1497b9882101817fce5a78e893fc68fbe48ef94c567bdbd',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt': 'a84632edbbcc76455c9a844fc3803ad51c255ab538a14bdd08f147cf1af6f1cb',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '33b0a9a58e99d65dca90d961a3eface21e8110720461a4731c6babe527304a18',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/NavigationAccessTest.kt': '6c0015c3c934891975a721057cf9da5cc61e5f85c7def976c726c4f67936a77d',
    'backend/app/__init__.py': 'c658f09126617dbbea4f2b9c533b883ac181ce3e0f2cb45156ecd151842c27c3',
    'backend/pyproject.toml': '406c288c5214589ed8c9189cac4c35fe7f74cab503fd3dc1fa93dfa9ec011dc7',
    'backend/tests/unit/test_release_contracts.py': 'acc6416be1ba5da51181f036887b0e31e045f7aa8792189d734ad3529493a725',
    'backend/tests/unit/test_remote_assistance_contract.py': 'c63b56e6b5b141d88ce26a69a59b59f4e38ca083cf151df1a41e9956ecb00dc2',
    'docker-compose.prod.yml': 'cd35bf747dbcf03e0018694196871150ffcac9608911ad011c43a280a885e52a',
    'docs/V3_1_62_RELEASE_CANDIDATE.md': '496a1acd8150fe6f1987dd948c7ba536fc14fd40787fa1476af9f5b35a592acb',
    'frontend/.env.example': '25766258629ad4e9e92fb0ae10aaf18832ec907fa50b8c06f735f65956eed861',
    'frontend/package-lock.json': '5cc71e199a7729de223c3188f27e06d236e4518cdc02e19ad6c416645ac83174',
    'frontend/package.json': '7c37ea3953d841cf0538d15fc305a2f15f88b555a519a8044d87a17851da7067',
    'infra/docker/verify-backend-runtime-profile.py': 'fc7163e52c09f4c943c1c7a6cd3911c8cc0a4e9f13a8b8c36bbff85e9565e749',
    'infra/scripts/install-on-vm.sh': 'b9b9192c8eb37560f5f41d800eb5bbf554ea45b03fb7aeffbd54890afa74e3f7',
    'infra/scripts/verify-build66-transition.py': 'cdeeed1477e24beec5d0807c348bc045a4025b083f6917dd218ec01c35ee98f8',
    'infra/scripts/verify-production-runtime-images.sh': '0364cbacb25c1303a0b1bede17e9f273e32cfe4175b00491c74b6be5f0bf35fd',
    'tests/test_backend_runtime_profile.py': '20e56af4c31ac2d2144460a853e865361e8169f67b256bccd51eac23900e4404',
    'tests/test_build55_pending_compatibility.py': 'fba7882d7e4181071312947ba0b9ae9fa9ac00eaf530cf77097fcbe4fa4b415c',
    'tests/test_build66_transition.py': '65ca4986ddb3e0b817c2107205d4a00d697ea12c9535e99c5a4b08e388692762',
    'tests/test_code26_physical_audit_lane.py': 'cc04b30a111d0f39b9ef04d022f52138541bcec1fdfb722a6fa51201e73fd861',
    'tests/test_verified_pip_bootstrap.py': '3d058c3c9fabff4b45b00a54911b21c6b86da6dd07322bdb1c1d30fca6af22ce',
}

REVIEWED_CODE30_4_BUILD70_SHA256 = {
    ".env.production.example": "1cd3285ced57c9f80646d22340832017e20ac473e5c4a1f12f7a3b39d3e58fe6",
    ".github/workflows/ci.yml": "d735a63b10fb83ad3c70891990084ef11da4e5fc89a99d099ba847c44323c863",
    ".github/workflows/release.yml": "55cacb663ebe186e5ea43e0f0668016c57248571a81c54e70eba7b01660187aa",
    "README.md": "f59e851057b7df25aa06979cb7c7ef49b1d0ef4f69f947702abe62eec994b0ae",
    "android-native/app/build.gradle.kts": "6589c45fd29fdb609119b91b149831781b78f7c67ec68a79fbcaaf04e680c11a",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "7e0fe706950c06ebe47257c41defd0c0d10b0ec9d967df75df29ce5c47e5c0ed",
    "backend/app/__init__.py": "d02f5839958d727d98e9c3516c7bc1b33dac4bcffff65e45352c16062b7ce33c",
    "backend/pyproject.toml": "60a4bcb652a678f064e7fb1874f389e9603444f661b1b9cbb46e58424dab545d",
    "backend/tests/unit/test_release_contracts.py": "1658cfb3b630591cb21b1524ea34fedf1334cf9bf35289d1adc60803ce5c9c18",
    "backend/tests/unit/test_remote_assistance_contract.py": "746ec3f8f10e23263c0cb26e7d637acea75acd9ce07379f39e62c5966ebf1742",
    "docker-compose.prod.yml": "55b2db4bccd047714e70eb81d34e6bcd75e2c258c6356adede816ae2a0d3415b",
    "docs/V3_1_63_RELEASE_CANDIDATE.md": "61674a3bf33ef0eff3c3dc7d51d10d4f2d4eceeb7ec32b8a851d3bde1ca5dcb8",
    "frontend/.env.example": "b96cf2728125ed7a3ed983cbbc991eab439262e43fbdbe6dd5b2a8b7e96d730d",
    "frontend/package-lock.json": "b9b499f4aaf28c1cac4de8f4908ec06207701449590b492c0ff8c93c57dc0d9a",
    "frontend/package.json": "61631b3116c87ccf7ddd5568a48c294b836156c2a8a4263f610698e826c41110",
    "infra/docker/caddy-build/go.mod": "672bef1f67a2d8b616bbb6000a1ca591a81a2f220a1c961c7c4673bb16a007cf",
    "infra/docker/caddy-build/go.sum": "20ad2dbec847df1fb9c2bcaf1963089230850fe14d2301ff9bf41573cd15e16b",
    "infra/docker/caddy.Dockerfile": "358cc22ba543511b40e1b98f52df1a9d912d2c67003fe95784c8b13eb271f0e1",
    "infra/docker/frontend.Dockerfile": "1be0170e2f0a4b6d96f0de0c0e98f33489c623fcb6b78d597af91cccd1236066",
    "infra/docker/install-pinned-musl-utils.sh": "4bc177bb4d85dbeb202a49a16fb9edf689551760eb03c8468411f76c86bd7888",
    "infra/docker/postgres.Dockerfile": "7e1860c58553f7e7f2da4fa5111a2c716207724255e0d4f7e2d6a56b4ac3e07e",
    "infra/docker/redis.Dockerfile": "1ca1f05b9e97b4790bf297beca5f15117a6fb3e7890b572c3e3cec06df1c98b4",
    "infra/docker/verify-backend-runtime-profile.py": "53bb2f66e4bc55d8c89d48cd01937f88f4121b5b5ea73c07d50b73fbf94edb5f",
    "infra/scripts/install-on-vm.sh": "e92aa668f70229725dd30e55721547e3542b387d13a31be62f13028a424995c4",
    "infra/scripts/verify-build66-transition.py": "2496be0e041f05feac08ce6169ac340b01303398c277507fe9e741dc71100266",
    "infra/scripts/verify-production-runtime-images.sh": "57923b8b4c7140574d78344a66f43b8a5e7d34672f5a8e7519b03fd744617fba",
    "tests/test_backend_runtime_profile.py": "8bd8df334ee348965ba46e75efcccc442e6ab5789a2e0f9640d404117454227a",
    "tests/test_build55_pending_compatibility.py": "df98c5d1b24f679ca95b3794fe7b30925e3b72899438298a916db57de29f4f18",
    "tests/test_build66_transition.py": "3e8a515d435c509da993c9f8c37acd363c3a714b2cad4c3cd766f2939bbf5789",
    "tests/test_caddy_dependency_security.py": "eb28550ee90812c417ff26c8fdd7e83eeac9677075ca149c1ee4304e53eb2ff2",
    "tests/test_code26_physical_audit_lane.py": "eb2cad0b44fcf4c971ba8ba9367a6feca888c3e411df16f8bbd7072c298a55b4",
    "tests/test_musl_utils_security.py": "2906dbf86335471a32138b067deea9f4273a97a4c652467e720b115beabe5c99",
    "tests/test_verified_pip_bootstrap.py": "c43b2559104cfbb85efd793635ce4197aa09a304b295a04d4ef136f1d77610a1",
}

REVIEWED_CODE30_4_BUILD71_SHA256 = {
    ".env.production.example": "830d5a54975cb15063144a31caf03facf6974735609e643743466fbc55f9f410",
    "README.md": "a34159372e7aafcb18be309fad1b6dc27db6cd5674d1f5167ef5c4c091da861e",
    "android-native/app/build.gradle.kts": "0b9fd3457526e7a60f801f578cff1de0ec0b6ef8a3b6a9dec7947e62c3482681",
    "android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingGlassUiTest.kt": "b9b5d6177ec37367f319d43b3a72d815c409b5a3c8bc94ee85e143728757842b",
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt": "4946e22973336aeef66a549c2bedc547def101a1daa58284f066ae7a1fd5d7b7",
    "backend/app/__init__.py": "ecf6f65fce8213a6dd9d404f30d1345b8a57bb34af967ae704aef1994fc936b0",
    "backend/pyproject.toml": "1bdb3e62ad777f287307934ceb1c78c22f1a04cda778ef852155c73f9f07748c",
    "backend/tests/unit/test_release_contracts.py": "6ab3eb65f063702437382875306396ba503bf27880594df20f80082643469560",
    "backend/tests/unit/test_remote_assistance_contract.py": "f4310df8524c8e2defca03484e264dab4cf4f8b88a3b4b97daded980316ba97d",
    "docker-compose.prod.yml": "62807188f1b23953bc85d8458aa5358c414f39b8acae0a8d894f48401eb6eb54",
    "docs/V3_1_64_RELEASE_CANDIDATE.md": "1561c9443b73cf625330a553d7d260f29e45bcd58263847d4a15df588cb20051",
    "frontend/.env.example": "04bb0271a35f08839540a6071b92c921475fcf040819d18cb74b848bdfeb6c74",
    "frontend/package-lock.json": "cf3e92be59d3158e0089be807df3473179d216605f723d404a96070105e68d4d",
    "frontend/package.json": "582fd053c9e2b72b73b04de555302cf316e2b13bd2e3601e168d15e2813b8208",
    "infra/docker/verify-backend-runtime-profile.py": "612f5a1018024b4b20bd9b495062e1cf2574cb5349652a027c704acc5570523a",
    "infra/scripts/install-on-vm.sh": "d7d5cc2139fed3ef7b53a34f8aa3a96165e620c5aa60723c82753fb619f600d4",
    "infra/scripts/verify-build66-transition.py": "8fb619becc16682aaf5a4c76012ef2738b58de633e1f3d593328e5c650079373",
    "infra/scripts/verify-production-runtime-images.sh": "942ffa4526467ab26764e050cd690c66fd5f25411486408ccd6fb5df81b11570",
    "tests/test_backend_runtime_profile.py": "12599fb41def0f75b67d288bef487cfb015c194aa05fb6373c4a99b5824b1366",
    "tests/test_build55_pending_compatibility.py": "c7fac4cd4f9bfa74d685673fdeeb39e41d8995bd4b1efaf4605060b8301c55ef",
    "tests/test_build66_transition.py": "a3fef178046156ef76937bf17dcdc6fbf22dcb389c60007e8b502f68e560183f",
    "tests/test_code26_physical_audit_lane.py": "7aa5b7ab5751bf90d29fd2e2843deb0270a4308b39b0a54e755122a2f880bd94",
    "tests/test_verified_pip_bootstrap.py": "336a8bc8ee7971220e84acdbd0c2becebb17e67817d200dbb75b3a26bee89062",
}

REVIEWED_CODE30_4_BUILD72_SHA256 = {'.env.production.example': '3d2da9400f5b233d04d486bade4430ecb5fc29c2349dcbd343f9286d32847ac9',
 '.github/actions/scan-production-images/action.yml': 'b06684cd4c848591487b91a9585c0d78d94d94bf3f49dc6af13020358a7fea54',
 '.github/workflows/ci.yml': 'bd0f6cd9da4b1c373a3ab04e5c0ea9266d22830563e3bf36f8b0863165a51730',
 '.github/workflows/release.yml': 'cab7376d95f46a66cec39ac0317925d7f38b84444219b52bf1b1bcdfcb40846a',
 'PROJECT_STATE.md': '58349b18c1ef790b197745ab9c14b3e50c938708696d385730cd781d9f67d46d',
 'README.md': '7ec678e641494d4d11ae95a175369f12b8f49443c7945c3d1af6b29a14a2b9e5',
 'android-native/app/build.gradle.kts': 'e61c7cc3c9ff9d4d7d1bfb43ae3ba7d4c41f3cf6b7cc9a94f47a13319b0ebd2e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/CaptureFailureDiagnostics.kt': '55efc382ec1e59862fdbda7262f0d78231cd33e470eea2a04eb6d3ef32a89c0e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/PhysicalSmoothnessUiTest.kt': '5829ccc4e3386a4c9ad4e5bf7dc728a3090908bb61b4bc33ba7aa9eba66421e6',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/TillTakeoverBlockerUiTest.kt': 'b9aecb3417460e043248a3835767eff26428c8d5770713b3cbeb3ec5c8a3b67a',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '382d4b91e3190bc11bb76a97538e8f718374aa5ed3e176607d0f824388526d11',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScreenshotCapture.kt': '3708a0124b4ebf933763493b71eab3c262556bf2788e7e2bbfb61ba10a55b194',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': '1a0c98a2ec95e718f9aa0d74579f49db5e89f9a78f423e943c85614b799780d9',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/EntryBackFailureObservation.kt': '68be18b97303a28b7458014db6a1b0bdf3c6efc48ad9adbc08665edb5ab14def',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationUiTest.kt': '6c80d568f2f8a1cc9214430002e6bd38b8411f9d157f2c78ba7eccdbf62a56a7',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt': '4c6aa4550a64230861c26e7b07c8a88a48b4183a3743cd2e226a3e289a4375b9',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '480b05dc2ff808bfffaa7d3626d0d1ecd44a7cd492bf18c9f0ba3ef70857797b',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosGlassUiTest.kt': '73d164cf76f022c8ff26add0f1e0df80e45899a7d63a2278e56103464e38258c',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ReceiptCorrectionUiTest.kt': 'affc4fe7abb352d3b7e5b4eda9dfe69e09a41eb1de1b919a9f29e050ff388f1b',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '88b58692121dff27ce812c916186bb283140a8f14186bf23bb9c66bb708bfb3a',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDraftRecreationUiTest.kt': '6791f824974fd82471b469c6b67f9553a1980da24e57a231b2173c9694dc1757',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingGlassUiTest.kt': '0cf2d5ac19b85835891fe5ec9de289c93ea8ea53a410dba1307b92b1ac6f41ae',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt': 'fc580f643a68f6d38dab681a1366423b4c3d8410c924df8b9920fb46a95fe27d',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingVoidImeUiTest.kt': '9df7770b4071ff88336c54e12b6fcd839515128b6f9bff57f0bdbaa9ce88d338',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/home/StaffHomeTillUiTest.kt': 'a8bcd8a1d6d327e3a86a7f5333fd020c6e6a7fba62e3f00b44e51e30ab55d7c4',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/DailyWorkHubUiTest.kt': '8b44173a8fc9fc656cd64a6d7f29055a178649830f502e812cb7467bbd4d2682',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': 'c81a1ddac80d8d2f8d2d66a1837455a684698d7f7d096cf204cac6d1c1dd7673',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/work/AtomicStartWorkStoreTest.kt': 'a9dfabbd8089ec3cfd06ec51e92e82700c023524fc4ddcd0fec7d1c0fd0e8803',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/BackgroundLifecycleTraceRule.kt': '546efbcd285f8a2e75c322924444125f98b052992c59d9730f1da57ff1021b64',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundUiTest.kt': 'efddf3bebaf6d79e26a8a6f4a12edd9e422be0d98a2ffaf572226b3a56659946',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassUiTest.kt': 'e328adcec1a6b4b0d2d0f7edd70d672767c037932ad010cb79834872551ef222',
 'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '2065dd2b089feb076c892792088c58d90f669d0e61acb73c9d1fd2b8966283a6',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/EffectivePermissions.kt': '5f9a71ffff0f92e29a8c1955e77562a37e8d816a50b364f1156054053a29d41b',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/RolePresentation.kt': 'f36d3097a1849ad7500e3d33d5e82636611ba7dd94050e7f0fac5317fe049526',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/auth/TerminalStore.kt': 'f61157906972d468d8009988278cb959c14e044f138b22e8e093209ae7eb2310',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/checkout/HeldOrderClaimPolicy.kt': '912b60e74899eedcb1bfa2580833b4a35830acbc7bdbacd3dfd99b19aec308c0',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/db/ShiftDao.kt': '4535cc8421de86506e4567f8f8d96ab25f0cb0b7e32028131e405452b494b20c',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverCoordinator.kt': '9216182904b63733160956d7acdf277aa2268c6a8989017c467a1a5b1b35f0f2',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverOperations.kt': '19d311952c123bf8bd05b7d03146d64a9c16501a8f46070f98bfb93a595cf9c8',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/KnownJournalAttempt.kt': '609f30737cb723db71528817fc9b8e416b49c3e0835d9a13286f15a3dfacb3b6',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/LocalHandoverWork.kt': 'cc60144c3d17253db616b2405b76f094c3c505cd31e6da3348124b0fe7654dfa',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/OperationDispatch.kt': '19732a4f41e18005d9c1e1a3e244c1bb00e829c255627f8264fe27b891bdd12a',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/StartWorkReview.kt': '589bdb7dc85049a7a14381c1aae2100f7c20e6c5825338cf178cc5c816e5d20d',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/TillPreparationTrace.kt': 'da85b27dccbb3d5bd7420f688be9ccdcefa1336349ff830fecee29532ed2946a',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ApiClient.kt': 'b74838c6a18f9a7aa4065228e11c46503dc086ffcf812f9d009608686a05a16c',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ErpApi.kt': '48cef3674be9c7996330955eb72e61a1d9fc4fd616afd6835977fb8a357be3a7',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt': 'e202912e942ddfca9ed63a15475ea80da7144ab15d80619a340234d126aff05a',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ReceiptHistoryModels.kt': '8018e54270b112f31bdbb2d3310d9a569c200fb12290c0849b67b03d46b8f0f5',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ReceiptMistakeModels.kt': '2f6c32a7bcc642d675ad0356a21f9715c6f4bb52084879ca8e1673aa9520f922',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/ShiftMapping.kt': '7f2888bed226fc644a54fc63f575a55629db2e756508a2f5bd4e94ee94bb811c',
 'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': '403ca60fdd48e484e591ee4ea01847654c4f9e3fe567ef8224020d097dad74b8',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/CashierSignOutGuard.kt': '280dd07f1349587d307d849c7ed44d84380a7d3f1bf4a2a3d9d3382257f303d4',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailScrub.kt': '42682d2ec949ccd8d7990248c35a8e72e5500489dca5d65d7f8546009137669c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailVisibility.kt': '56f494a8d085463df20708a7be394a15bd2f1a2759034bd5d5de0476e6fd407e',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': '471bf007cfc66337bf09faca632dec31a4a268f4cac2df04b9299c014cea304c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/NavigationAccess.kt': '250257923e94f671232997fdcde9b58626d38ebf9f236486549382db31dbe6a2',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt': '4edbc7e9883550395aa051e2fb3131291c7ab2ae9febe294cfae64e926f147f1',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/TillCompletionNotice.kt': 'fae4d395dccc8ca7803d54fe1e3f233c72f09ebdd7b1bdf61004d0b5c4a0e3d8',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/TillOperatorDisplay.kt': 'ae2b718a18b4b4e0a8f0c7d0fe69b09c0143bfebb2c85705d9772572c56683f2',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/TillTakeoverUi.kt': '7470839e8b8dab6de6c3295cdc360d72c6aa9da6705b8814b43d72f7b94cc57f',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/VoidReasonInput.kt': '8529da9c8a0fc5555173b3c69b91af2d28e53e0845ed6ec02add3e16520d3389',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/CanonicalReceiptHistoryDialog.kt': 'bac0422cb882111414b1c1d52a4368e85db0f8405e4458c02dac8be18a38a73c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosFavourites.kt': 'c8df5deee35979860f446f0f4027e3500037a758bf3ed62538cc1aae8efe1122',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '6597c377567900541b3665ba0cd62829643d7012f8f9971b80e52a02fe1af17b',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '7b025f00cb2638079a366705d069b395b6bd03f0e2641c4b64cce00c269feda3',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptMistakeJournal.kt': 'cde635c73b946036e81bdbe8be172930c208b0dcaaf3943a3d3da841c9509cc1',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ReceiptMistakeReports.kt': '278285814af04fe8cbdb65ea52b6f1e0b5d8ab9d27e5d33444e96c3d011df9f1',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlApi.kt': '92111bbbfeba3a00cd920abd3a7acdfd45e1982d7282cfbe7af17501bc480f55',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlScreen.kt': '88edbb7d0b7f18dddb844f47719f64faf9dea3eb6ee6927aed80080e1e15d7db',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlViewModel.kt': '864d6aa5025f910a8769d2fc47266b319c3f4e07b93722021ec319d7ca5f3e4f',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FileTenderJournalStorage.kt': '35c8e2b5f60886caa137452718686896c0be22d4dcae4a5a2199947e0314a85c',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogBodyFit.kt': 'd5aa083cced6c7d52e9614458ba4d34c7f4eb0e5ff3392bde5ffee2c14320910',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '65f1cade7a81616839fd9ff11ed1ef989c40915a8f641744e55032624cb273f0',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': '7bf1d9bba56e2239328bc2d1b6b2693abe58e66fe16cc00c224cf5000c067bc0',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt': '2000e066b4aae2f211878d9453bf15f40148083b403895b5648642bebb4e4b22',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningWorkspace.kt': 'c8501a7e08922fb9383fcbb868b01e7c2e866c6f2aab6335199c1ebcff37081f',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftApi.kt': '883c481c3d43223a830589a1b4fe35125a8984471f67f8234198f39aeb899f76',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '2207824cc0c81f09bfbdad193b9eda397ce85ce610ce0c6e780808d410374fea',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftViewModel.kt': '934d332bd3ca274d31160c16d4b9a114755aabba557a9bbfb7214838a0396973',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/StartWorkRecovery.kt': '54c9d9bd2fe8f79185c837a07b06a33bc34e2c18404c318062f44972439782cb',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/work/AndroidStartWorkRuntime.kt': 'd2de993be44a839da932ff0b03f3b390ccdebce7e5705a333074393339431bfb',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/work/SavedStartWorkRecovery.kt': '454536a954c092c4c205324bfbf6b799aa1398b257d264a2ce502348b05eb2cb',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/work/StartWorkApi.kt': 'ae91f0be38f4d89956f2831dc1f15893f04eec5e3b9e10ec35e1868cda0b2adc',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/work/StartWorkController.kt': '64a2fe75c4dccdc54e40d80175805691f9e8fac95a99c5a92dfd8e8f85d24166',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/work/StartWorkPolicy.kt': '1dfe55a9ff2e2b12b79e5dad21365bd80f3923a0664a8516503c78d828512fe9',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/work/StartWorkStore.kt': 'a8ed0aeba63808d8b4ed63201b2091cfedd29dbf488bdf975d560cd58ce111cc',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffApi.kt': 'ee5f11549c657faa18e738a644cf1946bad140b755e9911a201e0c6d9d136f24',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffRolePolicy.kt': '058198cc3f739f99b1fc72d4aebe872090914537bab9b7f6d6b519f8eb59c2ba',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffScreen.kt': 'e23f7fcbf6db33e40c562d14a3c715a550f5602d12b3af086ac635f354906fe0',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffViewModel.kt': 'fc6aa02c0356038484784053d24a548342ce4d5b5f702e68429cd3ba8e383438',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceCard.kt': 'ba67cf2d29cfb7a71a530ccc39bc53a333ae9f52d332a9e5943ad645bce9f003',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/SharedStaffTimeWorkspace.kt': 'c15fa1e3f37ff8be8e12ce92f48e6e483cb415e04308c4dc500eb5d757be1af1',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePolicy.kt': '4d1979b8a0368b8c0ca40b6ecf946f4824ae10bb25ae8e4fcd7dcdd81d999a20',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeScreen.kt': '3a8c8a4c3e933be6e89f69412833dfbf48feac2dd16ba398012f12789f790bb5',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPresets.kt': '3b9f4221ff6fb31884ab55712199563a561cfee8216be43436937416a838dfae',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundRenderer.kt': 'de08426faf8eed9ed0abc6398627c2a1526a2c037cb529ef006d3c3e3f5e3c94',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceGlass.kt': '7cd6a7c2aa58c45109ccde4c624408866b632dd9c915255e79d44259419890e4',
 'android-native/app/src/main/res/drawable-nodpi/workspace_preset_violet_glass.jpg': '4bbb18c70b040b4657c1395de6db3c43196c1c71161e96088925c3724a30cb99',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '5a9d8d880defa28ebc45ce852121234d1ea1deb44b003448f3472af9a09dda85',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/DirectOrderPublishContractTest.kt': '18028a0f71201c1c9a09b61c41d7827c570b9941d2c38b0cfb3844e7b919f424',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/checkout/HeldOrderClaimPolicyTest.kt': '893f024c24622a6aa83097d5682cb2175675c3e1633f3503474d8b22b7fa0cac',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/db/CanonicalReceiptMappingTest.kt': '6751b1348a4928ff6052d702759f0a0e34a802f29925390cd4e26abe64d76332',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OperationDispatchTest.kt': 'e70ece039a0d9da12540254ac6a640eee84f38574e2febe6b30a0b906df6f928',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/StartWorkReviewTest.kt': 'b00fcadc0a7a0e26aa04527904fba0bd4b412b08ebc5e4198e662de1ddca8ca2',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/TillPreparationBlockerTest.kt': '80c0bae82b2743147d4058b894393731170515825441f5dfab5bae1053b87ae1',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/net/PaymentBundleApiContractTest.kt': 'b1a6c82b0fd588de74a3f0c08a2ea7f438815f68ad6576eac848b38ee2743a5d',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/ShiftAccountingContractTest.kt': '664c587b3b9cf8f8dd4c46bbb6dbd504ecdbc8e0597479d41ba212fb9ef1a0ec',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/SyncResourceLockCoverageTest.kt': '1250ca7337b6d48bc0fb3d7be804436f35ccca772f80b369879c3dd3f05d9b9d',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/CaptureFailureProbeTest.kt': 'bdf84ad15c4d2ac4eee4a88cf8433b84c604cb0d9e2873ec0100f26e5daf7cfe',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/CashierSignOutGuardTest.kt': '19b4c9ffe8b1b22e564ca7ee44698b5226406ed4290a69743d39808c5aa545a0',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/ExecutiveRailScrubTest.kt': 'a7b65d3bc22eae508e89c6aee55ff71a4005e0ed4a19b823f7cce4199a127c1d',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/FiniteEntryAcknowledgementWaitTest.kt': '41776acbebc6088f179b7616f8fead637178a3582281483f9d73dd040215c4c9',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/GamingCentreFeatureProfileTest.kt': '4eefae8d1818a094a744a804b5ff79630cbdac5a4695d623dff810eea795b217',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/NavigationAccessTest.kt': '6051ecffc0b5c5101f9311cf06d23bbac4c8de249693259c2f5ee8351f609957',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/StoreStaffNavigationTest.kt': 'e2119dcb208f379f9bdd30e2eec52cb556c2fd3349f01dd11d831a40de9f77a8',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/TillCompletionNoticeTest.kt': '5358cf79c7b1802af6855a1a928088eab3eabeff77d652660e69a2a2f21ad30b',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/TillOperatorDisplayTest.kt': 'cc8d03994798af641f2b2a71d9c6e6229bfdfeb826f3a663376b5ec12406392e',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/TillTakeoverPresentationTest.kt': 'b91fde4fdf31d185966ce1b921837b40a17f7a1493b6e65e3d13e16ff1a34450',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/WallPacedRailWaitTest.kt': '6a49cba0cee41cbc9e0218c57cf27c89f426d38f855de58c7dfe48d8bc6c3d0f',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLeaseFeedbackContractTest.kt': '931b5130f63308cbad1c54af7b1b9ce3f0e214ea0830167f307f5f63cb05a456',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceRouteAuthorityTest.kt': '0298d41192e5197cd4bddc3c2a05690af9da522b6924a8c69186ac92f1b68f78',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/components/VoidReasonInputTest.kt': '8934a81fcf4264716f249559d033fe326cb453123e79134abb28eb96af1da396',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosPresentationPolicyTest.kt': '038bd0d17849d8a165cd9412340be42c675faf80efdd6f63577052f236adf023',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/PosRetainedMistakeContractTest.kt': 'bf5a4e00a1d307f8084ccf2386497474a266c92e7f2e2785cfbf2232115e7ecb',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/ReceiptMistakeReportsTest.kt': '569a31480eea16c278704328b373d3c2b2f7510fdf617124b15035f4b445e325',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/accesscontrol/AccessControlContractTest.kt': 'adb5941232863ee70b0187767a32d47ffef6f822bd9a80346729c9ed63c4a771',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialGeometryContractTest.kt': '4b8314a43f51929090ea1b31defedb3e40ba6719adacaefda73a56210dba2102',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogBodyFitTest.kt': '56255f6b8b4a80e40e1c00375e4ace94d8d72857d28af3834341a32c5337cee4',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingVoidV2ContractTest.kt': '96ec1b4e147337d6b7b3b82558526713d610b620bdfe8cec8c1fe0c8dfccb285',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/home/StaffHomeTillPolicyTest.kt': '5f2701b5daf2af4603dc462a4cd377cd40be41808602ce1f88b3fe9d0cd68905',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/shift/work/StartWorkControllerTest.kt': '308f3b25e16efe8d8ce558e95cbceaa6a0b1b043ab3b06d476241dc4f51b0c48',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/StaffRolePolicyTest.kt': '45aa5ed82c771412632c1f49257ee6efee1efab4c0aa21f46fe3c22a7723425d',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimeNavigationTest.kt': '4ad630638ced96512605743ab40818c3e21548dd15abd81e2d9a80c920ade89a',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/StaffTimePolicyTest.kt': 'b56013727a2e9404da90286faddf083ebfede7aed44d6f5b1c1d645b29621841',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/BackgroundLifecycleTraceTest.kt': '2d46e72f0950f9204f999dd52092b076a0b69ceca57f4dc78c3e5d73e649875a',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPolicyTest.kt': '953c3834acbd6399bf1a7594fa3d7375dd44672f92d902b6baedca681a3f48f6',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassPolicyTest.kt': '54e8311d3f7c74843dfd359a468a794c38ab3f4b2ba987162fea11703d135678',
 'android-native/app/src/testShared/java/cloud/dcompany/erp/ui/CaptureFailureProbe.kt': 'a66ea926302467179607f909e8e7ba5fb24cd1d5026236f903d8048fa390bf0d',
 'android-native/app/src/testShared/java/cloud/dcompany/erp/ui/FiniteEntryAcknowledgementWait.kt': '445b9ee7b07c100d290e1c142c4e854f6dcdbf480573e68bef3dab59f1acdc74',
 'android-native/app/src/testShared/java/cloud/dcompany/erp/ui/WallPacedRailWait.kt': 'f2bd0d4d7c98a0b53bd58cfa29557c5e899ea8e8f250ae72ae380808c4086898',
 'android-native/app/src/testShared/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialGeometryContract.kt': 'bce9736f14f7e700b5a758e490e1527b7e1101a72bf618dc5734af49fb669433',
 'android-native/app/src/testShared/java/cloud/dcompany/erp/ui/theme/BackgroundLifecycleTrace.kt': '02a248863ddfd03f24ac58656ac57f2ffe5b77509d93bbbd808cf44a33773e49',
 'backend/alembic/versions/0096_gaming_retained_bill_corrections.py': '1d1022487147f55657eda2297cb6499fbf306159afc11621a7222330775e8c5c',
 'backend/alembic/versions/0097_pos_receipt_corrections.py': '945a984b9bbe94b24ed1a1c232782b69e7c7f1fb2208d56204742ffa22f8f9bc',
 'backend/alembic/versions/0098_pos_receipt_stock_restoration.py': '1c2b136129d3b8e535d8b0754b033c08c51e6a9ee2535bd6729f36b1ce5040eb',
 'backend/alembic/versions/0099_shift_start_work.py': 'b2787243c08ded6cb85facde933d0902e04d59c9e51cc0ff57e1e3c3e89792a0',
 'backend/alembic/versions/0100_paid_bill_amendment_intents.py': 'e9eff2b66a954472ee8208802dcbe8b6578930092546dd0c0fdf55eaf7b3686b',
 'backend/alembic/versions/0101_paid_bill_action_decisions.py': '565b468eeed2d25b8bd54c6b4e76a96f2a2e6d47d5ee9be0fc4e8a360b2d1a48',
 'backend/alembic/versions/0102_paid_bill_recovery_sessions.py': '2d3485e39add2dffc873236c6c7fc29d45b94bd937fd656669803fca76f8528c',
 'backend/alembic/versions/0103_grn_durable_commands.py': '0308772fb704ef2d3e25800d07c627839b63d855ef3897831c93d05dcb07e432',
 'backend/alembic/versions/0104_receipt_stock_timezone.py': 'c5cc094de62be34d6e93903612ed26aeef00d3d5533d59baaccae1884589f63e',
 'backend/alembic/versions/0105_pos_receipt_mistake_reports.py': '1c20e477853a2660303da6a03a0be2b4e986b310a6f8d7d842d50fe83e59b0fa',
 'backend/app/__init__.py': '8476f7cfa95cc62280e1a08641e03c9c2107e3736780bbed789e355751ca691a',
 'backend/app/api/v1/admin/router.py': 'dd134423e15fc8664f3eef258ec5e1563a198cc5c05dc9e45d0a8b427dbfa232',
 'backend/app/api/v1/analytics/router.py': 'f66ab1aebb25aa9e438ac03a06c20574f9fc3eac304e2a0ed52f7c39bc07bcf4',
 'backend/app/api/v1/finance/tender_corrections.py': '7214dcaa98715fa23d33cb755f1dc9316642e07efa20511811b9e089f9ed7044',
 'backend/app/api/v1/insights/router.py': '1cfe484747554d3f640ba1a91c60dd2ac4abe18de5b8ac4eaad922bb2166ef0e',
 'backend/app/api/v1/inventory/grn_commands.py': '20d111ac6e431ea6bcd44752b64ac767b55b335239d1a9c5fea076f4767a65c4',
 'backend/app/api/v1/inventory/router.py': 'c784b9f57ccb9d3394c2e2c9fc09f8e4e561ba540aebab2db6eebe4a4bef1cf4',
 'backend/app/api/v1/pos/paid_bill_amendments.py': '6f9c522828360f741488baca870d604489546acd666ad3ac7b8483c5782bf3b7',
 'backend/app/api/v1/pos/paid_bill_decision_route.py': '20a5f54bd4b84195bc5fd787d188ddd10688f32389d200b0c2b7c788e48e4af9',
 'backend/app/api/v1/pos/paid_bill_recovery.py': 'ab479f8911ecf3e4172c823a33d2873e749ccc3172ddd792dcee82150e7d1849',
 'backend/app/api/v1/pos/receipt_corrections.py': '13267f942ae13fc3f6aca0d58ccacf5fa7ba06cc06f7821cc6e2e376a924b2a0',
 'backend/app/api/v1/pos/receipt_mistake_reports.py': '754da4b164a8a581ae875589bb9816873570a776250b7bb867a59daf67e7fb0d',
 'backend/app/api/v1/pos/router.py': 'a880e274457d61292b633d7fd424c7feb9519259ff3f1064efda8b552888f7ee',
 'backend/app/api/v1/pos/start_work.py': '90bea5aa650106791a5fac22e761b01b51097d483793037a49f0c5300250e6a9',
 'backend/app/api/v1/reports/router.py': 'df8977513c25c1e8f95bdcc343393d0ca468ffa8696b0c67c21e2dc6f1876605',
 'backend/app/api/v1/router.py': '924e8a6705e9d0092fa501233f5d45a62dbc5b8ef11e19de74bcecf64a7e38ad',
 'backend/app/api/v1/settings/router.py': 'e7b4cd84db2332dc1982881a6ffa1648a4ad06b1198d14e4ba64da1b28d5ca73',
 'backend/app/api/v1/staff/router.py': '250d963e7a41923765e8f7c75f44b8645bea4b2527e0ee0b3ab62ff9cbbfde8d',
 'backend/app/core/middleware.py': '67e2c1b72daaa4502b84b6ac5ce3a789499bf9362b8a73103f1eb2f11047928c',
 'backend/app/core/permissions.py': '707140c0516af174fdf98d31499e1cbded856ff53af1737d100b3936e252eafd',
 'backend/app/core/roles.py': '77f568ac3335c2b304b4c537b3dbeece1b01a92fc1ff2e77ba902b43a0dcd977',
 'backend/app/core/security.py': 'a4db954015a66157111f4cbdd83d0db114c8d7cec32628bad9203772aba9c3a5',
 'backend/app/models/__init__.py': '0f62525ec04c52dcdb53ba2e151ce27df1f2b2c2d83c3a8b4b2bdf23b17df3f4',
 'backend/app/models/gaming.py': 'a7ec8e23ac44f767a224a1fd723ad7fe5264ff7ee69650e3908d3e54bfa1bc87',
 'backend/app/models/grn_commands.py': '05e70b80bf1485e66548beadfe2ef7bc39acf85d412f2beca250b7cf7c496699',
 'backend/app/models/paid_bill_action_decision.py': 'c9858a0ea4b0c273ca149c0289ec58fc8f51fe9b4641895610300baca1fa7c5a',
 'backend/app/models/paid_bill_amendment.py': '3942e1076b6c57785f82108f0ac03a58ff637484c35ec15c44fb2cd05198ffab',
 'backend/app/models/paid_bill_recovery_session.py': '1ed22d731e2a5db5fd749f5224ec04c8123edea89c73717bf619ca2856c63a9c',
 'backend/app/models/pos_receipt_correction.py': 'b302019079746ad1618b9f52d1c442c7a81b68af82a4b5af30cb0bec91ac4a6e',
 'backend/app/models/pos_receipt_mistake_report.py': 'fa9dff84d7df586183ddc3668adb24a1be6b67a6a6b4c896cf9ffde2aa0936d1',
 'backend/app/models/shift_start_work.py': 'fe0b89bcf1b19e40b1bc1a1703e501d7615b4c251bfa0e2387013c391dee2fec',
 'backend/app/schemas/grn_commands.py': '5b8b6a81a8f7988974625d3432be50cb4d064e41ccdf5413f2806d9743bc2fa4',
 'backend/app/schemas/paid_bill_action_decision.py': '9e5e9cd52a0db616b2961ed658b3b0c8bd17ca62d10ea18a9604e41aeab653c8',
 'backend/app/schemas/paid_bill_amendment.py': 'd8e39ef161d03d1cf463a00b14f831e148bc714814aab955c607b32a77877d42',
 'backend/app/schemas/paid_bill_recovery.py': 'b1a4314575974a694175e1d4db27ccf343bf43c1d66e7cd142eb702beb2e0848',
 'backend/app/services/accounting/ledger.py': '8b60a90bac21ae506d0bc0c35c3ad525b03e0c3d119e528f02f8890f847341f2',
 'backend/app/services/analytics/home_read_model.py': '4c3d029ea2228c95a90c4f8c36dbce53afc9a41b7c73493575d9425da4db6775',
 'backend/app/services/audit/catalogue.py': '9a72ec0cd91e83f027d4f6749a0b9879efdb07d7eca58d1120b7a564a7bae2ce',
 'backend/app/services/audit/recorder.py': '6eda31d8b6aaefb695ffd21d09999526c8c6d51a4c7c97bb870d332db036ad0e',
 'backend/app/services/integrations/google_sheets_collections.py': 'd37a33992f6253bbe5e389501d75738832f58fb8a1a02e2e247125f75e8fee05',
 'backend/app/services/inventory/accounting.py': '26ae4b9e3fbb0f175cf7478c62feec7e1f05ddd40c51b962df600c0e79284f53',
 'backend/app/services/inventory/deduction.py': '5f2ce99b7e91c90cfe69e642ef05ce830df1126a26a4523c3709627de7a398fe',
 'backend/app/services/inventory/grn_commands.py': '453b04d30be848886804a12e319fe556679719b60444c5870fcebafad0db0854',
 'backend/app/services/inventory/grn_recovery.py': 'c8fbe1558a0f1f063b1fc14cb90fd040045a1f94ab461ef3ea3f619d8945f01a',
 'backend/app/services/inventory/receipt_cache.py': '726bc570f173ebe58c1a3c9ee465e63c7def86c0a2e919a1b73f6a206ed901cd',
 'backend/app/services/pos/paid_bill_action_decisions.py': 'b451dd462a1f541feaca775072d9efeaffe03c44b2402ae4d67a33e1a56ff874',
 'backend/app/services/pos/paid_bill_amendments.py': '46761c9841e6377779d17ebd20675fe43994170d5ed10bf52d4be4065d7db67b',
 'backend/app/services/pos/paid_bill_projection.py': '075ea46e28e0ccf0f2dfee168cd4d21184bf63dedb65ab1d13f2df05c1abc268',
 'backend/app/services/pos/paid_bill_recovery.py': '9de840612f6f287701acbd2bba357177f3e4ea2fe54aed32a132f2b61776d2ec',
 'backend/app/services/pos/receipt_correction_projection.py': '814ec4d3cd8f83e6b87a47cedf4dab5809064c15e56f1c618786d5f91836b587',
 'backend/app/services/pos/receipt_corrections.py': '299d5bca64ae3227f7ac1ac143cfca51910f3947a18544665fd19385427e99c7',
 'backend/app/services/pos/receipt_stock.py': 'f37e4b2b2c8e53cb838a64af59d4f98d21cc60c51a5654afe186ea11f3d049d1',
 'backend/app/services/pos/refund_requests.py': '0e75e207caf3d2c15cd35075b8451bbd9690e420a9fb29cc2fe10aae6681b95f',
 'backend/app/services/pos/retained_bill_corrections.py': '19e4a7cb3c84a565696f92b1fc0e78bbad42bdf6a5d77fa21cde248d7511ffc4',
 'backend/app/services/reports/aggregator.py': 'c39bfcf66eb0b34e15bbd3e0a6151a819eac016719e5266d851858d40f4f62fd',
 'backend/app/services/reports/overview.py': '70904d094cc2fe35e7a355ebd05bda67459cceab042380728c4580a21372b16c',
 'backend/app/services/reports/overview_csv.py': '8f0880247b604eb6135979167ec3994a6d6936dbfb314eeda6bb745244452fc1',
 'backend/docs/POS_START_WORK.md': '8972fc3f7a14401a5ae3bdf8bf5d531030f8ec0414fc2cf40f3f06445092dfe7',
 'backend/docs/TENDER_CORRECTIONS_API.md': '0b8f37774a4520787f87074c187f59dbaddc04dfcd8afb71843d6cb4ebb8d53b',
 'backend/pyproject.toml': 'a523328d7e54cb1bead60cc6163e4b3592a0b990d313d34b41438b333c6cbe6f',
 'backend/requirements-ci.lock': '00d2bcd11933a3183035c276830b5c4e8bc71f4ea13c577b03e6939d6daf26f1',
 'backend/requirements.lock': '83ace6c37e8158251a544f023d48fd55e99c5bd5a1010715f9f24ad1fbd01150',
 'backend/scripts/physical_audit_fixture.py': 'db40691a92fefa4557ea374d51619609a47850e36a1d04c9306c6009f8b57f26',
 'backend/scripts/seed.py': '5bd0e5afa2f15f642448fc6bebca5a689a921cf3b6ea8c6057626e969b1c6f20',
 'backend/tests/integration/fixtures/build71_pg16_restore_catalogue_pairs.json': '6c8b261567343f1db58d7a6a0356e8d76795c665034283362c861567461b4df2',
 'backend/tests/integration/historical_tender_producer.py': '1c62b087a4f51e48b39dad38e86e2463b710d98aae01154ec8b2dbbc2952ec81',
 'backend/tests/integration/test_audit_business_events.py': 'f3b4d14205b1209f0758b880d96261c7cb8fe32dbefe74ba275cad322b2f1b35',
 'backend/tests/integration/test_build51_history_bridge.py': 'b939d01ad148660c1d8eabca65ca827ac138ed5f7ab157ae7975374f93c32bf2',
 'backend/tests/integration/test_build55_transition_state_query.py': '2d44b6dd9e1c13223c2451f6a1e9b57d271368892a8f8a817f4e874132f6f98f',
 'backend/tests/integration/test_build71_candidate_migration.py': '4bb2ed47452cc255ae222e742330ad83068235a4f06db483fb383779fed23a90',
 'backend/tests/integration/test_checkout_claim_contention.py': 'bfc8d81aa277b230672ecc5540f4403a32f7bd5fe03c9067bda50fdddb4a2314',
 'backend/tests/integration/test_gaming_cashier_provisioning.py': '8afd4c7b7f970e49c540239f6544794b730240116817c5c2cecee1911ace9bb0',
 'backend/tests/integration/test_grn_command_migration.py': '0289ef7bdee88233ef0e7f8ebe55a294a0b5604002445e81126976196fe6fc87',
 'backend/tests/integration/test_grn_command_races.py': 'd378b7d2cde9459e0c7feb2ce3d69b8764b24ba1704932c4aa2e5ea9bbebbcc7',
 'backend/tests/integration/test_grn_command_recovery.py': '79611a891ebbe36878eb66f283e2f3178d335f567d34d8df9c1b27bcc4a21831',
 'backend/tests/integration/test_paid_bill_action_decisions.py': 'f9cf4a5122c6c35fe77b9122c38bc2b238c8402d334df8610c52eb2c790e1ced',
 'backend/tests/integration/test_paid_bill_amendments.py': 'dcec6904effd6c2d1f79aafebbb120fcca3095ab75be1b48bec7acf82c6442ab',
 'backend/tests/integration/test_paid_bill_historical_recovery.py': '096a6a3c0b14ea81dccd0aebb1cea3c22a4462fdecde5bd09685d29964561e62',
 'backend/tests/integration/test_paid_bill_historical_recovery_migration.py': 'aa0fe8e383db7e06c259d18b6e2a14feb146bc30932138886b0ba7f61fa63fef',
 'backend/tests/integration/test_pos_receipt_correction_http.py': 'e25bae362e581dc2deb9df01fee0dbb2b985ddf5029ec1d5f5dd78ca4f93cbd3',
 'backend/tests/integration/test_pos_receipt_correction_preview.py': 'ea73ce88e421c4deb100c94271b7392d84e05642941ba2c723e34f377f9dd7c5',
 'backend/tests/integration/test_pos_receipt_corrections.py': '38e4f75b8ee09a3babf22b18f06b9afdca2eb4addaf5803285aa9cf3c57fb1cb',
 'backend/tests/integration/test_pos_receipt_mistake_reports.py': 'ef903365a3a246518846b26fa5c221702327db0554f200ace7ed9b4a2cb9ad12',
 'backend/tests/integration/test_pos_receipt_stock_corrections.py': '0055e5b299b3866c7c4798f2d6ddb0c262421f61ea39d79f1cea2bd82b8b1dd9',
 'backend/tests/integration/test_pos_receipt_stock_lock_order.py': '9f2afacfcf165566bd112ad6f80d636401fed27756e855bccfa4d740ffcca96c',
 'backend/tests/integration/test_pos_refund_settlement.py': 'ea91437bc3307ce0657ca944b77b839b3ee9f8d531f3a38276971fe40d4f6913',
 'backend/tests/integration/test_production_redis_acl.py': '3ecb5ba11de5f61035008f16145e2713c33c12391241796cf604cf83ca5bb15d',
 'backend/tests/integration/test_receipt_stock_timezone_migration.py': 'da28ec9866a86bb0e9279d9ea2e5c81c2fd970e6e80d93ad39a7f7346da68cfd',
 'backend/tests/integration/test_reports_overview.py': '325fef58f4bad0c602c097b568c668690be30017c258ba63d5d8b918c6e5b4bb',
 'backend/tests/integration/test_retained_bill_correction_migration.py': '36f3ed20665f4458c2d510daa7fa12b9139fc7c791ab09cf4a90a2fc5549b4d5',
 'backend/tests/integration/test_retained_bill_mistake_correction.py': '64ab6ef8292a64e13bbde6c16d76bb529ff09587d9ea09e408f80e8864ea18e4',
 'backend/tests/integration/test_shift_start_work.py': '9e268192c5c64a6e4eb1d051ff0ddb7da99e1fa81991340169909a992a3f6a9a',
 'backend/tests/integration/test_tender_correction_edges.py': 'c67a2e8c15d4455c74321f55f2e78fe93b9ad5c1af37159a5d0b3764251ea93b',
 'backend/tests/integration/test_tender_corrections.py': 'a6c6b5e86bb8c3bbafe4c5f37c3c049dbacd15a577c4eeeb9b8228f18bee62a5',
 'backend/tests/unit/test_access_control_owner_presentation.py': '78a0f51dada51fea99d4b15d8a9f44b12f0f5f5cc46994f0dcf83ad192b9bfeb',
 'backend/tests/unit/test_accounting_provenance.py': '88d1702bb47f75464a1d89fca615fd417d4dd7c70b87fb1845ab9f2257c857b0',
 'backend/tests/unit/test_audit_business_catalogue.py': 'a70a7d7336b91ecab7f0438cf7fdf241fab838dfb7d5eeb5a2f80e96c7af3067',
 'backend/tests/unit/test_cafe_active_line_consumers.py': '9aab35e9135c77d083185908c295c01b263a721213864e640493d763a5a47b5d',
 'backend/tests/unit/test_cleanup_replay_fence.py': 'b4f0b64db26a56f8913202ef395697949ab4efc1b0a5420ddcc6586985b9508e',
 'backend/tests/unit/test_depreciation.py': 'ca418f6b688484d6358efcc871c6011433de4ed9eecf316e816199e133344d87',
 'backend/tests/unit/test_event_ticket_report_integrity.py': 'cc4d9881edc1da7865f8005fb8afdbb4b73c6e81e113e452b3c228e737b7b7cf',
 'backend/tests/unit/test_gaming_cashier_access.py': 'cafac9ef5b9f79cc2e6d5a82ebe30bae2694dd68e94abfdff333519a2dd1a6a1',
 'backend/tests/unit/test_grn_command_contract.py': '6369981fc1d51a4e28bd4430b0c593c85a0d6a9acea948779922a7f3cc0daf3e',
 'backend/tests/unit/test_inventory_router_idempotency.py': 'f888121177e41e44920b96229d037d7ee11514722d5b67feb8e0537e15df4f10',
 'backend/tests/unit/test_manual_collections.py': 'f1d5656532c343066afb83bc1e6bd2217d10d40a5bc6df545883a948227ee6eb',
 'backend/tests/unit/test_membership_benefits.py': '83b1c963172ebdc9dc7ffd09ca80f2c91d7eba0191df85536b8d9858f56e7c7c',
 'backend/tests/unit/test_operational_route_integrity.py': 'ff074e97fde11f1d49d704eb057a11a207e35696922841704bf45d90677eaeaa',
 'backend/tests/unit/test_paid_bill_action_decision_contract.py': '04801072e9a7999e86b18acd69c53367f0f2a696318d11acf4b3c161ea1b490a',
 'backend/tests/unit/test_paid_bill_amendment_contract.py': '96acb0535c06592f932b173f4508aa0efefda41daa5028d37df28fba66157b45',
 'backend/tests/unit/test_paid_bill_historical_recovery_contract.py': '6873fe6d01f812bc007dc6a2197bd73338bb9246c67e7fc626653aedff4fd4d2',
 'backend/tests/unit/test_permissions.py': '1d7ca5ecee1c310aa8c602f1b87d1dbcce99444eee8ec101f55e4af2619a26b0',
 'backend/tests/unit/test_pos_receipt_corrections.py': '16b4ae912f4e3609714488c6a35f6476bb16b9834bc05d443473f4bb190d6117',
 'backend/tests/unit/test_pos_receipt_stock_review.py': 'a67f605299c587ddda489d086fe675cd7a320edd6b122d574ac911585bdacf5b',
 'backend/tests/unit/test_release_contracts.py': '6e5ff113ce031bf3e47344269b33e1c05a247821c927cc517cb28507f788936d',
 'backend/tests/unit/test_remote_assistance_contract.py': '76c704b15848949129e72121765f937daeae30e562692902bede2af713f754c2',
 'backend/tests/unit/test_report_defaults.py': '36089fa651f3e6f4b9ad9f155bad6e4b9df0e39586dec66fc8040623332998a7',
 'backend/tests/unit/test_report_roundoff_reconciliation.py': '76030cd80aee4846a2e9d3a4597b52fe7e906cc4891722a3041ca9f585388c31',
 'backend/tests/unit/test_retained_bill_correction_contract.py': '5a947f8ad87a44a488d10b0159265e71aed30bf472dca7abcc18573983fc5876',
 'backend/tests/unit/test_staff_discount_access.py': 'a244e41a725d6e7e1ec3d582f6b79ba9857e4b480ca8544d6a75b49d6f6acc07',
 'backend/tests/unit/test_staff_role_security.py': '9648479c3dad74c86982719b5e76eb406433fee266a587be98729dd324e827d7',
 'backend/tests/unit/test_store_staff_access.py': 'dd34974fcd09f3512ec4971d503c6a6b40f23eabe43f4c607826b8d92eeee0b1',
 'backend/tests/unit/test_tip_payouts.py': '8c2f04e3459a899c3ffab66f87da9616114fb746cc0fe2b904fec9cd7b8a3832',
 'backend/tests/unit/test_tip_refund_ledger.py': '9483678f26cbbc724f4699fb8003cade7da18ce21686b87a5fad0d1e7073cef1',
 'backend/tests/unit/test_versioned_cleanup_replay_fence.py': 'ba72a4f85af7f8991108bdb4e3a55a7344f52fd2fea9dc10d9c3757aee0d12dd',
 'docker-compose.prod.yml': '496947fef06bd5dc20d4e07321504a919b8ffec1a583fdd80c0a078eb38b8792',
 'docs/V3_1_65_RELEASE_CANDIDATE.md': '221b171d72a4f7ae599c84a350d64d210aa001d6ed863e66d4f7874fb32aeb9e',
 'frontend/.env.example': '163b2dc23bc840126d3fcf156b1e293553f5779e082d947e047a3241156f4e61',
 'frontend/package-lock.json': '657e5d1de6ef9ddc510c0cabb60b601b97fcb9cfb555d8c98b1b23720e0e2a8f',
 'frontend/package.json': '942d0cd69d7c13033cf1b983b84d73a2a773966d22e093d7276dfd30c8fa2b53',
 'frontend/src/app/App.tsx': '6ebfc58e507bbb5625eda53b08db25cf14f62595e35bbf888331be0b0ce75ce8',
 'frontend/src/app/OrdinaryApplication.tsx': 'c6bad6c19476beb1f4cc6389a2a00614b68b2020700b876877273f9de8098a2b',
 'frontend/src/app/RootRecoveryGate.tsx': 'e12ca573fb4739eb0ffa985d052f6b57163c45e686389a0c919468f0e1c69864',
 'frontend/src/app/cold-recovery-boot.test.tsx': 'a8ce55503873e564ba0eab6de4b713653564b54ea2800337bc57504949a6e816',
 'frontend/src/app/staff-time-route.test.tsx': 'a69304134d614766cb5ea1365d7b3ef6e69ddd424841462e6104be025ad7bdbe',
 'frontend/src/components/layout/AppShell.tsx': 'ebac23e0f3c53905a156581ade6f7f1f3cfd9d1355f5ec92ac66180d10f9c0f8',
 'frontend/src/components/ui/PaidBillWorkNotice.tsx': 'b982a4695e523a4060ab01d24a4b77aca307699f9fa761ef1fc23a71b5a14e9f',
 'frontend/src/components/ui/SavedOwnerRecoveryLink.tsx': 'b758f1bfeb90571bad797b085b1f422abab21f527e67944fe37122247d050bba',
 'frontend/src/lib/api.ts': '8dd9ed8c059344bacea990dba86ae690751879ae1bd6b7819f31f2b53800c5ea',
 'frontend/src/lib/configured-api-base.ts': '96cd7917744f65fded3e3111cb6a08878f9576ce87b6823ffcfab77db4b2fbec',
 'frontend/src/lib/effective-permissions.test.ts': '0dc3a92e052ce4c32fe6371913b8558529abfbdc25a582b37c0e8194f1a5eeb2',
 'frontend/src/lib/effective-permissions.ts': 'eef55880a00601b9b7aade6b570e4d10004ecaf6f2c509662006678a92b81414',
 'frontend/src/lib/erp-api.ts': '2e0af17b0b61334ca2a5aa03caa5998e62e8f2e3c73c8929309c9b7b168e4af1',
 'frontend/src/lib/operational-context.ts': '68eca76c2c1a8eab09c2b4cb4677a4d6894796dfb16000bfbf78c70982645137',
 'frontend/src/lib/owner-workspace.ts': '021b1efe8f67bb5f42717ea3576a45016e1c0f38e6734feeaab4e66c04a10313',
 'frontend/src/lib/paid-bill-admission.test.ts': '41791322b8452f6c40e3c52a4b9d4fab2304354c1bd7d256799e4d78b2bb117b',
 'frontend/src/lib/paid-bill-admission.ts': '9424bd172fdb0b8484a3285ac11815ac888f0e1fd3e7fef1fe6ce472333bd6b1',
 'frontend/src/lib/paid-bill-api.test.ts': '2e04d15f87fac94644df393bc64935f9258eb5f7cf8e399ec12040fd00768653',
 'frontend/src/lib/paid-bill-api.ts': 'b163c3c446ac638ae2ff080362f8034232b1e7b63757b4168a40fdf4fe928cce',
 'frontend/src/lib/paid-bill-context.test.ts': 'd144b4e141bfa14816b3948aa5212adfa59796809f291dd8e3e608bc549e9076',
 'frontend/src/lib/paid-bill-context.ts': '34a45a5e5f0ec53da23517cf36091f8def0697bdc05f42843af028d4e5101e16',
 'frontend/src/lib/paid-bill-contract.test.ts': 'ee11000bd7b58a78e3624266a6e87d367a8c13604fe38e1c742673c222afec80',
 'frontend/src/lib/paid-bill-contract.ts': '324d89f555250525c6a4fef652eef711f5161bc3d70c40e4d26db8a2d71e6e2b',
 'frontend/src/lib/paid-bill-historical-api.test.ts': '70ba8d40607872a3e904e038776df78b0a946b012947bc525f02f52c92943531',
 'frontend/src/lib/paid-bill-historical-api.ts': '99391feb33b5b4e04a0f6faa6157751c57087c1caef7aa1f275e197588d1ff75',
 'frontend/src/lib/paid-bill-historical-controller.test.ts': '089602550e3f309523d32ca07868fc286e4df2a46ad95477f75994b9bdc0a733',
 'frontend/src/lib/paid-bill-historical-controller.ts': '95000b021bbcdffb5a825347de678ade60258bfe3fda27f2ee373c6045279930',
 'frontend/src/lib/paid-bill-historical-lease.test.ts': '4b27debc3213aaf78942247aac865d67f3e3117bc1db9911ba6b79be164a776b',
 'frontend/src/lib/paid-bill-historical-lease.ts': 'feb8bbd58eddbdfca2c157ba7df4939bc2836cd37509f1f258abf368d64ebc0c',
 'frontend/src/lib/paid-bill-journal.test.ts': '91e3a2fe92ed1c4a85c19ce03907053c09860501497b528b62864e9da5985fd1',
 'frontend/src/lib/paid-bill-journal.ts': '84e0d736fc48b00cf9fa84e2871e673ecc637a2d8b151085ca057e60fa626a1b',
 'frontend/src/lib/product-profile.test.ts': '0db34b8c415f5f7c9d3604ec7c457c5d9a33a3bbb9009a82678a2039302a37fd',
 'frontend/src/lib/product-profile.ts': '879bb4adcbe207d23dc3b26cf22422f090dffb96e64f8a0648303d648d7f912a',
 'frontend/src/lib/roles.test.ts': '24c1c8c9561931dc66c99c998a09353c803c4aced370ebddac8edb2c2b5d26c2',
 'frontend/src/lib/roles.ts': 'b2a9d9fa8e0cdc17ea09ad6349f005034cc0876db9f1332448307799eb5bf22f',
 'frontend/src/lib/root-workspace-epoch.ts': 'aaf0101d61e9f6ed0807ea7e6edab638ba2b336e93acb5675d25ffa30dec8b7f',
 'frontend/src/lib/start-work.test.ts': '173b48e38d9a97288884527842c0100f684e18d91551d4cfb9c3a17c76c4620d',
 'frontend/src/lib/start-work.ts': 'f385319a9c31fd8cc514f6dfd05dc065add0abde788d9121f976b0799e320583',
 'frontend/src/lib/use-inline-workspace-focus.test.tsx': 'eb333e7b44522ba7806b50ba8bd4a3c00f6d53b25f4189a1d0ce293032060117',
 'frontend/src/lib/use-inline-workspace-focus.ts': '566cb20997ab6d11d06cd60efe0f1b9d33da2d38ce365b474ef715d26de0dfaa',
 'frontend/src/main.tsx': '9b12df42e2445776e4dc5d3ed8e10c13be2bfb79d3662d32ab41ecdc728353a3',
 'frontend/src/modules/auth/AuthContext.tsx': 'b237400c2f107187f8643ada9b469ea8fcaaab05d4f642b9024c8723a04db9b9',
 'frontend/src/modules/auth/Login.tsx': 'b5a7e1edd76a3a50ba3c666ab6fcc3d0b7b2fb6db73b1d66753678cf90983356',
 'frontend/src/modules/customers/CustomersScreen.focus.test.tsx': '736a4e48f6522082149f2ec928660fdd5dd0cdd552cfe590c62ef5b7aa73bf41',
 'frontend/src/modules/customers/CustomersScreen.tsx': '9c55f71848622e2e63a07e55e5c19daf72543c23e7dc919aba60bef2233d8779',
 'frontend/src/modules/finance/AssetsTab.tsx': '273e7a55717ad76c74464756ae5eba2c37916cb4e0bcfa229a83740c960b6c1b',
 'frontend/src/modules/finance/BusinessViewerControls.test.tsx': 'd25e874a3c95f23232d8f38ba06322a748aa8037228802db020533461e9fe3b6',
 'frontend/src/modules/finance/FinanceOverview.test.tsx': '44c3ed0c9e7fdda16792e34718716570d2911953aedd3f26c1b75d238e0e01c9',
 'frontend/src/modules/finance/FinanceScreen.tsx': 'cab17f4c79005f91e4ebcfc3b89cff388ddba9fd93d0d98cc46020ce8b675912',
 'frontend/src/modules/finance/ManualCollectionsTab.test.tsx': 'be56328cb81864680e1d003b1c8b7b56cb5fdd92c8cecf816d9e437fad8122da',
 'frontend/src/modules/finance/ManualCollectionsTab.tsx': '492e4e7ee7a937b07f27c23f2d20a2498c11e54aaecba3c5247e2017936acd22',
 'frontend/src/modules/finance/TenderCorrections.test.tsx': 'c7cdd43b42b2d4391b26594213aece092735febed98ce3dbf9b1f539a725e089',
 'frontend/src/modules/finance/TipPayoutsTab.tsx': '521f319f5bc00ac5341899ce415cb86b2b6ed03322a677088d4b52be34341fc6',
 'frontend/src/modules/gaming/GamingInlineShift.test.tsx': 'adabffa565e72f3d7c1cff3dc540049ef379fbd92ca36801a53114771da231a3',
 'frontend/src/modules/gaming/GamingReadState.test.tsx': '7e21f8826a98a7634627d1cce00294119c53081dfc8c26fae5b0dc1d104fa042',
 'frontend/src/modules/gaming/GamingScreen.tsx': '2a2a7fedc6791abae7d9aa21f3fb86b470fcfaf0dc8b991c4ef17d258a1220c2',
 'frontend/src/modules/inventory/InventoryScreen.test.tsx': '98adcf4b39b9be511e8e8d4cb82969c43ac711d2592b00603694b115643e8374',
 'frontend/src/modules/inventory/InventoryScreen.tsx': 'dfef4c0f4c0c9c68abca0bf8d97ca5704c10311d2c448e00181648e2dd60142d',
 'frontend/src/modules/pos/HistoricalPaidBillRecovery.tsx': 'ab804bde48582118639f34add1f3a1001d57133de5798911ca950d84e13a3a66',
 'frontend/src/modules/pos/LivePOSScreen.tsx': '01590068a39841850851250a61329a26157792700d6aae2abc0130eb067261f3',
 'frontend/src/modules/pos/OperationsReadState.test.tsx': '9cdb0c66be9661d64eb8c906d204e99a54b75abc1c6485730633498f4068f747',
 'frontend/src/modules/pos/OperatorRecoveryScreen.tsx': '85a6bf4e91dc866a80eff5407eb9b5ed57b4ebf9077e91d8861a96bb5cc041ff',
 'frontend/src/modules/pos/OrdersAndShiftsScreen.test.tsx': '69e77baa61b26dcc51af462d2585ee9f7df117856130e5113f3f9d7e2afd0b66',
 'frontend/src/modules/pos/OrdersAndShiftsScreen.tsx': '65d049d21f8eda5350d5a0cf0424fac93aafd4007d178ebc4d469df1093457ab',
 'frontend/src/modules/pos/PaidBillAmendment.test.tsx': '8c8082e83fdb73403b6ac1a941ed091c35c7d18b91f14122bb226aafe6b53e2d',
 'frontend/src/modules/pos/PaidBillAmendment.tsx': 'e1a7f8da5a226cefb92e7d19cac2ef9dc5df36d9239d7bb8d6967d4b387c01da',
 'frontend/src/modules/pos/PosPermissions.test.tsx': '6c03b055a2a29d1b48bd943148928d2f5da7c2a2448deb2d1bc38a61ae75e555',
 'frontend/src/modules/pos/PosWorkspace.tsx': 'bfc09ed9d39141caa439dd3ac3d94c4bc2629c7e3a5057ace3c892668f01edc0',
 'frontend/src/modules/pos/ReceiptNoValueCorrection.test.tsx': 'eec44ab5d207715abad99db3ea97e32379e311661cd1c448ca44b79ca5bb0af3',
 'frontend/src/modules/pos/ReceiptNoValueCorrection.tsx': '25ffadb95507c7ffadc50f8ee29e116b648e4f743dc999b120ba58b7826df1d8',
 'frontend/src/modules/pos/RetainedMistakeCorrectionDialog.test.tsx': 'e7cf53dac56c551163300c663704b567d1ddafde9a5f4c4ca16530aa7e27ea48',
 'frontend/src/modules/pos/RetainedMistakeCorrectionDialog.tsx': '309b1f0af8e58ae13a8a2cbf2c0b4ba87daf6e0edfb6730497fce4250d14065d',
 'frontend/src/modules/pos/receipt-correction-journal.test.ts': '8fc27482e7ce2b2cc1a7d1587e9210cd18b081e80081541a22e5abe75da79c8c',
 'frontend/src/modules/pos/receipt-correction-journal.ts': '7771ad32a52b7b4005728f631e30238a69e978ad1ee20eb388993c7af1500fcf',
 'frontend/src/modules/pos/receipt-paid-summary.test.tsx': 'affde64f9ec1f57dd235ed9f409e4f905adda85e4272eb210cea55e40810d66b',
 'frontend/src/modules/pos/use-paid-focused-field.test.tsx': '18aa3a8bb433b4ab0b4c827c0c22da9bae6d2da258b5377519d47e9c37cbd38c',
 'frontend/src/modules/pos/use-paid-focused-field.ts': '1db65f564675f68fabe001f04829a8c23b8a606e4200fedcd3a441914518664f',
 'frontend/src/modules/refunds/RefundsScreen.tsx': '4725b000add8d5b584119fb3243fe7612b9d602dab42c4ac3c9925241eae6998',
 'frontend/src/modules/refunds/exact-refund-task-screen.test.tsx': 'a36f651cdc2b588425674bdd79d2a6a09afe1328ba3fb2b35cd01da91fdf34c7',
 'frontend/src/modules/refunds/exact-refund-task.test.ts': '309a3f222930ed86fde8ee6a3059131a557f25bf1014d0c79caaaa2843ebb80d',
 'frontend/src/modules/refunds/exact-refund-task.ts': 'e1dda8b3dbe2042eabceeebe0a0f3102616f1a88c13a47bed905482826960eba',
 'frontend/src/modules/reports/ReportsScreen.tsx': '007d38d896e0e83321528715a5f7e3fa7d23f31fae34bff6943ab2838789508a',
 'frontend/src/modules/settings/SettingsScreen.tsx': '1f8de5cd62b93ff2c18d676431286af963927080bdc15ac43b7fd2f162a53cf0',
 'frontend/src/modules/settings/tabs/AccessControlTab.tsx': '90b6f25c46945ca3d8e1c3370dc78d88b237cee66dac3f7f38325c71025e23a5',
 'frontend/src/modules/settings/tabs/AccountTab.tsx': 'f7bffae30ff8dbe9eab3613e4cf9e6bf00566768f64eaedb623c5524b010eaf6',
 'frontend/src/modules/settings/tabs/CompanyTab.test.tsx': 'ab44b0666e1e0ec938f231d4f394d240394c223c199418a219687c8999f8f96e',
 'frontend/src/modules/settings/tabs/CompanyTab.tsx': '3536d94812e42265984a80bde107685dd50d5ef86d54625d4c15b92f99d91195',
 'frontend/src/modules/settings/tabs/access-control-policy.test.ts': '43235be33955e51ec56c2ddfedd1c50d15d0742a7b0f8086ae41dc23259eaee0',
 'frontend/src/modules/settings/tabs/access-control-policy.ts': 'cea9f9cbf243ea30da6e8af070f73a3c0f9730dd06e44c7f9dd17b2559afb8f3',
 'frontend/src/modules/staff/DailyWorkPanel.tsx': 'a3f6a5685020bd7b0e15c804f340f2559b65ddde48b96d648b2da934e373d426',
 'frontend/src/modules/staff/DailyWorkWorkspace.tsx': '96ad7650c0f05217a0b22073055524c69c85421ee733baa47b88c13c6ab6181c',
 'frontend/src/modules/staff/SharedAttendancePanel.test.tsx': 'c8e53fd6f3e56dd80bd55d34b19bd45d312a26f8936e7528339080ccc45bdcdc',
 'frontend/src/modules/staff/SharedAttendancePanel.tsx': '6192684da851a22edcf4291c8ef0409a799a8d172c30693a5445548e71db84d1',
 'frontend/src/modules/staff/StaffScreen.tsx': '6906f432d2ef019bdb1aaa90573da467a1cc5b98fbf4729c37847f216f69587e',
 'frontend/src/modules/staff/StaffTimeScreen.test.tsx': '9a65ec3513fbb1cebc87fc7bc9942c3fec685754e5a62acb22a129401a32954d',
 'frontend/src/modules/staff/StaffTimeScreen.tsx': '30e5ad86f48e55d93fcb54b10950a50ebebbc05ea8a39fde268b9a1f673a73de',
 'frontend/src/modules/staff/staff-edit-policy.test.ts': '0b78aed7dd290a9126cc2ebf92b1afff3aa0f1fe70ec5eda1e3e8f028085d1cd',
 'frontend/src/modules/staff/staff-edit-policy.ts': 'a49ff80bd8093d43c369f604ba89ea6134157a18d5a78bbca456d3812eb8a89b',
 'frontend/src/modules/staff/staff-password-paid-admission.test.tsx': 'e7279835dd548fc625ccf61c8c0780b9a28b6e2bcbf63637dc543b822f7c2d4e',
 'frontend/src/modules/staff/staff-time-policy.test.ts': 'ab928d64e2eafc85494f942ea46bf3fd0c6c53f515aaf76259fd5eaf061e5b21',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/staff/time/SharedAttendanceControllerTest.kt': '8063838473e8459621aa06e3c07b9ec65fc8fdaf943c51d276b1afef4552d115',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/components/LiquidSharedComponentsUiTest.kt': '0a8efbf3cc5c8ee91967eb0ac9d10066d0b7a0480f076ee45b35c6c196b7e54f',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/TerminalSelectionUiTest.kt': 'e8f30957c7397e6728550a22eea3d12fe41ac2cbb3b55cf2254fbacb29a5ae72',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/customers/CustomersTableUiTest.kt': 'b28e681c060a8b7e4c746141e500500fe1e767e86e8018ea1c0805b724f26069',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationUiTest.kt': 'bf3dace22fd18a915041487fe8843c66c7a84843dbbd6c9dfa741aa182a03f03',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewUiTest.kt': 'd62f5da7b9fdff85c4f12c2bce0a34f6ea777c8bba099fad897bc70b85ab4913',
 'frontend/src/modules/staff/staff-time-policy.ts': 'e8101eabdfc39157777428b8e026f619480d830545f2b4adb0e08b2515bfed2f',
 'frontend/src/registerServiceWorker.test.ts': '3e3b7a250304d02636e0e553100de46992e3e02494db7ce00267227bf4273dfc',
 'frontend/src/registerServiceWorker.ts': '0cba9ee2ad0a86a3d49b53ba5fd9aa06a116e5ab38036b6a871a7ae2ca8c2b94',
 'frontend/src/test-fixtures/paid-bill.ts': '68598b5b80db0a50ab19f7362dd124007e8e3fd95eb0569c0faa96c6d8ce4bc5',
 'frontend/src/test-fixtures/root-recovery.ts': '6a8a9bb41f25d513361ee2123e6fb0413086b64a22487fd2bc7c696b60323248',
 'infra/docker/backend.Dockerfile': '14d10f5b7e5e54fe40694d7b60d59738ed8b67a72f2d5f949c7e4c7d89140e63',
 'infra/docker/caddy-zlib/README.md': 'f0949f69b77712a0431f60af62e797d4441e1fe7b233142167e48655001de038',
 'infra/docker/caddy-zlib/runtime-probe.c': '5add619f241be021a6bae5bde641266e672c45fac821aae4508c417277c47cab',
 'infra/docker/caddy-zlib/verify-official-zlib.sh': 'a673cb4dd14417cdf527d4300847d02dbaa333a955077163ba5f25a890fa173a',
 'infra/docker/caddy.Dockerfile': '5acf0c8d434e68fad9a388fce0d1f7877a37b082db08c0dbdbb71404691f730d',
 'infra/docker/cpython/README.md': 'd60b00d63224462c8bf56ffa9a94d9d17a2ad2448bafddcd37cd3912005f3b16',
 'infra/docker/cpython/build-hashlib-backport.py': 'b0a11ff3f686252d7428b05c6b6f496c2431b56016fb65f730a5e748bb882654',
 'infra/docker/cpython/cpython-7d9da920.patch': '346c4b31e1cdd87d08cd2e79dbbcc00e6e8c6d47bdb045346be7bbf40c283fed',
 'infra/docker/cpython/verify-hashlib-fips.py': 'bf68db56077fded82f43dc6b6f7dd9f9d734348c425cef0952ca13d29c765275',
 'infra/docker/frontend.Dockerfile': 'ef73e061c5b1fbdef6c50a65d1a94a54863818126c161643a95304586f796707',
 'infra/docker/postgres.Dockerfile': '7c2917c3909ee6c6c092ba7b1283782341a92cfc98da462ada5094438ef0feff',
 'infra/docker/redis.Dockerfile': 'd88f5607d18ce708011356dcf373ba4fed643be9365c13b5d67a9eeeacfd722a',
 'infra/docker/verify-backend-runtime-profile.py': '47050fc151188f655f0af8c2d38b90b4fe07cf1d776829412c3d6a2a55017aca',
 'infra/scripts/install-on-vm.sh': 'f9e0c2cee79d3584c7bd72de145f31afd187b29c8e0cabe34bb4a744995e14c9',
 'infra/scripts/run-hardened-image-scanners.sh': '1057a67e3921cf7ab8e2769b7809f2907361e5f2234dce9a5c57adaa12b649bb',
 'infra/scripts/verify-build72-readiness.py': '6ea525dcddc7e841eaa3353ff93250199d2f6ee3009cfcc1811da223a3d0bd76',
 'infra/scripts/verify-build72-transition.py': 'a8c9182bd744fde1ff4019c55f7ddd8f6f9579ff49677d3ef7464c0bd7eb818d',
 'infra/scripts/verify-build72-upgrade-runtime.py': '5c1a48733f13d75edf8c3dba16c620612ca87b5f89df5dbf88c40593a8829a3f',
 'infra/scripts/verify-production-runtime-images.sh': '73271faac5decb05871193c2bf5f98e0c87be02a275ff70dc5f85ca8f0ab2ba0',
 'infra/scripts/verify-zlib-vex.py': '521d9afdcf42b27af9d5a66db0c622923c9db1fa4e17622533423a263e9a5419',
 'ops/stage_android_release.py': 'be366a445e8e3085ba369a9ab256f74a6a95abf5339df2ef37d286732b67b916',
 'scripts/run_android_instrumentation_ci.sh': 'ca8c6639c73fd41f4483dfe0c82c967309078398af4529d2ad68d677c8c40699',
 'scripts/verify_android_instrumentation_shards.py': 'fa04552ffcc5902aabb0eb636dc13cf911b88e68e1364f17c74c71d6a123d8e9',
 'tests/test_android_instrumentation_shards.py': '25149d3aabce18dbbeddb0aea375701bedadee0e38182b189e204ee2721ed5ab',
 'tests/test_android_release_pipeline.py': '61aca24758fe3dd959260fcdf32f19b3265e78f8f9dea0f9d9e85d074b166a83',
 'tests/test_android_release_staging.py': '5ebdc790f1b0b15aec409cec86b413487bb8ae3a5d49d82f17ff11dcf1d58320',
 'tests/test_backend_runtime_profile.py': 'f8bbaa1aa026a898d0785ae02f64bf47115171a61603a0baa40d05e217b91929',
 'tests/test_build42_pending_compatibility.py': '811c8569352103b35a5ed7733afd320881ec825e761027d8e5d49c61ac24bcd0',
 'tests/test_build66_transition.py': 'cf9f2086d7ae5a7f1defa288801f9c1af2f2db571ad00b626840477d742beb84',
 'tests/test_build72_readiness.py': 'a01802c691b3050411f22990173e61b0e0d508fa0b25997da88e03ae8d5ea839',
 'tests/test_caddy_dependency_security.py': '840bf03d6e36f348f5d9d707cd2ad15ea5875b549879d2b7c9a6542a118ecce2',
 'tests/test_ci_docker_connection.py': '83453eca762f227a1646534b7627117be59867cf122062bb1430e6a19e652731',
 'tests/test_code26_physical_audit_lane.py': 'd2b0abe0aa2d102bd251327b488cf3a8fda06d0aff5f01cdb1dc6a7e31365a70',
 'tests/test_docker_context_safety.py': '37c65ed3e6609475caf677fb804089310e97507560ac9f3eb44bd03750819d79',
 'tests/test_hardened_scanner_runtime.py': 'b4ad2eb8aaf37c1b32ef03efc4083cddc170659bc30a42e16555d5ac93235b71',
 'tests/test_installer_firewall_idempotence.py': '09eddf06f7484a1f2c4f1f7881ed1ae2b2fa7cfa6ef4ec137531bc0ce9443041',
 'tests/test_official_zlib_runtime.py': 'd9882f8752e522a471daebb103e8892f924479d32974e340bc70727ebbc56701',
 'tests/test_production_installer_safety.py': 'dd6032cbe67b4d0c83bfb2badad27c5e6cdd2c050cd67ca6ae047d7259412ea8',
 'tests/test_unreviewed_build72_hold.py': '862ca43fcd0df0e342c4517d8e570dd3076254b24fd182c3f6736459c5558b04',
 'tests/test_verified_pip_bootstrap.py': '43e9829a713577dbf7b550eaba03abc9f3c5fb6f99e9c5934158b5974d8ab30a',
 'tests/test_zlib_security_remediation.py': '3214117cd45745f50db24dbac9494f0c3ec1a127ed77496836e72aed68a728fb',
 'tests/verify_production_installer_lock_metadata.py': '912d8c7cad665f81a8c3919f944ff894e08082ed6db196b6e441ef2c2a7b1877'}

REVIEWED_CODE30_4_BUILD73_SHA256 = {'.env.production.example': '784386e8f33c4a8df6de4822ff6abf5ec7b317e80c14a6bf44b77abe5f3d1d94',
 'PROJECT_STATE.md': '5c4a54ae804f70cfd6c07762cbc23a3115c96c89a32c18f4fa5c64f39903ceb0',
 'README.md': 'c6f7b9e6c05429d8c20fad110cc9bcf7569ab3648213fef34506406e1a863ab7',
 'android-native/app/build.gradle.kts': '39ff4a128aadf16566a603aec62356ea260b3ea95690ab0182756002c7e348d2',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/PhysicalSmoothnessUiTest.kt': '4f4fb6a335f5e67fb84bdf4df2360b06be0b5d8241784a0833032621e9c5f3cb',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '595e9d7104c51c390877c4fbbac381a6cf8421d39e6167f792ea60423fd954e9',
 'android-native/settings.gradle.kts': '6d058b77d9c4af9a4f2de2bed076daaa0d7c4eee6bcb835f9d3ef47feb0ba0a7',
 'backend/app/__init__.py': 'fec581423f9ae83e3f84f3cc9bffd6697b22a8e386a4e2469632e2ccf20ef92a',
 'backend/docs/POS_START_WORK.md': 'e5b11c2748b4c1139cc625b1d6d140ff1843cea93037da460cce6b47147560d6',
 'backend/pyproject.toml': '4f99ff37e97eb46f8efd3cc12251b499e37819022c0d3c93041b273eef5f4444',
 'backend/tests/unit/test_release_contracts.py': '014e7598ee56d7e2c325aad0a31d8b0ca9fa42e32c774288ad0d4fabc56ab74a',
 'backend/tests/unit/test_remote_assistance_contract.py': '9de61d944666130d1036f2da2e986219d04015c1a3ad62b5b9f9f0716c61c79f',
 'docker-compose.prod.yml': 'bb527b5f409cf8e76cf973e546202d7d0af34d1d1e9acd65071c35bfe2d8225e',
 'docs/V3_1_66_RELEASE_CANDIDATE.md': '207be705ab7f6f003fc5a30982a997a865aabee8948162ba628cfc3698b58795',
 'frontend/.env.example': '83742553a94772ec2015f0fce89a8bba4bf4277d8e1783dfbe07f2873cb52322',
 'frontend/package-lock.json': 'f345cf9cf6167b4da5cb5e5d4fbac6c065f0024b37a95f9c8d4d222ae7a53e0e',
 'frontend/package.json': '0e55758b4abef5d6c8de491e4d8c9592050937975438ff1048a45eebdbb3561c',
 'frontend/pnpm-lock.yaml': '8be15bbd04af80d1f5b591982df40a43ac1edf7247190c71fcf1dc0e076ce669',
 'frontend/pnpm-workspace.yaml': '458c979159f56678a7337e8161138a32aace8e535b4090272cc27a5a012620d4',
 'frontend/scripts/verify-picomatch-extglobs.mjs': 'c2d0996ecfcddeb89c04c161a3d4161a5183f687a4487dcda9d56780d751954a',
 'frontend/vendor/picomatch-v2/LICENSE': 'd0cd141b0c322fded5dfad1d4645bb2fedfc05b7321fe1009469638190d59ef9',
 'frontend/vendor/picomatch-v2/NOTICE.md': '2e6761da0e68c03a2d9493c5740e131fa899ce855d1a4c58532fd3340dccf793',
 'frontend/vendor/picomatch-v2/index.js': '5695ff5dfcd5a338a40630bd506056f2950bcb08fe1cc068519cbbfe60add480',
 'frontend/vendor/picomatch-v2/lib/constants.js': '980225ab847a88a784f6d315557b8434f7742b2551ce20e354455c61b938c0a5',
 'frontend/vendor/picomatch-v2/lib/parse.js': 'b216da71ff9f39f61c46878a7f1a8e67ec6e04e574c806fe798e016d0a789bb4',
 'frontend/vendor/picomatch-v2/lib/picomatch.js': '2cb169cbe17d356036c5f62a377318b85e30817877e59797842aec9d8b15f54b',
 'frontend/vendor/picomatch-v2/lib/scan.js': '227fcc994a477ea95c5a0435d32783566334c6bd0dcc4a103029735ad8c9c535',
 'frontend/vendor/picomatch-v2/lib/utils.js': '809fc29cf35ab0aa76b99cad29182f62c0ae598902481d10f9868eaef71981ee',
 'frontend/vendor/picomatch-v2/package.json': 'a6a7812bacc6665b59016c6a7c62e5ab7f3baf7776e58514372aebc1cc9cc928',
 'frontend/vendor/picomatch-v4/LICENSE': 'd0cd141b0c322fded5dfad1d4645bb2fedfc05b7321fe1009469638190d59ef9',
 'frontend/vendor/picomatch-v4/NOTICE.md': '9056e925fbdfa37b543a93c8b4e64639d29275bc4234a046f8b8e744faefff04',
 'frontend/vendor/picomatch-v4/index.js': '02ae26406508e28f9ba0865be16cf77f0b33de6c4d4d49c212c4176df1d5625a',
 'frontend/vendor/picomatch-v4/lib/constants.js': 'c28f952d2758261fe5428a121add485cc25b03e0193633f649de903dc0e5e222',
 'frontend/vendor/picomatch-v4/lib/parse.js': '46c19521acb0aa05a48fd7a2ddcb7b737b1fdbf289780bca0413c49afe8903b6',
 'frontend/vendor/picomatch-v4/lib/picomatch.js': 'fdd249d7ffff853f3bb1c77eafc8baa1a437bea85a94c35877b83c6a40d9ca94',
 'frontend/vendor/picomatch-v4/lib/scan.js': '6457a1764e5c2e543cc3a0c00ce12ebb3764097628868198370b64d4e642aaae',
 'frontend/vendor/picomatch-v4/lib/utils.js': 'f04604f70cd1a3f6ace80b84766468674ff38b4bb83818d2ef1d81fc6355f935',
 'frontend/vendor/picomatch-v4/package.json': '69462602c9f9e78593939f63b1250cadeb424e23d2d4c5d1c465b69691fcb024',
 'frontend/vendor/picomatch-v4/posix.js': '5695ff5dfcd5a338a40630bd506056f2950bcb08fe1cc068519cbbfe60add480',
 'infra/docker/frontend.Dockerfile': 'b660bf4417b4a86eb19c19ecb43d259fff989a98232f1fa7d7cd24928f74d1d2',
 'infra/docker/verify-backend-runtime-profile.py': '404f77ab199ed54b565510da2de85e83f3cf6073dcb03318561da01dc6d05246',
 'infra/scripts/install-on-vm.sh': '2ca07948170e8ab0f424bade357695985993bf16d391d10a0c26d156ad387781',
 'infra/scripts/verify-build72-transition.py': '97331f2a339afe11823ca72d5267875126feeddbb325412bd46f1bc817dc9dd2',
 'infra/scripts/verify-build72-upgrade-runtime.py': '98b8a94c8506cab3bc2fda6c02c7da71285151405edbd4cecaf36f257ad1373f',
 'infra/scripts/verify-production-runtime-images.sh': 'b766905c8b05dd095c3c3915989df7c47a7f6b811fecf382c4e235f1186e35e0',
 'ops/stage_android_release.py': '2ec7913135dd5c17d366ad6f18c27d8279b0f257bf1421bafac9206c891b974c',
 'tests/test_android_release_pipeline.py': '5bbb45c3aed57f86877cb0c9901d61bd7e6d13c5283a68a41eefd9dade5eb5db',
 'tests/test_android_release_staging.py': '704cf7f83b3fc88bdbe450a6b6f4b03602884eb207f21b75bc2d301159ed07a6',
 'tests/test_backend_runtime_profile.py': '41601456f530c68b1237da692c97991e49fd8af30983298af7df4ed818f9c348',
 'tests/test_build72_readiness.py': '4f358a4e16953f61bb5cfb45106b4470cd648120e520d1bc7e011dceb2b76d3d',
 'tests/test_caddy_dependency_security.py': 'febb1927ca3ebd35fb7fef041c4d91c29f9116c575a1e4267ac0f0320675d47b',
 'tests/test_code26_physical_audit_lane.py': '6084944c232219034920a7a2b1ad55a49aea3ede5166e39fcaa8dd8ed2a0c561',
 'tests/test_docker_context_safety.py': '8a5efb58e1c7f74da0469cbaa9b555e164bf6a74fdaa2f17a38e546421545397',
 'tests/test_unreviewed_build72_hold.py': 'ecc58e5239077158a1d1d01c6b96c29b29d16019b5594345593cb5a9c197215a',
 'tests/test_verified_pip_bootstrap.py': '4f53b2a9886e039435e7aeec1113fa17ac1dcececbe186f45169032e12f13f6b',
 'tests/verify_production_installer_lock_metadata.py': '3f05abbbb236b4c69b1133ede9c04397bf9c9bbc819b621e9260322cf43bcdf3'}

REVIEWED_CODE30_4_BUILD74_SHA256 = {'.env.production.example': 'ac7c7f01191230bd2b1e7fc90d1e0c320b65b24e3630061f8282a513e3a9a99c',
 'PROJECT_STATE.md': '9e1cbab17cc9a94bd01ae24af7c6bc4b7bb4324379b74d52d413434db7bd4234',
 'README.md': '2adf428e6b67a150f76f9ca8e012f29b80330994975f3666dead9e1fbf6bcefa',
 'android-native/app/build.gradle.kts': '6a204f44fb7d9ef7cb80b312a81c0e626d78b85f004744fdc514f0287333688e',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/PhysicalSmoothnessUiTest.kt': '3b353dd6fe122daa3ce36272b56dbc2693ec1b608c994977d85ad84a5d9c70c2',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '61ba859a9b5a11ddbe3ae4e744ba09a97ccad7b4a18eca208fc72d357df7d505',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScreenshotCapture.kt': '50ae790efaa10bbed83d1aad089cceedbdb31dcf14ec64b93fa52017e99ad5b3',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ControlDeckFullShellScreenshotsUiTest.kt': '2a50cd81875cf389afddea64d060377126fe1d2a8b5008aac103984104fb971a',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '46faa0020038f51a44bd85f4fb3ba4a4f32e3e0ebf45477d2c12050c3c4e327f',
 'backend/app/__init__.py': 'ea127ad8ee6dc08c2f79828c6d2fd41ac187b6c3abdded846957cf333d2bcefc',
 'backend/docs/POS_START_WORK.md': 'f2773546c1c97430d6cc7e5364907ee269c596b00a6837d7146103be12348871',
 'backend/pyproject.toml': '9c3653f02f0bed5b009744ffdde8bbde5cb0da2e0df9b7e7f73cf490fcaaf38f',
 'backend/tests/unit/test_release_contracts.py': '8bff16dc4cf3adc14c438ed8b09a41db848956ed03a5797c7a14909c42a4c323',
 'backend/tests/unit/test_remote_assistance_contract.py': '54ab134e713db98c974f2ec57a505d6c8d9df6cc6e040a586c0b5ce0872a266b',
 'docker-compose.prod.yml': '8c860f46197f6e9ac7a5bae5989aa3babc38b7a219098cfdcaf486d42a922331',
 'docs/V3_1_67_RELEASE_CANDIDATE.md': '1e9056aa35b9bdae604183d2117d40f98ae5a01d70206a7b54ff47f122d8ce6c',
 'frontend/.env.example': 'de20380a1f206f62cd1c44cff7b8e86e52f851ec0f529c09e54ac3a1bce6d8cb',
 'frontend/package-lock.json': '926e372b5328b8fa2f4d012d852d5fb48144884ac5bf840f0487c6970a44c4c3',
 'frontend/package.json': '02f8ad76ab39e882b5bc8fdf0de745bb0d2e94fe9564e30dee92c1660f18e37d',
 'infra/docker/verify-backend-runtime-profile.py': '4eb995f6bd9ea0e3edf03377ddbb28fe508d44133895d21b119aa103ad5e22f3',
 'infra/scripts/install-on-vm.sh': '5eb7c0eaf0f355014f8866f0c4faf25c81a0dbf94dbd06b0db9df85f3fb79ff7',
 'infra/scripts/verify-build72-transition.py': '3a0af86769e3faac9b9c483568682dadbbdfd91365fe7935ccea1be12fb1a6bf',
 'infra/scripts/verify-build72-upgrade-runtime.py': '9a6a614921780d65b56c2c345001aedb64d94c5693bb25234408664632f44c04',
 'infra/scripts/verify-production-runtime-images.sh': 'dd4d14e91bc176538b9a26150404e3698fd2bb3a1930954cb85163d3372ca48f',
 'ops/stage_android_release.py': '4c90dd9a9b3d588c199e9188459a189d1809394a29c5c665a371be083e63a9aa',
 'scripts/run_android_instrumentation_ci.sh': '90dab35dedae8f75fce494c4d148e4696eee57f4d7d517644716a232f3a15211',
 'scripts/verify_android_instrumentation_shards.py': '5ce503b0521da19be3053db13dff76723e6029c5a0983cd49b1a7bd9408f7402',
 'tests/test_android_instrumentation_shards.py': '632afc5219c358718c70b2283c83fa359d24321155eb0160b45c70bca3ce0e4d',
 'tests/test_android_release_staging.py': 'd357806d91fb18ee9e42f48f159326bcb93391438a4313cf8ebed2953ebffb55',
 'tests/test_backend_runtime_profile.py': '68f7e43d5f5cdd7b8d090e58047f6eb19c64669dd4102297ae8928fd9255e970',
 'tests/test_build72_readiness.py': '1555ad17d637b8adbd964757f7e9a390d4dd6041207fbbf84d75421838d1af33',
 'tests/test_code26_physical_audit_lane.py': '0bea0024f9ed6a1f337a0418519c1dce2c21b25705b1bc23f2063debead4d11c',
 'tests/test_unreviewed_build72_hold.py': 'c362bf077ec3f1d736d24f525d206730dbebd3bfacc4b03d41c8a3f1cf935c0d',
 'tests/test_verified_pip_bootstrap.py': '330f5cb74a6ae710b1c52a461e2131696211aafa0464ae79dc65bf9657eac0a5',
 'tests/verify_production_installer_lock_metadata.py': 'ef80f9afc5733d1389d6ece8660131fab2e7af08b27ebd9d1aaa78e29cb0ba23'}

# Separate successor overlay. Signed Build 74 maps and source remain immutable.
REVIEWED_CODE30_4_BUILD75_SHA256 = {'.env.production.example': 'cb328fa12c0e9b91003ce8bbc55ba860d19bb6e33be002571a52e446ae06c35f',
 '.github/actions/scan-production-images/action.yml': '604ce930de605ef58918759a04c7af1ec94506b1ae2b09f90c39d63f783d744d',
 'PROJECT_STATE.md': '9a23c759794a78002b22890663b8a07b73cf323884dcabd32ec6aebba7ed66d9',
 'README.md': 'b8e440b3601e4b6a2cfbba7f83e3c86a835c45aed01a2e28e537b62fabe15f85',
 'android-native/app/build.gradle.kts': '21971a4529829d96baea5c6c20264c31f2d96ca87b8a7edea14805c9db5759cb',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceContextInvalidationUiTest.kt': '442ebf311126b15824097aee83832cf8080a92ea0bdb0f532392cfd2fc3b9aff',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '0b342df943a4b6034fac173fa3be38e8f2ca25c957cc9069440cd3942ed11e6a',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/components/LiquidSharedComponentsUiTest.kt': '2830874eb4369027730a5b68a0ab7dc45b0537705fb06115cdd7f52eaa2da4ba',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/components/TouchRippleLifecycleUiTest.kt': 'f4a90ed893fc614eb35e0a8f07e52827cb64f6df2931e903335b1743cbd4bf0a',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationUiTest.kt': '8c8ac346bed081b6d74437bee71b667919f2bfc1d12732437f41c308fb5d6059',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '6e185dbe630480f6165b1941a45e6635cbbf3cef40038d590598557f2eac7add',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassDerivativeUiTest.kt': 'bdee6971d0b91f5a305e8b52f52ddaa8f910fd967a7fd70fe5bc33f95b0d6dd6',
 'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassUiTest.kt': '26dcfeee95841cb69147188978529a59e62a12d32e514b2f2d6b0bcb7ba4cdd3',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': 'd74753f1a976df8c8860bce60479f6631e0dca4bd473400978e7544b49e87979',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/Primitives.kt': '77ebd135957b50b180693a053f885dda5b6daf9c4e3c7754146a9e78eb4a66ca',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentation.kt': '39478ce4a52aaa0f95e25b722a278d41f88df8133698a3e1f4314141a372c97d',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': 'fd84be9a1737f9f0943c31994c5a8ad6b643729b6842f38701983c9ff2cf503a',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': '57e5d4f2163d68aa20706948243eb6e9c8c8981809ae1cd763923389e4344373',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '30eebc4ceeaebfac948f6582bbc357d262395e5aa12ace595eb70ae015cd43fa',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeFinish.kt': '1b4d859d6851b9b2a0a00dc578f9f455e7f942b34befaf6ca4f421702428cf9a',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': 'd0bc0421a9f70758715736cb8577a15f7e8f4aba8d708a12d5b0add29a4a72dc',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundRenderer.kt': '61eac7d4e49ca0067e168bce7a34aa2a4fdbf653e051bbe4e77704d0a360bd46',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceGlass.kt': '9fa9c3c14fc60e3549360265531bedcb6f20495428503385d90f174bc7355f31',
 'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceInteractionFeedback.kt': 'd0edf5753c3dbced37e71d786d268676b84b229ceff39459b30bece01185a023',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '4aa5c9973ce9ee462a0261b004726d71c99da7ba97cbf4f390831fd89f3a8b61',
 'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassPolicyTest.kt': '205f56e99139850b739817b5e2daa235c18619d8bddf7f2dadd7d255699a7bb4',
 'backend/app/__init__.py': '7590e9978ef0c7bbfaeab63f922100b55362ccd74192ba9fff32f6628a30d252',
 'backend/docs/POS_START_WORK.md': '9aeb86cd7e636d659220ec34de8bb77aeea620053570a342e3f27d7f962ee674',
 'backend/pyproject.toml': 'c554c9be8f3688362e4b01da0ff7b913673750160f723a866788f20d6543d4e7',
 'backend/tests/unit/test_release_contracts.py': '2dce05efc358251818a07b0883b2c2f6d4e7519c21527f03b502e30f5e411dfe',
 'backend/tests/unit/test_remote_assistance_contract.py': 'b64835d9e6ea97f0f1ea795e5e84bedeef1ad8bc727ef3782608e1341e4e9d0c',
 'docker-compose.prod.yml': '70c363f8ff5f6870704dbc03227e7d7905142e8fd8e6620661fcdd7f3001276d',
 'docs/V3_1_68_RELEASE_CANDIDATE.md': 'a4906f948fb8cd2f856c1b17ee800efc8e78b00878a9507efdaaa4521067af01',
 'frontend/.env.example': '41d4b2de478c5c622abe9c616637db58850a32441aaa97c7c2f2e0bd0cdd8931',
 'frontend/package-lock.json': '8f2bd6c86b927bdbbd10255c34a48c1cc75c6a9e366165bf388c2fe3e3768cef',
 'frontend/package.json': '057def6962b4f96871ee72ed41199447314add4d7a668760d185b8d9e7f8dbc6',
 'infra/docker/verify-backend-runtime-profile.py': '584bd377d8b051b0d97d97fe60e8cd0b7d0f8750ba7b13b680261d98dbc0ddcc',
 'infra/scripts/backend-openssl-assessment.py': '846825fc9f0d47884e56cd6e252bad6c4e867a2d349e413b0b185211cb752d35',
 'infra/scripts/install-on-vm.sh': '4de634110fcec4cd67bb4c38c7cb647d0506382bdfb7c6206d436c4293e72ded',
 'infra/scripts/run-hardened-image-scanners.sh': '7cee31bd0537df820bd0fe94a029b1e21bc068c5c22b2da781ca353489cc4538',
 'infra/scripts/service-openssl-assessments.py': 'e598b3d3b5d14d3e58008cc7ea1ec7a4384b13dfc511932c0885a9c43fe16409',
 'infra/scripts/verify-build72-transition.py': '7dbe22517fbaa8e7f35de20d5719eb963bbe42b72ee1c9e556e631574ae6d069',
 'infra/scripts/verify-build72-upgrade-runtime.py': 'f6f01e35381ce362763e138e1056e26290ad7b4544e4841de726e485ea753408',
 'infra/scripts/verify-production-runtime-images.sh': 'd697e3d6fcb9ad6f006904af1a1f2f7389cdac4af507023f48695eb95fe21753',
 'infra/scripts/verify-zlib-vex.py': '2743e4c2780b1e5fa4a19f3978059d247c6787a43e792575749a0f3b2b2f2c66',
 'infra/security/vex/README.backend-openssl.md': 'b61246900c54883b6286f50212f43f4efe6b0de2e7555cf52d9b35c7d10beeeb',
 'infra/security/vex/README.service-openssl.md': 'ee8a48f8a97d997ff17ff8217a788dc1ccf68d5fc43d79f2b8105064fd9680bd',
 'infra/security/vex/backend-openssl-reviewed.json': '3d38cd80311413765aabe730c2f699b98155c4634f98c3007850e498fdc759e0',
 'infra/security/vex/caddy-static-go-openssl-reviewed.json': 'd358db4689ba3e64baa93ceaa5f585add96f7ee17f038144ba7a4f025cc64eb3',
 'infra/security/vex/frontend-http-only-openssl-reviewed.json': '8af722d5698169766d293a1abebab1b394960cb488c8a74504f24dfe464c7bac',
 'infra/security/vex/postgres16-pgcrypto-openssl-reviewed.json': 'f381a5f54d42354f7bdad357fde3ced186ff448c0ffac108174867d689c7e83a',
 'ops/stage_android_release.py': 'cbb5c0eddd448d920cb05110eb2e489a3e4a225dc9b479bddb5b38f79fd7c1c3',
 'tests/fixtures/backend_openssl_reviewed_matches.json': '761500b346a490be2c9835ba68d2da97a96340f62f6db886d9efe97f99e3ab73',
 'tests/fixtures/backend_openssl_syft_artifacts.json': '99cc75e1e3881da50a8371695ffbe2f5050df17e2abebae2ec3f36dfeebc5361',
 'tests/fixtures/caddy_openssl_reviewed_matches.json': '011830c44373d40274e8c17a7311ffdf55a8db45c3bf8b1e014c83e7dd1695fa',
 'tests/fixtures/frontend_openssl_reviewed_matches.json': 'b01d8b8344f21d5abedd03f63175524a89eeb197b0492ec31ace69bd4b5fa2a8',
 'tests/fixtures/postgres_openssl_reviewed_matches.json': 'c2317c2c4b90cd594e165bd28a656392131d5d91128d0e27f99dd976f0675faf',
 'tests/test_android_release_staging.py': '09fd8bfb62a5ba23c6dedc418239e48bdfc420540149ea4c3d72a8b0591c5257',
 'tests/test_backend_openssl_assessment.py': '3dd33bf3ef83e5d98b78ba626c16fb844ae5b33c77d3912812f60c2c8f0cf68b',
 'tests/test_backend_runtime_profile.py': '09d80777c3f0bf6b2861ca96c2b1a680f867243681717c3ac0feecd1fd9a958c',
 'tests/test_build72_readiness.py': 'e96d747e39f7e0178a7a66b83bb0eba160d79c793cf19f821791b07440881f60',
 'tests/test_code26_physical_audit_lane.py': 'd78ec63e118e9ae906aa738123d8aa5b71a52195f3c931230a56f900af7f0e98',
 'tests/test_hardened_scanner_runtime.py': '62c9fb83dceffa8ba8cfc00017a0c6c0c53777e18c218f5a54b9e0b77a19ba4a',
 'tests/test_service_openssl_assessments.py': '232eaaa95e02425c58b2dfb9ed8fa1b2d5957c7c6396c87bf545a3f1155f01da',
 'tests/test_unreviewed_build72_hold.py': '3c57ce4912f9a2d43f348aa128bf6743b61981930fc61bf66492f4554e94004a',
 'tests/test_verified_pip_bootstrap.py': '2ea04239233772635f9681ec0a00a6b2140e0f890b61526c54b2f002ac1853f1',
 'tests/verify_production_installer_lock_metadata.py': '8eceb19678ff080ddcb6d6e4d6f71faef2d736f2d2b3641001ab67ec5186c9a6'}

REVIEWED_CODE30_4_BUILD76_SHA256 = {'.env.production.example': '0147b90e91a99e94ebda1f7ee47312add507645fbb7785533f5faf29817c096c',
 'PROJECT_STATE.md': '9b170fc10737d1fe7ff27e1f85dd85ba9b6b3e12e46dbff02de60b2a584f9883',
 'README.md': 'fa9622307629a14c095031d14de8cebe81d9a7930194050efeecf14a80e40005',
 'android-native/app/build.gradle.kts': 'ef31f252c0f0b20949839a565e6e02d7a10726750bf2378cd117c09bd2daa9d1',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'de8279ead521c8348317c07e47e78022449b4132d0645d8b9f7b40a373e7b358',
 'android-native/app/src/test/java/cloud/dcompany/erp/core/update/VerifiedApkDownloaderTest.kt': '47c611558d25df6d724e4aa59080607b8b3b3e37de0e83d7fe9e1a3097dc9c5b',
 'backend/app/__init__.py': '4c4af0814d8ac2df73cce7ba6541ccebd9579985f6ae78f44531e2728d525887',
 'backend/docs/POS_START_WORK.md': '0712a7309862ea5d9136a423218b3f89a18bf64937b0562bb102fbb0dd3db5c9',
 'backend/pyproject.toml': '5de4f58f1775e49fa2fb880ca579af1a4a7f16ee07e31ea550497b37b19dd7a6',
 'backend/tests/unit/test_release_contracts.py': 'c795238758898e615f5aa5f669e111ec6c852d48c867bf9fb7e2d7d09a8f6875',
 'backend/tests/unit/test_remote_assistance_contract.py': '12ca4c0b1cb74633a6c1584f7d9362d21d4e1d25db19fdd661b4090b2f500c5a',
 'docker-compose.prod.yml': '5eb9eb2701b91912fd29523d4218e94eced2bbd13bf13d03e065add16f703344',
 'docs/V3_1_69_RELEASE_CANDIDATE.md': 'dbd0c0f47312126bd40827ba2c43089493cc840429082158b17aca5629682568',
 'frontend/.env.example': 'c726355f5a766816ec51bb3c1b4fae30ba54b95f38357e4f426dbd91eaedd578',
 'frontend/package-lock.json': 'c270e43f2592d053dde6e5ea379b8ef1a5282a3161c816789e9ecaa1145cc333',
 'frontend/package.json': '6aa26f31d869b90d9e2193eef937be3293e7677c28563db20da43f21fc4cb958',
 'infra/docker/verify-backend-runtime-profile.py': 'e888b6613fdf290f1427fc738de3b22be02110c41a4a327fbe8a49404e873283',
 'infra/scripts/install-on-vm.sh': 'd3dd84078feefbc8294f233fc093339e29ba4c97bd8215e06375b33bf6ea18d5',
 'infra/scripts/verify-build72-transition.py': '8ad3389c5c74208fa8dea4a22d372956d6c9a4a090e3f61b609e1070f01de8f3',
 'infra/scripts/verify-build72-upgrade-runtime.py': 'ecedd14486a43270a2faa120b1a143e29a4a95011153833f67e41fd608b7a404',
 'infra/scripts/verify-production-runtime-images.sh': '32a17f5277fb1777c43a1ddd42f5028b5c3ce509610a6585c5b9ef8ea7af26e5',
 'infra/security/vex/backend-openssl-reviewed.json': 'fb1cc5b72a5d1b280c8d3fa711d7992cce5573afdfbc7f70bb664e1ca0a5e145',
 'infra/security/vex/caddy-static-go-openssl-reviewed.json': '88214c00078b5ac528c098700519adb878f4f0b8b2874e931505269908b49680',
 'infra/security/vex/frontend-http-only-openssl-reviewed.json': '335be7af10528109e42c518bc6d4beff257fc4081b035089a550757504259303',
 'infra/security/vex/postgres16-pgcrypto-openssl-reviewed.json': 'b8c2a76e1b72b66d168315e9c31852ef3ed2605c48501c807467c87b86c4e62b',
 'ops/stage_android_release.py': 'bf9f2c1515aaf7d30c0d02dbdf2c3f867e6f54e24ee238fc274866cfc2d3de33',
 'tests/test_android_release_staging.py': 'd061e89f524ff567761ab99a7bf5b2c528d85dc31a19095caae06300eb603caa',
 'tests/test_backend_runtime_profile.py': 'adcd34283fad48924c67af05f5094698df939458bba3a726d474ed498f3b1b95',
 'tests/test_build72_readiness.py': 'c13ae31ea113402a46eb2ecd7e9a762e83fc1fd7f9c4fca706e66b7c670f8804',
 'tests/test_ci_docker_connection.py': '2f016c627856acd5ece85bbdec222c75469ec653651e9f2f2916324809754fbd',
 'tests/test_code26_physical_audit_lane.py': 'f6ebde88c272c68bc7f632b37d9147106f3999ee5beee1dc6871102f099e617f',
 'tests/test_docker_context_safety.py': 'b27c7cded6318f3f12066b8a015e0666326b9324676bf25902cd821a65b3f77e',
 'tests/test_production_installer_safety.py': 'ab10314a8d099ae6b18e8699121caaf2e7894a0b6818c3856f8a3fefdad5ae9d',
 'tests/test_unreviewed_build72_hold.py': '204e0a6fae33c2fe088f6656f9ac73abf4accef4fea16b8d260c89a8aa051dac',
 'tests/test_verified_pip_bootstrap.py': '85ea1dd894b2b6ab46cc3bb69700bf3c144a572ea28d11d3c52fac83308e60dd',
 'tests/verify_production_installer_lock_metadata.py': '274c6a03d562cb6e091b220c3708a4e8b2f08b8ef16fb21d2f589e1cdfff66b1'}

REVIEWED_CODE30_4_BUILD77_SHA256 = {'.env.production.example': 'c1283dfec95cfeee36c84571dabb2a6eb5062de768b7f2665ce51d8f12060e70',
 'PROJECT_STATE.md': '00dc7fb70cda4603541cd8b2d8486e69b07d90eee0e5278d334ec3f845514f50',
 'README.md': '76ad14b92930b2826659f2cd9cdef7644f9eac9c135cfe3edfd7be2c74fd63c3',
 'android-native/app/build.gradle.kts': '99dea936b935270b93758c4ff8e26ff4b30f1a7a23777cd68396b332ae7d970e',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'f45bcaf0a482acb1f04e8a4b54b1ddd2c63318f14be544bc76c566ce6cfd01ad',
 'backend/app/__init__.py': 'fe93375fce84382d88ed69e7a8b3b0ef8de6863d0c2cf0a6edd06913ebfc67ad',
 'backend/docs/POS_START_WORK.md': 'fc0acff1ea685d84686fefb54d39f546ca66246a828507717e64bd9c6c4dcbd7',
 'backend/pyproject.toml': '6f6e864413308393b22b7893f7af13a70cf37a4faaf24579bfc8e0fc3e15dc05',
 'backend/tests/unit/test_release_contracts.py': 'b1253d75506aa74ac36ea86171dfee67a61c88520475c0fec76a1b9fc05a1aa5',
 'backend/tests/unit/test_remote_assistance_contract.py': '0e67c2baacd4f2608d356535efaae8965a4f0b481c83aece7614ba248d6e4efa',
 'docker-compose.prod.yml': '9c5a1f6c6930e98a7f433fa2e4b33e0b7f02f24f3d2e64d6afaa11fa5bd890c2',
 'docs/V3_1_70_RELEASE_CANDIDATE.md': '10ebd7a71c9fb7c3304388500ac0be6646bb8143058e7c4fa13701dc1195d8a8',
 'frontend/.env.example': '8ffb665e8c99a4f09985afc3626c74b0e516423104fdff8ccfc274f8b60f804b',
 'frontend/package-lock.json': '019e9f6b8d4e11b937beb7825b4fc196911ea69d455b99598c50d1ed851908e7',
 'frontend/package.json': '745cef67d80b7cab40f52be9f25a862f8bb84ef58bba7fbec33b6def4c79181b',
 'infra/docker/verify-backend-runtime-profile.py': '8a6c5f64ab1211d5a8458edd55e5185e0042c58f9f1b0de34e704c3c82dcede7',
 'infra/scripts/install-on-vm.sh': '10bbff656e177f9c6bd236ee26acd9eda1928b93e6fdb98ebe93452171ba9ee4',
 'infra/scripts/verify-build72-readiness.py': '9a975f20333817350421bc149402b7d06ace1cc7f3f7a1b3a8fac418dc40e7f8',
 'infra/scripts/verify-build72-transition.py': '15de8f3ab404967bb2d238f6266a5142babab99ffc8c1f7f253bfc1dc56fccca',
 'infra/scripts/verify-build72-upgrade-runtime.py': '0b6ad995a72960506898aada470a20acdba15e56698f4da45aca5b98aaf2f6b4',
 'infra/scripts/verify-build77-tablet-close.sql': '7cf3c3f08f1cbaec49e652926f5a5fa1764b294a726980133c37778a081ea339',
 'infra/scripts/verify-production-runtime-images.sh': '8488c25bbb50fa9933f837195ac35905989f96e0fa10532a040cbf5451e1bc51',
 'infra/security/vex/backend-openssl-reviewed.json': 'ae8f99d49274584ba757bf041d62ac25ce2243420baece534f0c397cb4e50b87',
 'infra/security/vex/caddy-static-go-openssl-reviewed.json': '7802da773c47d83b7ebf33366316192f9ef88e982f6c86d3ca6b2e49d8b75f5c',
 'infra/security/vex/frontend-http-only-openssl-reviewed.json': '5f13f06471f75ad4ebf689ecd04e7e666d21c2b582f1ab8b0e7a9ba5c06686df',
 'infra/security/vex/postgres16-pgcrypto-openssl-reviewed.json': '5b2ee04d98eb6f8d06708fdd7e4f94d919eca82d3f57dafdf6b0b48da7d5b2ca',
 'ops/stage_android_release.py': '9d494bed6628039441a7aff36c511f4836a91c79b87ab740043ed5f4b6e23eb2',
 'tests/test_android_release_staging.py': '17e7ceedffb71809ee536a6d0b3899b12b8dfce91635a667016b6a49fd7204a6',
 'tests/test_backend_runtime_profile.py': 'f43de0bd54ce875073039dc78f8d208b7e79de2818eebb18e17eb76c2b242c87',
 'tests/test_build72_readiness.py': '18607a053492d1f1b3a1bfd354cd7993f91aabc11167d24dbf6909021b6d3112',
 'tests/test_code26_physical_audit_lane.py': '3cbdca95fdae404c41a96e5dd1799fbe8aebafb65d47b1f58cb99cf7322fdae0',
 'tests/test_unreviewed_build72_hold.py': 'e4c98f5555f553334c4f63bdde9fe90924dbe4315713766f5fe04cde5dbe70ee',
 'tests/test_verified_pip_bootstrap.py': 'b6ad78b21dee35d303561066de4d71a0757e344092358721d6119056e6fed28f',
 'tests/verify_production_installer_lock_metadata.py': '0758f4aaf3aad208e70cca1fac7727967d996cc0ab651173c36ac240a7aa896e'}

REVIEWED_CODE30_4_BUILD78_SHA256 = {'.env.production.example': '3e6a49729fbde656661aef19ed57cb3b2f075dea6e6b1242326f024cf6d0b7d7',
 'PROJECT_STATE.md': '4f0e0446532fe94756e67129e020c47a4a3b316fec2fbf2ad5ff06da64689301',
 'README.md': '944698d3d28b908bb7a2894a56333bd9242b72ee947327796f0f833c9ed9fca4',
 'android-native/app/build.gradle.kts': 'aeb908a4a50756f09334fabb1f9dd8a1b2678a5751c95624b10ed7b0ce278565',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '7e9e6acb7aa50d8528536b82bd5e20919aa678d7b8cbcd0e3a1ac55f445c0070',
 'backend/app/__init__.py': '384c59850e947b1ebf18a5726d3d4f48bd0ee787db7bacdc153657475ebbb16c',
 'backend/docs/POS_START_WORK.md': 'd2dd4bdae01aab261c4d6b1a24356fcacd31395835954dcb0a7513b4333b6333',
 'backend/pyproject.toml': 'b096abfae25ce5b600ab6ab65adbc13424bf6b7b2ba597d12dcfd08f02f5608e',
 'backend/tests/unit/test_release_contracts.py': 'c1a319052a43bc3f6770860f6e85a578a87fb8036ceac570f65f01c05fb9a6ff',
 'backend/tests/unit/test_remote_assistance_contract.py': '8544d484618e3bf5759209b2606b101c7a4015a87d48f0f25577fa03ae7e295d',
 'docker-compose.prod.yml': '737018a44cdb799862fa03a2f1cef342a5d44d12fb701921912f0ded8335ef8a',
 'docs/V3_1_71_RELEASE_CANDIDATE.md': 'e3c6b7def8d3b060e88471938b3e2e1b2cc01f5c8a772b2901df276bdeb005a6',
 'frontend/.env.example': '3e6ba2a9a568c4f5a329a73763ea2fdf57cd81573203c23fe1e7b72cb0ab3b01',
 'frontend/package-lock.json': '01833347bd8eedf37d998b1124edc7b0c9845b83c3903b4c0a3ff32eb82fe0ea',
 'frontend/package.json': 'f2efd6c6c243206ac9bc6eb5f8523b940574f99b2be4a1e6dd3eb5bc10ba8ba7',
 'infra/docker/backend.Dockerfile': 'ace1bad25e18ad127d23f774613b6a5fb5bb2c7fbfd728bf843d3289a5d789a4',
 'infra/docker/frontend.Dockerfile': '0f8c7a8f5b88c28d5f8dc8ade038072e00bc1ff09bea10c0f32b1343ec73cd45',
 'infra/docker/postgres.Dockerfile': '83bd0095f59e7a135bc198382240f65ba5f9bbc1a2101b5ccb8b0c46f8fd6a3c',
 'infra/docker/verify-backend-runtime-profile.py': 'a62e381a0cf6dbe725619ae45971aa7f44b0ac7d03193f27e4f1622babc68ea9',
 'infra/scripts/install-on-vm.sh': '4dd90eafa51310b4dc128ecc106e6142fba1ad3520405c9acc5628dd2f7b4769',
 'infra/scripts/verify-build72-transition.py': '036efdc0db94106324a68e575e3ff5ca609b465d3225a12b4684397977d59186',
 'infra/scripts/verify-build72-upgrade-runtime.py': '0485fcef91a92c72d2c0c3d9bb7ef11e9bf64eecfdc183b916d7aa1659d60b12',
 'infra/scripts/verify-production-runtime-images.sh': 'fa34b318fbe1aa60a9d0e6a912d49f35d9e81f83de86b502ea5f50d12b042be9',
 'infra/security/vex/caddy-static-go-openssl-reviewed.json': 'e841e4746b9fac6245a0263c652f8f87b98b90d2548bec32c7121e9e2358a6b4',
 'ops/stage_android_release.py': '16e728c63bbf9b75db33fcd4f900f97c4941ada7d7afe3bc985a6f02f8b5ce0f',
 'tests/openssl_historical_fixtures.py': '90f73544a6d606d3900fc8e8884d80ff6b19dade0490a047eb2d5f220aa846b7',
 'tests/test_android_release_staging.py': '82559d699330170fffde4497984260e4a76b59cb9d65fe1abf02aee061d5831e',
 'tests/test_backend_openssl_assessment.py': '2ba890ecd2c1fd94ee7065dde839363b0db7544ec593fd31b8d2aee0224efc31',
 'tests/test_backend_runtime_profile.py': 'a53805258438ad20f29abadc15f838788fd63b0df3746fa2e5eb6c7af7a233d3',
 'tests/test_build72_readiness.py': 'be0da857fbd8b344936b2485d8da027e393f94bb60b296bd57297e5e27d035ac',
 'tests/test_caddy_dependency_security.py': '98c9da42ed47808a7897e5f31b4717048f72ec6b21377aab3ebc1bdbd2ed81a2',
 'tests/test_code26_physical_audit_lane.py': '646829fc97d68c81ba12d29b837276605221954074ae07c2e4531a9fa66ffcd8',
 'tests/test_service_openssl_assessments.py': '78e9b6f03b50a3eaea962924aed947a7eed9793f52be0c46929bc085d804a114',
 'tests/test_unreviewed_build72_hold.py': 'e4fee28b1e5feee16f07de91d5e77878f07f5ba3764c8e7360a2055bbbb5d59a',
 'tests/test_verified_pip_bootstrap.py': '969cc6a8b80d3efea670762d55eae4c7bc525ff3b08fad5e45c4ff28390dc6d6',
 'tests/verify_production_installer_lock_metadata.py': '1df749e0e826b3a6934df9370ce1c2852c5c08c8b0e4a1140690e75a24101ee1'}

REVIEWED_CODE30_4_BUILD79_SHA256 = {'.env.production.example': '3e1b9e64cf17e4255d8d249978be4075fcde197b1d0848e86ba0422ffe763de1',
 '.github/actions/scan-production-images/action.yml': 'f6845bc54d9418d24cbd8770dfbc9a3f43b1769284edbc31ac04b9524b4b1226',
 'PROJECT_STATE.md': '81acba06f2e515d69d4e421bd5e061a29559f14487400fab093cce007b064f8b',
 'README.md': 'be8d5e4334922a7b7c2ef382cf05a2f3ac71dd4cfb434389fa7514df0f0e594a',
 'android-native/app/build.gradle.kts': '51d3d11ea73b17b8016f443275c0af594b97f00b8dc9ac082ab3e7c0f2d67459',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'b6af44924d2958538cd49efac46ec18f662a83bad4c36ade335c29043ad2f4c2',
 'backend/app/__init__.py': 'cca3518f56773719ba45aefd0a8ce4e22a9baa697f0c3287ea58be5719337f10',
 'backend/docs/POS_START_WORK.md': 'e5d7cdebf677ee011c7fd7fd6a521af4a52f26592ca20a5beb047aaa40806d75',
 'backend/pyproject.toml': '372e746903093a37c9ebaec22be17e0f2f54a3f8e750e7b87ef9642c87d6f7e6',
 'backend/tests/unit/test_release_contracts.py': '3d850e881f61990b2a0717272c8ad1163d5e3ba9f3e6007c1d45073329662bdd',
 'backend/tests/unit/test_remote_assistance_contract.py': 'f9b5c88a08e7c8f6dff0cd0cc63a15b311b31ec6871f553a4d4ed72627196e76',
 'docker-compose.prod.yml': '11e0f0dd50ebd4ddeff0e6d11b5017c23ca72861ecf70c61b1b55af43668ac02',
 'docs/V3_1_72_RELEASE_CANDIDATE.md': '2d148e013e62010a72181b2e822050bba446b7725459d99eb841b38539003919',
 'frontend/.env.example': '4253e265bd5be35c322204f56648bc18310a1a176b0590b986865a3ea80a3dae',
 'frontend/package-lock.json': '98dac020c8016f6c1e4bdbf5bd5f4abf9137bf608a6fd90bc79ba70c713b678b',
 'frontend/package.json': '619fe857c6986461c17db5d2bb84ced29f494b673e931a46da06685e91d0e105',
 'infra/docker/openssl/verify-vendor-r1.sh': 'fe6c70da6e6856198bc1434372bdb5b8cadd3e491a02ac3a193fe73dd41586e9',
 'infra/docker/verify-backend-runtime-profile.py': '2c7dae54456cfcbcf58792acd19fcb3092c582cedbf4abc23e49b123263780f4',
 'infra/scripts/install-on-vm.sh': 'e9f8ddb37f4a6f012b096481fa653e3a3222cf6a96cf15fdee0fd9d0ffaa356f',
 'infra/scripts/openssl-vendor-fixed.py': '5819f122c833b7e523c589a6d17e1a02d172f62852d644014ba073923fe1f5df',
 'infra/scripts/run-hardened-image-scanners.sh': 'd37b0d514ec384f7c1078b9894a10e1add442c42b5d49cba0dd582c9be3a18ea',
 'infra/scripts/verify-build72-transition.py': '32be5bc52ecba7ce0711d04dba8df5ac09a63b3300503ca5b42b89d9561ccf7a',
 'infra/scripts/verify-build72-upgrade-runtime.py': 'e6ce91bd25b295f0d9213b267011d56b1575828557c788965d441487bde6fd9d',
 'infra/scripts/verify-production-runtime-images.sh': '818048165e5a7d5f851f425546d0db1e24ee82c60390c3cccf7405153b41f15e',
 'infra/scripts/verify-zlib-vex.py': '46356acb29296f03a55d59005c3fcf304b5756245e9948116ac27b11f72f9e92',
 'infra/security/vex/README.openssl-vendor-fixed.md': '6566b4e026c59bc0ae78b547350d5332f4295ad855219ca4d144767e1cc65181',
 'infra/security/vex/caddy-static-go-openssl-reviewed.json': 'f28c54c8ec593b73b84018a23986b879cf52b582de27d4496d3d068ab4eb70b3',
 'infra/security/vex/openssl-alpine324-r1-fixed.json': '628c4643002e4bec9a69f07285ccfc21c56a9d74f552e6c622c4040dfdf37640',
 'ops/stage_android_release.py': '04f401aa175d8fd7f8fb02bc40d9c730098f4c10ce71903841b73bdc4385cd37',
 'tests/fixtures/openssl_alpine324_r1_vendor_matches.json': '05e73088e2fdbf6fdbe10805278126589b82b595ce0cd08ce88585c9fa85a62a',
 'tests/test_android_release_staging.py': '36ddd258d74a4192579799cb2c065119bae6180f228593a381c79aed9e5720ed',
 'tests/test_backend_runtime_profile.py': '8c0f1ad64fb2617c768807177228974ffca486ec9fd654b6a86797d5d48f907e',
 'tests/test_build72_readiness.py': '6c76567ce0b343b28375ff9c0a9b54b8f9ee4d33aeb80ff5c9c6cac34c4000c1',
 'tests/test_ci_docker_connection.py': '0f41a7d417511d29e9d58d097280799576caf51eb4f1b92dce451bf097e9d5c6',
 'tests/test_code26_physical_audit_lane.py': 'a012b80979f07ece406a40174d2447bf4d15a974fda348ecdfb129218512383e',
 'tests/test_docker_context_safety.py': '21912bc2f7c72c04be703142a2454082eb67e8a1a78411bcfb384b59641cd60a',
 'tests/test_openssl_vendor_fixed.py': 'a9c9573b1a583a98e0f6fefa8fa9c2ec950dbfb20dfa73683de822bc12cc7042',
 'tests/test_production_installer_safety.py': 'a2b4ee62a76f5e0b85835a485d4b86a47f32c1e2a548f6fe017fc5d845b25fb0',
 'tests/test_unreviewed_build72_hold.py': 'fd9705a0284a4d937a0b53e5e39b007d92f0d2dbfe490b58ace52f18668e2fd7',
 'tests/test_verified_pip_bootstrap.py': '6d874336143cdd08702f037dd40beac4d3e820f0898e07e74e34420e86b880ab',
 'tests/verify_production_installer_lock_metadata.py': 'b6988d474a1079f65f7475cf61895e06e7a8c34029776f79a2bcd91332ab7437'}

REVIEWED_CODE30_4_BUILD80_SHA256 = {'.env.production.example': 'b58853023a29f792ed2830066d65b793e6d0f7cc120d94eb7b1b41c2f42a540b',
 '.github/workflows/ci.yml': '83175ce74e0497f97bb966c0ac3759f12886e8e56000eb7659ddd79ebf1357b9',
 '.github/workflows/release.yml': 'b314e438f6375d0d56d48ae5bc10590b2bf0549e3144701b23f63b6f31261a2e',
 'PROJECT_STATE.md': '4f580b77bd83320297e564211a36eb24c3996c8dd9bf30f9dbe07229189b8362',
 'README.md': '063adfb0ce07b30de4535145edaa12ba4fd14f8f786d4ed1bb15c4c8c7210271',
 'android-native/app/build.gradle.kts': '931881d7ff855f06fa4f1b3499a4dbc1a5575248bb31b1a5527992fe42b8e2d1',
 'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '9d4f6783b7d16c8b60604cd571868b296995f827d643f9166bd2130dbe808173',
 'backend/app/__init__.py': '74517ec3df0377f90342fddc75b3e71a3fd22d561f1dd0464693d1625212d147',
 'backend/docs/POS_START_WORK.md': '48164f51db3a4803d8caab14f51d2046e641e6f1e2f9ca4beffd2439401c8e21',
 'backend/pyproject.toml': '7d8a856fc89eef93ffd73a0cb2279f8e88209bd95f8d3a24f6de4ccb85c60b59',
 'backend/tests/unit/test_release_contracts.py': 'c46588beeb2cbd3fdd2ac27b1b55e7f9a21f81f16246e30b0bcf4d4b9be4391b',
 'backend/tests/unit/test_remote_assistance_contract.py': '449ac0e140ffa1988beccd65ad18b6edc27767a632ffeb5f7a5b9a586551f91b',
 'docker-compose.prod.yml': '99d9a8267ad359d175196dc3b25fa0715ed0ef132bc21482274a53aa93501e30',
 'docs/V3_1_73_RELEASE_CANDIDATE.md': '1f5ceacb52c4f2b18afbb03e47e78478d909707f8860c38ccc2afb9c7a62bc0d',
 'frontend/.env.example': '292b62cdc274ac45057f5ec44041a2588bf2a88fa7b95bfd3c4eee549fc72701',
 'frontend/package-lock.json': 'e3db2480ddaafe0a5f4ffae80f50e9fcbd32fc4e54e1b999a6406c81f0bda726',
 'frontend/package.json': 'dc952bda00d0be4c2a5a330552033c4a6f52e9d9341fac773cc19f3e5781173d',
 'infra/docker/caddy-zlib/verify-official-zlib.sh': '68cc449113dd67227d7eea109f9d313b8b10ea56c987e7a74583910b7cfe7845',
 'infra/docker/openssl/verify-vendor-r1.sh': 'ea1dcba0912d2161ee172838d64c961c3ab34329f18eaffa61242cf0b73fd392',
 'infra/docker/postgres.Dockerfile': 'd9a6e091ee26b6d12b41c81202360e487e61336f1d4f7a1e5f80326a182c442e',
 'infra/docker/verify-backend-runtime-profile.py': '6586b291cc353d12325ae68a2cb81c3b3e5cab2cf2f99a5eed9899adebe3e6f2',
 'infra/scripts/install-on-vm.sh': 'bb566462803aae7a56ed3156eb0fe31d23d59b9e9a912e337042fb4b5a5be743',
 'infra/scripts/openssl-vendor-fixed.py': '139ef461148a6b43898e7f7608d4432264849def35ce75c6f8beb00a8b5f316b',
 'infra/scripts/postgres16-compatibility-fixture.sql': 'f3cbadc5834fb0570102f7394b39e4ee8bf7fbc9ee14e97aade840057db9030f',
 'infra/scripts/select-ci-postgres16-client.sh': 'e91ca18603a04aca48790210d2e835011c5323661b47d4b7b7ffb88d72db9b2d',
 'infra/scripts/verify-build72-transition.py': 'f8d681f6372c982852216f42555e613e26b5cc4ff034167941ee249247d2d295',
 'infra/scripts/verify-build72-upgrade-runtime.py': 'a7a9520671b47945257121189eb5c0dc2de979e451e1bfef8265358719774548',
 'infra/scripts/verify-postgres16-image-compatibility.sh': 'd38ba0b980deadcb25469d1f14c30af621678a125018f9d8ef77969b0e67a263',
 'infra/scripts/verify-production-runtime-images.sh': '069972220adcb7eb8b60863d739c1713b051796d1520ff02b95fdfb001f79f05',
 'infra/scripts/verify-zlib-vex.py': '891bc39fa123956ab23aa3940747376bbd20d4cf7e98b2323bf7e2f8a22bacfc',
 'infra/security/vex/caddy-static-go-openssl-reviewed.json': 'd03e48a7f829b0c52668d8aaced8b5a142c1cde80fe622e9a50c674a56b6f759',
 'infra/security/vex/openssl-alpine324-r1-fixed.json': '9d62ada5fadcb809b8f987b41d1017e5b4fc1e3d5761f8e96e137e53555992b0',
 'ops/stage_android_release.py': 'da59c313b8c49bca6a43bdd562f5fd717c5fd004e5d75ca5820ce9b007465498',
 'tests/postgres16_security_fixtures.py': 'eb7990ad986528242dc3ce0d17146eb3dc3e16d47aa55196f8e733ff1807cec1',
 'tests/test_android_release_staging.py': '91616d1811b5d7f16c6902ecedf58638d75a996c10911f67f9a9b6010f8b86a7',
 'tests/test_backend_runtime_profile.py': '1afd2f185b71be2159ea6a6b4e34de79243833b4365d85444c78d0647e48fde7',
 'tests/test_build72_readiness.py': 'a3d6d1a9294872d17eeb3ab1250c58d782fca02528901293a098e5935092e952',
 'tests/test_caddy_dependency_security.py': '3b3be6cbf6b7f7bb04ec554f9bfd0aecf169e8f04cfe76d2a962d0a69fc0030d',
 'tests/test_ci_postgres16_client.py': '39c7d78821f832fdd0b080b0b3e2b51c38081553abc8c2a42cd16e2cf6174c9f',
 'tests/test_code26_physical_audit_lane.py': '9b5f79406e48bf726bb6a8e68731ce177b1bc53cf66f50d686615b9fb52eaa7a',
 'tests/test_hardened_scanner_runtime.py': '2f962c898b88797cf56be8256d0bb081c4b1942f7e6ab7c202050e4b7601388b',
 'tests/test_openssl_vendor_fixed.py': '4a8728acac47ffffe865b080d26e5496a7cae278b8c80a3ce2ab88f7606136df',
 'tests/test_service_openssl_assessments.py': '3d6dfcfcb9328e32fe9203c8d5e34e0f13f2cb3279c82cb256b0943adeb2e69a',
 'tests/test_unreviewed_build72_hold.py': '02fc92c786a21e00043e2eb386e648d1ea1b23d5e24410d050744d5cb56ba373',
 'tests/test_verified_pip_bootstrap.py': 'e936873679324614f2f3fdbbff33c7960b74715bdecf6afe36053a32e47d5516',
 'tests/test_zlib_security_remediation.py': '05e1c61aa3f8fb5c12d1a236126f6875c8aefed72ce9e6d6606266e694d86c00',
 'tests/verify_production_installer_lock_metadata.py': '4e69eaf0f4c1a543a67dbc294de886ac59dda0d408b73fef073e65aa4e39639b'}

REVIEWED_CODE30_4_BUILD81_SHA256 = {
    '.env.production.example': '9b43414d01b8865297bfdfc51f1f3838db82230dfc6c0274d137c351c8d75789',
    '.github/actions/scan-production-images/action.yml': '2783774ecf36d6fa0d89b39abdf702017ab1102ed5052757e1686a5373f5e8eb',
    '.github/workflows/ci.yml': '3b4f22932ef1444927350781310c1a61a65955840aca45ce39e9f50899007194',
    '.github/workflows/release.yml': 'd4ad082ed92c90e44c661811957b48a166f940b26be8da737e39f325c9f70225',
    'PROJECT_STATE.md': '22eb4a71e3a40c1cc7c46af04ea7fe12757d3893fc47514f42d083a72144fbac',
    'README.md': 'b02e22265ca85f9ea154ddd84a1ce1d904a2451307d12b7b3e4b6926a99ddff1',
    'android-native/app/build.gradle.kts': '70a21572dca4c1ffcb2dce55f4a25163578ddd4c67511805def85856c7cdad1c',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt': 'a072a2b03b6deb757b30b697a22214b765dda61a4fdd9baa90d9e34d96910bc3',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDialogUiTest.kt': 'c0367a714a7af76da11eaef1bec0ece6b5769e6befd347e756b6e1546104904b',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'd444b9212499fe1c1026b9fc3802c6dfbfd69bcedd1c3478201ced0e9ca74cd5',
    'backend/app/__init__.py': '28ed5c19b4fbc3ec66e3c8f05e4bbed7447dd53e76b1b4d0775ae4c60771bac1',
    'backend/docs/POS_START_WORK.md': '89b82ba49f9faa60535a616799a685da4a8017802bd2b2d4cd5824ca4dc1627e',
    'backend/pyproject.toml': 'a64b829c1a34dada04e54dbfbe35da914ad270c5239e743ecbdbf12c27bd4f8a',
    'backend/tests/unit/test_release_contracts.py': 'f1a8bbeaa5d071d85f79291e08f758cdcb77ca72e574c72c8130717a3ab455da',
    'backend/tests/unit/test_remote_assistance_contract.py': '2ccc0ad3db98a7050728e298d10803b9a8212e396e2f5824070cc6142fe00285',
    'docker-compose.prod.yml': 'f5f82d0015fb17615ebaae076ccc5d990e93a96fd8134c964a4f4b75ccd0b800',
    'docs/V3_1_74_RELEASE_CANDIDATE.md': '347c02e3d727b9b5899e745153b4b50ba1b1dd6692629850f6475395f45325c6',
    'frontend/.env.example': 'ac48fb239251fe6b43f807a00cd2b4a404b98c061414ba3c2a286a697c0c1a06',
    'frontend/package-lock.json': '004a1a9b6ffdd1b55d5523d27503e6a9e1b8dce5fd80a17e955e7f474a5a9248',
    'frontend/package.json': 'f103d7632cfaf5a505ec6d106747342d2218774d61f0f32ba28935047905024b',
    'infra/docker/backend.Dockerfile': '86d2d052ce8dd539caee5a2132f830e928c0112d0bd4dab24dd7c593a7aae4e3',
    'infra/docker/caddy.Dockerfile': '42886724edbd12ead28641e7c21968c2d817d5c4a70ccc43b7e403f9529c1006',
    'infra/docker/frontend.Dockerfile': '53bc5e4f8bbc69e845cfe0a4445c46b02e12ef72ca011b15581b6df655c6338b',
    'infra/docker/openssl/backport.Dockerfile': '8e7134e9a2b91e63662ae6fdbaf3976cd2b183d4831b099912319c085b499f8d',
    'infra/docker/openssl/install-backport.sh': '3565888f8231a00d05a57c1cfa8a04b25128f671a4be10e2d607fc36cfd76a6a',
    'infra/docker/openssl/verify-backport-runtime.sh': '7288a1fb650b6e91e43bbd341ca67d59a5ac9313a982bfbf2376c8f3eb04c6e5',
    'infra/docker/postgres.Dockerfile': 'd86f3d1718e4d84f6fb39ff13fea81dd4a242b3f4b4474fe9e393d67edbe82e5',
    'infra/docker/verify-backend-runtime-profile.py': '31884bce99bf15d22bd1d94cb8ef3d05adefb906f829db72779bdcc7f739ff0f',
    'infra/scripts/install-on-vm.sh': '00dce67a9cd1e2846589ad06472628cc0a13a1ad320e03b061d892932c863af9',
    'infra/scripts/openssl-vendor-fixed.py': 'f09794fdc6b8c4cdfbfca689f967eeaef787cc3dedab78b8892fabddfcc0739c',
    'infra/scripts/run-hardened-image-scanners.sh': '5f9aa97f39df24df3574da7d3f27f81b6b19686c48d26ec14be5784bdc71b079',
    'infra/scripts/verify-build72-transition.py': '2bc3e340bc7c6ebbf6a66b0eaff3f505a716e406ccc5c133cca19e589e5aeecf',
    'infra/scripts/verify-build72-upgrade-runtime.py': 'b6a8736702a1a2157a844b875bb6ee26ab5e2b55d15add0751b6c83df6d58088',
    'infra/scripts/verify-production-runtime-images.sh': '8a67da7819024209754330b85413a33dce637c5c4c78ade449854ea67283deca',
    'infra/scripts/verify-zlib-vex.py': '92d2e2e09b141eccc4251e091ce9fd6f266377a0ad41b07a8f3b7690fc92e722',
    'infra/security/vex/caddy-static-go-openssl-reviewed.json': '52d6ea9208988fad265c54d875980dd2efd488044319e831b42729834bea65b6',
    'infra/security/vex/openssl-dcompany-backport-fixed.json': 'c3783a70cc3c21266490b0999c45dfef5ed563f54757802def2298533882a11b',
    'ops/stage_android_release.py': 'f8a6e1b0f694e2e34e89ea37d3aab43ce519ddca94ce364ce23011560f5e553f',
    'tests/test_android_release_staging.py': 'b02b7ab48591710977148aa0dc743a3adefab1a92992bab355a6a056df16ea6e',
    'tests/test_backend_runtime_profile.py': '0ade29e0013f4076496c2c76fe5d2c8555fa0e8f1377e172b31d6e3076326f89',
    'tests/test_build72_readiness.py': '92f05aa619251922c1575f747b78db5de8601957d516c44728d1cbc938dd2cb1',
    'tests/test_caddy_dependency_security.py': '5253b32e827ce51cedf01127624aa14e6d1a8b7eb02410dd4ac9d2e37b87080d',
    'tests/test_ci_docker_connection.py': 'cf98b9a98a418228e335bc5ec2ea03fcdbaff6f1a2ca6747240d71b5541a9f4c',
    'tests/test_code26_physical_audit_lane.py': 'edc4cc83b16062dba3b5f80c13b03c6d0dafaeb4fd56d9db939ad8c5d38d514b',
    'tests/test_hardened_scanner_runtime.py': '92b2f53b4d4fdfa336ced4a5a840d9dfe5f048a242bec3354ae4fbeacb1831b1',
    'tests/test_openssl_vendor_fixed.py': 'f450d2bcc2e11cac3beee8cfaf80246de709a296cd846bfa444f1f94da96a7eb',
    'tests/test_production_installer_safety.py': 'b3a2d7d3b9cd68ee7aec54fc4b8e526f88c6144b146cbd321d8571f4534c7a71',
    'tests/test_unreviewed_build72_hold.py': '9b85440e6f1d19e198cf11ecc6f2830f1369e69b86802546dfcb1368f594623b',
    'tests/test_verified_pip_bootstrap.py': '0ab041c81d9c1ef8ede1fd256a523c297baeb411d2f8e7fb0dc953b7cb3eb291',
    'tests/verify_production_installer_lock_metadata.py': '3d0a93d5bb5623aae723dd7bfdd8761a84f6735fa16a630324f4b01bf996e9ad',
}

REVIEWED_CODE30_4_BUILD82_SHA256 = {
    '.env.production.example': '3f1912e74ba94aeda9d76dc6145bf4238d8f0c76bf2c94656361d6fb3dd5b255',
    'PROJECT_STATE.md': 'bab7388ec9240fc742916d1d0ab890ef0b3ba8d22d4aff0f4038568e1a62d86b',
    'README.md': 'd04218292c5548ce24c5e9f833b250e681dbc5b2d23881f38eaf132a840c33d3',
    'android-native/app/build.gradle.kts': 'c284d3debf886a6ce0ff6991084582841935df8dfec321890414f7f0da2ab4bf',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '08a3e5f3d1902310b9e43c448fbdacb6fe557294dddc520ef60e6889fb2325e5',
    'backend/app/__init__.py': '13a8c9d84944ffb77dfbbb617ea4c95e7cb930e0f386d44ae10484f589caff7c',
    'backend/docs/POS_START_WORK.md': '4e080562140c176ae19ab5e86fbb43c8dde256e67f79c509c0da1ee4a911de6b',
    'backend/pyproject.toml': '34007f2361c1387b66464c7ced8e2937f7eb2b6fdae58150358247cf34dff644',
    'backend/tests/unit/test_release_contracts.py': 'e005d909d56430df8b440342989bda40cb0d6f0c0a086954dc875330b4867e40',
    'backend/tests/unit/test_remote_assistance_contract.py': 'a75108b4a14405b0feb2ba1239f0ce1384d43334b91423daa55a7bbdaaa1896d',
    'docker-compose.prod.yml': 'e43368f6ae1d768b5f384303cded158ed13ddbba122ff503cdab30e18afd72f5',
    'docs/V3_1_75_RELEASE_CANDIDATE.md': '6a98f59327be4594798f3b2af93e2d79f2283496ef1ca8eb045e3828c820b0a0',
    'frontend/.env.example': '6115282e02512b90ad18e0146d45954acc1c6286e745d558c82535a76cfc98b7',
    'frontend/package-lock.json': '8db784def618d014a41397effccee724830c45bc77ea337069293930fbaf810c',
    'frontend/package.json': '56ce0d7f5a184fae2a6f91177ae6fa2d3f114706ffa1168b0c6cf41bb9dce04d',
    'infra/docker/verify-backend-runtime-profile.py': 'c3f27b5e17b04a6b826a648dba6d08e053031708c4eb4d44305085b9f6fb4300',
    'infra/scripts/install-on-vm.sh': 'dbca9b815cbd711296b8c82a1db0297b35868b68b4c3681a989466a52d142986',
    'infra/scripts/verify-build72-transition.py': 'd355e5a3e2e90be6d8146d80bfe8cc2cb79a0272ae6e57807cbc6e1c222dc6ac',
    'infra/scripts/verify-build72-upgrade-runtime.py': '70f985518414005ec24ff77ac1d884ada24be7d2a26ac1c3194a5054b893529f',
    'infra/scripts/verify-production-runtime-images.sh': '5e7deb7a057965103400c415519d2ea6c7ca2274d810298dab0488ba45e4cd4f',
    'ops/stage_android_release.py': '2a8c1351a7fd1a30f6d926d9ec71185dd7ff1b20c5ece29bd4c019974c48d116',
    'tests/openssl_historical_fixtures.py': '6d75204f8e2d068e585a4bd15b4bbbad321f6b6f342756cf051f7235e7af692f',
    'tests/test_android_release_pipeline.py': '04d5146d9205c72e709e9c8f48885586af5cb4e05936784e92d8392b7e3eb434',
    'tests/test_android_release_staging.py': '6559bdf09003eab62bd31247a608cec5408d0c836870df3f8a7770f75db95172',
    'tests/test_backend_runtime_profile.py': '174b944d0a815cf5a269350d2c1135d9e1f40ec536617299e902170620a71fc9',
    'tests/test_build72_readiness.py': '60cb69cc0ad636a8b708c25f280d8a4bef221b20a3ebb9af770271a29ed429a9',
    'tests/test_code26_physical_audit_lane.py': '5f48b4afd1263cdf6f7d74cc78b7a4ba25c75e218d1c38ab06b4b309d09e6ef2',
    'tests/test_service_openssl_assessments.py': 'd52eb739e626578516684e85923997ba4d44081a76b65a084addd5b374e75cc1',
    'tests/test_unreviewed_build72_hold.py': '8170e9e0d85b5e21ce5c321bc500be0902e18e96ccc0c8bfbbaf7911ce870c92',
    'tests/test_verified_pip_bootstrap.py': 'b4a13310e55469d4f738b3026f614e0c8eddf707d66087fc206734ecee945fc3',
    'tests/verify_production_installer_lock_metadata.py': 'b376fc999a8560a41d943824475458ae57c14c4e9d143dbdeff315fa2ba90ff0',
}

REVIEWED_CODE30_4_BUILD83_SHA256 = {
    '.env.production.example': '3b87cc81f3460fd3c43daf89d0ca9393d98044b30e992b1611affbc5670a6313',
    'PROJECT_STATE.md': '001f11dcd0d207359243630fb532fc88fee631611a1a7da6b9942a72806b8039',
    'README.md': '852c54b7a950ec7359b19299da9eff58cf8f1ee9f00d87e74909b5d5646eee40',
    'android-native/app/build.gradle.kts': '684c3ef73b8098138082a02fa0acd4c60104d9f07d075c0b26eb907fe74ee888',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'fb54b035b9129576f40cf5374948922a9d23b17e24281133fb07dc22f7f976b9',
    'backend/app/__init__.py': '6f283bfee61fca797521c1801e3db53981062070bdaee6b07394b3df400900de',
    'backend/docs/POS_START_WORK.md': '1426ec63b06abcb5b619506e58b8c502704d3d3486078e594b7879f0ba8bd09f',
    'backend/pyproject.toml': '8a3fbc2320fce125e61bb9048db09d455cf61fcac3056e24dea37cd1b11d6160',
    'backend/tests/unit/test_release_contracts.py': '0a6dbdbcad167283b6c82258e49813ad28f2e86421fc174843dd88621a219b8f',
    'backend/tests/unit/test_remote_assistance_contract.py': '8f1f59d76e7eef70c8b423ca132ef476be56bda93ebb1d9c58463a8f951adfec',
    'docker-compose.prod.yml': '971cf0d8a027e52e22791f2e705e5796cf2644d4e99007c3baeac03f9e3726a5',
    'docs/V3_1_76_RELEASE_CANDIDATE.md': '5034dbb4971ac3e7f5149893d9f5afc36f83436fb27a8a4f466cfcfeccce0be9',
    'frontend/.env.example': '21a091617bad0771aa90c3f21fa4badb567606b5dc70eaf42dcad30ad7ee3b48',
    'frontend/package-lock.json': '4a635f64dc0709172e1e95f0e85a081ef912c3fbe9fd65eb26e370fd46bc5576',
    'frontend/package.json': '750b252995e3638f24731f2fecf19533b9f250305b1e36c828f39d45283ffa4c',
    'infra/docker/verify-backend-runtime-profile.py': '4f0dde57e1a903ee8641b8f93f3946312cc9eb5643de7a04b07150e0c2354bd9',
    'infra/scripts/install-on-vm.sh': 'f1e83901f0079ca548572e6aec9d6e39ce7b6adb9bc4f774457069c13ed0445d',
    'infra/scripts/verify-build72-transition.py': 'c158eed8afd1549e00295f934fcd049b12f937c9f1ed10fed58060b6f41bf0f3',
    'infra/scripts/verify-build72-upgrade-runtime.py': '9264cb33fb4622fc8e8dc0d95db2c11f54fedba08c7a3c594cd72f6a07c8d693',
    'infra/scripts/verify-production-runtime-images.sh': '945a19fbdc6d4e15a4a6a23bccb59d87d318685f954c4750d40f7040799c11a7',
    'ops/stage_android_release.py': 'da87d5cea7eee6b4bea7f5ced0792c45ed28317868a6f547e3133249a7f2e9aa',
    'tests/test_android_release_staging.py': 'd96833bfb642fa96f4c8ea969808fad5488996992156561e896039771c8580cb',
    'tests/test_backend_runtime_profile.py': 'e65d9bf257a3306b3055cc415ab60c4760ff1977e91f960b6a0f6a1af8e973f8',
    'tests/test_build72_readiness.py': 'b41fb6ee62d6a5d3e85c8162a267bf7dd560d855a0ded3bfdc558e79d98cf79f',
    'tests/test_code26_physical_audit_lane.py': '05a59fe4df73b1c9a5ca988c4eb34ff6460b957319e9d8e408b2128d8c4a601b',
    'tests/test_unreviewed_build72_hold.py': 'fa28165b7cb72b2bd307127eb044525fc877accce71f34c8f023138db0c81ccc',
    'tests/test_verified_pip_bootstrap.py': '5d5f2eeacd7b4b02447df6308473aa1690fe0d7cfc6626b766cb46608a6b6a6e',
    'tests/verify_production_installer_lock_metadata.py': '0953a5a04871bf9992ebf00056afea64199b199113279d2dddf2ca34ddf0eda8',
}

REVIEWED_CODE30_4_BUILD84_SHA256 = {
    '.env.production.example': 'bbf14f03bf7895e1ae0b8b5e24ee0fbf8327a2f2c4f805e6e30cdb7229a74cac',
    'PROJECT_STATE.md': '8bfa47c4d6633f5d3770e2dc413d52713cc8f9b6149c950d63444a8f9eba1172',
    'README.md': '87f638177a73aaa5a590a3e0d7364f85b23403e381b39969dd9d19d6db8c1043',
    'android-native/app/build.gradle.kts': 'ff8dffd72f2ebe364692e8d004facfc6d914a61ca09ab573393b4a04d5705cc4',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverCoordinator.kt': 'c91de5f655ca4ff5d801fd0cf0d8f2395df940526d59a030dba841ff7b22510e',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/HandoverOperations.kt': '535fb5466aea0472a80b91e2cbd27b0710501bd6a57222da01bf4a9804e62392',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt': '2fdb73df8949dbd921815e5402da9f14fafbc5f843be7263caae8a80626046e7',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'c5ad6d80a57e74592bb50b40d35eb961f4d292cb366c54cbc8043668f060f8cf',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/HandoverOperationsTest.kt': '4f6ea1b0ae6ecfffb3031e573101d8b82dc34b30919fee1b687c5ffd5a548904',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/TillHandoverTransportTest.kt': '69a49ff16f450c0b74737a55112b3e384fdebdff279c72d9b40ca77284cd25a7',
    'backend/app/__init__.py': '7f7cfaf8853a8203fc842b33a915e481554a3019f573c7071957245e80318e1c',
    'backend/docs/POS_START_WORK.md': '679a388c0841d5200e6203be35c4a51c5a3607072ad619b62a1dcc9a7aa7b801',
    'backend/pyproject.toml': '26cf27e453f62519976706c24fd25ff07dac19ac30e60feab71c1f5743e545d8',
    'backend/tests/unit/test_release_contracts.py': '2f487f454afaacf0c269533158668aa3a46e65a06250a212d466293543b47fe9',
    'backend/tests/unit/test_remote_assistance_contract.py': 'aabd222971d310fd1e1f40b48132f2bb1f004e67681ed6040c85c86c1b522628',
    'docker-compose.prod.yml': '30079c69131c442a33fcb75ecd6d107eae2367b8b8124a12b4108b6ac8443961',
    'docs/V3_1_77_RELEASE_CANDIDATE.md': '36063d5b52bda1271351c85342d64055ca307bf30a388115c369d2fe32909061',
    'frontend/.env.example': '7458a0da607264bd32dbcdc777f52241753b524119c88207102ad30cbe6e5563',
    'frontend/package-lock.json': '63b6b0d2f0e234c28697f6a25b4a1df03da5f6ad32a8ea60e2a03ec2c5648e4b',
    'frontend/package.json': '90106538253377f8b80af65c810bbc904d0c715c6b4dcd2add4af1458f410fc3',
    'infra/docker/verify-backend-runtime-profile.py': '0af3a18cf73d48b23320244d582a070d1108791f965df38a5ab9fe6c5d476ad4',
    'infra/scripts/install-on-vm.sh': '288fe85f89a283d773406cfbea81e1d487d5407fa941ac4e47771d5686c99284',
    'infra/scripts/verify-build72-transition.py': 'd94e6a77e30a99a7dfc89fcb8a794e70ddb63a21c624174f108f10c7fd3eded2',
    'infra/scripts/verify-build72-upgrade-runtime.py': '3a27a7c5e298abbb7c3dd5fcca97190cc77e3365b9d9675caa7e78db1bfe2cb6',
    'infra/scripts/verify-production-runtime-images.sh': '59a3af34ab258973372a4a5d6c025539129d128f15b6e03b5b4ec10264adfd1e',
    'ops/stage_android_release.py': 'aadb2502fc6b8096977913575d43854da92be8cd509f5c35b2a72cd1ed85b38a',
    'tests/test_android_release_staging.py': '1c23a15f9f1df2551493ad19192e9f1217e048647a3555fbb61b028eefb6be1b',
    'tests/test_backend_runtime_profile.py': '565742d6c7015a6f65477ecb1675475e90506d8a93c71dc5b4accd6cb313dc33',
    'tests/test_build72_readiness.py': 'cf53d9e366231791c6eac6d3f78ecf8f0fc9721721e7558722821c3b54f12be5',
    'tests/test_code26_physical_audit_lane.py': '253fc2a38ee8a22d547db08b5a0fd93bb6d0f8fc84566e40d68589168c14e063',
    'tests/test_unreviewed_build72_hold.py': '0621c62987592b7b1f11c40bee2f62e34adfd9ce4bc545966427f776920fca3d',
    'tests/test_verified_pip_bootstrap.py': 'bfd042049c6ccb34c07033a45a201a486670fd558fc7284c24071cdf8dc8da67',
    'tests/verify_production_installer_lock_metadata.py': 'b3b4805053341d09925e37311b4ab700e65ff83e4b04e895cbc7437fba34c691',
}

REVIEWED_CODE30_4_BUILD85_SHA256 = {
    '.env.production.example': 'ed3f95e417123af5c8431ae5896ebabce32b51cd231b5984eceacd9e512b0597',
    'PROJECT_STATE.md': '3f2fb02267ade7f136ec1041b3fe2d57d21410204f87e21ca33cdf0cdc312b2e',
    'README.md': '174d31b08f522b19d5ca88e636bc091bc2ab429fd974b81da8abc66ff92369db',
    'android-native/app/build.gradle.kts': '8a1bb454d056385013012127c4913a312e01ea52d3ab2e2127e2c850ef0f6d94',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '4a3669afdac8b87994c9ee85d40044f92047db8364cd80f4d8792f75816865b0',
    'backend/app/__init__.py': 'bf49c462abc8f3a7b6f9e0545ea41f6f8d5a3e30ce3b89e2c7a1863c30e0e341',
    'backend/docs/POS_START_WORK.md': 'ad53b1075509b9bc43218319af9e9711b9eae604cd84185bbc8dc4c888c8fb2c',
    'backend/pyproject.toml': '5c2f35ddc01612eb508529d1442ec8621a43bfe6ac7a1d803d863b0f2791ea43',
    'backend/tests/unit/test_release_contracts.py': 'fa349936580e043c688b7fa448968a46e3ced74435128d611fc68bf3e92fd357',
    'backend/tests/unit/test_remote_assistance_contract.py': '72404270118a5a2fcb8038746db60b3e6c3de67fd87fe33387f648242fdd58de',
    'docker-compose.prod.yml': '8f616cc3e66b987fdd940fc3c2495c888e43dae0cb214bc04ded4a2cabc5b883',
    'docs/V3_1_78_RELEASE_CANDIDATE.md': '081987c8485f7d6f5c7705ae9b5b356159e3630933f7ca5b31348eac9bd745a5',
    'frontend/.env.example': 'a31282fbe3946cd5f861a4662fb5eed3145aa06523964d7965b98c16c81ace0b',
    'frontend/package-lock.json': '370b7e132fc70467e1c93a81528e0644ea0044fc23d7edd92b65e4b56e17fbb1',
    'frontend/package.json': 'a10b3d3743a84129c220949f0ab8ac48c5e4651788764f964059511e21ad9d29',
    'infra/docker/verify-backend-runtime-profile.py': '5b975643bc6dd05b13de6c4cb1078f854e6702904d5828176318210164ce90e5',
    'infra/scripts/install-on-vm.sh': '976330d035092afd7bec2ed644cced29ec20444d002e4eebaa1b06217dde8d52',
    'infra/scripts/verify-build72-transition.py': 'f027748e9725c3acdbffd7e4d941337b252fb4bda4da1d00ad36d9ef2d6554fd',
    'infra/scripts/verify-build72-upgrade-runtime.py': '99ad402718cbf57cdbee00831934fedadd15fef88d21a2716bc29e43ee5e8851',
    'infra/scripts/verify-production-runtime-images.sh': '13da9feef97c5d464761ca2ce1272771c8e0d21d7c5c012e3e2ff648d4042fb6',
    'ops/stage_android_release.py': 'a6206c4ce43e843133cbeeefcee71e9b906f44ce3a8d8e2328cffebb42761f15',
    'tests/test_android_release_staging.py': 'b8cc74171e58d68685f9770659d62f7bbfbaddba940d21de974974d517196cba',
    'tests/test_backend_runtime_profile.py': '22262c2fa879e63ef88e8ea141a572e5fea25d08f1a1b2fad7d8090eb025e62d',
    'tests/test_build72_readiness.py': 'd04d8ca6cc90b2988b7c22b5b51cf68bdb649b7cae2108c7b2bcd358a6d296dc',
    'tests/test_code26_physical_audit_lane.py': '66a8b142daf8471aa792047744278f4170ae78c6090c53c4ccbd87f4d5b4ff88',
    'tests/test_production_installer_safety.py': '7b50466d454aecadd50effceef45dc697b63ce8272dc33aaca85dc3c75df146d',
    'tests/test_unreviewed_build72_hold.py': '92f9c0bd23f5c783d8404ff7d2a4cbc7326a4db5cb0628777ab9a262b67170d5',
    'tests/test_verified_pip_bootstrap.py': '9f19348be7715478c3eaa41ce6fca2bc0ab634eff498c470d97e9d376f1a5322',
    'tests/verify_production_installer_lock_metadata.py': 'd56202ee7ea8c5798ce8fac2daa728cd4fdf5603b0fbb393ad1b3371f211e2ea',
}

REVIEWED_CODE30_4_BUILD86_SHA256 = {
    '.env.production.example': '2cef365685d48ffaf6456e24153cf80a83fb028275e1799a7dcb92d59b93c7c8',
    'PROJECT_STATE.md': 'e209448f280bd8beda33ee9f00ed12d08a200ace13db0091a4c253134b4f3f21',
    'README.md': 'f56966f2cf96676bb47b50b16282f35b0b56950a6524a0518b04b688d4978eb4',
    'android-native/app/build.gradle.kts': '48064f07e492a06a8162eaad35ad7fe376cdc1103ea4355a417a0ec7a4216ce6',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'eaa260c32fedf123e4a14ec6381a6eeaa524cd00a37a31e496e8311b8af0a13b',
    'backend/app/__init__.py': '511cc9c25b8d14b22d1b9a5bd4ca6090d98be6d85ec994f65a1918aa0f03375e',
    'backend/docs/POS_START_WORK.md': 'e6f1b1bc1389507c0fc268d7601fb500c9c302d4160522bd5b00ff108d9fe950',
    'backend/pyproject.toml': '41dfe4c83d216e9ddcc11149904f2085adf8473aea0d7c1e60ba9ff48fe0b320',
    'backend/tests/integration/test_build71_candidate_migration.py': 'c8cddc3b58ad3cdd9a83191abc878a4b02370965bc5b0752f3d90b13aab425fc',
    'backend/tests/unit/test_release_contracts.py': 'ade3572ba9ebe7a7b80e8158cc61648494bb9728c7343b469270be7c5c710f06',
    'backend/tests/unit/test_remote_assistance_contract.py': 'c8aa959cb44d66baa00563afb3ea1f799714f0e7540ef83d42bcc207ca56348c',
    'docker-compose.prod.yml': '8ac39f0b3e3bb700d1a2fa5e8d4a98e1967f6256b882caac8d11f25c5605a4d3',
    'docs/V3_1_79_RELEASE_CANDIDATE.md': 'd4e192798ff083248d081bc264af33c55e0ffde13a804554b432943f931b92ea',
    'frontend/.env.example': '05569efcc0f77ef5c5c56644120e65e58b2a689506ade501cc2f36c482e40a54',
    'frontend/package-lock.json': 'e5976cefb37f7b6d71be93318526c9c16caf74d8ae42024ff7fec177bfe13a9e',
    'frontend/package.json': 'a251e576395e179c8c30ed2f3b6bb9f82dfc7cc75f1d4ca0ca7b30098833d868',
    'infra/docker/verify-backend-runtime-profile.py': '9d806fc81fcaf73b0c8d170f610effc6983dbeda1d4bdaf54c2445c94f6d6fd1',
    'infra/scripts/install-on-vm.sh': 'b0474bc9bbfd4573643b500e8d1b2a356104f48674853a46390ddb90096f22f1',
    'infra/scripts/verify-build55-transition-state.sql': 'a5612479a990718b8b2a2a85959fbe240a2da304fe7b98b6fdf30f01635c7cfb',
    'infra/scripts/verify-build72-transition.py': '0b9a7528f9c5aa9cec213dd238dea5bd22a7d0712049b1b4ea64ef9eba91b669',
    'infra/scripts/verify-build72-upgrade-runtime.py': '170c13ef3187fc0dfb54cf516eba692d3167b45c3235dfffab4284552694ca37',
    'infra/scripts/verify-production-runtime-images.sh': '70eb8502d1e7eea0134352f6f0d59dcd26bf898201dd7def8a635eeef64cc6d1',
    'ops/stage_android_release.py': 'a9255910d7cfc5a12f4ba5483dd9a5ea296b80fee41f27d33644aa8461bc38e6',
    'tests/test_android_release_staging.py': '7b246d2faba526e5412be9e79e3e7467a640f072c353d5b0c42ed5cf6c99cc0f',
    'tests/test_backend_runtime_profile.py': '1b2f97c9732c1e9bc6529435f5fb65e66d68be27ad020d29531f63b561f44a5f',
    'tests/test_build72_readiness.py': '4033ef5ca8cb6d5ba0f49c6e6f5de3529813ccd1810f0c31a55b37104cb3becf',
    'tests/test_code26_physical_audit_lane.py': 'c2fd8c054f943e6cc029b0c8e5d64c735b1bf4580ed57ab3c9ccf7e6a5c8b19e',
    'tests/test_unreviewed_build72_hold.py': '1930fd72ea8dded820831ca1755ceb050e916572d452b450e1b1a54647307a6c',
    'tests/test_verified_pip_bootstrap.py': '0410f001ea95f51c5becddfe923f545097853b317735bae2b000e649f474db42',
    'tests/verify_production_installer_lock_metadata.py': '4c68c882c546c42a8b275265d65b86c960ba86b4f47a884c8d797f40448bb51b',
}

REVIEWED_CODE30_4_BUILD88_SHA256 = {
    '.env.production.example': '4a3403dde214346b9586244638cd166351169843efe046524fea6c1278fba8fb',
    '.github/actions/scan-production-images/action.yml': 'd5c546f37fbf2b88b5dfced30aef8f7fb6144c219fdc1913ce76f378ba6f223b',
    '.github/workflows/ci.yml': '83175ce74e0497f97bb966c0ac3759f12886e8e56000eb7659ddd79ebf1357b9',
    '.github/workflows/release.yml': '10492f58c2b20a6222bc1155e1af597579b3a94a5c46f1ca4df86f1085659f3c',
    'PROJECT_STATE.md': '4e3e236563ddd48b53e9a91612bbe7eb2c1949f2cb5e5c0257a454cc164e8f9d',
    'README.md': '934fd4de308335a95ece6642b01bf88893bd53f790ba1e3d8af022f749394c1d',
    'android-native/app/build.gradle.kts': '63c0c3654d78041641d1bd40721d88b9cfe1b256e251ca3c66c12497268d67b5',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '3f8ee90e7256144c9db1ad4d4bd4be1d27b1e9842ae06395e4afa569bb0915a8',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': 'f9c4be6183ff2b4aa14634e80a7796f3a9db938a8d90b16a0f160134e5285995',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingGlassUiTest.kt': 'b4614ab59c97b92a908fad6b63f5a4ea399094291a9a8ad05116fad1bf4b4b65',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt': '5fdd18e648c6cc4e708207273a7d50f4d10c538b2db0e69ccc287279e8ff70b0',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewUiTest.kt': 'dbc9646828d27a9a1397d94e5595bf871d89a1d0afdecb665ba2be2e4dfec59e',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/ShiftOverviewUiTest.kt': '96a8204a4b11bacb24f96ad91c079141e2a2010d3f2aa1edf7a63cacd2a4318b',
    'android-native/app/src/executiveReview/java/cloud/dcompany/erp/review/ExecutiveReviewActivity.kt': '52926d46894ddbeb796c50424a96c97c8a7f5db53c02fc2ea8c674f940a65657',
    'android-native/app/src/executiveReview/java/cloud/dcompany/erp/review/ExecutiveReviewGaming.kt': 'f1ff74fa256ad26b5977b26580109b8b9844fbb269a2e7b0f7e87a0f9b8a429e',
    'android-native/app/src/executiveReview/java/cloud/dcompany/erp/review/ExecutiveReviewLayouts.kt': '7874251eb11906804f144afff0a069b329292d2514e0a6ab0e1f35f88ce7d9b7',
    'android-native/app/src/main/java/cloud/dcompany/erp/DCompanyApp.kt': 'b612f181959c846eee8d0587d7ffaba3a8224fa0e506fb664fbf30fa74ec4be3',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '20d0b28224005da8f0e86fb532e9921144143d140ddc69763eaee0422bfb1946',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/OperationDispatch.kt': 'e72fec11197383dd6573f15308191cf77374c4ced30e89976e1205974924f73d',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteAssistanceCoordinator.kt': '4e6c51f57f52a0aa99168172a5a112f21b7b4263a3baf22040b9cbc98217845d',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/remote/RemoteEnrollmentAttempt.kt': '91132d7943b2c0e4eb96eaeb9f7ce52f32d9e61d7fa9359c7e6a3c341645f2fe',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/update/UpdateTelemetry.kt': '8de662752a1f15153545b0c897072758b3addd94af7bf01788dd460fdba13aa8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailReview.kt': 'ed4cc966025282cafde677b806d592532449cc11738de7f07b1f586031d9c7f4',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailScrub.kt': 'c306c2d8e7918fe243bbf0e3af5e54b073602de9fabc93820221ea925fff7ee6',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/ExecutiveRailVisibility.kt': '8563b42b3076996585d9b831079cf716279229dba9b70d099788aa5f872e5ab8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': 'f6f7077f8ef75d0d3b867875ab9eb9478c392077dbd6261c32f55dc48d8f480e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/ReviewLayoutController.kt': '2756eff9478a61d8d0d15679a7c53be3606b2b783e8dda4971d62e3cd8c55508',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt': '71bc6bc655d200a6db46588ffe733439ba66549c18f4007a6b9099b5203c5fd7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/TillOperatorDisplay.kt': '04d640f1a9843a33882a9f1baf49f63a74e955b72e533dd53f1f4b2e3f3ce13e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/WorkspaceLayoutSettings.kt': 'a1402622a4d20d99f813b8d2185e6aa83cca9243382c37fd6af7abc8e3fc2f07',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/PremiumComponents.kt': '4c2d4428bae5407100b26373f8226db7b5f0c03fc9ea5bf82306b9026c56ef94',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt': '93241193b0813e4a4d1dfe34b71f91515a80a3d4a1dea179aa9c1507f440a997',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersViewModel.kt': 'f72c1fdaba2caf8b1365f6b6605608aba50d93d2f876bcbba1bab446e61592b1',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': '52da567cfbafd832673ff00e53ab3d6f0043cc3c333da014c75db59246d88361',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingReviewGestures.kt': 'cf90673643e84672ad55f7be26c29b87a4e2877afbfb5518451bd301f3054f9c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': '6d02f52ad33f547737aba8ebb8756a70d92fbde075e4f9b8eb88ad9150fd11d2',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationArtwork.kt': 'f35df636b8933587bcb1e2515c352decab4756f9463518dc366d2bef3d88a112',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt': '9cecc4f29e38627a10a93c958554a08526fd3bb2e9ed14ca66bbcdd844148c87',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsCsvDocumentPicker.kt': 'd53b247c0fffea56af5cdbdcf471a46a2e6a7f8872ad0460036f72dd700fd185',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOperationalContent.kt': '8fc5b950ccafb4572687700512d48bc80d2cfc9376722a173b729576feb7d9df',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewExport.kt': 'd884b926c065bb148160f23f5d2d23061cfe550d0c2d01ecbec7a5b3878b6cc9',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsScreen.kt': '7c8c3857964c26231dabb5811b2b2d2c9f25ff223b0cd6043e07a0f5f19230f2',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsStationHours.kt': '90641553b7bf2cdc5fcfdf9244f104728b976677909f8bd8a6fb21cc8f7aa64e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsStationService.kt': '7c86d90b53a17cf9aa8a3d369ff7c169a4511ca3fe09465954bd73dba02b8487',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/reports/ReportsViewModel.kt': '2d5cc177892c1cf787cea1a8065123af1ad61edd74dc021d2dc2a0d65c6e0c54',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '0d6f4c904273e1d293e494facdb17ba8c612a7423a5130c6f1f6766dd96a827d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': '6f75f8666b5a1df0cd9a8e3a32351d7acdb25e65ef68db15797d48ba4ee6f3ec',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceGlass.kt': '9f4db6fecd5e33adae2a7584c2f0134c9eb01b41d1408a37da8acad5eeb72fa6',
    'android-native/app/src/main/res/drawable-nodpi/station_ps5_brand.png': '3a1f2713ca8b50310bc3a45112f462ca72c9594d99083a4b602e755b30f4b614',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'c40746e22aeca01ecb7e3e4fa6100fec971560e013d28e6a657122d4108b23ff',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/OperationDispatchTest.kt': '9143fd44725ad977a2dbd9d5c4cbe00d535f79180fe5a75a80cc431681b67dd6',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/remote/RemoteEnrollmentTransportTest.kt': '09add5ea94b352a241db83f3f487087d6b8448bfb07f2ae7c37cb02e57bc45b8',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/AndroidPerformanceOwnershipContractTest.kt': '069e26132d514314e92588abf38bae61cf291533585a3de5ef11e5a007a2ccbe',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/TillOperatorDisplayTest.kt': '50dd358f9e7fcc296cb36ff6fc882c762a3334e711464b78b73ba598233a7b48',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLayoutControllerTest.kt': 'f10cdb5437f7816fabb6d65f34d223511fcfab1059af0d70275ba7c4b477b0c2',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingProjectionPerformanceContractTest.kt': 'acc20bf0b35e256d35d9971ee12675c598a6655abae3d2886235e1b2ced217dd',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/home/StaffHomeTillPolicyTest.kt': 'ee9bfa3cc8721cda78136a8f7190755fe4dd26d612bd2cc6cc8165d8688b7739',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/reports/ReportsOverviewExportTest.kt': '9192ac75400cba5e4143670a58722a632c74959317c505f6b2e89683d4e54b67',
    'backend/app/__init__.py': '4650b8da386eb5f502effeb2556ae82f3132c13fdb072c1e5e8df3c1f7d8401f',
    'backend/app/api/v1/gaming/router.py': '302c8840c9c702ad976f5d379fda17da45cb4c876bec80c2dbd7c14cec78deb8',
    'backend/app/api/v1/reports/router.py': '2c32d0d4cc5e7a54ef3ada341850cb76cbb1266e3a7cef0515077760efd40d32',
    'backend/app/services/audit/catalogue.py': '9036352790e69203037c2399e9eb761c5f3c7ca64f0c21dd2540b254131e51e0',
    'backend/app/services/audit/events.py': 'aa6e3ebcb813fc5919cdf546feb7011a3547f87c64f6a09464ce22046dbce7de',
    'backend/app/services/gaming/station_service.py': '1e81784ac6af0439ea1435145642cf2e7c24df0c3db3deb1361e52fc6414e8bd',
    'backend/app/services/reports/overview_csv.py': 'b7bb3815b36f8b094cc1d43bb6e62ba581627b4bf7051b92bfb59caf6221ada4',
    'backend/app/services/reports/station_hours.py': 'c874392e847b7f6f20461fd658bc30f865d025a435c25fe2ead243d867c39258',
    'backend/pyproject.toml': '4240a5f1bff90964882277eef642396fd941cdc48ec0696f217d04c503ac0ad3',
    'backend/tests/integration/fixtures/build86_pg16_restore_catalogue_pairs.json': 'd1899c6510695684441334c7ea0d5d1f22d231580b54cf4d0169995a6e9dd78d',
    'backend/tests/integration/test_audit_business_events.py': '268f56d0505bc6d1f5b3a52e2c946f97cb5d5ce17a415336ffee2777eca38306',
    'backend/tests/integration/test_gaming_phase2_contracts.py': 'a216cca93d5b0b9dee656e3031f779a089a0fbb691c9f8056d4497eaa59d33e1',
    'backend/tests/integration/test_reports_overview.py': '8ed75a888d9435e9ebb062fd9efb4f6b1c80d367014365e8df648bdbd18c8e48',
    'backend/tests/unit/test_audit_business_catalogue.py': '7ede9db925216ce7b6ea91a5bc76d337bb2e5b48e1954cb23460685723e98745',
    'backend/tests/unit/test_release_contracts.py': 'ba4eb31d48fd7e4e7e56810591d4d7907bc841c0218b12c9d9009812efd67619',
    'backend/tests/unit/test_remote_assistance_contract.py': '59be23b0cb37fd0f83d28e904a0ff80626c04fbae38b83d53d2dd31eb33f81e9',
    'docker-compose.prod.yml': 'bbd3c6008c43049040282f13715c77bdfe93970468fa7aec7dddce83eedf4c4f',
    'docs/ANDROID_OFFER_PREFLIGHT.md': '0766c08c01da5e1db3f1c9d36b67fc2885d6aa33ac8a3deaf13a636e89a572c4',
    'docs/V3_1_81_RELEASE_CANDIDATE.md': '4caec880bfb2a34ee1d22e9869bbebf2a7df653766619a6559c59f17a1379a6f',
    'frontend/.env.example': '980d6575c3120019055bba8433f96d30902f32c41bf6746d84e24f2fa56e8125',
    'frontend/package-lock.json': 'a49dfc8f1cbcb474347a497492b6b5915a55e49568f32ecfcb0dce7e9fd9e190',
    'frontend/package.json': '7bd611c2e4b889975b1e4d513cca1ab215e4a8bf331f1aca2579c5becb86fe8a',
    'infra/docker/backend.Dockerfile': '28ae6ed9a29afa0ca127fa2cd413242e4e876a6c0e6887c9d85edefe26840d86',
    'infra/docker/caddy.Dockerfile': '8a836f599363a18aa2f19f46465e5416b107ee5ced34a5b3dc77583ed018c9f4',
    'infra/docker/cpython/build-hashlib-backport.py': 'ebbeea14e989413613d81eb86cf7bfd9873f7177f29a63503b2c720a19c735c0',
    'infra/docker/cpython/verify-hashlib-fips.py': '7edad8192229af1e90b5ee0d8d402c312c9f01cb9cd50a14b4c56fee1e2db9a6',
    'infra/docker/frontend.Dockerfile': '3b7357f87e4b3a6e838dfa7d90ec8f183dd0ee6b30965a6bf07c645c3686a979',
    'infra/docker/postgres.Dockerfile': '167947a9f3cf9c5e99cfd5bdda8e9e30cd07c18b740345083daae8036a25ccad',
    'infra/docker/redis.Dockerfile': 'a613f2f4344f6fe96a9bef8fa4bf77efa3781f8cabedd375b5b1fb6b30a4c793',
    'infra/docker/verify-backend-runtime-profile.py': '51d1dee9e05f77a49cc1cf3c812aa885aa0359961b65c99c6954b157096ee248',
    'infra/scripts/install-on-vm.sh': '2dfdff677e17660b6e249724ec10a6ab86b6b65ef0dc0dacd9fd9fa136e73d46',
    'infra/scripts/run-hardened-image-scanners.sh': '31107cfc0f50ebbd1387adab1bce1b3f9edc681f12f43e732fe8ff9c0070be67',
    'infra/scripts/verify-build72-readiness.py': '482b6c53f455ffe2888cb3c83d8a7acb07ae7a79341c5e09eed762c55397372e',
    'infra/scripts/verify-build72-transition.py': 'b6e67c8e3472295769ccffd7bde69772ecfde12024276b678e64c63f4fec14b6',
    'infra/scripts/verify-build72-upgrade-runtime.py': '397a67146c27b6bb305d82b819557e285134dba110ac7e18b43b1f2cd53d9578',
    'infra/scripts/verify-production-runtime-images.sh': '3cc4dc29cf1d80d12d4be82c52d483e972944e6582d51c6d17963dacc4881947',
    'infra/scripts/verify-zlib-vex.py': '6f01c1c8035f7f17909212ffd3153ffa68bc5207db3aa11c2bb82cc1b1ae8928',
    'ops/stage_android_release.py': 'fec8e937c2234ced7c211b669b34f0437a10d1f78efddb1c40293bd678cddb05',
    'scripts/run_offer_preflight.py': 'ec515046c06ea451298af3125327bf0ac9d8a8868640c34db2bf80d04d85ab46',
    'tests/test_android_release_pipeline.py': '90f8dfa5545afb4efb53cf58c21dabbb7209df7788c638a10517f8c4af079779',
    'tests/test_android_release_staging.py': '43853328749d0f679bbe5d4687d5b96ef34d82bdde517a47c745bdacf4186b15',
    'tests/test_backend_runtime_profile.py': '8f57b2b6924248d5fc00c6cd3b42343a040e04b6be524808ff8330879a25672d',
    'tests/test_build66_transition.py': '4422e892544150b1f9428408e740245a55b4c63e1bc3cd237a193027a7d88d33',
    'tests/test_build72_readiness.py': '043f5c257105260aa36dae8c9d44d9651959e5adca636de45ce154a8ec7d2c07',
    'tests/test_caddy_dependency_security.py': 'e23e3c62bd18d0f29bc39697d104f07f390a10152c118022f86b5037e3f014f0',
    'tests/test_ci_docker_connection.py': '7b3f566a06638bd745f8c9099d1b6f3915b8d5d34df07887168267e07ab30bb8',
    'tests/test_code26_physical_audit_lane.py': '4fe3c3331bf5343061221525d765b74825545c849ffcec0e026f6d04c59c959d',
    'tests/test_hardened_scanner_runtime.py': '36204800fd09cb61eb22a6facbc8795c45f4d42c08c121e26f8c13dd6af9bdea',
    'tests/test_offer_preflight.py': '23bd6d9d6206bfa98d0180b471bc393c81199d42d0efe27dcd9b64ed54877c78',
    'tests/test_openssl_vendor_fixed.py': '74915a9b6094792010c54eb36be12226bee02b712d5e27df59e024459367813b',
    'tests/test_service_openssl_assessments.py': '5659b76e0117d3f15b529e7a1c8844391dd3c34bd2b491c45c9c39528459658e',
    'tests/test_unreviewed_build72_hold.py': '05baaf90d17566de21eabfee27828e98e8f69dea489251f964ff6cefbec8704c',
    'tests/test_verified_pip_bootstrap.py': 'e9e7342819fc676ef6fef2a30ee4a33f4ea465db26eee1288ea8c83317018d35',
    'tests/test_zlib_security_remediation.py': '7601d4ac99cede89fe4b9d018a2c798ddb23a4db270bb9d0d1e4d06e9d71b6d7',
    'tests/verify_production_installer_lock_metadata.py': '70379f0086d2cfc50d5fe98f5ec32fab418ec1c8db6a46a8753db35b48bed7d9',
}


REVIEWED_CODE30_4_BUILD89_SHA256 = {
    '.env.production.example': 'e6cf0125ba18bd8b92b6b0182513bac446c711c2b50174a81209635cfdc0e271',
    'PROJECT_STATE.md': 'c3197c66e1e668737fabdf80b060a2e3385410a06a069ff677fbfc443a274a09',
    'README.md': '3bd89d97948936cceb025f083b1369312d63f00b1f7e8b898b95e01ed3e438af',
    'android-native/app/build.gradle.kts': '3caa1c419ce10ab34a467392244abad09fd3af195970e0e93aa2a5f946f104eb',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt': '32c41133e6c908cba043ed0f6a42ee003a7ca408ea400be9a117eee050e9ed1f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'a7d98a2bd9ba117d5ace0747cd491ea334d6c7652bd3eb504298da38f7707003',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningWorkspace.kt': '4078d3be4a2fb26c5a431d2f169df7b6c00cb5383f58ad3823f17938bd486e35',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '9088ea98e0f237c603f844e0859c10c173391310794659b3a6aad0d90fea437c',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'e15bc6a42a84104739e255202278be920ba2e961fdd9bef226e88a00da04dc66',
    'backend/app/__init__.py': '66cc5466766f17501e37038025f542176d8264d8f36c73b17f6ecb34c6803b0f',
    'backend/pyproject.toml': '5fb7e7213564a7bdd568d70f5a05a1a4c72ada2ea1c686cd9b0d3ff59e337e80',
    'backend/tests/unit/test_release_contracts.py': 'ddd78b6f5da255d66fddd75e4e2a27a08d437e3b87041b4302d75c8bae57b06b',
    'backend/tests/unit/test_remote_assistance_contract.py': 'e1d0e3c7ab3f3fe3d07014243565651def1818222f837b43f30c1ac5b666239e',
    'docker-compose.prod.yml': '5cf4031fc9547781a566fd916bf213816b776c3652d5efb153c7fcd915ed610a',
    'docs/ANDROID_OFFER_PREFLIGHT.md': '5486361e18876d036d1860e1c028b6836e63178992fd27d9ce1fe88f63b466d1',
    'docs/V3_1_82_RELEASE_CANDIDATE.md': '8bf8c65f506dad495d14d0184f85667e0c140f2dae411c6fbf272378682006ec',
    'frontend/.env.example': '81051398102cffee1e349b3ed383052806b07f11d8633032da6f84018d72fd27',
    'frontend/package-lock.json': 'af3f6a488b8af29a85bee03f005686232ac0e6b0c285e79f41d894292547d946',
    'frontend/package.json': '376cab7e373eafce7dac69dedb1e8b1dba7931c8f2a1e206a548bca7ab155648',
    'infra/docker/verify-backend-runtime-profile.py': '48f3205aac9beff9908ec419861008ce03eab5c23b507654eb28bcb060006eab',
    'infra/scripts/install-on-vm.sh': 'c475605b138db7fee31d9c4726906672baac4a8ace2870830f4d63e77c45c81a',
    'infra/scripts/verify-build72-transition.py': '5313ba6bfce11b16c288e4709030442e1720c06ee708c0c2ba73e4bf5aa892ea',
    'infra/scripts/verify-build72-upgrade-runtime.py': 'ebddcbdaad925d7d45e21646cfdf33e11ff8d9e4e94556db6636fdb63394fdb6',
    'infra/scripts/verify-production-runtime-images.sh': '3d2021056f6fb1ce45db49c987a6ef5ac229b16e6e91f6fbe696b0de2463cc91',
    'ops/stage_android_release.py': '19bd39bd9a7329159e2126c083c2b64fd10592c7a0b63c6abb78dcb25147e3b8',
    'scripts/run_offer_preflight.py': '0e46b00ce269e8a8186dd697984c5beddf37debc6617d9af4c2c46a51fe7d16c',
    'tests/test_android_release_staging.py': '4320c0a0494672e139defce0124f8a1ac2026ab07076ac7dae4921e8eaf7dda4',
    'tests/test_backend_runtime_profile.py': 'f2b91c8bb5a2ea14a65d3eb9e5b98f5422d34b8aa94714e3243faa530e0d979d',
    'tests/test_build72_readiness.py': 'e8b76845629a1bb49f438bcda8cea415a21339c2065c418d9a812a117d6215c2',
    'tests/test_code26_physical_audit_lane.py': '8dab19eb1d21193dd56a2715f6f030598887e2f5f79cb2d1523e0521527051a3',
    'tests/test_offer_preflight.py': 'eb05dfa8a699f8c64120ef5ad5f9469924af59bc7effdb6bf302a7617ccf5387',
    'tests/test_unreviewed_build72_hold.py': '9cccf61b6bd1b40de327135b1f30bb4f7dae32482038debba63f08ba2a769d8a',
    'tests/test_verified_pip_bootstrap.py': 'a51eb416fdd27940562930474d338a2602d1b11c59a070e7e722c5446b9415ea',
    'tests/verify_production_installer_lock_metadata.py': 'cf2266436e3d22135c2d381e68f1717298837f66703d0cd87708d60131bf0b1c',
}

REVIEWED_CODE30_4_BUILD90_SHA256 = {
    '.env.production.example': 'c89cca1d81d6f5638696479565716817b201c4ed166a9ef56b23d5b25f6e6183',
    'PROJECT_STATE.md': 'e3f27d63added09a15c459252308217a692b3a08610e16e1087268df542ad613',
    'README.md': '6b4401b422ffcb4154e556fa10d257e507187e192cd4ce7dfdc38f08997cd11c',
    'android-native/app/build.gradle.kts': 'f8e4e981f8087b8f2814e5c1410db9d2bf4b8d37bb9ee4e079dfd6bdb90f0e76',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '1738c8fb71daca2bb03aba533a45e61e3ba0d5487fb983934d6e6222741fe8e4',
    'backend/app/__init__.py': '9f353be949838a53dceab42d18c8006b855f4f8b3521f68e017ed8f848592d54',
    'backend/pyproject.toml': '02b4e9e5196e192595c8ef27e5dcc916080367dc39d49862bc7a9a589575031f',
    'backend/tests/unit/test_release_contracts.py': 'a1e405c1a9236457913156a236b34ef89eebc7e374fe3ad0b446c2130eac4529',
    'backend/tests/unit/test_remote_assistance_contract.py': '004836b3e8490ddc3899b13bccf045b169bb220633ad2bfb8b5b3d22ddf68dfd',
    'docker-compose.prod.yml': '840cfe04a1329dac3d7e9a31b43a7a305975ed80693e858cc93e191b11fc3818',
    'docs/ANDROID_OFFER_PREFLIGHT.md': '2f87ce3d56d40f6822a29a66992bc53df90c356ade618c5fdf21d0293497a9b1',
    'docs/V3_1_83_RELEASE_CANDIDATE.md': '0d356e4e6359bcfce24f4c70c5eaa6acacda99fa7377c051860cf825174fcbad',
    'frontend/.env.example': 'feda5eaf6648e0452484581280709f7377635ad39665674823c37492eb4aa923',
    'frontend/package-lock.json': '379788b3cac74f31f5a47745421dd7230e34486a7d1bf826f76567b0732e7913',
    'frontend/package.json': '4446b4560b1847109fa31719a5c94840bb1f8e360a88e76de290cd2264a3bd85',
    'infra/docker/verify-backend-runtime-profile.py': 'd0d1f1e0a3bc91a1c84baccc7c4a0275e350eb203c522fe51591f8a23e370beb',
    'infra/scripts/install-on-vm.sh': '86e1d680ea1979680f5d99dd7e6ba5858acc6955d0db5ec7a7758aad5cb77f9b',
    'infra/scripts/verify-build72-transition.py': '58c9d0e4de163571d7dd6eab4ec53f55a0b97450bb5c38846826a7e25bc3eadd',
    'infra/scripts/verify-build72-upgrade-runtime.py': 'a5f4e46297947c79fc551359abc85f4ae413ebc4847ff59daaef67c7aaf68976',
    'infra/scripts/verify-production-runtime-images.sh': '30649028dd5be40d4d0260ab2fde1c80a6c72d76de9523e863af482a4198bffb',
    'ops/stage_android_release.py': '1408e78ecc70d666a5d784eb90a6fe4d74c5d7972e3f0c39239bd846dec40343',
    'scripts/run_offer_preflight.py': 'c231e2b81d4e8ea30e3440857051e9bca9f619ef9231a0127582431b797eaba1',
    'tests/test_android_release_staging.py': '769431861d77c321c971ad862a268771fc12b5399625a60db81f8725710ad6eb',
    'tests/test_backend_runtime_profile.py': 'ef69f73213901996f40821bf0eac8e9134eab0e9a9f25451cdc99211afd4169b',
    'tests/test_build72_readiness.py': '6dd04a24fc46a7d26d37a8f71e6ce01a65e6fb37ee0274e21bbba731be57a933',
    'tests/test_code26_physical_audit_lane.py': '057ad959da3ae8faf7a349124f0f5cb8491853f18835e05e6a224802da9c064d',
    'tests/test_offer_preflight.py': 'e21822496c6e0e0c0fa86ee58267f721f2b395d805a24f696d70aac4f3db9c97',
    'tests/test_unreviewed_build72_hold.py': '022540c0756ab72714a56fe816fcf798859a1df7f5c48744342b42fc623d3b0a',
    'tests/test_verified_pip_bootstrap.py': 'b3489e24582b75a9d1b0d14a98be4d8f84addcf53eef523a66cb01f181edcda9',
    'tests/verify_production_installer_lock_metadata.py': '8855c4731844895719d441fcbf6ff46bd5cc7654140fa2dc755c25dbc5f00434',
}

REVIEWED_CODE30_4_BUILD90_PATCH_SHA256 = {
    '.env.production.example': '641ded216620985fb3a7591fa9698921f4f3c78669106419c624a44d15ec0f85',
    'README.md': 'a6906e7fd58b42797870968074ae548d49c90d09040b0656e6522e58a18d175d',
    'android-native/app/build.gradle.kts': '5bfeec5ba9960efa4f0f8403ebf9948651615bfc35ab5cc2fd3de2ba49f9fd2e',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': 'e52c5a4989472db8427c8d1cf820b871fe9647a99336dfed32495fbea0a30dc1',
    'backend/app/__init__.py': 'b550a977e9eb4733dbd3ec45c7928d4090951f5a5a33dc2f64b51b6f5031f206',
    'backend/pyproject.toml': '474fbb6125cae63020b771b11710f7cd805c68f85e8a643935b00712a7fb7a3e',
    'backend/tests/unit/test_release_contracts.py': '4442561d75dbce38eaa90984b6c92576cecd5cd45401844f06d77bb9dd998753',
    'backend/tests/unit/test_remote_assistance_contract.py': '08537fa41f0ea50c23ccfed251c3f973a9a02bbd506df074f752e615de028a10',
    'docker-compose.prod.yml': '0257eb1c9ab8bc0a361b6ed069ceb2f0f26536e77f77a28c5adf68bd866ec049',
    'docs/ANDROID_OFFER_PREFLIGHT.md': '1064470fc11896f6ec5d0d2d0b2f8b85301df3136881126411586ee54bb8e359',
    'docs/V3_1_84_RELEASE_CANDIDATE.md': '83d9dd824a7a4f66c8569728dbc91e82f80e7959acfcfacb902dae578ff5c01e',
    'frontend/.env.example': '34a9b06cee1a2d9003dd3cd2d689e3b13b943c2c148b106724a44ee98b76a30b',
    'frontend/package-lock.json': 'c7e4cf441ce234057a501e6584856620e4964b980eda30d4079a712d1c0ed107',
    'frontend/package.json': '9c47dc34c97d8dc84349a422d03299948312a33f099ba5143396c8820965e820',
    'infra/docker/verify-backend-runtime-profile.py': 'd9d12b48b3603ff2f3bcea4ef3097d22399b79bffc76535cc045cc4f3e5314b2',
    'infra/scripts/install-on-vm.sh': '18e0a7a2051927857e89b89b09f3254460d7910aaeedb6a907584f19da439cab',
    'infra/scripts/verify-build72-readiness.py': '0553b4972d509dde5078ceb02a1086cb7bba4f38c91a35d954509ba09de46c2d',
    'infra/scripts/verify-build72-transition.py': '112273cfddc7876eebe4b234cf10d2fc2a0a8ff137f2fce22eefb0c1d622eaba',
    'infra/scripts/verify-build72-upgrade-runtime.py': 'ca3be979790bb0983fe275ff0cf20dfe3e8ff98dc0f6c15632a2f3d3e3f0cc12',
    'infra/scripts/verify-build77-tablet-close.sql': '12a594731c53f52848e0ce0718f2adf88749f3c584f4f66e6a7cf646416c2962',
    'infra/scripts/verify-production-runtime-images.sh': '2021ccbe716d23b257108f774a0ca7a62c1192f1b0b34af92ce7c6974543c852',
    'ops/stage_android_release.py': 'd13092637a33bf5a54885f0616fc6cd2038e594aab1a801774c7aa73fc81125d',
    'scripts/run_offer_preflight.py': 'c3792fbaef91d357ac069bd18d465c2ce335e8c6f4b305ceea953970c209f633',
    'tests/test_android_release_staging.py': 'b3d4d25a79296e7e40f391a44693d8d7de05e5ebc0497ad9001f5baebc6fba51',
    'tests/test_backend_runtime_profile.py': '34f13d57829191a88f09858d7e85628867fd0484f3cf4cbfbbce94a37547829d',
    'tests/test_build72_readiness.py': '01082336d7291489613b87c933e7233ed61898666f0ed5188ba8faab097b265a',
    'tests/test_code26_physical_audit_lane.py': '9b1a00c5040d375432ec19131c5936209fa9d631e4b549754df57f782a2f2dc8',
    'tests/test_offer_preflight.py': 'd3f7a8bc9cd200c323a5d86697f0d33b6e486e65524ad4b19f72d3d2d1dbd547',
    'tests/test_unreviewed_build72_hold.py': '91180e6c0336aa804fc5b32c14c48ce23e68d0d63be59fd6a1943d294d935066',
    'tests/test_verified_pip_bootstrap.py': 'd3420a78686e0c0d0de55536350ed302d692405bff06968f734de1ea365a2df6',
    'tests/verify_production_installer_lock_metadata.py': '87940f6232ffe26d4501fa23603ea5af7ba5d688dec388a10555568d508aa5eb',
}

REVIEWED_CODE30_4_BUILD91_SHA256 = {
    '.env.production.example': 'eff73bed84d5502541d2501b9d14419eafcf4068ad18de116973d77e29df1aa0',
    'PROJECT_STATE.md': '8291717ccb8e79da29dd4a9cddb55083d7fc7a89443dc246ab0c8721fb22f039',
    'README.md': '265567eaf609e34f4c9b8d15f8c96b16b34cfa816dd207be94e05769adb5cac6',
    'android-native/app/build.gradle.kts': '9bf113cc95de01debcb17b78a9f0135bcd6105f1b2026dac2ad960ac215254bb',
    'android-native/app/src/androidTest/AndroidManifest.xml': '838b82a14d59c487b6c449138302259ac6a0d108a128e10343398f6a214c0b4b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/GamingDaoRecoveryTest.kt': 'd9bbe6cd35c34aa8f24d33dedaaa3f5292d8a1d42020de2567a0b584afdc5664',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/core/db/HeldOrderDaoRecoveryTest.kt': 'aea226a6873b703b620b4cb6030e636bb593ff0f62aea7ad68af3e1ddfe00db1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/TillTakeoverBlockerUiTest.kt': '28fbb17f07309b780582b6859b256b2f270ffb4a35e7f8efa9fe38f28bcc28c9',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': '8b42de6ef3dce9f4bdf9fbb8ecf3cd72ff6123c0723619c480b5722a58e1e6d1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationUiTest.kt': '49454596e84e0bff7b6e7f382b1d267b88dbda91d559b8c78441725d9c93f124',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt': 'a1c883a9297d5a848f88264f4baa60db11abd35049ce388ab7efd658b27c1efe',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosBillQueueUiTest.kt': '3c907d08cd2f2201f485c3de2105f2c00c2062a9c59f4957efa1779461c2f935',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '312ada73ebe6c1b597668686970bb672a6ad440c5236946dbfeb0242ff83e2e7',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationFloorUiTest.kt': '53c5b8b01f7749b33c96a48f3a6c37dc898e67f190e3ad97749a80f4f2580c29',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningUiTest.kt': '9b78243e4e74acedc59cfd8383f335cb7e6522bb62a1d2ae2ecbc66e8070a9a0',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundFixtureProvider.java': 'cf6915ee69fdcf17f3bd9ac1f15b142138d0531c7af0585aea908a6dc17b7ed5',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundFixtureProvider.kt': 'ca3cbe850395e0aa1cd1392c21c4fdd5a178ab6fc219129a38b71d7c1bcedae5',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundUiTest.kt': '46330d70199621912008dd2e18fe2a7907ae0441db3fa38c01e88f66ffdc48cd',
    'android-native/app/src/debug/AndroidManifest.xml': 'f50236b7822000e6aee07809d6fb63c9f48e94653d18dbe1ea2abdd5a2bcecda',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': 'dd3bf90530810796c7d849cd6f00e96fe44a6e5c925140da197ccd61d9d0d55a',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingDao.kt': '6a0f9e46d74d88ef5254535c953aafd668947385e1354812dafbfbf1c3f5f429',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/db/HeldOrderDao.kt': '2b0318d0c4a4c19db94d343dacd35493c93c7bf969588faa9d249a75b95a7a95',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/handover/TillPreparationTrace.kt': '25acd765eaed3da8a3e410c9323178b53b4102c5914dd8724bc115f49bba1da5',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/ErpApi.kt': 'd97690d1ee0e7bf9a8a9c2ec13e8f5564b9fa621d7c2ad8d4492fafdf86d7c99',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/net/Models.kt': '41bbb4cc6e8d37b691a168efb3badcf738e628af86c4fbd40d256cb8e03d35d3',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/GamingPosDelivery.kt': '1637eec91094a96982b5a3ec625baa7e911e604401e739f7ee1c1699bff703e6',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/HeldOrderQueueRefresh.kt': '2f0d7fc474596e7b3c45e7a31239f135b561e333ea49059c81d0c57b053323e8',
    'android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt': 'f5c7b84680f951ccdad916e0af85f335726b5c410496c3820a1de15a062181f9',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': '85ada80311232e0a3cdbb38ae3a1ea8c5a74242bd1be1883c672fe54129a22f1',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/ReviewLayoutController.kt': 'b600f2f6225f95a90c45fadf0db64bebef361a0064c643477dbed2099ad46227',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/TillTakeoverUi.kt': '74f71cc92ad46b5ee7c17acfa5f08a431fd3995ec308ac56fcd4869989dbd401',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/WorkspaceLayoutSettings.kt': '34fdff8a8717dec1e38ef8de1f50a1df3ef9ee665dbee617a6f555bef926f334',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt': '7a34cb523eb86b938f2d1c9d4c979402fdbdc0fd1eddbe55a86046045d07680a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': '52538528d052e92dccadc9ae18f3e49e9b30a21a1353057e0ca99567b27c50d6',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt': '846b86f05d4633cece11bfb4619405eeb5191b627563c9bc3f6b328484cc7bbc',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt': '5f7a04326ade8c375e1faf232816bcfd462d4d57ac6074c15f7815a1a82fc07c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': 'cb102d4badb3de4890c00b98fddb3aa3fff1bb2bc74b676470f5637f325c117d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'cc34334f3e32213d49ec14b3229505650ebfe627865ad4b1bd76d70a77c3ed4c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationFloor.kt': '4f5d6dd301238209655712f911ebe4ab55eccfe898b9b3ddcd510e9e8106c77e',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt': '195e7cbae751290b0ca1a45a86e7a9251221faaf32185aabcb97ba1b05a419ab',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt': 'bf45a1fd948b06a6d1bb3f262e501c72d59947aa3002098494ddc88c63c8788a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/InlineShiftOpeningWorkspace.kt': '20445991725125ca3cfb014a2e5729ce74fbbc42d92f54cef38e5704f16b9bb4',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '5e5d55e7198ea4d06396754feeefad7db09b67be96a6a6dd4f000e7c624553f5',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/handover/TillPreparationBlockerTest.kt': 'f69fa5a1cdd9debbe618994dffcd54693c9437070f258264d149122a8b8a8796',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/GamingPosDeliveryTest.kt': 'fdfe7a48546f97c5c9d377ad6107e57388853227ce52394d2dd3488c0692170a',
    'android-native/app/src/test/java/cloud/dcompany/erp/core/sync/HeldOrderQueueRefreshTest.kt': '3b857ff91b471ed56c51e06ba668a84931a5891920673c5878a8f8edce6ff6aa',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceLayoutControllerTest.kt': 'c6bf06987c2befe7f2ac223d05fec957ecafdf284a7d532d4771dd41bb9f68f5',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/home/StaffHomeTillPolicyTest.kt': 'a15c7fef13c63e091a9ffaf8cdee56ce01b48f6854cb0f29f5159267e277ea98',
    'backend/app/__init__.py': 'ffcff676ed62b74f2b7c7f20d122fdc95258771269eec67ba96896581ef63da8',
    'backend/app/api/v1/gaming/router.py': '5495067e46afc2fa6b5af754c97f3af8ea416619b0bab9f2d8cf8ad5927decb1',
    'backend/app/api/v1/pos/router.py': 'a8afce2b32db8e9d3a99b31f3830a5b8d05eaf174d0536d5821ffeedb455a04c',
    'backend/app/main.py': '29155ef1174159953799bfc590d1ff82361d1cce62918b9284e721c84fe7fabe',
    'backend/app/services/realtime.py': '90e876265ecca693ba052db6596a06529ea0add35f1b447d01773b3ec556bf34',
    'backend/pyproject.toml': 'a8a527f526958e58ae96795e9da8657990f3edc601150ac3a010b87e9f220459',
    'backend/requirements-ci.lock': '58d6ffa9d7edd37d38ecd3484709c3c26f2a79a6ecb1eef233408b2d4fab4ce8',
    'backend/tests/integration/test_gaming_tariff_pos_e2e.py': 'c789bf31b974dbe60f7338f154350fb436cf3c68a699efd1fe192ecd67a976df',
    'backend/tests/integration/test_held_queue_paging.py': '13938d24ddfd61028c22192cc0417209e301d71423a26b548c18068b8d864235',
    'backend/tests/unit/test_realtime_resource_map.py': '05e8589e160c9f25862b86f50140c1272520dfc361627c7cc37536fcfe710865',
    'backend/tests/unit/test_release_contracts.py': '1e7149a3efd95b5dabe37ca9fbe2bf962b8da2d57f2a252e57e037665d63000d',
    'backend/tests/unit/test_remote_assistance_contract.py': 'efebea2668bc56675df8ad785c29511a20328e2741bf364aa814f963063e6872',
    'docker-compose.prod.yml': '26646e20eee2df19b576373cce8d615a0102ec117a13342c5ddc213c3149d6ee',
    'docs/ANDROID_OFFER_PREFLIGHT.md': 'be2b6730d0c00454df924980e95a49ec4e0230fa3c34682b732b61592b479bee',
    'docs/V3_1_85_RELEASE_CANDIDATE.md': '9a242cab8da49cc83035d819ac6eaccd03ce26868d6fad52dbf37cd711c22a6a',
    'frontend/.env.example': '9a8dbb75eee961eeede620a0b10fe04a04a37192e0649f76a2b40d5216d06a8c',
    'frontend/package-lock.json': 'e43ec0047f0d438f75ed4821c553fae3bf66f87f221026962ea414ae5b2b69d2',
    'frontend/package.json': '5527ad16e6646e3242b8be65315289db0909efb9c00fd2db89983f257c51132b',
    'frontend/src/lib/erp-api-held-orders.test.ts': 'f3a5efd25d5ea4f5c15f41d71785fd4fc016fcd4c2aeb2531f37987becd94fa1',
    'frontend/src/lib/erp-api.ts': '35e9a0089a5cb3ad86c9a0fdf23914eafbabbaca13735c8ddb0c2a0f50d080f9',
    'frontend/src/modules/pos/LivePOSScreen.tsx': '8b7f5b64afc2110123e1b5efc1aada4286bcf39ad1b99005e908dc85af073c75',
    'frontend/src/modules/pos/PosPermissions.test.tsx': 'ce535c9c7fac8d40674a993443fdcd6d96b0523a6018216db6c6179335daafc7',
    'frontend/src/modules/pos/incoming-gaming-bill.test.ts': '808da1b70aa626e071d8a5ae6c8c6af5f56a98ebeccf35ef80781029824ff668',
    'frontend/src/modules/pos/incoming-gaming-bill.ts': 'f67921042e52a5e0905ddc6ca5eeeecee2a345b4e39407742c3aecb3e3880200',
    'infra/docker/verify-backend-runtime-profile.py': '5a285c07987ff10b30685ac237daaa8c45463f5d30847b847c2e913d9093b210',
    'infra/scripts/install-on-vm.sh': 'c0db6e1f49fb8f45770e52789d963f51cc714847a15fa05a97e3538209beff3d',
    'infra/scripts/verify-build72-readiness.py': '56d753160f068772091e0ab75adfbc524abd07911e45258fb5fecc8d758fb4be',
    'infra/scripts/verify-build72-transition.py': 'ef9cd96122b2d2f6c8ed4c48829f78b1ca1c515cfc05f3c24287bdc7f41c66e1',
    'infra/scripts/verify-build72-upgrade-runtime.py': 'dafd978f77b99edfd15fb28888184218015cceef7b266052f052c86fd0ea71c4',
    'infra/scripts/verify-production-runtime-images.sh': '364e6c2730cea82a756f339549385040d7cb84aac70e5d521748dbdb6116a5eb',
    'ops/stage_android_release.py': 'bdd3e2ef017b0707549be49d025485f517ad45195112f8cbcd42b6a04ab3fe08',
    'scripts/run_offer_preflight.py': '6b819dbada9e90395e95787163e1507f0fce8ab0f7dd02fc2797c73978a7aa2f',
    'tests/test_android_release_staging.py': '3e278a5ea9066555ab2c7d9303efe13e9f2a5f1fc9ba2ae010ae11d5e446a37d',
    'tests/test_backend_runtime_profile.py': '6b3f6f8f0de6f660821e779516f98c512f73c95ac61629b4bba4c4bd880ed545',
    'tests/test_build72_readiness.py': '012db9f1622b28141bb22b14396ddd7550352c3bfea51a3a5432641fcb5c668b',
    'tests/test_code26_physical_audit_lane.py': '201d4b83a082cbb9683b3a4516e9766b73952b765ae6936f9e75a2abdfa0c6fe',
    'tests/test_offer_preflight.py': '0d438a1caaea8ca17b010f69a8dc3da1bbbd03922703cfc003d21e82e6447e16',
    'tests/test_unreviewed_build72_hold.py': 'b8113389a67e8a4990d3743c8307cdb162045c539077c04ad1321af6441938f9',
    'tests/test_verified_pip_bootstrap.py': 'f1aed359ff2448868fc4764f3fad998dfbae7e9a5efe30be465d9c9a6545bd01',
    'tests/verify_production_installer_lock_metadata.py': '1e38b05126fba7f6051671662619d1ec2e31630084f3f2ba9c88bdad80cac54f',
}

REVIEWED_CODE30_4_BUILD91_PATCH_SHA256 = {
    '.env.production.example': 'b167c97611a8648f5b45af27af1bbd41fca31545a2a1d7ff412681639001922a',
    'PROJECT_STATE.md': '5db45eb596116dca04d8b0a89f81e09a4872d26e55e7b70c7aa4cad0370a98c4',
    'README.md': 'fdb5711f5c4d944636753c4893505e6b7d432dbb4c19a8b1437f9222be42f1d8',
    'android-native/app/build.gradle.kts': 'c378b8654cf33627a64985c6962672cfb9b5a30a53f9e65ccdb5eedf37472f72',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/GamingCentreNavigationUiTest.kt': '3406a6eccb80ab95a1e463ab05c09b1a77005daa92e2388b0fb6ddfe4afdd4a4',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceScaffoldUiTest.kt': 'ed80defce4258286647404aa4f11948658b665581c2bec8aa36e793a6ede3e68',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationUiTest.kt': 'daeeba34a44653d4eb310a7d32846264bd29b66caae48d5ab1e33e2a71a019fc',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/LoginWorkspaceUiTest.kt': '555a0a59ace0c271be8b167bd5457065f8c4a1ed3d64e87498fa9ca1d3536ebc',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosGlassUiTest.kt': '5a7a553efe5d378161b708e2d996d40221ae19ecd6a8d650629eaa7f94411183',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingBoardUiTest.kt': '60f99e9c211bfee05265f314ff82799f28aafe79b22fc161a7090f1d9d89a462',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingDraftRecreationUiTest.kt': '1bda79051216abdcf2b37026feb340a8816c375cbc48efba32f82f021d9c11a2',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingNextActionUiTest.kt': '50ed28fc207a393c5c6b2fb8bf731c1dc0ec1261bb6410a0b10d956066996233',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingRingReadoutUiTest.kt': 'c11ced0ca2b0d4f5068e06c22185a91670e266b3b69900afc34ac78e11ce8d6b',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationFloorUiTest.kt': '28113b7318033e58fd9d14fdc0e190b824fc61df384cce681bb331f70d6f38b7',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomePresentationUiTest.kt': 'bf0a842c7a32bf1e78bde49fdad9cb97313f3f54d6f21859a27c9e32e0c4d836',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/theme/WorkspaceGlassUiTest.kt': '173162faaf4091592f0e68cec240a3a0acddd4f67137f5e90d3188c4a6591bff',
    'android-native/app/src/main/java/cloud/dcompany/erp/MainActivity.kt': '1c943aff2209efe617e8ac89e9e920fe6eb75425c1d07424e87bef048c285deb',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/Nav.kt': 'cb0ab7f88108d77de8ce067b8e34cf86b0573d3ccf003ca3ffb17a0cd1a449c8',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/components/DCompanyBrandMark.kt': '8439a19fcfe8d700c15444dd44242b6dbab763235118057dda44164acbee4807',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/LoginScreen.kt': 'f7d3c163befdad89c7b849be18d86beb824ae1c4d8cd3aaf25aae50e6fe8e3cd',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt': 'dfb0a57597c4faccdc96c1213315d89a8d79af2b4546e83c77c24e0d32b00ebf',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingDurationDial.kt': '93a06814759004717f83a4a9d77496bb1df49beb5d6832fa4eb6a841456a06c7',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingRingReadout.kt': '77cb777ca453099d75a9d4212fb6226c5e3db4ebd8684a468793910657428e37',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt': 'ad6be7fee5f2715b5534c1423dec28712f26280666c5d6710094def7e2cbbefc',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationArtwork.kt': '3533d5bf37958fc662b47010cfcfdd0474545f16c0d90c04566d82791461e01a',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationFloor.kt': '2c483dc6291895bb649dfafe6550364ae958a2888e0d9ba07f76256c34e6317f',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeFinish.kt': '609ab180c9efbacef76ac4828e240471b8f3ecb0c0ec2fdda088b03790f5884d',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/home/ExecutiveHomeScreen.kt': 'd29e905ddc656a99fa02e5d4151e66742f37dcda82b1023cc48bb822e42c0488',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/SettingsScreen.kt': '2ef5da9563834a2bfa178479a9370a9b159b90b9d6b2078db4adb3c4d3120d4c',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/shift/ShiftScreen.kt': '67f1964362f904e7e38a408ca10b03e93e6930ee3d006e58a5f5ed8b3d79c632',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/Theme.kt': 'd20331d489e3e76602d9c5ecfffc9e7d98ae062fb8fbfbb570073c9c3cce9cf1',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackground.kt': '44c1523bf4e47ebfd61e919cd0a744cefdbc737a0a656a30e1f002db8a7da969',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPresets.kt': '24706ac4c38363946d6b8827d256ff1211349a3832228b41172ccba521963771',
    'android-native/app/src/main/res/drawable-nodpi/den_emblem_gold.png': '1ed1c3e2fae4cf196971c46a12ce14f17b18942f3f9a228a3134e57b292ee859',
    'android-native/app/src/main/res/drawable-nodpi/station_ps5_original.png': '555080636cb821bdfb3118e03cfcafd78affa007cd808f2ef3d48a0427a1dc76',
    'android-native/app/src/main/res/drawable-nodpi/workspace_gta_original.jpg': 'e281ec18926442d85c4eb4bb81992eafa9d1d0af28a93e29a69dd03094bbd57b',
    'android-native/app/src/main/res/values-night/colors.xml': '4faed483ee27d26b32dabe302ea5c5c6ee369929e89007698b5308f4efa56651',
    'android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt': '7b96fcab31c5d20ef74165faa23261dce8c6031723d3b777afa20bba4441e2cc',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/AndroidInteractionContractTest.kt': 'debfcfed5f06a413d3be7145b0232fcf8bc6e32a9f499634f0e054cabeefa9db',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/PremiumFoundationContractTest.kt': '18908c49a76d9b3890802cc19aa17f39ab53b09fa0c2ffe902ae995ba67b6601',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/WorkspaceShellPolicyTest.kt': 'c58df2c53598dad2bed9bac9a71f804cf02fa74a1a53354909518c1bd905773a',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/ExecutiveEntryPresentationTest.kt': '4af5bd3a294feaccaf4f9bfa67d74dddbd96b97acafb5ba86ab6c5e1e8f180bb',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/screens/gaming/GamingStationPresentationTest.kt': 'c9b4cb1c1fc54f99a635a27cd3db9f6bcce607f09be60b7d45f50af896cfe583',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/ThemeContrastTest.kt': '4c4a8ab7729874f8589184984a6544667cc2546f70fcccc51fa0c1ab63284ffa',
    'android-native/app/src/test/java/cloud/dcompany/erp/ui/theme/WorkspaceBackgroundPolicyTest.kt': 'cac3d4edd456037ff08652fa9b5ff0e71b8f4d6dc60878295323d61fb8470ffd',
    'backend/app/__init__.py': '2bd4e0378541db9b2e357cd1093f45dca15923a0a96c8640d2880dc129de3619',
    'backend/pyproject.toml': '34e6dae0e5c50b4c2597f6e58f0ab5c819571f1c4a7f61fad75d2f3ef3e5c7e3',
    'backend/requirements-ci.lock': '3679ca02285034743c5023738cfb83010e434172944f4e4108a1060bc9a2e667',
    'backend/requirements.lock': '8f38447172e2d642147d46e3e00637c43556ad708ba669b957267d761047e6d4',
    'backend/requirements.txt': 'a9dcd3cd62a71de8adeb3a40beff40c69950e4b52323f8a1f47536b11438fa89',
    'backend/tests/unit/test_release_contracts.py': 'eecfb2a43b56780c672c417cd8edb6e992ef4391c74e80d56e7848100c9787eb',
    'backend/tests/unit/test_remote_assistance_contract.py': '97c8dd85ed29a115745a23314e25e792e9753190ba80ced5ebcb1182e31d3a8b',
    'docker-compose.prod.yml': 'ed87ef898c99dc31250632325802f53f733c46785a22fad6f80d5219478bc6fb',
    'docs/ANDROID_OFFER_PREFLIGHT.md': '3f85328224917e0007ebc94c12306a149eb4f31f202d4db19d0b1ead0081a16f',
    'docs/V3_1_86_RELEASE_CANDIDATE.md': 'f90a9c31c036adabc7633e58a338d20990e6aa3afa0ccbb4cb2e2fe2946b572e',
    'docs/V3_1_87_RELEASE_CANDIDATE.md': 'aa35a33b69a290b8598df21954e41c8d7fd9d774601b9dc2a0593b37f3995c89',
    'docs/V3_1_88_RELEASE_CANDIDATE.md': '47d20d9699233d99539d0380e793842d06fdc1812bf159d1af799b610e290bfe',
    'frontend/.env.example': '4ad0fe1848ab8ebb7263a752a9040a6683fd46fb38367d7f95569f616440e2b8',
    'frontend/package-lock.json': 'cb7721302e22d5e393132cf8acdf0d4ebf23e734880625d1ea456d68b0742be3',
    'frontend/package.json': '845e4b34cc8fd131357fd2fbfa0f003b186d8482c82ad91cfc2c1aad81391585',
    'infra/docker/verify-backend-runtime-profile.py': '3cb0544d311728f6e91607f4c42fe56481a0e8bafe327f6c88c3730b0904c6a0',
    'infra/scripts/install-on-vm.sh': 'cd3da6eb8c5112b5a1f05a4b92e20037fcd6ae5218d7e4229fb2020402466624',
    'infra/scripts/verify-build72-transition.py': 'af4ca2e1b71048692600a64c43cb81b75d8f46884bc3e47b9097d64259b459b9',
    'infra/scripts/verify-build72-upgrade-runtime.py': '3f484dcb3cc87fcb1b7598e3bbd91e5090ed2b36f00f6a9f0f19f796c2bdb2e1',
    'infra/scripts/verify-production-runtime-images.sh': 'f1e5796fac8669fa22c54a4b7868a93cfc72fea33149891efbc8a794b76cd652',
    'ops/stage_android_release.py': '45426667aaaa7a4b4dd01bd4b1513f440f352223722603e217ebfc1072a9c023',
    'scripts/run_offer_preflight.py': '802cb0b548fb8843f1f72db27c8755438d57d1c98de20b79a2678aa7c761fe79',
    'tests/test_android_release_staging.py': '0ef0207a72a041653115232ee8e1d6d1f9eefa00668e2e41d3f234f6eb04928b',
    'tests/test_backend_runtime_profile.py': '826a115c45f7223c44eaeed264eeee185f74546b7bdf6ffbbef8623b46e50036',
    'tests/test_code26_physical_audit_lane.py': 'a4da0d4725dce047efbec286d8899aa60cffa0ee85571bc3038aa32a3aeb621d',
    'tests/test_offer_preflight.py': 'e5bcd6a4d8bb9c42c4bf1d70a96fe079521c6819f9339e80b7aa96843b12c5c1',
    'tests/test_unreviewed_build72_hold.py': '6210486b7fd509ec542dfc9d670880b18a2b7e2167ef3daefa2d7a1014a5d4f7',
    'tests/test_verified_pip_bootstrap.py': '5be7b62a4ef343e35cd07453621cd61215a458d0b37f24e05b701f65340645d5',
    'tests/verify_production_installer_lock_metadata.py': '31f2ce6d843e8e6592aaeeee840bb07747c96436459e24bb11f461ddaf8df1a1',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/PosEmptyCatalogueUiTest.kt': '5d512490ae85e4a41ea3ac695ca44d334936e19468bf2ca8968601014c810d63',
    'android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt': 'ea24c44bd19c2dc240d734199540b98f72bc9d31fc0283627bcc93ff46cd9144',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/WorkspaceTillStatusUiTest.kt': '8840a736c397905b11d9786a475b6a720525d286c63476ba464605c1ecc06157',
    '.github/workflows/ci.yml': 'cdf3ba7380a891a07a5d75b99c7bc8921410d22efcb64be41ef01988bfaade26',
    '.github/workflows/release.yml': 'b9a4af01938d82b7f66bc6682429532c477a3070b96aa8e55e043547453df0a0',
    'scripts/run_android_instrumentation_ci.sh': 'd6c61900107488b3fb92938010908d87864765d52b7c1ac0a9ba0e82f70cdbf4',
    'docs/V3_1_89_RELEASE_CANDIDATE.md': '31c12ed1d2df50a2e6541c873c8aafa434d108ab0bd637f0c04ead852750182e',
    'tests/test_ci_runner_dependency_recovery.py': '606cc7b81a48240538fcc1975be087de83f4cc64de1be50f817ae19809184e0f',
    'tests/test_caddy_dependency_security.py': 'f2a0e88638852e7286c4f5c497791614f95e8a19fa64a212b805b797270f8559',
    'tests/test_code26_runtime_failure_scan.py': '754ec2c0f10434d2ce49327af80379584b40486da8aa38efbec7a95f1853593e',
    'docs/V3_1_90_RELEASE_CANDIDATE.md': 'f0720f64d3de078a1810a7b9b4fe2770e99fc5f035795245aee778f32366b590',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/settings/SettingsAccountScrollUiTest.kt': '5e6f9e3dff0fd6f529ea80bcb8ed405d1b7d118e4e69874608d12b85b792180f',
    'docs/V3_1_91_RELEASE_CANDIDATE.md': 'e694015f2bb3ec8133b8f7a4a99a8ca3abed3309fa627adf5bf234ce4bc069e9',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingGlassUiTest.kt': '6ab582443e0cfea9fddbbf168d700c1739efce7bc9471524e3cb0f6b7fecfecf',
    'android-native/app/src/androidTest/java/cloud/dcompany/erp/ui/screens/gaming/GamingInlineShiftWorkspaceUiTest.kt': 'f408d8b093fb3e5abe7128d0f2969a706d54d44ad9fe2850bb7b83c58eb1047b',
    'docs/V3_1_92_RELEASE_CANDIDATE.md': 'e6342b186cf43c5b2f557d2c9a711598a0a2e323c8e0ed20a8835d3bc4fd98d6',
    'docs/V3_1_93_RELEASE_CANDIDATE.md': '9c66f171e68e9b142f3ebfe432a20615e7271174e324d2d9a8ffa17a96b03f7a',
    'backend/app/api/v1/client_updates/router.py': '9a3f7ab71df15268ef8f95317cc611b128dbd489c271723aaf061cf8d861bd30',
    'backend/app/services/client_updates/build91_admission.py': '09a9c4a1749a409024257ef4aced61e95e0e7f4bea2b598afe968e6ad4f0cdee',
    'backend/app/services/client_updates/build91_sql/business.sql': '72c19cbfd9032f4166503cfb13271dbef5f136ee6fa7b292966e0fa41c8937f3',
    'backend/app/services/client_updates/build91_sql/fleet.sql': '13e475e787c322eb93c4bd83be7bd5d4d52b3e3cb8dc8d551ed27ffe3b6b5c0b',
    'backend/app/services/client_updates/build91_sql/tablet.sql': 'cc6f589ebbdfef48e205081f7c242d20a4e38c83dbd3d7c6f6236fb57a737991',
    'backend/scripts/register_android_release.py': 'f80098fdbb2e06b8d0cc1671993d033aba473ec731eb8b6beed8a46300d86614',
    'backend/tests/integration/test_build91_activation.py': 'cce36e81886e2424eb347874fe3e8d61e627d70f37ffd38b64d8dea1431e7309',
    'backend/tests/integration/test_gaming_tariff_pos_e2e.py': '949393b0efc9212a6260374749576031d75023911601b29b8cf5ba6edf21c6e5',
    'docs/V3_1_94_RELEASE_CANDIDATE.md': '95a91da6465ab648539494e8b15789ca00fb11ab83f6b96d83dac142b1bf8e6f',
    'infra/scripts/verify-build72-readiness.py': '500f772c3cf8dbbc28a3b9b7ca4aa5ae2f5e9718ca708be9dc78d7781ca44bde',
    'infra/scripts/verify-build91-retained-work.py': '74b7d408445758cc53457d91fac8752a826f3cfc15c68ea1ccd40068ff705326',
    'scripts/build91_replay_receipt.py': 'b74115c587fd0d05d49a94150a490c0b55099b14923085f23018d032ead37e06',
    'tests/test_build72_readiness.py': '8fdb55e6f195068a5c906a0afae9b6cc55104d79d2652d079f28df9543fc0ee1',
    'tests/test_build91_signed_retention.py': '9ea5bc6c6b6a6c372fa1967a781f70059cb179a19d3f8a131d8ee61074819412',
}
REVIEWED_CODE30_4_PRODUCTION_PATHS = frozenset(
    path
    for path in (
        REVIEWED_CODE30_4_SHA256
        | REVIEWED_CODE30_4_HOTFIX_SHA256
        | REVIEWED_CODE30_4_BUILD41_SHA256
        | REVIEWED_CODE30_4_BUILD42_SHA256
        | REVIEWED_CODE30_4_BUILD43_SHA256
        | REVIEWED_CODE30_4_BUILD44_SHA256
        | REVIEWED_CODE30_4_BUILD45_SHA256
        | REVIEWED_CODE30_4_BUILD46_SHA256
        | REVIEWED_CODE30_4_BUILD47_SHA256
        | REVIEWED_CODE30_4_BUILD48_SHA256
        | REVIEWED_CODE30_4_BUILD49_SHA256
        | REVIEWED_CODE30_4_BUILD50_SHA256
        | REVIEWED_CODE30_4_BUILD51_SHA256
        | REVIEWED_CODE30_4_BUILD52_SHA256
        | REVIEWED_CODE30_4_BUILD53_SHA256
        | REVIEWED_CODE30_4_BUILD54_SHA256
        | REVIEWED_CODE30_4_BUILD55_SHA256
        | REVIEWED_CODE30_4_BUILD56_SHA256
        | REVIEWED_CODE30_4_BUILD57_SHA256
        | REVIEWED_CODE30_4_BUILD58_SHA256
        | REVIEWED_CODE30_4_BUILD59_SHA256
        | REVIEWED_CODE30_4_BUILD60_SHA256
        | REVIEWED_CODE30_4_BUILD61_SHA256
        | REVIEWED_CODE30_4_BUILD62_SHA256
        | REVIEWED_CODE30_4_BUILD63_SHA256
        | REVIEWED_CODE30_4_BUILD64_SHA256
        | REVIEWED_CODE30_4_BUILD65_SHA256
        | REVIEWED_CODE30_4_BUILD66_SHA256
        | REVIEWED_CODE30_4_BUILD67_SHA256
        | REVIEWED_CODE30_4_BUILD68_SHA256
        | REVIEWED_CODE30_4_BUILD69_SHA256
        | REVIEWED_CODE30_4_BUILD70_SHA256
        | REVIEWED_CODE30_4_BUILD71_SHA256
        | REVIEWED_CODE30_4_BUILD72_SHA256
        | REVIEWED_CODE30_4_BUILD73_SHA256
        | REVIEWED_CODE30_4_BUILD74_SHA256
        | REVIEWED_CODE30_4_BUILD75_SHA256
        | REVIEWED_CODE30_4_BUILD76_SHA256
        | REVIEWED_CODE30_4_BUILD77_SHA256
        | REVIEWED_CODE30_4_BUILD78_SHA256
        | REVIEWED_CODE30_4_BUILD79_SHA256
        | REVIEWED_CODE30_4_BUILD80_SHA256
        | REVIEWED_CODE30_4_BUILD81_SHA256
        | REVIEWED_CODE30_4_BUILD82_SHA256
        | REVIEWED_CODE30_4_BUILD83_SHA256
        | REVIEWED_CODE30_4_BUILD84_SHA256
        | REVIEWED_CODE30_4_BUILD85_SHA256
        | REVIEWED_CODE30_4_BUILD86_SHA256
        | REVIEWED_CODE30_4_BUILD88_SHA256
        | REVIEWED_CODE30_4_BUILD89_SHA256
        | REVIEWED_CODE30_4_BUILD90_SHA256
        | REVIEWED_CODE30_4_BUILD90_PATCH_SHA256
        | REVIEWED_CODE30_4_BUILD91_SHA256
        | REVIEWED_CODE30_4_BUILD91_PATCH_SHA256
    )
    if path.startswith(("backend/app/", "frontend/src/", "android-native/app/src/main/"))
)


def _current_code30_4_sha256(path: str, fallback: str | None = None) -> str | None:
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
                path, REVIEWED_CODE30_4_SHA256.get(path, fallback)
            ),
        ),
    )

# Separate from the signed Code30.3 release inventory: these are reviewed
# post-release maintenance tools only. Their exact bytes must be pinned before
# they can coexist with the immutable v3.1.30 application in this checkout.
REVIEWED_POST_CODE30_3_MAINTENANCE_SHA256 = {
    'docs/CODE30_3_COMBINED_CLEANUP_HANDOFF.md': 'd9477f880b06bd58e8ae3478b01a8c3f72478e8455587edaf6478fa96c734717',
    'infra/scripts/apply-code30-3-combined-cleanup.sh': 'c45dcc346f4bee884632e597f7ef3a081423d25f8c8bf25ed07f0c137c29c417',
    'infra/scripts/apply-code30-3-combined-cleanup.sql': 'fe4f9617577f5c9c8e3b94d9e41cfa4507ed15604699b6de8c7c915761e772ea',
    'infra/scripts/code30-3-combined-cleanup-body.sql': '76f7cbb82366705a5a2b2bc4346b0c7a6f9735ddb8ba0acc2965cea67ee799db',
    'infra/scripts/code30-3-combined-cleanup-lock.py': 'a8099996145c8d4a0a9a5c4d5fce577e9fca3f330c40d1a7b9af313afb8d2f89',
    'infra/scripts/code30-3-combined-cleanup-runtime.sh': 'e2a9fcdd22883ecb0096db9b9e733db3a0c4b3b3dfc7a0a6d5d6e17a38499c25',
    'infra/scripts/generate-code30-3-combined-cleanup-candidate.py': 'ed1e86fc08c072e81a5622f8cc8451ca2f9e17dfa9c575a897c6e35ebd746cd4',
    'infra/scripts/postcheck-code30-3-combined-cleanup.sh': 'f598cbd1ad91bf80fb13b6bce3a9c3e2fb5a6d5c7e0dd36166f8cc070c0076c4',
    'infra/scripts/postcheck-code30-3-combined-cleanup.sql': '9bf08364de1c12158f6829d4c269d49eea5d31bfa4d65641286f8e5bc3cf7668',
    'infra/scripts/prepare-code30-3-combined-cleanup.py': 'c597cdac38b1b6ae09acfa0b7c1f066b585aebafeae1e1cc0d397f2904c8e983',
    'infra/scripts/rehearse-code30-3-combined-cleanup.sh': 'a0d31c840662cbd38d19b81da09ab79d92d3e28581586a991cbe187afd7f53ab',
    'infra/scripts/rehearse-code30-3-combined-cleanup.sql': '661afcb57c2f53d8904bfa6ffe4b890e1c18cb0fb2ad91f3c4cae8e7a61b7200',
    'tests/test_code30_3_combined_cleanup_preparation.py': 'bea67ede3c8d2e59fcc6fdbdb7a95dc608513fcfe4502d2edc23468b4e63970c',
}

RELEASE_IDENTITY_TESTS = {
    "android-native/app/src/test/java/cloud/dcompany/erp/AndroidReleaseIdentityTest.kt",
    "backend/tests/unit/test_client_compatibility.py",
    "backend/tests/unit/test_release_audit_fixes.py",
    "backend/tests/unit/test_release_contracts.py",
    "backend/tests/unit/test_remote_assistance_contract.py",
    "backend/tests/unit/test_runtime_release_parity.py",
    "tests/test_android_runtime_parity.py",
}

REVIEWED_WEB_AUTH_PATHS = frozenset({
    "frontend/src/lib/api.ts",
    "frontend/src/lib/realtime.ts",
    "frontend/src/lib/api-cookie-session-renewal.test.ts",
    "frontend/src/lib/api-session-renewal.test.ts",
    "frontend/src/lib/realtime-auth-renewal.test.ts",
    "frontend/src/lib/realtime-lifecycle.test.ts",
})

REVIEWED_PRICING_PRODUCTION_PATHS = frozenset({
    "backend/app/api/v1/gaming/router.py",
    "backend/app/services/gaming/tariff_catalog.py",
    "frontend/src/modules/gaming/GamingScreen.tsx",
    "frontend/src/modules/gaming/gaming-tariff.test.ts",
})

REVIEWED_PACKAGING_UI_PATHS = frozenset({
    "frontend/src/modules/settings/tabs/DevicesUpdatesTab.tsx",
    "frontend/src/modules/settings/tabs/SystemHealthTab.tsx",
    "frontend/src/modules/settings/tabs/SystemHealthTab.test.tsx",
    "frontend/src/modules/remote-assistance/DeviceListPanel.tsx",
    "frontend/src/modules/remote-assistance/DeviceDetailPanel.tsx",
})

REVIEWED_CODE29_2_PRODUCTION_PATHS = frozenset({
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/Dao.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingDao.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/GamingEntities.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/Migrations.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/sync/SyncEngine.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/FeatureProfile.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomerPlaytimeViewModel.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersApi.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersModels.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/customers/CustomersScreen.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceModels.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingApi.kt",
    "backend/app/api/v1/customers/router.py",
    "backend/app/api/v1/pos/router.py",
    "backend/app/models/__init__.py",
    "backend/app/models/customer.py",
    "backend/app/models/gaming.py",
    "backend/app/services/audit/recorder.py",
    "backend/app/services/customers/__init__.py",
    "backend/app/services/customers/identity.py",
    "backend/app/services/customers/playtime.py",
    "backend/app/services/pos/customer_identity.py",
    "backend/app/services/pos/membership_benefits.py",
    "backend/app/services/pos/points.py",
    "backend/app/services/pos/pricing.py",
    "frontend/src/app/App.tsx",
    "frontend/src/lib/erp-api.ts",
    "frontend/src/lib/product-profile.test.ts",
    "frontend/src/lib/product-profile.ts",
    "frontend/src/modules/customers/CustomerPlaytimePanel.tsx",
    "frontend/src/modules/customers/CustomersScreen.tsx",
    "frontend/src/modules/customers/customer-access.test.ts",
    "frontend/src/modules/customers/customer-access.ts",
    "frontend/src/modules/customers/customer-playtime.test.ts",
    "frontend/src/modules/customers/customer-playtime.ts",
})
REVIEWED_CODE30_PRODUCTION_PATHS = frozenset({
    "android-native/app/src/main/java/cloud/dcompany/erp/core/db/CustomerDao.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingCustomerSearch.kt",
    "frontend/src/modules/gaming/GamingCustomerPicker.test.ts",
    "frontend/src/modules/gaming/GamingCustomerPicker.tsx",
})
REVIEWED_CODE30_1_PRODUCTION_PATHS = frozenset({
    path
    for path in REVIEWED_CODE30_1_FEATURE_SHA256
    if path.startswith("android-native/app/src/main/")
})
REVIEWED_CODE30_1_DELETION_REPLAY_PRODUCTION_PATHS = frozenset({
    path
    for path in REVIEWED_CODE30_1_DELETION_REPLAY_SHA256
    if path.startswith(("backend/app/", "frontend/src/", "android-native/app/src/main/"))
})

ALLOWED_PRODUCTION_PATHS = {
    "backend/app/__init__.py",
    "backend/app/services/auth/refresh_sessions.py",
    "android-native/app/src/main/java/cloud/dcompany/erp/DCompanyApp.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/PersistedStartupState.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/alarm/AlarmReceiver.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/alarm/AlarmRescheduleWorker.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/alarm/OperationalAlarmRuntime.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/auth/CacheScope.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/DiagnosticOutbox.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/diagnostics/DiagnosticRuntime.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/money/MoneyInput.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/net/ApiClient.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/quantity/QuantityInput.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/core/sync/BackgroundSyncWorker.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/SessionViewModel.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/Primitives.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/components/QuantityField.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosScreen.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/PosViewModel.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/finance/FinanceScreen.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/inventory/InventoryScreen.kt",
    "android-native/app/src/main/java/cloud/dcompany/erp/ui/screens/settings/BugReportOutbox.kt",
} | REVIEWED_WEB_AUTH_PATHS | REVIEWED_PRICING_PRODUCTION_PATHS | REVIEWED_PACKAGING_UI_PATHS | REVIEWED_CODE29_2_PRODUCTION_PATHS | REVIEWED_CODE30_PRODUCTION_PATHS | REVIEWED_CODE30_1_PRODUCTION_PATHS | REVIEWED_CODE30_1_DELETION_REPLAY_PRODUCTION_PATHS | REVIEWED_CODE30_2_PRODUCTION_PATHS | REVIEWED_CODE30_3_PRODUCTION_PATHS | REVIEWED_CODE30_4_PRODUCTION_PATHS

PRODUCTION_PREFIXES = (
    "backend/app/",
    "frontend/src/",
    "android-native/app/src/main/",
)

DISABLING_PATTERNS = (
    re.compile(r"@pytest\.mark\.(?:skip|skipif|xfail)\b"),
    re.compile(r"@unittest\.(?:skip|skipIf|skipUnless)\b"),
    re.compile(r"\bpytest\.skip\s*\("),
    re.compile(r"@Ignore\b"),
    re.compile(r"\bAssume\.assume\w*\s*\("),
    re.compile(r"\b(?:describe|it|test)\.skip\s*\("),
)


@dataclass(frozen=True)
class RegressionFreezeReport:
    baseline_commit: str
    baseline_test_files: int
    preserved_test_files: int
    changed_production_files: tuple[str, ...]
    allowed_production_files: tuple[str, ...]


class RegressionFreezeError(RuntimeError):
    """Raised when the release no longer preserves its baseline."""


def _git(root: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout


def _git_bytes(root: Path, *args: str) -> bytes:
    completed = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )
    return completed.stdout


def _is_baseline_test(path: str) -> bool:
    if path.startswith(("backend/tests/", "tests/")):
        return path.endswith(".py")
    if path.startswith(
        (
            "android-native/app/src/test/",
            "android-native/app/src/androidTest/",
        )
    ):
        return path.endswith((".kt", ".java"))
    if path.startswith("frontend/src/"):
        name = Path(path).name
        return any(marker in name for marker in (".test.", ".spec."))
    return False


def _normalise_release_identity(path: str, text: str) -> str:
    if path not in RELEASE_IDENTITY_TESTS:
        return text
    normalised = text
    for current, baseline in (
        ("3.1.76", "3.1.14"),
        ("3.1.77", "3.1.14"),
        ("3.1.78", "3.1.14"),
        ("3.1.79", "3.1.14"),
        ("3.1.80", "3.1.14"),
        ("3.1.81", "3.1.14"),
        ("3.1.82", "3.1.14"),
        ("3.1.83", "3.1.14"),
        ("3.1.84", "3.1.14"),
        ("3.1.85", "3.1.14"),
        ("3.1.86", "3.1.14"),
        ("3.1.87", "3.1.14"),
        ("3.1.88", "3.1.14"),
        ("3.1.89", "3.1.14"),
        ("3.1.90", "3.1.14"),
        ("3.1.91", "3.1.14"),
        ("3.1.92", "3.1.14"),
        ("3.1.93", "3.1.14"),
        ("3.1.94", "3.1.14"),
        ("3.1.75", "3.1.14"),
        ("3.1.74", "3.1.14"),
        ("3.1.73", "3.1.14"),
        ("3.1.72", "3.1.14"),
        ("3.1.71", "3.1.14"),
        ("3.1.70", "3.1.14"),
        ("3.1.69", "3.1.14"),
        ("3.1.68", "3.1.14"),
        ("3.1.67", "3.1.14"),
        ("3.1.66", "3.1.14"),
        ("3.1.65", "3.1.14"),
        ("3.1.64", "3.1.14"),
        ("3.1.63", "3.1.14"),
        ("3.1.62", "3.1.14"),
        ("3.1.61", "3.1.14"),
        ("3.1.60", "3.1.14"),
        ("3.1.59", "3.1.14"),
        ("3.1.58", "3.1.14"),
        ("3.1.57", "3.1.14"),
        ("3.1.56", "3.1.14"),
        ("3.1.55", "3.1.14"),
        ("3.1.54", "3.1.14"),
        ("3.1.53", "3.1.14"),
        ("3.1.52", "3.1.14"),
        ("3.1.51", "3.1.14"),
        ("3.1.50", "3.1.14"),
        ("3.1.49", "3.1.14"),
        ("3.1.48", "3.1.14"),
        ("3.1.47", "3.1.14"),
        ("3.1.46", "3.1.14"),
        ("3.1.45", "3.1.14"),
        ("3.1.44", "3.1.14"),
        ("3.1.43", "3.1.14"),
        ("3.1.42", "3.1.14"),
        ("3.1.41", "3.1.14"),
        ("3.1.40", "3.1.14"),
        ("3.1.39", "3.1.14"),
        ("3.1.38", "3.1.14"),
        ("3.1.37", "3.1.14"),
        ("3.1.36", "3.1.14"),
        ("3.1.35", "3.1.14"),
        ("3.1.34", "3.1.14"),
        ("3.1.33", "3.1.14"),
        ("3.1.32", "3.1.14"),
        ("3.1.31", "3.1.14"),
        ("3.1.30", "3.1.14"),
        ("3.1.29", "3.1.14"),
        ("3.1.28", "3.1.14"),
        ("3.1.27", "3.1.14"),
        ("3.1.26", "3.1.14"),
        ("3.1.25", "3.1.14"),
        ("3.1.24", "3.1.14"),
        ("3.1.23", "3.1.14"),
        ("3.1.22", "3.1.14"),
        ("3.1.21", "3.1.14"),
        ("3.1.20", "3.1.14"),
        ("3.1.19", "3.1.14"),
        ("3.1.18", "3.1.14"),
        ("3.1.17", "3.1.14"),
        ("3.1.16", "3.1.14"),
        ("3.1.15", "3.1.14"),
        ("Code30.4", "Code25"),
        ("code30.4", "code25"),
        ("CODE30.4", "CODE25"),
        ("Code 30.4", "Code 25"),
        ("code 30.4", "code 25"),
        ("Code 30 point 4", "Code 25"),
        ("code 30 point 4", "code 25"),
        ("CODE30_POINT_4", "CODE25"),
        ("code30_point_4", "code25"),
        ("Code30.3", "Code25"),
        ("code30.3", "code25"),
        ("CODE30.3", "CODE25"),
        ("Code 30.3", "Code 25"),
        ("code 30.3", "code 25"),
        ("Code 30 point 3", "Code 25"),
        ("code 30 point 3", "code 25"),
        ("CODE30_POINT_3", "CODE25"),
        ("code30_point_3", "code25"),
        ("Code30.2", "Code25"),
        ("code30.2", "code25"),
        ("CODE30.2", "CODE25"),
        ("Code 30.2", "Code 25"),
        ("code 30.2", "code 25"),
        ("Code 30 point 2", "Code 25"),
        ("code 30 point 2", "code 25"),
        ("CODE30_POINT_2", "CODE25"),
        ("code30_point_2", "code25"),
        ("Code 30.1", "Code 25"),
        ("code 30.1", "code 25"),
        ("CODE30.1", "CODE25"),
        ("code30.1", "code25"),
        ("Code 30 point 1", "Code 25"),
        ("code 30 point 1", "code 25"),
        ("CODE30_POINT_1", "CODE25"),
        ("code30_point_1", "code25"),
        ("Code 30", "Code 25"),
        ("code 30", "code 25"),
        ("CODE30", "CODE25"),
        ("code30", "code25"),
        ("Code 29", "Code 25"),
        ("code 29", "code 25"),
        ("CODE29", "CODE25"),
        ("code29", "code25"),
        ("Code 28", "Code 25"),
        ("code 28", "code 25"),
        ("CODE28", "CODE25"),
        ("code28", "code25"),
        ("Code 27", "Code 25"),
        ("code 27", "code 25"),
        ("CODE27", "CODE25"),
        ("code27", "code25"),
        ("Code 26", "Code 25"),
        ("code 26", "code 25"),
        ("CODE26", "CODE25"),
        ("code26", "code25"),
    ):
        normalised = normalised.replace(current, baseline)
    normalised = re.sub(
        r"version_code\s*=\s*(?:26|27|28|29|30|31|32|33|34|35|36|37|38|39|40|41|42|43|44|45|46|47|48|49|50|51|52|53|54|55|56|57|58|59|60|61|62|63|64|65|66|67|68|69|70|71|72|73|74|75|76|77|78|79|80|81|82|83|84|85|86|87|88|89|90|91)\b", "version_code=25", normalised
    )
    normalised = re.sub(
        r"assertEquals\((?:26|27|28|29|30|31|32|33|34|35|36|37|38|39|40|41|42|43|44|45|46|47|48|49|50|51|52|53|54|55|56|57|58|59|60|61|62|63|64|65|66|67|68|69|70|71|72|73|74|75|76|77|78|79|80|81|82|83|84|85|86|87|88|89|90|91),\s*BuildConfig\.VERSION_CODE\)",
        "assertEquals(25, BuildConfig.VERSION_CODE)",
        normalised,
    )
    return normalised


def _normalise_pos_notice_dynamic_state_host(path: str, text: str) -> str:
    if path != POS_NOTICE_TEST_PATH:
        return text
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != POS_NOTICE_TEST_SHA256:
        return text
    replacements = (
        ("                        state = state.value,", "                        state = state,"),
        (
            "                        onDismissNotice = onDismissNotice,",
            "                        onDismissNotice = {},",
        ),
    )
    if any(text.count(current) != 1 for current, _ in replacements):
        return text
    for current, baseline in replacements:
        text = text.replace(current, baseline)
    return text


def _missing_ordered_lines(baseline: str, candidate: str) -> list[str]:
    candidate_iter = iter(candidate.splitlines())
    missing: list[str] = []
    for line in baseline.splitlines():
        if any(current == line for current in candidate_iter):
            continue
        missing.append(line)
        break
    return missing


def _normalise_audit_reader_locator(path: str, text: str) -> str:
    if path != "tests/test_android_audit_isolation.py":
        return text
    # Only this implementation locator changes. All cleanup assertions and
    # their ordering remain subject to the full baseline comparison.
    return text.replace(
        "        plan_read = source.index('JSONObject(readInstructionFile(planPath))', outer_try)",
        '        plan_read = source.index(\'JSONObject(device.executeShellCommand("cat $planPath"))\', outer_try)',
    )


def _normalise_realtime_api_mock(path: str, text: str) -> str:
    if path != "frontend/src/lib/realtime-lifecycle.test.ts":
        return text
    # Production now requires the session-generation and renewal exports. This
    # changes only the existing test's API fixture; all four lifecycle cases
    # and their assertions remain byte-for-byte subject to the baseline.
    return text.replace(
        "vi.mock('./api', () => ({ BASE_URL: '/api/v1', readAccessToken: () => 'test-token', readSessionGeneration: () => 0, renewSessionAccessToken: async () => 'test-token' }));",
        "vi.mock('./api', () => ({ BASE_URL: '/api/v1', readAccessToken: () => 'test-token' }));",
    )


def _normalise_web_auth_freeze_assertion(path: str, text: str) -> str:
    if path != "tests/test_code26_regression_freeze.py":
        return text
    return text.replace(
        '    assert {path for path in report.changed_production_files if path.startswith("frontend/src/")} == REVIEWED_WEB_AUTH_PATHS | {"frontend/src/modules/gaming/GamingScreen.tsx", "frontend/src/modules/gaming/gaming-tariff.test.ts"} | REVIEWED_PACKAGING_UI_PATHS',
        '    assert "frontend/src" not in "\\n".join(report.changed_production_files)',
    )


def _normalise_android_release_pipeline(path: str, text: str) -> str:
    if path != "tests/test_android_release_pipeline.py":
        return text
    image_dependency = "needs: coordinated-release-gates"
    parallel_image_dependency = r"    needs: release-authority\n"
    if (
        text.count(f'self.assertIn("{parallel_image_dependency}", image_job)') == 2
        and f'self.assertIn("{image_dependency}", image_job)' not in text
    ):
        image_dependency = parallel_image_dependency
    replacements = (
        (
            '            "needs: [coordinated-release-gates, production-image-gates, android-instrumentation]",',
            '            "needs: [coordinated-release-gates, android-instrumentation]",',
            2,
        ),
        (
            '        image_start = workflow.index("  production-image-gates:")\n'
            '        instrumentation_start = workflow.index("  android-instrumentation:")\n'
            '        coordinated_job = workflow[coordinated_start:image_start]\n'
            '        image_job = workflow[image_start:instrumentation_start]',
            '        instrumentation_start = workflow.index("  android-instrumentation:")\n'
            '        coordinated_job = workflow[coordinated_start:instrumentation_start]',
            1,
        ),
        (
            '        self.assertNotIn("docker buildx build", coordinated_job)\n'
            '        self.assertNotIn("scan-production-images", coordinated_job)\n'
            f'        self.assertIn("{image_dependency}", image_job)\n'
            '        self.assertIn("caddy validate --config /etc/caddy/Caddyfile", image_job)\n'
            '        self.assertIn("verify-postgres16-image-compatibility.sh", image_job)\n'
            '        self.assertIn("verify-production-runtime-images.sh", image_job)\n'
            '        self.assertIn("scan-production-images", image_job)\n'
            '        self.assertNotIn("run: python -m pytest tests", image_job)\n'
            '        self.assertNotIn("run: pytest", image_job)\n'
            '        self.assertNotIn("npm run test", image_job)',
            '        self.assertIn(\n'
            '            "caddy validate --config /etc/caddy/Caddyfile", coordinated_job\n'
            '        )',
            1,
        ),
    )
    normalised = text
    for current, baseline, expected_count in replacements:
        if normalised.count(current) != expected_count:
            return text
        normalised = normalised.replace(current, baseline)
    return normalised


def _disable_counts(text: str) -> tuple[int, ...]:
    return tuple(len(pattern.findall(text)) for pattern in DISABLING_PATTERNS)


def _code30_2_delta_paths(root: Path) -> set[str]:
    changed = set(
        _git(root, "diff", "--name-only", CODE30_1_BASE, CODE30_2_BASE).splitlines()
    )
    return {path for path in changed if path}


def _code30_3_delta_paths(root: Path) -> set[str]:
    changed = set(
        _git(root, "diff", "--name-only", CODE30_2_BASE, CODE30_3_BASE).splitlines()
    )
    return {path for path in changed if path}


def _code30_4_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_3_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build42_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD41_BASE, CODE30_4_BUILD42_BASE).splitlines())


def _code30_4_build43_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD42_BASE, CODE30_4_BUILD43_BASE).splitlines())


def _code30_4_build44_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD43_BASE, CODE30_4_BUILD44_BASE).splitlines())


def _code30_4_build45_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD44_BASE, CODE30_4_BUILD45_BASE).splitlines())


def _code30_4_build46_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD45_BASE, CODE30_4_BUILD46_BASE).splitlines())


def _code30_4_build47_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD46_BASE, CODE30_4_BUILD47_BASE).splitlines())


def _code30_4_build48_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD47_BASE, CODE30_4_BUILD48_BASE).splitlines())


def _code30_4_build49_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD48_BASE, CODE30_4_BUILD49_BASE).splitlines())


def _code30_4_build50_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD49_BASE, CODE30_4_BUILD50_BASE).splitlines())


def _code30_4_build51_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD50_BASE, CODE30_4_BUILD51_BASE).splitlines())


def _code30_4_build52_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD51_BASE, CODE30_4_BUILD52_BASE).splitlines())


def _code30_4_build53_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD52_BASE, CODE30_4_BUILD53_BASE).splitlines())


def _code30_4_build54_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD53_BASE, CODE30_4_BUILD54_BASE).splitlines())


def _code30_4_build55_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD54_BASE, CODE30_4_BUILD55_BASE).splitlines())


def _code30_4_build56_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD55_BASE, CODE30_4_BUILD56_BASE).splitlines())


def _code30_4_build57_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD56_BASE, CODE30_4_BUILD57_BASE).splitlines())


def _code30_4_build58_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD57_BASE, CODE30_4_BUILD58_BASE).splitlines())


def _code30_4_build59_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD58_BASE, CODE30_4_BUILD59_BASE).splitlines())


def _code30_4_build60_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD59_BASE, CODE30_4_BUILD60_BASE).splitlines())


def _code30_4_build61_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD60_BASE, CODE30_4_BUILD61_BASE).splitlines())


def _code30_4_build62_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD61_BASE, CODE30_4_BUILD62_BASE).splitlines())


def _code30_4_build63_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD62_BASE, CODE30_4_BUILD63_BASE).splitlines())


def _code30_4_build64_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD63_BASE, CODE30_4_BUILD64_BASE).splitlines())


def _code30_4_build65_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD64_BASE, CODE30_4_BUILD65_BASE).splitlines())


def _code30_4_build66_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD65_BASE, CODE30_4_BUILD66_BASE).splitlines())


def _code30_4_build67_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD66_BASE, CODE30_4_BUILD67_BASE).splitlines())


def _code30_4_build68_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD67_BASE, CODE30_4_BUILD68_BASE).splitlines())


def _code30_4_build69_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD68_BASE, CODE30_4_BUILD69_BASE).splitlines())


def _code30_4_build70_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD69_BASE, CODE30_4_BUILD70_BASE).splitlines())


def _code30_4_build71_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD70_BASE, CODE30_4_BUILD71_BASE).splitlines())


def _code30_4_build72_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD71_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build75_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD74_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build76_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD75_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build77_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD76_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build78_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD77_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build79_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD78_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build80_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD79_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build81_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD80_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build82_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD81_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build86_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--name-only", CODE30_4_BUILD85_BASE, CODE30_4_BUILD86_BASE).splitlines())


def _code30_4_build88_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--no-renames", "--name-only", CODE30_4_BUILD86_BASE, CODE30_4_BUILD88_BASE).splitlines())


def _code30_4_build89_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--no-renames", "--name-only", CODE30_4_BUILD88_BASE, CODE30_4_BUILD89_BASE).splitlines())


def _code30_4_build90_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--no-renames", "--name-only", CODE30_4_BUILD89_BASE, CODE30_4_BUILD90_BASE).splitlines())


def _code30_4_build90_patch_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--no-renames", "--name-only", CODE30_4_BUILD90_BASE, CODE30_4_BUILD90_PATCH_BASE).splitlines())


def _code30_4_build91_delta_paths(root: Path) -> set[str]:
    return set(_git(root, "diff", "--no-renames", "--name-only", CODE30_4_BUILD90_PATCH_BASE, CODE30_4_BUILD91_BASE).splitlines())


def _code30_4_build91_patch_delta_paths(root: Path) -> set[str]:
    changed = set(_git(root, "diff", "--no-renames", "--name-only", CODE30_4_BUILD91_BASE).splitlines())
    changed.update(_git(root, "ls-files", "--others", "--exclude-standard").splitlines())
    return {path for path in changed if path}


def _verify_public_checkout(root: Path, errors: list[str]) -> None:
    archive = root / "docs/cloud-migration"
    if archive.exists() or archive.is_symlink():
        errors.append("Private transfer data is forbidden in the public checkout.")


def _is_canonical_regular_file(path: Path) -> bool:
    try:
        return (
            path.is_file()
            and not path.is_symlink()
            and path.resolve(strict=True) == path.absolute()
        )
    except OSError:
        return False


def _verify_code30_2_audit_plan(root: Path, errors: list[str]) -> None:
    try:
        plan = json.loads(
            _git(root, "show", f"{CODE30_2_BASE}:{CODE30_2_AUDIT_PLAN_PATH}")
        )
    except (subprocess.CalledProcessError, UnicodeError, json.JSONDecodeError) as exc:
        errors.append(f"Code30.2 business audit plan is unreadable: {exc}")
        return

    steps = plan.get("steps")
    if not isinstance(steps, list):
        errors.append("Code30.2 business audit plan has no steps list")
        return
    if plan.get("name") != (
        "Code30.2 3.1.29 current-tariff Gaming and Finance emulator acceptance"
    ):
        errors.append("Code30.2 business audit plan identity changed")
    if len(steps) != 390 or plan.get("expected_sessions") != 16:
        errors.append("Code30.2 business audit plan must retain 390 steps and 16 sessions")

    rendered = json.dumps(steps, sort_keys=True, ensure_ascii=False)
    category_markers = {
        "shift": (
            "Capture shift opening offline",
            "Request shift close",
            "Confirm shift close",
            "Closer attribution persisted",
        ),
        "gaming": (
            "standard-single-session-30m",
            "standard-single-session-60m",
            "standard-dual-session-30m",
            "standard-dual-session-60m",
            "standard-simdrive-session-15m",
            "standard-simdrive-session-30m",
            "standard-simdrive-session-60m",
            "vr-games-session-15m",
            "vr-games-session-30m",
            "vr-games-session-60m",
            "vr-racing-session-15m",
            "vr-racing-session-30m",
            "vr-racing-session-60m",
            "standard-single-extension-30m",
            "standard-single-extension-60m",
            "standard-dual-extension-30m",
            "standard-dual-extension-60m",
        ),
        "POS": (
            "request POS handoff",
            "open one held bill",
            "continue verified bill",
        ),
        "payment": (
            "submit cash once",
            "submit UPI once",
            "All sixteen receipts loaded",
        ),
        "offline": (
            "Disconnect before opening shift",
            "Reconnect for ordered replay",
            "Post-close disconnect",
            "Post-close reconnect",
        ),
        "restart": (
            "Force-stop and restart actual ERP offline",
            "Restart after complete business day",
        ),
    }
    for category, markers in category_markers.items():
        missing = [marker for marker in markers if marker not in rendered]
        if missing:
            errors.append(
                f"Code30.2 business audit lost {category} coverage: {', '.join(missing)}"
            )

    try:
        runner = _git(
            root,
            "show",
            f"{CODE30_2_BASE}:scripts/run_code26_physical_business_audit.sh",
        )
    except (subprocess.CalledProcessError, UnicodeError) as exc:
        errors.append(f"Code30.2 business audit cleanup runner is unreadable: {exc}")
        return
    for marker in (
        "cleanup() {",
        "trap cleanup EXIT INT TERM",
        'rm -f "$CREDENTIAL_FILE"',
        'dropdb --force --if-exists "$DB_NAME"',
        "write_source_recheck",
    ):
        if marker not in runner:
            errors.append(f"Code30.2 business audit lost cleanup coverage: {marker}")


def _verify_code30_2_exact_delta(root: Path, errors: list[str]) -> None:
    expected_paths = set(REVIEWED_CODE30_2_SHA256) | set(
        CODE30_2_FREEZE_CONTROL_PATHS
    )
    current_paths = _code30_2_delta_paths(root)
    for path in sorted(expected_paths - current_paths):
        errors.append(f"reviewed Code30.2 delta path disappeared: {path}")
    for path in sorted(current_paths - expected_paths):
        errors.append(f"unreviewed path entered the Code30.2 delta: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_2_SHA256.items():
        try:
            candidate_bytes = _git_bytes(root, "show", f"{CODE30_2_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(
                f"reviewed Code30.2 file is absent from its immutable base: {path}"
            )
            continue
        actual_sha256 = hashlib.sha256(candidate_bytes).hexdigest()
        if actual_sha256 != expected_sha256:
            errors.append(f"reviewed Code30.2 file differs from its approved bytes: {path}")

    for path in CODE30_2_FREEZE_CONTROL_PATHS:
        try:
            _git(root, "cat-file", "-e", f"{CODE30_2_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(
                f"Code30.2 freeze control is absent from its immutable base: {path}"
            )

    _verify_code30_2_audit_plan(root, errors)


def _verify_code30_3_exact_delta(root: Path, errors: list[str]) -> None:
    expected_paths = set(REVIEWED_CODE30_3_SHA256) | set(
        CODE30_3_FREEZE_CONTROL_PATHS
    )
    current_paths = _code30_3_delta_paths(root)
    for path in sorted(expected_paths - current_paths):
        errors.append(f"reviewed Code30.3 delta path disappeared: {path}")
    for path in sorted(current_paths - expected_paths):
        errors.append(f"unreviewed path entered the Code30.3 delta: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_3_SHA256.items():
        try:
            candidate_bytes = _git_bytes(root, "show", f"{CODE30_3_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(
                f"reviewed Code30.3 file is absent from its immutable base: {path}"
            )
            continue
        actual_sha256 = hashlib.sha256(candidate_bytes).hexdigest()
        if actual_sha256 != expected_sha256:
            errors.append(f"reviewed Code30.3 file differs from its approved bytes: {path}")

    for path in CODE30_3_FREEZE_CONTROL_PATHS:
        try:
            _git(root, "cat-file", "-e", f"{CODE30_3_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(
                f"Code30.3 freeze control is absent from its immutable base: {path}"
            )


def _verify_code30_4_exact_delta(root: Path, errors: list[str]) -> None:
    # The unoffered signed candidate remains auditable at its immutable Git
    # object. Only the narrow corrective overlay may differ in this checkout.
    for path, expected_sha256 in REVIEWED_CODE30_4_SHA256.items():
        try:
            original_bytes = _git_bytes(root, "show", f"{CODE30_4_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"signed Code30.4 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(original_bytes).hexdigest() != expected_sha256:
            errors.append(f"signed Code30.4 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_HOTFIX_SHA256.items():
        try:
            signed_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD40_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"signed Code30.4 build-40 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(signed_bytes).hexdigest() != expected_sha256:
            errors.append(f"signed Code30.4 build-40 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD41_SHA256.items():
        try:
            signed_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD41_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"signed Code30.4 build-41 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(signed_bytes).hexdigest() != expected_sha256:
            errors.append(f"signed Code30.4 build-41 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD42_SHA256.items():
        try:
            tagged_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD42_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"tagged Code30.4 build-42 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(tagged_bytes).hexdigest() != expected_sha256:
            errors.append(f"tagged Code30.4 build-42 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD43_SHA256.items():
        try:
            tagged_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD43_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"tagged Code30.4 build-43 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(tagged_bytes).hexdigest() != expected_sha256:
            errors.append(f"tagged Code30.4 build-43 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD44_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD44_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-44 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-44 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD45_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD45_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-45 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-45 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD46_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD46_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-46 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-46 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD47_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD47_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-47 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-47 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD48_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD48_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-48 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-48 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD49_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD49_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-49 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-49 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD50_SHA256.items():
        try:
            released_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD50_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-50 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(released_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-50 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD51_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD51_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-51 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-51 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD52_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD52_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-52 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-52 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD53_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD53_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-53 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-53 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD54_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD54_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-54 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-54 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD55_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD55_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-55 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-55 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD56_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD56_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-56 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-56 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD57_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD57_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-57 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-57 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD58_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD58_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-58 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-58 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD59_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD59_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-59 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-59 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD60_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD60_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-60 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-60 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD61_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD61_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-61 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-61 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD62_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD62_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-62 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-62 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD63_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD63_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-63 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-63 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD64_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD64_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-64 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-64 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD65_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD65_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-65 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-65 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD66_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD66_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-66 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-66 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD67_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD67_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-67 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-67 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD68_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD68_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-68 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-68 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD69_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD69_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-69 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-69 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD70_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD70_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-70 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-70 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD74_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD74_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-74 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-74 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD75_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD75_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-75 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-75 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD76_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD76_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-76 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-76 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD77_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD77_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-77 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-77 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD78_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD78_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-78 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-78 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD79_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD79_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-79 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-79 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD80_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD80_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-80 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-80 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD81_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD81_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-81 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-81 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD82_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD82_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-82 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-82 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD83_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD83_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-83 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-83 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD84_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD84_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-84 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-84 file differs from reviewed bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD85_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD85_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-85 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-85 file differs from reviewed bytes: {path}")

    if set(REVIEWED_CODE30_4_BUILD86_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-86 product overlay overlaps freeze controls")
    expected_build86_paths = set(REVIEWED_CODE30_4_BUILD86_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build86_paths = _code30_4_build86_delta_paths(root)
    for path in sorted(expected_build86_paths - current_build86_paths):
        errors.append(f"reviewed Code30.4 build-86 delta path disappeared: {path}")
    for path in sorted(current_build86_paths - expected_build86_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-86 delta: {path}")
    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD86_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD86_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-86 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-86 file differs from reviewed bytes: {path}")

    if set(REVIEWED_CODE30_4_BUILD88_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-88 product overlay overlaps freeze controls")
    expected_build88_paths = set(REVIEWED_CODE30_4_BUILD88_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    actual_build88_paths = _code30_4_build88_delta_paths(root)
    for path in sorted(expected_build88_paths - actual_build88_paths):
        errors.append(f"reviewed Code30.4 build-88 delta path disappeared: {path}")
    for path in sorted(actual_build88_paths - expected_build88_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-88 delta: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD88_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD88_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-88 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-88 file differs from reviewed bytes: {path}")

    if set(REVIEWED_CODE30_4_BUILD89_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-89 product overlay overlaps freeze controls")
    expected_build89_paths = set(REVIEWED_CODE30_4_BUILD89_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    actual_build89_paths = _code30_4_build89_delta_paths(root)
    for path in sorted(expected_build89_paths - actual_build89_paths):
        errors.append(f"reviewed Code30.4 build-89 delta path disappeared: {path}")
    for path in sorted(actual_build89_paths - expected_build89_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-89 delta: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD89_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD89_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-89 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-89 file differs from reviewed bytes: {path}")

    if set(REVIEWED_CODE30_4_BUILD90_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-90 product overlay overlaps freeze controls")
    expected_build90_paths = set(REVIEWED_CODE30_4_BUILD90_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    actual_build90_paths = _code30_4_build90_delta_paths(root)
    for path in sorted(expected_build90_paths - actual_build90_paths):
        errors.append(f"reviewed Code30.4 build-90 delta path disappeared: {path}")
    for path in sorted(actual_build90_paths - expected_build90_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-90 delta: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD90_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD90_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-90 file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-90 file differs from reviewed bytes: {path}")

    if set(REVIEWED_CODE30_4_BUILD90_PATCH_SHA256) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-90 patch product overlay overlaps freeze controls")
    expected_build90_paths = set(REVIEWED_CODE30_4_BUILD90_PATCH_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    actual_build90_paths = _code30_4_build90_patch_delta_paths(root)
    for path in sorted(expected_build90_paths - actual_build90_paths):
        errors.append(f"reviewed Code30.4 build-90 patch delta path disappeared: {path}")
    for path in sorted(actual_build90_paths - expected_build90_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-90 patch delta: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD90_PATCH_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD90_PATCH_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-90 patch file absent from immutable base: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-90 patch file differs from reviewed bytes: {path}")

    if set(REVIEWED_CODE30_4_BUILD91_SHA256) & CODE30_4_FREEZE_CONTROL_PATHS:
        errors.append("Code30.4 build-91 draft overlay overlaps freeze controls")
    expected_draft_paths = set(REVIEWED_CODE30_4_BUILD91_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS
    actual_draft_paths = _code30_4_build91_delta_paths(root)
    for path in sorted(expected_draft_paths - actual_draft_paths):
        errors.append(f"reviewed Code30.4 build-91 draft delta path disappeared: {path}")
    for path in sorted(actual_draft_paths - expected_draft_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-91 draft delta: {path}")
    for path, expected_sha256 in REVIEWED_CODE30_4_BUILD91_SHA256.items():
        try:
            frozen_bytes = _git_bytes(root, "show", f"{CODE30_4_BUILD91_BASE}:{path}")
        except subprocess.CalledProcessError:
            errors.append(f"Code30.4 build-91 file absent from immutable draft: {path}")
            continue
        if hashlib.sha256(frozen_bytes).hexdigest() != expected_sha256:
            errors.append(f"Code30.4 build-91 file differs from reviewed draft bytes: {path}")

    build_label = f"Code30.4 build-{CURRENT_CODE30_4_BUILD}"
    if set(REVIEWED_CODE30_4_BUILD91_PATCH_SHA256) & CODE30_4_FREEZE_CONTROL_PATHS:
        errors.append(f"{build_label} product overlay overlaps freeze controls")
    expected_candidate_paths = set(REVIEWED_CODE30_4_BUILD91_PATCH_SHA256) | CODE30_4_FREEZE_CONTROL_PATHS
    actual_candidate_paths = _code30_4_build91_patch_delta_paths(root)
    for path in sorted(expected_candidate_paths - actual_candidate_paths):
        errors.append(f"reviewed {build_label} delta path disappeared: {path}")
    for path in sorted(actual_candidate_paths - expected_candidate_paths):
        errors.append(f"unreviewed path entered the {build_label} delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-81 product overlay overlaps freeze controls")
    expected_build81_paths = (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build81_paths = _code30_4_build81_delta_paths(root)
    for path in sorted(expected_build81_paths - current_build81_paths):
        errors.append(f"reviewed Code30.4 build-81 delta path disappeared: {path}")
    for path in sorted(current_build81_paths - expected_build81_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-81 delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-80 product overlay overlaps freeze controls")
    expected_build80_paths = (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build80_paths = _code30_4_build80_delta_paths(root)
    for path in sorted(expected_build80_paths - current_build80_paths):
        errors.append(f"reviewed Code30.4 build-80 delta path disappeared: {path}")
    for path in sorted(current_build80_paths - expected_build80_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-80 delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-79 product overlay overlaps freeze controls")
    expected_build79_paths = (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build79_paths = _code30_4_build79_delta_paths(root)
    for path in sorted(expected_build79_paths - current_build79_paths):
        errors.append(f"reviewed Code30.4 build-79 delta path disappeared: {path}")
    for path in sorted(current_build79_paths - expected_build79_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-79 delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-78 product overlay overlaps freeze controls")
    expected_build78_paths = (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build78_paths = _code30_4_build78_delta_paths(root)
    for path in sorted(expected_build78_paths - current_build78_paths):
        errors.append(f"reviewed Code30.4 build-78 delta path disappeared: {path}")
    for path in sorted(current_build78_paths - expected_build78_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-78 delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-77 product overlay overlaps freeze controls")
    expected_build77_paths = (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build77_paths = _code30_4_build77_delta_paths(root)
    for path in sorted(expected_build77_paths - current_build77_paths):
        errors.append(f"reviewed Code30.4 build-77 delta path disappeared: {path}")
    for path in sorted(current_build77_paths - expected_build77_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-77 delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-76 product overlay overlaps freeze controls")
    expected_build76_paths = (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build76_paths = _code30_4_build76_delta_paths(root)
    for path in sorted(expected_build76_paths - current_build76_paths):
        errors.append(f"reviewed Code30.4 build-76 delta path disappeared: {path}")
    for path in sorted(current_build76_paths - expected_build76_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-76 delta: {path}")

    if (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-75 product overlay overlaps freeze controls")
    expected_build75_paths = (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build75_paths = _code30_4_build75_delta_paths(root)
    for path in sorted(expected_build75_paths - current_build75_paths):
        errors.append(f"reviewed Code30.4 build-75 delta path disappeared: {path}")
    for path in sorted(current_build75_paths - expected_build75_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-75 delta: {path}")

    expected_build42_paths = set(REVIEWED_CODE30_4_BUILD42_SHA256) | set(
        CODE30_4_FREEZE_CONTROL_PATHS
    )
    current_build42_paths = _code30_4_build42_delta_paths(root)
    for path in sorted(expected_build42_paths - current_build42_paths):
        errors.append(f"reviewed Code30.4 build-42 delta path disappeared: {path}")
    for path in sorted(current_build42_paths - expected_build42_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-42 delta: {path}")

    expected_build43_paths = set(REVIEWED_CODE30_4_BUILD43_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build43_paths = _code30_4_build43_delta_paths(root)
    for path in sorted(expected_build43_paths - current_build43_paths):
        errors.append(f"reviewed Code30.4 build-43 delta path disappeared: {path}")
    for path in sorted(current_build43_paths - expected_build43_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-43 delta: {path}")

    expected_build44_paths = set(REVIEWED_CODE30_4_BUILD44_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build44_paths = _code30_4_build44_delta_paths(root)
    for path in sorted(expected_build44_paths - current_build44_paths):
        errors.append(f"reviewed Code30.4 build-44 delta path disappeared: {path}")
    for path in sorted(current_build44_paths - expected_build44_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-44 delta: {path}")

    expected_build45_paths = set(REVIEWED_CODE30_4_BUILD45_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build45_paths = _code30_4_build45_delta_paths(root)
    for path in sorted(expected_build45_paths - current_build45_paths):
        errors.append(f"reviewed Code30.4 build-45 delta path disappeared: {path}")
    for path in sorted(current_build45_paths - expected_build45_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-45 delta: {path}")

    expected_build46_paths = set(REVIEWED_CODE30_4_BUILD46_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build46_paths = _code30_4_build46_delta_paths(root)
    for path in sorted(expected_build46_paths - current_build46_paths):
        errors.append(f"reviewed Code30.4 build-46 delta path disappeared: {path}")
    for path in sorted(current_build46_paths - expected_build46_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-46 delta: {path}")

    expected_build47_paths = set(REVIEWED_CODE30_4_BUILD47_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build47_paths = _code30_4_build47_delta_paths(root)
    for path in sorted(expected_build47_paths - current_build47_paths):
        errors.append(f"reviewed Code30.4 build-47 delta path disappeared: {path}")
    for path in sorted(current_build47_paths - expected_build47_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-47 delta: {path}")

    expected_build48_paths = set(REVIEWED_CODE30_4_BUILD48_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build48_paths = _code30_4_build48_delta_paths(root)
    for path in sorted(expected_build48_paths - current_build48_paths):
        errors.append(f"reviewed Code30.4 build-48 delta path disappeared: {path}")
    for path in sorted(current_build48_paths - expected_build48_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-48 delta: {path}")

    expected_build49_paths = set(REVIEWED_CODE30_4_BUILD49_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build49_paths = _code30_4_build49_delta_paths(root)
    for path in sorted(expected_build49_paths - current_build49_paths):
        errors.append(f"reviewed Code30.4 build-49 delta path disappeared: {path}")
    for path in sorted(current_build49_paths - expected_build49_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-49 delta: {path}")

    expected_build50_paths = set(REVIEWED_CODE30_4_BUILD50_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build50_paths = _code30_4_build50_delta_paths(root)
    for path in sorted(expected_build50_paths - current_build50_paths):
        errors.append(f"reviewed Code30.4 build-50 delta path disappeared: {path}")
    for path in sorted(current_build50_paths - expected_build50_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-50 delta: {path}")

    expected_build51_paths = set(REVIEWED_CODE30_4_BUILD51_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build51_paths = _code30_4_build51_delta_paths(root)
    for path in sorted(expected_build51_paths - current_build51_paths):
        errors.append(f"reviewed Code30.4 build-51 delta path disappeared: {path}")
    for path in sorted(current_build51_paths - expected_build51_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-51 delta: {path}")

    expected_build52_paths = set(REVIEWED_CODE30_4_BUILD52_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build52_paths = _code30_4_build52_delta_paths(root)
    for path in sorted(expected_build52_paths - current_build52_paths):
        errors.append(f"reviewed Code30.4 build-52 delta path disappeared: {path}")
    for path in sorted(current_build52_paths - expected_build52_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-52 delta: {path}")

    expected_build53_paths = set(REVIEWED_CODE30_4_BUILD53_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build53_paths = _code30_4_build53_delta_paths(root)
    for path in sorted(expected_build53_paths - current_build53_paths):
        errors.append(f"reviewed Code30.4 build-53 delta path disappeared: {path}")
    for path in sorted(current_build53_paths - expected_build53_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-53 delta: {path}")

    expected_build54_paths = set(REVIEWED_CODE30_4_BUILD54_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build54_paths = _code30_4_build54_delta_paths(root)
    for path in sorted(expected_build54_paths - current_build54_paths):
        errors.append(f"reviewed Code30.4 build-54 delta path disappeared: {path}")
    for path in sorted(current_build54_paths - expected_build54_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-54 delta: {path}")

    expected_build55_paths = set(REVIEWED_CODE30_4_BUILD55_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build55_paths = _code30_4_build55_delta_paths(root)
    for path in sorted(expected_build55_paths - current_build55_paths):
        errors.append(f"reviewed Code30.4 build-55 delta path disappeared: {path}")
    for path in sorted(current_build55_paths - expected_build55_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-55 delta: {path}")

    expected_build56_paths = set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build56_paths = _code30_4_build56_delta_paths(root)
    for path in sorted(expected_build56_paths - current_build56_paths):
        errors.append(f"reviewed Code30.4 build-56 delta path disappeared: {path}")
    for path in sorted(current_build56_paths - expected_build56_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-56 delta: {path}")

    expected_build57_paths = set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build57_paths = _code30_4_build57_delta_paths(root)
    for path in sorted(expected_build57_paths - current_build57_paths):
        errors.append(f"reviewed Code30.4 build-57 delta path disappeared: {path}")
    for path in sorted(current_build57_paths - expected_build57_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-57 delta: {path}")

    expected_build58_paths = set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build58_paths = _code30_4_build58_delta_paths(root)
    for path in sorted(expected_build58_paths - current_build58_paths):
        errors.append(f"reviewed Code30.4 build-58 delta path disappeared: {path}")
    for path in sorted(current_build58_paths - expected_build58_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-58 delta: {path}")

    expected_build59_paths = set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build59_paths = _code30_4_build59_delta_paths(root)
    for path in sorted(expected_build59_paths - current_build59_paths):
        errors.append(f"reviewed Code30.4 build-59 delta path disappeared: {path}")
    for path in sorted(current_build59_paths - expected_build59_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-59 delta: {path}")

    expected_build60_paths = set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build60_paths = _code30_4_build60_delta_paths(root)
    for path in sorted(expected_build60_paths - current_build60_paths):
        errors.append(f"reviewed Code30.4 build-60 delta path disappeared: {path}")
    for path in sorted(current_build60_paths - expected_build60_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-60 delta: {path}")

    expected_build61_paths = set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build61_paths = _code30_4_build61_delta_paths(root)
    for path in sorted(expected_build61_paths - current_build61_paths):
        errors.append(f"reviewed Code30.4 build-61 delta path disappeared: {path}")
    for path in sorted(current_build61_paths - expected_build61_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-61 delta: {path}")

    expected_build62_paths = set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build62_paths = _code30_4_build62_delta_paths(root)
    for path in sorted(expected_build62_paths - current_build62_paths):
        errors.append(f"reviewed Code30.4 build-62 delta path disappeared: {path}")
    for path in sorted(current_build62_paths - expected_build62_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-62 delta: {path}")

    expected_build63_paths = set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build63_paths = _code30_4_build63_delta_paths(root)
    for path in sorted(expected_build63_paths - current_build63_paths):
        errors.append(f"reviewed Code30.4 build-63 delta path disappeared: {path}")
    for path in sorted(current_build63_paths - expected_build63_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-63 delta: {path}")

    expected_build64_paths = set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build64_paths = _code30_4_build64_delta_paths(root)
    for path in sorted(expected_build64_paths - current_build64_paths):
        errors.append(f"reviewed Code30.4 build-64 delta path disappeared: {path}")
    for path in sorted(current_build64_paths - expected_build64_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-64 delta: {path}")

    expected_build65_paths = set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build65_paths = _code30_4_build65_delta_paths(root)
    for path in sorted(expected_build65_paths - current_build65_paths):
        errors.append(f"reviewed Code30.4 build-65 delta path disappeared: {path}")
    for path in sorted(current_build65_paths - expected_build65_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-65 delta: {path}")

    expected_build66_paths = set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build66_paths = _code30_4_build66_delta_paths(root)
    for path in sorted(expected_build66_paths - current_build66_paths):
        errors.append(f"reviewed Code30.4 build-66 delta path disappeared: {path}")
    for path in sorted(current_build66_paths - expected_build66_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-66 delta: {path}")

    expected_build67_paths = set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build67_paths = _code30_4_build67_delta_paths(root)
    for path in sorted(expected_build67_paths - current_build67_paths):
        errors.append(f"reviewed Code30.4 build-67 delta path disappeared: {path}")
    for path in sorted(current_build67_paths - expected_build67_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-67 delta: {path}")

    expected_build68_paths = set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build68_paths = _code30_4_build68_delta_paths(root)
    for path in sorted(expected_build68_paths - current_build68_paths):
        errors.append(f"reviewed Code30.4 build-68 delta path disappeared: {path}")
    for path in sorted(current_build68_paths - expected_build68_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-68 delta: {path}")

    expected_build69_paths = set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build69_paths = _code30_4_build69_delta_paths(root)
    for path in sorted(expected_build69_paths - current_build69_paths):
        errors.append(f"reviewed Code30.4 build-69 delta path disappeared: {path}")
    for path in sorted(current_build69_paths - expected_build69_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-69 delta: {path}")

    expected_build70_paths = set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build70_paths = _code30_4_build70_delta_paths(root)
    for path in sorted(expected_build70_paths - current_build70_paths):
        errors.append(f"reviewed Code30.4 build-70 delta path disappeared: {path}")
    for path in sorted(current_build70_paths - expected_build70_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-70 delta: {path}")

    expected_build71_paths = set(REVIEWED_CODE30_4_BUILD71_SHA256) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build71_paths = _code30_4_build71_delta_paths(root)
    for path in sorted(expected_build71_paths - current_build71_paths):
        errors.append(f"reviewed Code30.4 build-71 delta path disappeared: {path}")
    for path in sorted(current_build71_paths - expected_build71_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-71 delta: {path}")

    _verify_public_checkout(root, errors)
    if (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))) & set(CODE30_4_FREEZE_CONTROL_PATHS):
        errors.append("Code30.4 build-72 product overlay overlaps freeze controls")
    expected_build72_paths = (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256))))))))))))))) | set(CODE30_4_FREEZE_CONTROL_PATHS)
    current_build72_paths = _code30_4_build72_delta_paths(root)
    for path in sorted(expected_build72_paths - current_build72_paths):
        errors.append(f"reviewed Code30.4 build-72 delta path disappeared: {path}")
    for path in sorted(current_build72_paths - expected_build72_paths):
        errors.append(f"unreviewed path entered the Code30.4 build-72 delta: {path}")

    # Post-release Code30.3 maintenance tools are pinned by their own map.
    expected_paths = set(REVIEWED_CODE30_4_SHA256) | set(
        CODE30_4_FREEZE_CONTROL_PATHS
    ) | set(REVIEWED_POST_CODE30_3_MAINTENANCE_SHA256) | set(
        REVIEWED_CODE30_4_HOTFIX_SHA256
    ) | set(
        REVIEWED_CODE30_4_BUILD41_SHA256
    ) | set(
        REVIEWED_CODE30_4_BUILD42_SHA256
    ) | set(REVIEWED_CODE30_4_BUILD43_SHA256) | set(REVIEWED_CODE30_4_BUILD44_SHA256) | set(REVIEWED_CODE30_4_BUILD45_SHA256) | set(REVIEWED_CODE30_4_BUILD46_SHA256) | set(REVIEWED_CODE30_4_BUILD47_SHA256) | set(REVIEWED_CODE30_4_BUILD48_SHA256) | set(REVIEWED_CODE30_4_BUILD49_SHA256) | set(REVIEWED_CODE30_4_BUILD50_SHA256) | set(REVIEWED_CODE30_4_BUILD51_SHA256) | set(REVIEWED_CODE30_4_BUILD52_SHA256) | set(REVIEWED_CODE30_4_BUILD53_SHA256) | set(REVIEWED_CODE30_4_BUILD54_SHA256) | set(REVIEWED_CODE30_4_BUILD55_SHA256) | set(REVIEWED_CODE30_4_BUILD56_SHA256) | set(REVIEWED_CODE30_4_BUILD57_SHA256) | set(REVIEWED_CODE30_4_BUILD58_SHA256) | set(REVIEWED_CODE30_4_BUILD59_SHA256) | set(REVIEWED_CODE30_4_BUILD60_SHA256) | set(REVIEWED_CODE30_4_BUILD61_SHA256) | set(REVIEWED_CODE30_4_BUILD62_SHA256) | set(REVIEWED_CODE30_4_BUILD63_SHA256) | set(REVIEWED_CODE30_4_BUILD64_SHA256) | set(REVIEWED_CODE30_4_BUILD65_SHA256) | set(REVIEWED_CODE30_4_BUILD66_SHA256) | set(REVIEWED_CODE30_4_BUILD67_SHA256) | set(REVIEWED_CODE30_4_BUILD68_SHA256) | set(REVIEWED_CODE30_4_BUILD69_SHA256) | set(REVIEWED_CODE30_4_BUILD70_SHA256) | set(REVIEWED_CODE30_4_BUILD71_SHA256) | (set(REVIEWED_CODE30_4_BUILD72_SHA256) | (set(REVIEWED_CODE30_4_BUILD73_SHA256) | (set(REVIEWED_CODE30_4_BUILD74_SHA256) | (set(REVIEWED_CODE30_4_BUILD75_SHA256) | (set(REVIEWED_CODE30_4_BUILD76_SHA256) | (set(REVIEWED_CODE30_4_BUILD77_SHA256) | (set(REVIEWED_CODE30_4_BUILD78_SHA256) | (set(REVIEWED_CODE30_4_BUILD79_SHA256) | (set(REVIEWED_CODE30_4_BUILD80_SHA256) | (set(REVIEWED_CODE30_4_BUILD81_SHA256) | (set(REVIEWED_CODE30_4_BUILD82_SHA256) | (set(REVIEWED_CODE30_4_BUILD83_SHA256) | (set(REVIEWED_CODE30_4_BUILD84_SHA256) | (set(REVIEWED_CODE30_4_BUILD85_SHA256) | set(REVIEWED_CODE30_4_BUILD86_SHA256)))))))))))))))
    current_paths = _code30_4_delta_paths(root)
    for path in sorted(expected_paths - current_paths):
        errors.append(f"reviewed Code30.4 delta path disappeared: {path}")
    for path in sorted(current_paths - expected_paths):
        errors.append(f"unreviewed path entered the Code30.4 delta: {path}")

    current_hashes = (
        REVIEWED_CODE30_4_SHA256
        | REVIEWED_CODE30_4_HOTFIX_SHA256
        | REVIEWED_CODE30_4_BUILD41_SHA256
        | REVIEWED_CODE30_4_BUILD42_SHA256
        | REVIEWED_CODE30_4_BUILD43_SHA256
        | REVIEWED_CODE30_4_BUILD44_SHA256
        | REVIEWED_CODE30_4_BUILD45_SHA256
        | REVIEWED_CODE30_4_BUILD46_SHA256
        | REVIEWED_CODE30_4_BUILD47_SHA256
        | REVIEWED_CODE30_4_BUILD48_SHA256
        | REVIEWED_CODE30_4_BUILD49_SHA256
        | REVIEWED_CODE30_4_BUILD50_SHA256
        | REVIEWED_CODE30_4_BUILD51_SHA256
        | REVIEWED_CODE30_4_BUILD52_SHA256
        | REVIEWED_CODE30_4_BUILD53_SHA256
        | REVIEWED_CODE30_4_BUILD54_SHA256
        | REVIEWED_CODE30_4_BUILD55_SHA256
        | REVIEWED_CODE30_4_BUILD56_SHA256
        | REVIEWED_CODE30_4_BUILD57_SHA256
        | REVIEWED_CODE30_4_BUILD58_SHA256
        | REVIEWED_CODE30_4_BUILD59_SHA256
        | REVIEWED_CODE30_4_BUILD60_SHA256
        | REVIEWED_CODE30_4_BUILD61_SHA256
        | REVIEWED_CODE30_4_BUILD62_SHA256
        | REVIEWED_CODE30_4_BUILD63_SHA256
        | REVIEWED_CODE30_4_BUILD64_SHA256
        | REVIEWED_CODE30_4_BUILD65_SHA256
        | REVIEWED_CODE30_4_BUILD66_SHA256
        | REVIEWED_CODE30_4_BUILD67_SHA256
        | REVIEWED_CODE30_4_BUILD68_SHA256
        | REVIEWED_CODE30_4_BUILD69_SHA256
        | REVIEWED_CODE30_4_BUILD70_SHA256
        | REVIEWED_CODE30_4_BUILD71_SHA256
        | REVIEWED_CODE30_4_BUILD72_SHA256
        | REVIEWED_CODE30_4_BUILD73_SHA256
        | REVIEWED_CODE30_4_BUILD74_SHA256
        | REVIEWED_CODE30_4_BUILD75_SHA256
        | REVIEWED_CODE30_4_BUILD76_SHA256
        | REVIEWED_CODE30_4_BUILD77_SHA256
        | REVIEWED_CODE30_4_BUILD78_SHA256
        | REVIEWED_CODE30_4_BUILD79_SHA256
        | REVIEWED_CODE30_4_BUILD80_SHA256
        | REVIEWED_CODE30_4_BUILD81_SHA256
        | REVIEWED_CODE30_4_BUILD82_SHA256
        | REVIEWED_CODE30_4_BUILD83_SHA256
        | REVIEWED_CODE30_4_BUILD84_SHA256
        | REVIEWED_CODE30_4_BUILD85_SHA256
        | REVIEWED_CODE30_4_BUILD86_SHA256
        | REVIEWED_CODE30_4_BUILD88_SHA256
        | REVIEWED_CODE30_4_BUILD89_SHA256
        | REVIEWED_CODE30_4_BUILD90_SHA256
        | REVIEWED_CODE30_4_BUILD90_PATCH_SHA256
        | REVIEWED_CODE30_4_BUILD91_SHA256
        | REVIEWED_CODE30_4_BUILD91_PATCH_SHA256
    )
    for path, expected_sha256 in current_hashes.items():
        # These files define the freeze itself and cannot carry a current-tree
        # hash of their own contents. Their signed bytes are checked above.
        if path in CODE30_4_FREEZE_CONTROL_PATHS:
            continue
        candidate_path = root / path
        if not _is_canonical_regular_file(candidate_path):
            errors.append(
                f"reviewed Code30.4 file was removed, linked, or non-regular: {path}"
            )
            continue
        actual_sha256 = hashlib.sha256(candidate_path.read_bytes()).hexdigest()
        if actual_sha256 != expected_sha256:
            errors.append(f"reviewed Code30.4 file differs from its approved bytes: {path}")

    for path in CODE30_4_FREEZE_CONTROL_PATHS:
        if not _is_canonical_regular_file(root / path):
            errors.append(
                f"Code30.4 freeze control was removed, linked, or non-regular: {path}"
            )

    _verify_post_code30_3_maintenance_bytes(root, errors)


def _verify_post_code30_3_maintenance_bytes(root: Path, errors: list[str]) -> None:
    for path, expected_sha256 in REVIEWED_POST_CODE30_3_MAINTENANCE_SHA256.items():
        candidate_path = root / path
        if not _is_canonical_regular_file(candidate_path):
            errors.append(
                f"reviewed post-Code30.3 maintenance file was removed, linked, or non-regular: {path}"
            )
            continue
        if hashlib.sha256(candidate_path.read_bytes()).hexdigest() != expected_sha256:
            errors.append(
                f"reviewed post-Code30.3 maintenance file differs from its approved bytes: {path}"
            )


def verify_repository(root: Path, baseline: str = CODE25_BASE) -> RegressionFreezeReport:
    root = root.resolve()
    _git(root, "cat-file", "-e", f"{baseline}^{{commit}}")
    baseline_paths = _git(root, "ls-tree", "-r", "--name-only", baseline).splitlines()
    test_paths = sorted(path for path in baseline_paths if _is_baseline_test(path))
    if not test_paths:
        raise RegressionFreezeError("Code 25 baseline contains no test files")

    errors: list[str] = []
    _git(root, "cat-file", "-e", f"{CODE30_1_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_2_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_3_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD40_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD41_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD42_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD43_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD44_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD45_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD46_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD47_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD48_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD49_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD50_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD51_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD52_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD53_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD54_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD55_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD56_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD57_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD58_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD59_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD60_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD61_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD62_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD63_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD64_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD65_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD66_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD67_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD68_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD69_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD70_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD74_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD75_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD76_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD77_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD78_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD79_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD80_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD81_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD83_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD84_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD85_BASE}^{{commit}}")
    _git(root, "cat-file", "-e", f"{CODE30_4_BUILD86_BASE}^{{commit}}")
    _verify_code30_2_exact_delta(root, errors)
    _verify_code30_3_exact_delta(root, errors)
    _verify_code30_4_exact_delta(root, errors)
    for path in test_paths:
        candidate_path = root / path
        if not candidate_path.is_file():
            errors.append(f"baseline test file was removed: {path}")
            continue
        baseline_text = _git(root, "show", f"{baseline}:{path}")
        candidate_text = candidate_path.read_text(encoding="utf-8")
        baseline_normalised = _normalise_release_identity(path, baseline_text)
        candidate_normalised = _normalise_release_identity(path, candidate_text)
        candidate_normalised = _normalise_pos_notice_dynamic_state_host(
            path, candidate_normalised
        )
        candidate_normalised = _normalise_audit_reader_locator(path, candidate_normalised)
        candidate_normalised = _normalise_realtime_api_mock(path, candidate_normalised)
        candidate_normalised = _normalise_web_auth_freeze_assertion(
            path, candidate_normalised
        )
        candidate_normalised = _normalise_android_release_pipeline(
            path, candidate_normalised
        )
        reviewed_test_sha256 = (
            REVIEWED_CODE30_4_BUILD91_PATCH_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD91_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD90_PATCH_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD90_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD89_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD88_SHA256.get(path) or REVIEWED_CODE30_4_BUILD86_SHA256.get(path) or REVIEWED_CODE30_4_BUILD85_SHA256.get(path) or REVIEWED_CODE30_4_BUILD84_SHA256.get(path) or REVIEWED_CODE30_4_BUILD83_SHA256.get(path) or REVIEWED_CODE30_4_BUILD82_SHA256.get(path) or REVIEWED_CODE30_4_BUILD81_SHA256.get(path) or REVIEWED_CODE30_4_BUILD80_SHA256.get(path) or REVIEWED_CODE30_4_BUILD79_SHA256.get(path) or REVIEWED_CODE30_4_BUILD78_SHA256.get(path) or REVIEWED_CODE30_4_BUILD77_SHA256.get(path) or REVIEWED_CODE30_4_BUILD76_SHA256.get(path) or REVIEWED_CODE30_4_BUILD75_SHA256.get(path) or REVIEWED_CODE30_4_BUILD74_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD73_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD72_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD71_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD70_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD69_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD68_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD67_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD66_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD65_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD64_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD63_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD62_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD61_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD60_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD59_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD58_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD57_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD56_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD55_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD54_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD53_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD52_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD51_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD50_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD49_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD48_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD47_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD46_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD45_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD44_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD43_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD42_SHA256.get(path)
            or REVIEWED_CODE30_4_BUILD41_SHA256.get(path)
            or REVIEWED_CODE30_4_HOTFIX_SHA256.get(path)
            or REVIEWED_CODE30_4_SHA256.get(path)
            or REVIEWED_CODE30_3_SHA256.get(path)
            or REVIEWED_CODE30_2_SHA256.get(path)
            or REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.get(path)
            or REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256.get(path)
            or REVIEWED_CODE30_1_RELEASE_TEST_SHA256.get(path)
            or REVIEWED_CODE30_1_FEATURE_SHA256.get(path)
            or REVIEWED_CODE30_TEST_SHA256.get(path)
            or REVIEWED_CODE29_2_TEST_SHA256.get(path)
            or REVIEWED_PRICING_TEST_SHA256.get(path)
            or REVIEWED_PACKAGING_TEST_SHA256.get(path)
        )
        reviewed_test_bytes_match = reviewed_test_sha256 is not None and (
            hashlib.sha256(candidate_path.read_bytes()).hexdigest()
            == reviewed_test_sha256
        )
        if reviewed_test_sha256 is not None and not reviewed_test_bytes_match:
            errors.append(f"reviewed test differs from its approved bytes: {path}")
        if not reviewed_test_bytes_match and _missing_ordered_lines(
            baseline_normalised, candidate_normalised
        ):
            errors.append(f"baseline test was rewritten or reordered: {path}")
        baseline_disables = _disable_counts(baseline_text)
        candidate_disables = _disable_counts(candidate_text)
        if any(after > before for before, after in zip(baseline_disables, candidate_disables)):
            errors.append(f"baseline test gained a skip/xfail/ignore path: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_1_FEATURE_SHA256.items():
        candidate_path = root / path
        current_expected_sha256 = REVIEWED_CODE30_3_SHA256.get(
            path,
            REVIEWED_CODE30_2_SHA256.get(
                path,
                REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.get(path, expected_sha256),
            ),
        )
        current_expected_sha256 = _current_code30_4_sha256(path, current_expected_sha256)
        if not candidate_path.is_file():
            errors.append(f"reviewed Code30.1 file was removed: {path}")
        elif hashlib.sha256(candidate_path.read_bytes()).hexdigest() != current_expected_sha256:
            errors.append(f"reviewed Code30.1 file differs from its approved bytes: {path}")

    for path, expected_sha256 in REVIEWED_CODE30_1_DELETION_REPLAY_SHA256.items():
        candidate_path = root / path
        current_expected_sha256 = REVIEWED_CODE30_3_SHA256.get(
            path, REVIEWED_CODE30_2_SHA256.get(path, expected_sha256)
        )
        current_expected_sha256 = _current_code30_4_sha256(path, current_expected_sha256)
        if not candidate_path.is_file():
            errors.append(f"reviewed Code30.1 deletion-replay file was removed: {path}")
        elif hashlib.sha256(candidate_path.read_bytes()).hexdigest() != current_expected_sha256:
            errors.append(
                f"reviewed Code30.1 deletion-replay file differs from its approved bytes: {path}"
            )

    for path, expected_sha256 in REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256.items():
        candidate_path = root / path
        current_expected_sha256 = REVIEWED_CODE30_3_SHA256.get(
            path, REVIEWED_CODE30_2_SHA256.get(path, expected_sha256)
        )
        current_expected_sha256 = _current_code30_4_sha256(path, current_expected_sha256)
        if not candidate_path.is_file():
            errors.append(f"reviewed Code30.1 build-36 release test was removed: {path}")
        elif hashlib.sha256(candidate_path.read_bytes()).hexdigest() != current_expected_sha256:
            errors.append(
                f"reviewed Code30.1 build-36 release test differs from its approved bytes: {path}"
            )

    for path, expected_sha256 in REVIEWED_CODE30_1_RELEASE_TEST_SHA256.items():
        candidate_path = root / path
        current_expected_sha256 = REVIEWED_CODE30_3_SHA256.get(
            path,
            REVIEWED_CODE30_2_SHA256.get(
                path,
                REVIEWED_CODE30_1_BUILD36_RELEASE_TEST_SHA256.get(path, expected_sha256),
            ),
        )
        current_expected_sha256 = _current_code30_4_sha256(path, current_expected_sha256)
        if not candidate_path.is_file():
            errors.append(f"reviewed Code30.1 release test was removed: {path}")
        elif hashlib.sha256(candidate_path.read_bytes()).hexdigest() != current_expected_sha256:
            errors.append(
                f"reviewed Code30.1 release test differs from its approved bytes: {path}"
            )

    refresh_locking_test = root / REFRESH_LOCKING_TEST_PATH
    if not refresh_locking_test.is_file():
        errors.append(f"reviewed test file was removed: {REFRESH_LOCKING_TEST_PATH}")
    elif hashlib.sha256(refresh_locking_test.read_bytes()).hexdigest() != (
        REFRESH_LOCKING_TEST_SHA256
    ):
        errors.append(
            f"reviewed test file differs from its approved bytes: {REFRESH_LOCKING_TEST_PATH}"
        )

    changed = set(
        _git(
            root,
            "diff",
            "--name-only",
            baseline,
            "--",
            *PRODUCTION_PREFIXES,
        ).splitlines()
    )
    changed.update(
        path
        for path in _git(root, "ls-files", "--others", "--exclude-standard").splitlines()
        if path.startswith(PRODUCTION_PREFIXES)
    )
    changed = {path for path in changed if path}
    deleted = {
        fields[-1]
        for line in _git(
            root,
            "diff",
            "--name-status",
            baseline,
            "--",
            *PRODUCTION_PREFIXES,
        ).splitlines()
        if (fields := line.split("\t")) and fields[0].startswith("D")
    }
    if deleted:
        errors.extend(f"production source was deleted: {path}" for path in sorted(deleted))
    unexpected = changed - ALLOWED_PRODUCTION_PATHS
    if unexpected:
        errors.extend(
            f"production source is outside the frozen Code30.4 scope: {path}"
            for path in sorted(unexpected)
        )

    if errors:
        raise RegressionFreezeError("\n".join(errors))

    return RegressionFreezeReport(
        baseline_commit=baseline,
        baseline_test_files=len(test_paths),
        preserved_test_files=len(test_paths),
        changed_production_files=tuple(sorted(changed)),
        allowed_production_files=tuple(sorted(ALLOWED_PRODUCTION_PATHS)),
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--baseline", default=CODE25_BASE)
    args = parser.parse_args()
    try:
        report = verify_repository(args.root, args.baseline)
    except (RegressionFreezeError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"passed": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps({"passed": True, **asdict(report)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
