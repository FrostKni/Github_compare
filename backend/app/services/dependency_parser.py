import json
import toml
from typing import List
from dataclasses import dataclass


@dataclass
class Dependency:
    name: str
    version_pinned: str
    dep_type: str  # direct | dev | peer
    license: str = ""


def parse_package_json(content: str) -> List[Dependency]:
    deps = []
    try:
        data = json.loads(content)
        for name, version in data.get("dependencies", {}).items():
            deps.append(Dependency(name=name, version_pinned=version, dep_type="direct"))
        for name, version in data.get("devDependencies", {}).items():
            deps.append(Dependency(name=name, version_pinned=version, dep_type="dev"))
        for name, version in data.get("peerDependencies", {}).items():
            deps.append(Dependency(name=name, version_pinned=version, dep_type="peer"))
    except Exception:
        pass
    return deps


def parse_requirements_txt(content: str) -> List[Dependency]:
    deps = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Handle: package==1.0, package>=1.0, package
        for sep in ["==", ">=", "<=", "~=", "!="]:
            if sep in line:
                name, version = line.split(sep, 1)
                deps.append(Dependency(name=name.strip(), version_pinned=version.strip(), dep_type="direct"))
                break
        else:
            deps.append(Dependency(name=line, version_pinned="*", dep_type="direct"))
    return deps


def parse_pyproject_toml(content: str) -> List[Dependency]:
    deps = []
    try:
        data = toml.loads(content)
        poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
        for name, version in poetry_deps.items():
            if name.lower() == "python":
                continue
            v = version if isinstance(version, str) else "*"
            deps.append(Dependency(name=name, version_pinned=v, dep_type="direct"))

        dev_deps = data.get("tool", {}).get("poetry", {}).get("dev-dependencies", {})
        for name, version in dev_deps.items():
            v = version if isinstance(version, str) else "*"
            deps.append(Dependency(name=name, version_pinned=v, dep_type="dev"))
    except Exception:
        pass
    return deps


def parse_cargo_toml(content: str) -> List[Dependency]:
    deps = []
    try:
        data = toml.loads(content)
        for name, version in data.get("dependencies", {}).items():
            v = version if isinstance(version, str) else version.get("version", "*")
            deps.append(Dependency(name=name, version_pinned=v, dep_type="direct"))
        for name, version in data.get("dev-dependencies", {}).items():
            v = version if isinstance(version, str) else version.get("version", "*")
            deps.append(Dependency(name=name, version_pinned=v, dep_type="dev"))
    except Exception:
        pass
    return deps


MANIFEST_PARSERS = {
    "package.json": parse_package_json,
    "requirements.txt": parse_requirements_txt,
    "pyproject.toml": parse_pyproject_toml,
    "Cargo.toml": parse_cargo_toml,
}


def parse_dependencies(filename: str, content: str) -> List[Dependency]:
    parser = MANIFEST_PARSERS.get(filename)
    if parser:
        return parser(content)
    return []
