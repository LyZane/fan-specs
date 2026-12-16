#!/usr/bin/env python3

import os
import sys
from pathlib import Path

FORBIDDEN_SUFFIXES = frozenset({".doc", ".docx", ".psd", ".psb"})
TEXT_SUFFIXES = frozenset({".css", ".html", ".js", ".json", ".svg", ".txt", ".xml"})
FORBIDDEN_TEXT = ("file://", "/Users/", "source-manifest.local.json")
MAX_FILE_SIZE = 100 * 1024 * 1024


def check_public_files(root: Path) -> list:
    errors = []
    file_count = 0
    index_path = root / "index.html"
    if not index_path.is_file():
        errors.append("缺少公开首页 index.html")

    for current_root, directory_names, file_names in os.walk(root, topdown=True, followlinks=False):
        current = Path(current_root)
        retained_directories = []
        for name in sorted(directory_names):
            path = current / name
            if name == ".git":
                continue
            if path.is_symlink():
                errors.append(f"公开仓库不得包含符号链接：{path.relative_to(root).as_posix()}")
            else:
                retained_directories.append(name)
        directory_names[:] = retained_directories

        for name in sorted(file_names):
            path = current / name
            relative = path.relative_to(root).as_posix()
            if path.is_symlink():
                errors.append(f"公开仓库不得包含符号链接：{relative}")
                continue
            if not path.is_file():
                errors.append(f"公开仓库只接受普通文件：{relative}")
                continue
            file_count += 1
            if path.suffix.lower() in FORBIDDEN_SUFFIXES:
                errors.append(f"禁止公开的文件类型：{relative}")
            if name.endswith(".local.json") or name.startswith("archive-plan"):
                errors.append(f"禁止公开的本地状态文件：{relative}")
            if path.stat().st_size >= MAX_FILE_SIZE:
                errors.append(f"文件达到或超过 GitHub 100 MiB 上限：{relative}")
            if path.suffix.lower() in TEXT_SUFFIXES:
                try:
                    content = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    errors.append(f"网页文本必须使用 UTF-8：{relative}")
                    continue
                for marker in FORBIDDEN_TEXT:
                    if marker in content:
                        errors.append(f"文件包含本机路径或本地清单标记 {marker!r}：{relative}")

    if not errors:
        print(f"公开文件检查通过：{file_count} 个文件。")
    return errors


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        print(f"检查目录不存在：{root}", file=sys.stderr)
        return 2
    errors = check_public_files(root)
    for error in errors:
        print(f"错误：{error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
