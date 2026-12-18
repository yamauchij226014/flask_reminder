from pathlib import Path

EXCLUDE = {".git", ".venv", "venv", "__pycache__", ".idea", "node_modules"}

def print_tree(path: Path, prefix: str = ""):
    items = sorted(
        (p for p in path.iterdir() if p.name not in EXCLUDE),
        key=lambda p: (p.is_file(), p.name.lower()),
    )
    for i, item in enumerate(items):
        last = i == len(items) - 1
        print(prefix + ("└── " if last else "├── ") + item.name)
        if item.is_dir():
            print_tree(item, prefix + ("    " if last else "│   "))

root = Path("..")
print(root.resolve().name)
print_tree(root)