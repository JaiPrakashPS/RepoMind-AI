import os
import sys

# Ensure the root directory is on the path so we can import utils
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from utils.repo_loader import RepoLoader
from utils.parser import CodeParser
from utils.embedder import LocalEmbedder
from utils.vector_store import VectorStoreManager

def main():
    print("=== Testing RepoMind AI Local Pipeline ===")
    
    mock_repo_path = os.path.abspath("repositories/mock_project")
    if not os.path.exists(mock_repo_path):
        print("Mock project directory not found!")
        sys.exit(1)
        
    print(f"\n[1] Loading local mock repository path: {mock_repo_path}")
    loader = RepoLoader()
    try:
        repo_path = loader.load_from_local_path(mock_repo_path)
        print(f"    [OK] Successfully loaded: {repo_path}")
    except Exception as e:
        print(f"    [ERROR] Failed to load path: {e}")
        sys.exit(1)
    
    print("\n[2] Scanning codebase and identifying tech stack...")
    parser = CodeParser()
    stats, files = parser.scan_repository(repo_path)
    print(f"    [OK] Files Scanned: {stats['total_files']} files")
    print(f"    [OK] File extensions distribution: {stats['extensions']}")
    print(f"    [OK] Indexable source files ({len(files)}):")
    for f in files:
        print(f"      - {os.path.relpath(f, repo_path)}")
        
    tech = parser.detect_dependencies(repo_path)
    print(f"    [OK] Auto-Detected Technologies: {tech}")
    
    print("\n[3] Generating visual directory tree structure...")
    tree = parser.generate_directory_tree(repo_path)
    
    # Safe terminal print replacing beautiful unicode drawing characters with ASCII
    safe_tree = tree.replace("├──", "|--").replace("└──", "+--").replace("│", "|")
    print(f"--- Tree Output ---\n{safe_tree}\n-------------------")
    
    print("\n[4] Chunking source files...")
    all_chunks = []
    for file in files:
        file_chunks = parser.chunk_file(file, repo_path)
        all_chunks.extend(file_chunks)
    print(f"    [OK] Split code files into {len(all_chunks)} semantic chunks.")
    if all_chunks:
        print(f"    [OK] Sample Chunk Metadata: {all_chunks[0]['metadata']}")
        
    print("\n[5] Initializing lazy local embedder...")
    embedder = LocalEmbedder()
    # Trigger lazy loading to download/verify SentenceTransformers model locally
    print("    Initializing SentenceTransformer model 'all-MiniLM-L6-v2' (lazy download)...")
    _ = embedder.model
    print("    [OK] Model loaded successfully!")
    
    print("\n[6] Connecting and indexing in ChromaDB...")
    vs_manager = VectorStoreManager()
    col_name = vs_manager.index_repository(
        repo_name="mock_project",
        chunks=all_chunks,
        embedder=embedder,
        progress_callback=lambda msg: print(f"      [ChromaDB] {msg}")
    )
    print(f"    [OK] Collection created and fully indexed: '{col_name}'")
    
    print("\n[7] Running semantic search retrieval check...")
    test_queries = [
        "Where is Express server initialized and database hook?",
        "Where is JWT authenticateToken validation middleware?"
    ]
    
    for q in test_queries:
        print(f"    Querying: '{q}'")
        results = vs_manager.similarity_search(col_name, q, embedder, n_results=2)
        print(f"      [OK] Retrieved {len(results)} matches:")
        for idx, res in enumerate(results):
            meta = res["metadata"]
            sim = res["similarity"]
            snippet = res["text"].strip().replace("\n", " ")[:80] + "..."
            print(f"        [{idx+1}] File: {meta['source']} (Lines {meta['start_line']}-{meta['end_line']}) | Sim: {sim*100:.1f}%")
            print(f"            Code snippet: {snippet}")
            
    print("\n=== End-to-End Pipeline Test Passed! ===")

if __name__ == "__main__":
    main()
