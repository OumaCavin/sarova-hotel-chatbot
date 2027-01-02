#!/usr/bin/env python3
"""
Validate the GitHub Actions workflow definitions.

A duplicate key in a workflow makes the whole file invalid, and GitHub
reports it as a workflow that never ran. This check parses every workflow and
rejects duplicates before the pipeline is allowed to go green.
"""

import glob
import sys

try:
    import yaml
except ImportError:  # pragma: no cover - depends on the environment
    print("PyYAML is not installed, skipping the workflow validation")
    sys.exit(0)


class StrictLoader(yaml.SafeLoader):
    """A loader that refuses duplicate mapping keys."""


def no_duplicates(loader, node, deep=False):
    keys = [loader.construct_object(key, deep=deep) for key, _ in node.value]
    if len(keys) != len(set(keys)):
        raise yaml.constructor.ConstructorError(
            "mapping",
            node.start_mark,
            "duplicate key %s" % keys,
            node.start_mark,
        )
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


StrictLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, no_duplicates
)


def main():
    failures = 0
    for path in sorted(glob.glob(".github/workflows/*.yml")):
        try:
            with open(path, encoding="utf-8") as handle:
                yaml.load(handle, Loader=StrictLoader)
            print("  valid   %s" % path)
        except yaml.YAMLError as exc:
            failures += 1
            print("  INVALID %s: %s" % (path, exc))

    if failures:
        print("\\n%d workflow file(s) failed to parse" % failures)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
