"""Test that write_constraints_file prefers the toplevel-pinned version
when the same package appears at two different versions in the graph.

Scenario (isolated from PEP 440 local version ordering):
- pkg-a==2.0 is a toplevel dependency (exact pin)
- pkg-b is a toplevel dependency
- pkg-b has install dep pkg-a>=1.0
- The resolver independently resolved pkg-a>=1.0 to pkg-a==1.5
  (e.g., due to caching, provider behavior, or version ordering quirks)
- Both pkg-a==2.0 and pkg-a==1.5 end up in the graph
- write_constraints_file should produce pkg-a==2.0 (the toplevel pin)

This reproduces a real-world issue where the constraint writer picks the
non-toplevel version, producing a constraints.txt that conflicts with the
original requirements.txt when used together via:
    pip install -r requirements.txt -c constraints.txt
"""

import io

from fromager import dependency_graph
from fromager.commands import bootstrap


def test_toplevel_pin_preferred_over_transitive() -> None:
    """Toplevel pkg-a==2.0 should be selected over transitive pkg-a==1.5."""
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
        "pkg-a==1.5": {
            "download_url": "url for a 1.5",
            "pre_built": False,
            "version": "1.5",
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
                    "key": "pkg-a==1.5",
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

    # The toplevel pin should be preferred since it satisfies all consumers
    assert "pkg-a==2.0" in output, (
        f"Expected toplevel pkg-a==2.0 in constraints but got:\n{output}"
    )
