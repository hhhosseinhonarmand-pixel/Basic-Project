import os
import tempfile
import unittest
import builder


class TestBuilder(unittest.TestCase):
    def setUp(self):
        self.times = {"a": 2, "b": 3, "c": 4}
        self.graph = {"a": None, "b": builder.Edge("a"), "c": builder.Edge("b")}
        self.reverse = {"a": builder.Edge("b"), "b": builder.Edge("c"), "c": None}
        self.files = {"a": ["a.c"], "b": ["a"], "c": ["b"]}

    def test_orders(self):
        self.assertEqual(builder.kahn(self.times, self.graph, self.reverse),
                         ["a", "b", "c"])
        order, cycle = builder.dfs_sort(self.times, self.graph)
        self.assertEqual(order, ["a", "b", "c"])
        self.assertEqual(cycle, [])

    def test_cycle(self):
        graph = {"a": builder.Edge("b"), "b": builder.Edge("a")}
        order, cycle = builder.dfs_sort({"a": 1, "b": 1}, graph)
        self.assertIsNone(order)
        self.assertEqual(cycle[0], cycle[-1])

    def test_layers_and_critical(self):
        self.assertEqual(builder.layers(self.times, self.graph, self.reverse),
                         [["a"], ["b"], ["c"]])
        self.assertEqual(builder.critical_path(["a", "b", "c"],
                         self.times, self.graph), (["a", "b", "c"], 9))

    def test_incremental_and_queries(self):
        self.assertEqual(builder.rebuild(["a.c"], ["a", "b", "c"],
                         self.files, self.reverse), ["a", "b", "c"])
        self.assertEqual(builder.why("c", "a", self.graph), ["c", "b", "a"])
        self.assertEqual(builder.rdeps("a", self.reverse), ["b", "c"])

    def test_empty_graph(self):
        self.assertEqual(builder.kahn({}, {}, {}), [])
        self.assertEqual(builder.dfs_sort({}, {}), ([], []))
        self.assertEqual(builder.layers({}, {}, {}), [])

    def test_one_target(self):
        times = {"only": 5}
        graph = {"only": None}
        reverse = {"only": None}
        self.assertEqual(builder.kahn(times, graph, reverse), ["only"])
        self.assertEqual(builder.layers(times, graph, reverse), [["only"]])
        self.assertEqual(builder.critical_path(["only"], times, graph),
                         (["only"], 5))

    def test_invalid_buildfile(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "Buildfile")
            with open(path, "w", encoding="utf-8") as file:
                file.write("this is not a valid line")
            with self.assertRaises(ValueError):
                builder.read_file(path)

    def test_large_graph(self):
        times = {}
        graph = {}
        reverse = {}
        count = 200

        for i in range(count):
            name = "n" + str(i)
            times[name] = 1
            graph[name] = None
            reverse[name] = None

        for i in range(1, count):
            name = "n" + str(i)
            previous = "n" + str(i - 1)
            graph[name] = builder.Edge(previous)
            reverse[previous] = builder.Edge(name)

        order = builder.kahn(times, graph, reverse)
        self.assertEqual(len(order), count)
        self.assertEqual(order[0], "n0")
        self.assertEqual(order[-1], "n199")


if __name__ == "__main__":
    unittest.main()
