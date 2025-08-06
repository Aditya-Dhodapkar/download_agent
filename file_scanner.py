import os
import hashlib
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Set
import logging

class FileScanner:
    def __init__(self, target_directory: str = None):
        self.target_directory = Path(target_directory) if target_directory else Path.home() / "Downloads"
        self.logger = logging.getLogger(__name__)
    
    def scan_files_in_timeframe(self, cutoff_date: datetime) -> List[Dict[str, Any]]:
        """
        Scan files in the target directory that were modified after the cutoff date.
        """
        if not self.target_directory.exists():
            self.logger.warning(f"Directory {self.target_directory} does not exist")
            return []
        
        files_metadata = []
        
        try:
            for file_path in self.target_directory.iterdir():
                if file_path.is_file():
                    try:
                        # Get file stats
                        stat = file_path.stat()
                        modified_date = datetime.fromtimestamp(stat.st_mtime)
                        created_date = datetime.fromtimestamp(stat.st_ctime)
                        
                        # Check if file is within our timeframe (using the more recent of modified/created)
                        relevant_date = max(modified_date, created_date)
                        
                        if relevant_date >= cutoff_date:
                            file_metadata = {
                                "path": file_path,
                                "name": file_path.name,
                                "extension": file_path.suffix.lower(),
                                "size": stat.st_size,
                                "modified_date": modified_date,
                                "created_date": created_date,
                                "hash": None,  # Will be computed later
                                "is_duplicate": False,
                                "duplicate_group": None
                            }
                            files_metadata.append(file_metadata)
                    
                    except (OSError, PermissionError) as e:
                        self.logger.warning(f"Could not access file {file_path}: {e}")
                        continue
        
        except PermissionError as e:
            self.logger.error(f"Permission denied accessing directory {self.target_directory}: {e}")
            return []
        
        return files_metadata
    
    def compute_file_hash(self, file_path: Path, algorithm: str = "sha256") -> str:
        """
        Compute hash of a file for duplicate detection.
        """
        hash_func = hashlib.sha256() if algorithm == "sha256" else hashlib.md5()
        
        try:
            with open(file_path, 'rb') as f:
                # Read file in chunks to handle large files
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        
        except (OSError, PermissionError) as e:
            self.logger.warning(f"Could not hash file {file_path}: {e}")
            return ""
    
    def detect_duplicates(self, files_metadata: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Detect duplicate files by computing and comparing hashes.
        """
        hash_to_files = {}
        
        # Compute hashes and group files
        for file_info in files_metadata:
            if file_info["size"] > 0:  # Skip empty files
                file_hash = self.compute_file_hash(file_info["path"])
                file_info["hash"] = file_hash
                
                if file_hash:
                    if file_hash not in hash_to_files:
                        hash_to_files[file_hash] = []
                    hash_to_files[file_hash].append(file_info)
        
        # Mark duplicates
        duplicate_group_id = 0
        for file_hash, file_list in hash_to_files.items():
            if len(file_list) > 1:
                # Sort by name to keep the "original" (usually shortest/simplest name)
                file_list.sort(key=lambda x: (len(x["name"]), x["name"]))
                
                for i, file_info in enumerate(file_list):
                    file_info["is_duplicate"] = i > 0  # First file is considered original
                    file_info["duplicate_group"] = duplicate_group_id
                
                duplicate_group_id += 1
        
        return files_metadata
    
    def get_directory_info(self) -> Dict[str, Any]:
        """
        Get basic information about the target directory.
        """
        if not self.target_directory.exists():
            return {"exists": False, "total_files": 0, "total_size": 0}
        
        total_files = 0
        total_size = 0
        
        try:
            for file_path in self.target_directory.iterdir():
                if file_path.is_file():
                    total_files += 1
                    try:
                        total_size += file_path.stat().st_size
                    except (OSError, PermissionError):
                        continue
        
        except PermissionError:
            return {"exists": True, "total_files": 0, "total_size": 0, "error": "Permission denied"}
        
        return {
            "exists": True,
            "total_files": total_files,
            "total_size": total_size,
            "path": str(self.target_directory)
        } 