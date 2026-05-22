import os
import re
import json

class CodeParser:
    def __init__(self):
        # Folder names to ignore completely
        self.ignored_dirs = {
            ".git", "node_modules", "venv", ".venv", "env", "__pycache__", 
            "dist", "build", "target", ".idea", ".vscode", "bin", "obj", 
            ".pytest_cache", ".chroma", "chroma_db", "repositories"
        }
        
        # File extensions we want to index
        self.supported_extensions = {
            ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".h", 
            ".json", ".md", ".yaml", ".yml", ".html", ".css", ".go", ".rs",
            ".sh", ".bat", ".ini", ".conf", ".sql", ".properties"
        }

    def is_ignored(self, path: str, root_path: str) -> bool:
        """Check if a file or directory path should be ignored."""
        rel_path = os.path.relpath(path, root_path)
        parts = rel_path.split(os.sep)
        
        # If any part of the path is in the ignored list
        for part in parts:
            if part in self.ignored_dirs:
                return True
                
        # Also ignore hidden files/folders (except .github, etc., if we want to parse workflows, but standard hidden files like .DS_Store are ignored)
        filename = os.path.basename(path)
        if filename.startswith(".") and filename not in {".github", ".gitignore"}:
            return True
            
        return False

    def scan_repository(self, root_path: str):
        """
        Scans the repository to count files, languages, and gather structural info.
        Returns statistics, visual tree, and a list of indexable file paths.
        """
        root_path = os.path.abspath(root_path)
        indexable_files = []
        stats = {
            "total_files": 0,
            "extensions": {},
            "total_lines": 0,
            "total_size_bytes": 0
        }
        
        for root, dirs, files in os.walk(root_path):
            # Prune directory search to avoid walking down ignored directories
            dirs[:] = [d for d in dirs if d not in self.ignored_dirs and not d.startswith(".")]
            
            for file in files:
                full_path = os.path.join(root, file)
                if self.is_ignored(full_path, root_path):
                    continue
                    
                stats["total_files"] += 1
                _, ext = os.path.splitext(file)
                ext = ext.lower()
                
                # Update stats
                stats["extensions"][ext] = stats["extensions"].get(ext, 0) + 1
                
                try:
                    file_size = os.path.getsize(full_path)
                    stats["total_size_bytes"] += file_size
                except OSError:
                    pass
                
                if ext in self.supported_extensions:
                    indexable_files.append(full_path)
                    
        # Sort files to keep order consistent
        indexable_files.sort()
        return stats, indexable_files

    def generate_directory_tree(self, root_path: str, max_depth: int = 4) -> str:
        """
        Generates a clean text directory tree representation of the codebase.
        """
        root_path = os.path.abspath(root_path)
        tree_lines = [os.path.basename(root_path) + "/"]
        
        def _build_tree(dir_path, indent=""):
            try:
                entries = sorted(os.listdir(dir_path))
            except Exception:
                return
                
            # Filter entries
            entries = [e for e in entries if e not in self.ignored_dirs and not e.startswith(".")]
            
            for i, entry in enumerate(entries):
                full_entry_path = os.path.join(dir_path, entry)
                is_last = (i == len(entries) - 1)
                connector = "└── " if is_last else "├── "
                
                if os.path.isdir(full_entry_path):
                    tree_lines.append(f"{indent}{connector}{entry}/")
                    # Recursive call if depth permits
                    depth = len(indent) // 4
                    if depth < max_depth - 1:
                        next_indent = indent + ("    " if is_last else "│   ")
                        _build_tree(full_entry_path, next_indent)
                else:
                    _, ext = os.path.splitext(entry)
                    if ext.lower() in self.supported_extensions:
                        tree_lines.append(f"{indent}{connector}{entry}")
                        
        _build_tree(root_path, "")
        return "\n".join(tree_lines)

    def detect_dependencies(self, root_path: str) -> list:
        """
        Scans setup files (package.json, requirements.txt, go.mod, Cargo.toml, build.gradle, pom.xml)
        to identify frameworks, libraries, databases, and general tech stack.
        """
        root_path = os.path.abspath(root_path)
        tech_found = set()
        
        # Dictionary of file signatures and keywords to match
        signatures = {
            "package.json": {
                "react": "React", "vue": "Vue.js", "angular": "Angular", "svelte": "Svelte",
                "next": "Next.js", "nuxt": "Nuxt.js", "express": "Express.js", "mongoose": "MongoDB/Mongoose",
                "sequelize": "SQL/Sequelize", "prisma": "Prisma ORM", "tailwindcss": "Tailwind CSS",
                "bootstrap": "Bootstrap", "typescript": "TypeScript", "redux": "Redux", "graphql": "GraphQL",
                "socket.io": "Socket.io", "jest": "Jest Testing", "vite": "Vite", "axios": "Axios"
            },
            "requirements.txt": {
                "django": "Django", "flask": "Flask", "fastapi": "FastAPI", "tornado": "Tornado",
                "sqlalchemy": "SQLAlchemy", "pymongo": "MongoDB/PyMongo", "pandas": "Pandas",
                "numpy": "NumPy", "tensorflow": "TensorFlow", "torch": "PyTorch", "scikit-learn": "Scikit-Learn",
                "streamlit": "Streamlit", "requests": "Requests", "celery": "Celery"
            },
            "pom.xml": {
                "spring-boot": "Spring Boot", "hibernate": "Hibernate ORM", "mybatis": "MyBatis",
                "mysql": "MySQL", "postgresql": "PostgreSQL", "lombok": "Lombok"
            },
            "go.mod": {
                "gin-gonic": "Gin Framework", "fiber": "Fiber Framework", "beego": "Beego",
                "gorm": "GORM ORM", "entgo": "Ent ORM"
            }
        }
        
        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in self.ignored_dirs and not d.startswith(".")]
            for file in files:
                if file in signatures:
                    full_path = os.path.join(root, file)
                    try:
                        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                        
                        # Match keywords
                        for keyword, name in signatures[file].items():
                            if keyword in content.lower():
                                tech_found.add(name)
                    except Exception:
                        pass
        
        # General file extension heuristics
        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in self.ignored_dirs and not d.startswith(".")]
            for file in files:
                _, ext = os.path.splitext(file)
                ext = ext.lower()
                if ext == ".py":
                    tech_found.add("Python")
                elif ext in {".js", ".jsx"}:
                    tech_found.add("JavaScript")
                elif ext in {".ts", ".tsx"}:
                    tech_found.add("TypeScript")
                elif ext == ".java":
                    tech_found.add("Java")
                elif ext in {".cpp", ".c", ".h"}:
                    tech_found.add("C/C++")
                elif ext == ".go":
                    tech_found.add("Go")
                elif ext == ".rs":
                    tech_found.add("Rust")
                elif ext == ".html":
                    tech_found.add("HTML5")
                elif ext == ".css":
                    tech_found.add("CSS3")
                    
        return sorted(list(tech_found))

    def chunk_file(self, file_path: str, root_path: str, chunk_size: int = 1200, chunk_overlap: int = 200) -> list:
        """
        Splits a code file into semantic chunks, tracking lines and file metadata.
        Returns a list of dicts: {"text": chunk_text, "metadata": {...}}
        """
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return []

        rel_path = os.path.relpath(file_path, root_path).replace("\\", "/")
        file_ext = os.path.splitext(file_path)[1].lower()
        
        # Combine lines and keep track of line index
        chunks = []
        current_chunk_lines = []
        current_chunk_size = 0
        start_line = 1
        
        for i, line in enumerate(lines):
            line_len = len(line)
            
            # If a single line is extremely long, split it or handle it
            if line_len > chunk_size:
                # Flush existing chunk
                if current_chunk_lines:
                    chunk_text = "".join(current_chunk_lines)
                    end_line = i
                    chunks.append({
                        "text": chunk_text,
                        "metadata": {
                            "source": rel_path,
                            "start_line": start_line,
                            "end_line": end_line,
                            "extension": file_ext
                        }
                    })
                    current_chunk_lines = []
                    current_chunk_size = 0
                
                # Output large line as single chunk
                chunks.append({
                    "text": line[:chunk_size],
                    "metadata": {
                        "source": rel_path,
                        "start_line": i + 1,
                        "end_line": i + 1,
                        "extension": file_ext
                    }
                })
                start_line = i + 2
                continue
                
            if current_chunk_size + line_len > chunk_size:
                # Save chunk
                chunk_text = "".join(current_chunk_lines)
                end_line = i
                chunks.append({
                    "text": chunk_text,
                    "metadata": {
                        "source": rel_path,
                        "start_line": start_line,
                        "end_line": end_line,
                        "extension": file_ext
                    }
                })
                
                # Retain overlap lines
                # Keep up to ~200 chars overlap from the end of the previous chunk
                overlap_size = 0
                overlap_lines = []
                for o_line in reversed(current_chunk_lines):
                    if overlap_size + len(o_line) < chunk_overlap:
                        overlap_lines.insert(0, o_line)
                        overlap_size += len(o_line)
                    else:
                        break
                
                start_line = max(1, i - len(overlap_lines) + 1)
                current_chunk_lines = overlap_lines + [line]
                current_chunk_size = overlap_size + line_len
            else:
                current_chunk_lines.append(line)
                current_chunk_size += line_len
                
        # Flush the final chunk
        if current_chunk_lines:
            chunk_text = "".join(current_chunk_lines)
            end_line = len(lines)
            chunks.append({
                "text": chunk_text,
                "metadata": {
                    "source": rel_path,
                    "start_line": start_line,
                    "end_line": end_line,
                    "extension": file_ext
                }
            })
            
        return chunks
