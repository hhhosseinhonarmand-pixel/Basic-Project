from graphviz import Digraph


class Node:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


class Queue:
    def __init__(self):
        self.first = None
        self.last = None

    def put(self, value):
        node = Node(value)
        if self.last is None:
            self.first = node
        else:
            self.last.next = node
        self.last = node

    def put_sorted(self, value):
        node = Node(value)
        if self.first is None or value < self.first.value:
            node.next = self.first
            self.first = node
            if self.last is None:
                self.last = node
            return

        current = self.first
        while current.next and current.next.value < value:
            current = current.next
        node.next = current.next
        current.next = node
        if node.next is None:
            self.last = node

    def get(self):
        value = self.first.value
        self.first = self.first.next
        if self.first is None:
            self.last = None
        return value

    def empty(self):
        return self.first is None


def add_edge(graph, start, end):
    graph[start] = Node(end, graph[start])


def neighbors(graph, name):
    result = []
    current = graph[name]
    while current:
        result.append(current.value)
        current = current.next
    return sorted(result)


def read_buildfile(filename):
    durations = {}
    dependencies = {}
    source_files = {}
    undefined = []

    with open(filename, encoding="utf-8") as file:
        for line in file:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue

            target, right = line.split(":")
            deps_text, time_text = right.split("|")
            target = target.strip()
            durations[target] = int(time_text.strip())
            dependencies[target] = deps_text.split()

    graph = {name: None for name in durations}
    reverse = {name: None for name in durations}

    for target, deps in dependencies.items():
        source_files[target] = []
        for dep in deps:
            if dep in durations:
                add_edge(graph, target, dep)
                add_edge(reverse, dep, target)
            elif "." in dep or "/" in dep or "\\" in dep:
                source_files[target].append(dep)
            else:
                undefined.append((target, dep))

    return durations, dependencies, source_files, graph, reverse, undefined


def kahn_sort(durations, graph, reverse):
    degree = {}
    queue = Queue()

    for name in durations:
        degree[name] = len(neighbors(graph, name))
        if degree[name] == 0:
            queue.put_sorted(name)

    order = []
    while not queue.empty():
        name = queue.get()
        order.append(name)
        for child in neighbors(reverse, name):
            degree[child] -= 1
            if degree[child] == 0:
                queue.put_sorted(child)

    if len(order) != len(durations):
        return None
    return order


def dfs_sort(durations, graph):
    color = {name: 0 for name in durations}
    order = []
    path = []
    cycle = []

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

    for name in sorted(durations):
        if color[name] == 0 and not visit(name):
            return None, cycle

    return order, cycle


def build_layers(order, reverse):
    level = {name: 0 for name in order}

    for name in order:
        for child in neighbors(reverse, name):
            level[child] = max(level[child], level[name] + 1)

    result = [[] for _ in range(max(level.values(), default=-1) + 1)]
    for name in sorted(order):
        result[level[name]].append(name)
    return result


def critical_path(order, durations, graph):
    best = {}
    parent = {}

    for name in order:
        best[name] = durations[name]
        parent[name] = None
        for dep in neighbors(graph, name):
            value = best[dep] + durations[name]
            if value > best[name]:
                best[name] = value
                parent[name] = dep

    end = max(sorted(order), key=lambda name: best[name])
    path = []
    while end is not None:
        path.append(end)
        end = parent[end]
    path.reverse()
    return path, best[path[-1]]


def find_why(start, end, graph):
    if start not in graph or end not in graph:
        return []

    queue = Queue()
    queue.put(start)
    parent = {start: None}

    while not queue.empty():
        name = queue.get()
        if name == end:
            break
        for dep in neighbors(graph, name):
            if dep not in parent:
                parent[dep] = name
                queue.put(dep)

    if end not in parent:
        return []

    path = []
    current = end
    while current is not None:
        path.append(current)
        current = parent[current]
    return list(reversed(path))


def reverse_dependencies(start, reverse):
    if start not in reverse:
        return []

    queue = Queue()
    queue.put(start)
    found = {start: True}
    result = []

    while not queue.empty():
        name = queue.get()
        for child in neighbors(reverse, name):
            if child not in found:
                found[child] = True
                result.append(child)
                queue.put(child)
    return sorted(result)


def incremental_build(changed_file, order, source_files, reverse):
    queue = Queue()
    affected = {}

    for target, files in source_files.items():
        if changed_file in files:
            affected[target] = True
            queue.put(target)

    while not queue.empty():
        name = queue.get()
        for child in neighbors(reverse, name):
            if child not in affected:
                affected[child] = True
                queue.put(child)

    return [name for name in order if name in affected]


def show_graph(durations, source_files, reverse, path):
    critical_nodes = set(path)
    critical_edges = set(zip(path, path[1:]))
    graph = Digraph("dependency_graph", format="png")
    graph.attr(rankdir="LR")

    for name in sorted(durations):
        color = "red" if name in critical_nodes else "lightblue"
        graph.node(name, label=f"{name} ({durations[name]})", style="filled", fillcolor=color)

    for target, files in source_files.items():
        for filename in files:
            graph.node(filename, shape="note", style="filled", fillcolor="lightyellow")
            graph.edge(filename, target, style="dashed", color="gray")

    for prerequisite in sorted(reverse):
        for target in neighbors(reverse, prerequisite):
            color = "red" if (prerequisite, target) in critical_edges else "black"
            width = "2.5" if color == "red" else "1"
            graph.edge(prerequisite, target, color=color, penwidth=width)

    graph.view(cleanup=True)


def main():
    durations, dependencies, source_files, graph, reverse, undefined = read_buildfile("Buildfile")

    print("\n--- برنامه ساخت پروژه ---")

    if undefined:
        print("وابستگی تعریف نشده:")
        for target, dep in undefined:
            print(target, "به", dep, "وابسته است؛ اما", dep, "تعریف نشده است.")
        return

    order = kahn_sort(durations, graph, reverse)
    dfs_order, cycle = dfs_sort(durations, graph)

    if order is None:
        print("خطا: در گراف وابستگی دور وجود دارد:")
        print(" -> ".join(cycle))
        return

    print("ترتیب ساخت با الگوریتم کان:")
    print(" -> ".join(order))

    print("\nترتیب ساخت با الگوریتم DFS:")
    print(" -> ".join(dfs_order))

    print("\nلایه های ساخت:")
    for layer in build_layers(order, reverse):
        print(layer)

    path, total_time = critical_path(order, durations, graph)
    print("\nمسیر بحرانی:")
    print(" -> ".join(path))
    print("زمان کل ساخت:", total_time)

    print("\nچرا app به utils وابسته است؟")
    print(" -> ".join(find_why("app", "utils", graph)))

    print("\nهدف های وابسته به utils:")
    print(", ".join(reverse_dependencies("utils", reverse)))

    print("\nساخت دوباره پس از تغییر src/ui.c:")
    print(", ".join(incremental_build("src/ui.c", order, source_files, reverse)))

    print("\nگراف وابستگی باز می شود؛ مسیر بحرانی با رنگ قرمز مشخص شده است.")
    show_graph(durations, source_files, reverse, path)


if __name__ == "__main__":
    main()
