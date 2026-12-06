import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

@dataclass
class CodeChunkData:
    path: str
    line: int
    end_line: int
    chunk_type: str # function, class, block
    chunk_name: Optional[str]
    content: str

def chunk_python(file_path: Path, root: Path, content: str) -> List[CodeChunkData]:
    rel_path = str(file_path.relative_to(root))
    lines = content.splitlines()
    chunks: List[CodeChunkData] = []

    try:
        tree = ast.parse(content, filename=rel_path)
    except SyntaxError:
        return chunk_generic(file_path, root, content)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = node.lineno
            end = node.end_lineno or start
            chunk_content = "\n".join(lines[start-1:end])
            chunks.append(CodeChunkData(
                path=rel_path,
                line=start,
                end_line=end,
                chunk_type="function",
                chunk_name=node.name,
                content=chunk_content
            ))
        elif isinstance(node, ast.ClassDef):
            start = node.lineno
            end = node.end_lineno or start
            chunk_content = "\n".join(lines[start-1:end])
            chunks.append(CodeChunkData(
                path=rel_path,
                line=start,
                end_line=end,
                chunk_type="class",
                chunk_name=node.name,
                content=chunk_content
            ))

    # If no top-level functions or classes (e.g. script), fallback to sliding chunks
    if not chunks:
        return chunk_generic(file_path, root, content)
    return chunks

def chunk_generic(file_path: Path, root: Path, content: str, window_size: int = 50, step: int = 40) -> List[CodeChunkData]:
    rel_path = str(file_path.relative_to(root))
    lines = content.splitlines()
    if not lines:
        return []

    chunks: List[CodeChunkData] = []
    for i in range(0, len(lines), step):
        slice_lines = lines[i:i + window_size]
        if not slice_lines:
            break
        chunk_content = "\n".join(slice_lines)
        chunks.append(CodeChunkData(
            path=rel_path,
            line=i + 1,
            end_line=i + len(slice_lines),
            chunk_type="block",
            chunk_name=None,
            content=chunk_content
        ))
    return chunks

def chunk_code_file(file_path: Path, root: Path, content: str) -> List[CodeChunkData]:
    if file_path.suffix.lower() == ".py":
        return chunk_python(file_path, root, content)
    return chunk_generic(file_path, root, content)
