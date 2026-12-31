"""An API description in a shared folder finds its service whatever the order of the files."""

from __future__ import annotations

import unittest

from kblayer import scan, sysmap
from tests_kblayer.helpers import TempCase


def spec(title: str, path: str) -> str:
    return f"openapi: 3.0.1\ninfo:\n  title: {title}\npaths:\n  {path}:\n    get: {{}}\n"


def entry(name: str) -> str:
    return ("apiVersion: backstage.io/v1alpha1\nkind: Component\nmetadata:\n"
            f"  name: {name}\nspec:\n  owner: guild-ash\n")


#: "contracts" sorts after "amberlode" and before "thornby".
FILES = {
    "amberlode/catalog-info.yaml": entry("amberlode"),
    "contracts/amberlode.openapi.yaml": spec("Amberlode service API", "/v1/lodes"),
    "contracts/thornby.openapi.yaml": spec("Thornby service API", "/v1/thorns"),
    "thornby/catalog-info.yaml": entry("thornby"),
}
LINKS = {("amberlode", "Amberlode service API"), ("thornby", "Thornby service API")}


class SharedContractsTest(TempCase):
    def links(self, *roots) -> set[tuple[str, str]]:
        conn = self.index()
        scan.scan(conn, list(roots))
        sysmap.build(conn)
        return {tuple(row) for row in conn.execute(
            "SELECT a.name, b.name FROM map_edge e JOIN map_node a ON a.node_id = e.src"
            " JOIN map_node b ON b.node_id = e.dst WHERE e.relation = 'holds_spec_of'")}

    def test_one_repository(self):
        self.assertEqual(self.links(self.make_root("norvane", FILES)), LINKS)

    def test_one_root_over_several_repositories(self):
        root = self.make_root("estate", {f"field-services/{path}": text for path, text in FILES.items()})
        self.assertEqual(self.links(root), LINKS)

    def test_descriptions_and_services_in_separate_roots(self):
        contracts = self.make_root("a-contracts", {p: t for p, t in FILES.items() if p.startswith("contracts")})
        services = self.make_root("services-of-norvane", {p: t for p, t in FILES.items() if "catalog" in p})
        self.assertEqual(self.links(contracts, services), LINKS)

    def test_a_name_that_no_service_has_is_not_linked(self):
        files = {**FILES, "contracts/osmund.openapi.yaml": spec("Osmund service API", "/v1/osmund"),
                 "docs/osmund.yaml": "kind: Component\nmetadata:\n  name: osmund\n"}
        self.assertEqual(self.links(self.make_root("norvane", files)), LINKS)


if __name__ == "__main__":
    unittest.main()
