import unittest
import builder


class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.durations = {"a": 2, "b": 3, "c": 4}
        self.graph = {"a": None, "b": None, "c": None}
        self.reverse = {"a": None, "b": None, "c": None}
        builder.add_edge(self.graph, "b", "a")
        builder.add_edge(self.reverse, "a", "b")
        builder.add_edge(self.graph, "c", "b")
        builder.add_edge(self.reverse, "b", "c")

    def test_kahn_order(self):
        self.assertEqual(builder.kahn_sort(self.durations, self.graph, self.reverse), ["a", "b", "c"])

    def test_dfs_order(self):
        order, cycle = builder.dfs_sort(self.durations, self.graph)
        self.assertEqual(order, ["a", "b", "c"])
        self.assertEqual(cycle, [])

    def test_critical_path(self):
        path, total = builder.critical_path(["a", "b", "c"], self.durations, self.graph)
        self.assertEqual(path, ["a", "b", "c"])
        self.assertEqual(total, 9)

    def test_why_path(self):
        self.assertEqual(builder.find_why("c", "a", self.graph), ["c", "b", "a"])


if __name__ == "__main__":
    unittest.main()
