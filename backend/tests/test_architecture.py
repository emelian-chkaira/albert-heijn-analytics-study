"""The architecture rules, checked by a test.

Clean architecture is a promise about which code may import which. A promise
that nothing checks gets broken on a busy day, so this test reads every Python
file and fails if a layer imports something it must not know about.

    domain          business rules. Knows nothing about databases, web or ML libraries.
    application     use cases and ports. Knows the domain only.
    infrastructure  adapters (SQL, scikit-learn, files). Knows domain and application.
    api             HTTP. Knows application (and its own schemas), never infrastructure.
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "grocery"
FRAMEWORKS = {"sqlalchemy", "fastapi", "sklearn", "joblib", "pydantic", "pydantic_settings"}

# layer -> (frameworks it must not import, layers of ANY feature it must not import)
RULES = {
    "domain": (FRAMEWORKS, {"application", "infrastructure", "api"}),
    "application": (FRAMEWORKS, {"infrastructure", "api"}),
    "api": ({"sqlalchemy", "sklearn", "joblib"}, {"infrastructure"}),
    "infrastructure": ({"fastapi"}, {"api"}),
}


def _imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def _feature_files() -> list:
    cases = []
    for path in sorted((ROOT / "features").rglob("*.py")):
        parts = path.relative_to(ROOT / "features").parts
        if len(parts) >= 3 and parts[1] in RULES and path.name != "__init__.py":
            cases.append(pytest.param(path, parts[0], parts[1], id="/".join(parts)))
    return cases


@pytest.mark.parametrize(("path", "feature", "layer"), _feature_files())
def test_layer_only_imports_what_it_may(path, feature, layer):
    banned_frameworks, banned_layers = RULES[layer]
    for module in _imports(path):
        parts = module.split(".")
        assert parts[0] not in banned_frameworks, f"{layer} must not import {parts[0]}"
        if parts[:2] == ["grocery", "features"] and len(parts) >= 4:
            other_feature, other_layer = parts[2], parts[3]
            assert other_layer not in banned_layers, f"{layer} must not import {module}"
            # A feature may use another feature's tables only for reading (SQL adapters).
            if other_feature != feature:
                assert layer == "infrastructure", f"{feature}.{layer} must not import {module}"
        # Only the two composition roots may know everything.
        assert parts[:2] not in (["grocery", "api"], ["grocery", "pipeline"])


def test_shared_kernel_does_not_depend_on_features():
    for path in (ROOT / "shared").glob("*.py"):
        assert not any(m.startswith("grocery.features") for m in _imports(path)), path.name
