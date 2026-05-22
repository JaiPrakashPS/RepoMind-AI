import os
import zipfile
import shutil
import hashlib
import urllib.parse
import git

class RepoLoader:
    def __init__(self, base_dir="repositories"):
        self.base_dir = os.path.abspath(base_dir)
        self.cloned_dir = os.path.join(self.base_dir, "cloned")
        self.extracted_dir = os.path.join(self.base_dir, "extracted")
        
        # Ensure directories exist
        os.makedirs(self.cloned_dir, exist_ok=True)
        os.makedirs(self.extracted_dir, exist_ok=True)

    def _get_hash(self, text: str) -> str:
        """Generate a short hash for directory naming."""
        return hashlib.md5(text.encode("utf-8")).hexdigest()[:10]

    def load_from_github(self, url: str, progress_callback=None) -> str:
        """
        Clones a public GitHub repository.
        Returns the absolute path to the cloned repository.
        """
        url = url.strip()
        if not url.endswith(".git") and "github.com" in url:
            # Clean up the URL just in case
            parts = url.split("?")
            url = parts[0]
            if not url.endswith(".git"):
                url += ".git"

        # Generate a folder name based on URL
        parsed = urllib.parse.urlparse(url)
        repo_name = parsed.path.strip("/").replace(".git", "").replace("/", "_")
        if not repo_name:
            repo_name = "github_repo_" + self._get_hash(url)
            
        dest_path = os.path.join(self.cloned_dir, repo_name)
        
        if os.path.exists(dest_path):
            # If it already exists, let's return it (or pull/update, but returning is faster and safer for our RAG)
            return dest_path
        
        if progress_callback:
            progress_callback("Cloning repository (shallow clone)...")
            
        try:
            # Shallow clone for maximum speed
            git.Repo.clone_from(url, dest_path, depth=1)
            return dest_path
        except Exception as e:
            # Clean up destination path if it failed midway
            if os.path.exists(dest_path):
                shutil.rmtree(dest_path, ignore_errors=True)
            raise ValueError(f"Failed to clone GitHub repository: {str(e)}")

    def load_from_zip(self, zip_file_path: str, progress_callback=None) -> str:
        """
        Extracts a ZIP repository.
        Returns the absolute path to the extracted directory.
        """
        if not os.path.exists(zip_file_path):
            raise FileNotFoundError(f"ZIP file not found at {zip_file_path}")
            
        filename = os.path.basename(zip_file_path)
        folder_name = filename.replace(".zip", "").replace(" ", "_") + "_" + self._get_hash(zip_file_path)
        dest_path = os.path.join(self.extracted_dir, folder_name)
        
        if os.path.exists(dest_path):
            return dest_path
            
        os.makedirs(dest_path, exist_ok=True)
        
        if progress_callback:
            progress_callback("Extracting ZIP file...")
            
        try:
            with zipfile.ZipFile(zip_file_path, "r") as zip_ref:
                zip_ref.extractall(dest_path)
            
            # Check if there is a single top-level folder inside (very common in ZIP downloads)
            # If so, return that inner directory to avoid an extra layer of nesting
            contents = os.listdir(dest_path)
            if len(contents) == 1:
                inner_path = os.path.join(dest_path, contents[0])
                if os.path.isdir(inner_path):
                    return inner_path
                    
            return dest_path
        except Exception as e:
            if os.path.exists(dest_path):
                shutil.rmtree(dest_path, ignore_errors=True)
            raise ValueError(f"Failed to extract ZIP: {str(e)}")

    def load_from_local_path(self, local_path: str) -> str:
        """
        Validates a local directory path.
        Returns the absolute path if valid.
        """
        local_path = os.path.abspath(local_path.strip())
        if not os.path.exists(local_path):
            raise FileNotFoundError(f"Local directory path does not exist: {local_path}")
        if not os.path.isdir(local_path):
            raise ValueError(f"Path is a file, not a directory: {local_path}")
        return local_path
