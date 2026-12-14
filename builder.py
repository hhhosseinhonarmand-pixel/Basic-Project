import os
import sys


class Edge:
    def __init__(self, name, next_edge=None):
        self.name = name
        self.next = next_edge


class Queue:
    def __init__(self):
        self.first = None
        self.last = None

    def put(self, value):
        node = Edge(value)

        if self.last is None:
            self.first = node
        else:
            self.last.next = node

        self.last = node

    def put_sorted(self, value):
        node = Edge(value)

        if self.first is None or value < self.first.name:
            node.next = self.first
            self.first = node

            if self.last is None:
                self.last = node

            return

        current = self.first

        while current.next is not None and current.next.name < value:
            current = current.next

        node.next = current.next
        current.next = node

        if node.next is None:
            self.last = node

    def get(self):
        value = self.first.name
        self.first = self.first.next

        if self.first is None:
            self.last = None

        return value

    def empty(self):
        return self.first is None


def read_file(path):
    times = {}
    files = {}
    graph = {}
    reverse = {}

    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.split("#")[0].strip()

            if not line:
                continue

            left, right = line.split(":")
            deps, duration = right.split("|")
            name = left.strip()

            if name in times:
                raise ValueError("Repeated target: " + name)

            times[name] = int(duration.strip())
            files[name] = deps.split()
            graph[name] = None
            reverse[name] = None

    for name in times:
        for dep in files[name]:
            if dep in times:
                graph[name] = Edge(dep, graph[name])
                reverse[dep] = Edge(name, reverse[dep])

    return times, files, graph, reverse


def neighbors(graph, name):
    result = []
    edge = graph[name]

    while edge is not None:
        result.append(edge.name)
        edge = edge.next

    return result


def kahn(times, graph, reverse):
    degree = {}
    queue = Queue()

    for name in sorted(times):
        degree[name] = len(neighbors(graph, name))

        if degree[name] == 0:
            queue.put_sorted(name)

    order = []

    while not queue.empty():
        name = queue.get()
        order.append(name)

        for child in sorted(neighbors(reverse, name)):
            degree[child] -= 1

            if degree[child] == 0:
                queue.put_sorted(child)

    if len(order) != len(times):
        return None

    return order


def dfs_sort(times, graph):
    color = {}
    order = []
    path = []
    cycle = []

    for name in times:
        color[name] = 0

    def visit(name):
        color[name] = 1
        path.append(name)

        for dep in neighbors(graph, name):
            if color[dep] == 0:
                if not visit(dep):
                    return False
            elif color[dep] == 1:
                start = path.index(dep)
                cycle.extend(path[start:] + [dep])
                return False

        path.pop()
        color[name] = 2
        order.append(name)
        return True

    for name in sorted(times):
        if color[name] == 0:
            if not visit(name):
                return None, cycle

    return order, cycle


def layers(times, graph, reverse):
    degree = {}
    current = []

    for name in times:
        degree[name] = len(neighbors(graph, name))

        if degree[name] == 0:
            current.append(name)

    result = []
    count = 0

    while current:
        current.sort()
        result.append(current)
        following = []

        for name in current:
            count += 1

            for child in neighbors(reverse, name):
                degree[child] -= 1

                if degree[child] == 0:
                    following.append(child)

        current = following

    if count != len(times):
        return None

    return result


def critical_path(order, times, graph):
    best = {}
    parent = {}

    for name in order:
        best[name] = times[name]
        parent[name] = None

        for dep in neighbors(graph, name):
            value = best[dep] + times[name]

            if value > best[name]:
                best[name] = value
                parent[name] = dep

    end = order[0]

    for name in order:
        if best[name] > best[end]:
            end = name

    path = []

    while end is not None:
        path.append(end)
        end = parent[end]

    path.reverse()
    return path, best[path[-1]]


def rebuild(changed, order, files, reverse):
    queue = Queue()
    found = []

    for name in files:
        for item in changed:
            if item in files[name]:
                queue.put(name)
                found.append(name)
                break

    while not queue.empty():
        name = queue.get()

        for child in neighbors(reverse, name):
            if child not in found:
                found.append(child)
                queue.put(child)

    result = []

    for name in order:
        if name in found:
            result.append(name)

    return result


def why(start, end, graph):
    if start not in graph or end not in graph:
        return []

    queue = Queue()
    queue.put(start)
    parent = {start: None}

    while not queue.empty():
        name = queue.get()

        if name == end:
            path = []

            while name is not None:
                path.append(name)
                name = parent[name]

            return path[::-1]

        for dep in neighbors(graph, name):
            if dep not in parent:
                parent[dep] = name
                queue.put(dep)

    return []


def rdeps(start, reverse):
    if start not in reverse:
        return []

    queue = Queue()
    queue.put(start)
    found = []

    while not queue.empty():
        name = queue.get()

        for child in neighbors(reverse, name):
            if child not in found:
                found.append(child)
                queue.put(child)

    return sorted(found)


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    times, files, graph, reverse = read_file(os.path.join(folder, "Buildfile"))

    for target in files:
        for dependency in files[target]:
            if dependency not in times and "." not in dependency and "/" not in dependency and "\\" not in dependency:
                print("Undefined target:", target, "->", dependency)

    order = kahn(times, graph, reverse)
    dfs_order, cycle = dfs_sort(times, graph)

    if order is None:
        print("Cycle:", " -> ".join(cycle))
        return

    level = layers(times, graph, reverse)
    path, duration = critical_path(order, times, graph)

    changed = ["src/ui.c"]
    if "--changed" in sys.argv:
        index = sys.argv.index("--changed")
        changed = sys.argv[index + 1].split(",")

    print("Order:", ", ".join(order))
    print("DFS:", ", ".join(dfs_order))
    print("Layers:", level)
    print("Critical path:", " -> ".join(path), "(", duration, ")")
    print("Rebuild:", ", ".join(rebuild(changed, order, files, reverse)))
    print("why app utils:", " -> ".join(why("app", "utils", graph)))
    print("rdeps utils:", ", ".join(rdeps("utils", reverse)))



if __name__ == "__main__":
    main()
