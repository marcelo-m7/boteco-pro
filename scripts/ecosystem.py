"""Dependency-free checks and component command dispatch for a Git superproject."""
import argparse
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from urllib.parse import urlsplit


def git(root, *args, allow_empty=False):
    result = subprocess.run(
        ["git", "-C", str(root), *args], stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False,
    )
    if result.returncode and not (allow_empty and result.returncode == 1
                                  and not result.stderr):
        raise ValueError(result.stderr.decode(errors="replace").strip()
                         or f"git {' '.join(args)} failed")
    return result.stdout.decode("utf-8", errors="surrogateescape")


def config(root, pattern):
    if not (root / ".gitmodules").exists():
        return []
    raw = git(root, "config", "-z", "--file", ".gitmodules", "--get-regexp",
              pattern, allow_empty=True)
    return [tuple(entry.split("\n", 1)) for entry in raw.split("\0") if entry]


def valid_url(url):
    # Credentials belong in the Git credential helper or SSH agent, not Git.
    if url.startswith(("./", "../")):
        return not any(c.isspace() for c in url)
    if url.startswith(("https://", "ssh://")):
        parsed = urlsplit(url)
        return bool(parsed.hostname and parsed.path and not parsed.password
                    and not parsed.query and not parsed.fragment
                    and (parsed.scheme != "https" or not parsed.username))
    # Standard SSH scp-like syntax, e.g. git@github.com:owner/repo.git.
    return ("@" in url and ":" in url.split("@", 1)[1]
            and "://" not in url and not any(c.isspace() for c in url))


def components(root):
    paths = config(root, r"^submodule\..*\.path$")
    urls = config(root, r"^submodule\..*\.url$")
    url_map = dict(urls)
    if len(url_map) != len(urls):
        raise ValueError("Duplicate submodule URLs")
    found = {}
    for key, path in paths:
        parsed = PurePosixPath(path)
        if (not path or parsed.is_absolute() or ".." in parsed.parts
                or "." in parsed.parts or path != parsed.as_posix()
                or path == "." or "\\" in path or path.startswith("-")
                or any(c.isspace() for c in path)):
            raise ValueError(f"Unsafe component path: {path!r}")
        if path in found:
            raise ValueError(f"Duplicate component path: {path}")
        url_key = key[:-4] + "url"
        if url_key not in url_map or not valid_url(url_map[url_key]):
            raise ValueError(f"Missing or unsupported remote for {path}")
        found[path] = url_key
    if set(found.values()) != set(url_map):
        raise ValueError("Submodule URL without a path")
    pins = set()
    for entry in git(root, "ls-files", "--stage", "-z").split("\0"):
        if not entry:
            continue
        metadata, path = entry.split("\t", 1)
        mode, _, stage = metadata.split()
        if stage != "0":
            raise ValueError(f"Resolve index conflicts first: {path}")
        if mode == "160000":
            pins.add(path)
    if pins != set(found):
        raise ValueError(f"Gitlinks and .gitmodules differ: "
                         f"missing config={sorted(pins - set(found))}; "
                         f"missing pins={sorted(set(found) - pins)}")
    return sorted(found)


def doctor(root):
    components(root)
    status = git(root, "submodule", "status", "--recursive")
    if status:
        print(status, end="")
    if any(line.startswith(("-", "+", "U")) for line in status.splitlines()):
        raise ValueError("Uninitialized, divergent or conflicted submodule. "
                         "Inspect local work before make bootstrap.")


# Native entry points for the existing components; no changes to their history.
NATIVE_TARGETS = {
    "app": {
        "test": ["flutter", "test"],
        "lint": ["flutter", "analyze", "--fatal-infos"],
        "build": ["flutter", "build", "apk", "--debug", "--no-pub"],
    },
    "website": {
        name: ["pnpm", "run", name] for name in ("test", "lint", "build")
    },
}


def component_command(directory, path, target):
    if any((directory / name).is_file()
           for name in ("Makefile", "makefile", "GNUmakefile")):
        return [os.environ.get("MAKE", "make"), target]
    if path in NATIVE_TARGETS:
        return NATIVE_TARGETS[path][target]
    raise ValueError(f"No command configured for {path}")


def run_components(root, target):
    doctor(root)
    paths = components(root)
    for path in paths:
        directory = root / path
        if not directory.is_dir() or Path(git(directory, "rev-parse",
                "--show-toplevel").strip()).resolve() != directory.resolve():
            raise ValueError(f"Component not initialized: {path}")
        print(f"==> {path}: {target}", flush=True)
        subprocess.run(component_command(directory, path, target),
                       cwd=directory, check=True)
    if not paths:
        print("No components registered; no component commands executed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "doctor", "run"))
    parser.add_argument("target", nargs="?", choices=("test", "lint", "build"))
    args = parser.parse_args()
    if (args.command == "run") != bool(args.target):
        parser.error("run requires a target; other commands do not")
    root = Path(__file__).resolve().parents[1]
    try:
        if args.command == "check":
            print(f"Valid Git metadata: {len(components(root))} component(s).")
        elif args.command == "doctor":
            doctor(root)
        else:
            run_components(root, args.target)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
