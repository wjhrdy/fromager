"""Test that write_constraints_file respects toplevel exact pins when a
transitive dependency resolves to a different version.

When a toplevel requirement has an exact pin (e.g., pkg-a==2.0) and a
transitive dependency has a loose specifier (e.g., pkg-a>=1.0) that was
independently resolved to a different version, write_constraints_file
should produce the toplevel pin — not the transitive version — because:

1. The user explicitly requested that version
2. It satisfies all transitive constraints
3. Outputting a different version causes pip to fail when used as:
       pip install -r requirements.txt -c constraints.txt

This reproduces a real-world issue in the RHAIIS downstream build where
the constraint writer picked a transitive version over the toplevel pin,
producing a constraints.txt that conflicted with requirements.txt.
"""

import io

from fromager import dependency_graph
from fromager.commands import bootstrap


def test_exact_toplevel_pin_not_overridden_by_loose_transitive() -> None:
    """An exact toplevel pin should not be overridden by a loose transitive dep.

    Scenario:
    - pkg-a==2.0 is an exact toplevel pin
    - pkg-b==1.0 is a toplevel dependency
    - pkg-b depends on pkg-a>=1.0 (loose), resolved to pkg-a==2.1
    - Both pkg-a==2.0 and pkg-a==2.1 exist in the graph
    - pkg-a==2.0 satisfies pkg-a>=1.0, so it's a valid choice
    - constraints.txt should output pkg-a==2.0 (the toplevel pin)

    If constraints.txt outputs pkg-a==2.1 instead, then:
        pip install -r requirements.txt -c constraints.txt
    fails because requirements.txt has pkg-a==2.0 and constraints.txt
    has pkg-a==2.1.
    """
    buffer = io.StringIO()
    raw_graph = {
        "": {
            "download_url": "",
            "pre_built": False,
            "version": "0",
            "canonicalized_name": "",
            "edges": [
                {
                    "key": "pkg-a==2.0",
                    "req_type": "toplevel",
                    "req": "pkg-a==2.0",
                },
                {
                    "key": "pkg-b==1.0",
                    "req_type": "toplevel",
                    "req": "pkg-b",
                },
            ],
        },
        "pkg-a==2.0": {
            "download_url": "url for a 2.0",
            "pre_built": False,
            "version": "2.0",
            "canonicalized_name": "pkg-a",
            "edges": [],
        },
        "pkg-a==2.1": {
            "download_url": "url for a 2.1",
            "pre_built": False,
            "version": "2.1",
            "canonicalized_name": "pkg-a",
            "edges": [],
        },
        "pkg-b==1.0": {
            "download_url": "url for b",
            "pre_built": False,
            "version": "1.0",
            "canonicalized_name": "pkg-b",
            "edges": [
                {
                    "key": "pkg-a==2.1",
                    "req_type": "install",
                    "req": "pkg-a>=1.0",
                },
            ],
        },
    }
    graph = dependency_graph.DependencyGraph.from_dict(raw_graph)
    result = bootstrap.write_constraints_file(graph, buffer)
    output = buffer.getvalue()

    print(f"Result: {result}")
    print(f"Output:\n{output}")

    # The toplevel exact pin should be respected since it satisfies all
    # transitive constraints. Picking 2.1 would conflict with
    # requirements.txt which has pkg-a==2.0.
    assert "pkg-a==2.0" in output, (
        f"Expected toplevel pkg-a==2.0 in constraints but got:\n{output}"
    )
