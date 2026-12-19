"""Map file paths to languages and top-level directories. Paths only, never contents."""
from __future__ import annotations

import posixpath

EXT_TO_LANG: dict[str, str] = {
    "py": "Python", "pyi": "Python", "pyx": "Cython",
    "rs": "Rust",
    "cu": "CUDA", "cuh": "CUDA",
    "cpp": "C++", "cc": "C++", "cxx": "C++", "h": "C++", "hpp": "C++", "hh": "C++", "inl": "C++", "mm": "Objective-C++",
    "c": "C",
    "ts": "TypeScript", "tsx": "TypeScript", "mts": "TypeScript",
    "js": "JavaScript", "jsx": "JavaScript", "mjs": "JavaScript", "cjs": "JavaScript",
    "md": "Docs", "rst": "Docs", "mdx": "Docs",
    "yml": "Config", "yaml": "Config", "toml": "Config", "json": "Config", "ini": "Config", "cfg": "Config",
    "sh": "Shell", "bash": "Shell", "zsh": "Shell", "bat": "Shell", "ps1": "Shell",
    "go": "Go", "java": "Java", "kt": "Kotlin", "swift": "Swift", "rb": "Ruby", "php": "PHP",
    "scala": "Scala", "cs": "C#", "m": "Objective-C", "lua": "Lua", "jl": "Julia", "r": "R",
    "html": "Web", "css": "Web", "scss": "Web", "svelte": "Web", "vue": "Web",
    "proto": "Protobuf", "cmake": "CMake", "mk": "Make",
    "sql": "SQL", "metal": "Metal", "glsl": "Shaders", "hlsl": "Shaders", "wgsl": "Shaders",
    "tf": "Terraform", "dockerfile": "Docker",
    "ipynb": "Notebooks", "zig": "Zig", "ex": "Elixir", "exs": "Elixir", "erl": "Erlang", "hs": "Haskell",
    "ptx": "CUDA", "triton": "Python",
}
NAME_TO_LANG: dict[str, str] = {
    "cmakelists.txt": "CMake", "makefile": "Make", "dockerfile": "Docker", "justfile": "Make",
    "containerfile": "Docker",
    "build": "Bazel", "workspace": "Bazel", "build.bazel": "Bazel", "workspace.bazel": "Bazel",
}


def language_of(path: str) -> str | None:
    base = posixpath.basename(path)
    lower = base.lower()
    if lower in NAME_TO_LANG:
        return NAME_TO_LANG[lower]
    if lower.startswith("dockerfile"):
        return "Docker"
    if lower.endswith(".bzl"):
        return "Bazel"
    if "." not in lower:
        return None
    ext = lower.rsplit(".", 1)[1]
    return EXT_TO_LANG.get(ext)


def top_dir(path: str, depth: int = 1) -> str:
    parts = [p for p in path.split("/") if p]
    if len(parts) <= 1:
        return "(root)"
    return "/".join(parts[: min(depth, len(parts) - 1)])
