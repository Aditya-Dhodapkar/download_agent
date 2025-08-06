import os
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Confirm
from rich.text import Text

from file_scanner import FileScanner
from gpt_analyzer import GPTAnalyzer

class DownloadsCleanupAgent:
    def __init__(self, target_directory: str = None, dry_run: bool = False):
        self.console = Console()
        self.dry_run = dry_run
        self.scanner = FileScanner(target_directory)
        self.gpt_analyzer = GPTAnalyzer()
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging to file with timestamps."""
        log_file = Path("cleanup_agent.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file)
                # logging.StreamHandler()  # Commented out to reduce console output
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def run_cleanup(self, time_range_input: str) -> Dict[str, Any]:
        """
        Main method to run the cleanup process.
        """
        results = {
            "start_time": datetime.now(),
            "time_range_input": time_range_input,
            "files_scanned": 0,
            "duplicates_found": 0,
            "files_flagged": 0,
            "files_deleted": 0,
            "space_freed_mb": 0,
            "errors": []
        }
        
        try:
            # Step 1: Parse time range using GPT
            self.console.print(f"🧠 Parsing time range: '{time_range_input}'...")
            cutoff_date = self.gpt_analyzer.parse_time_range(time_range_input)
            
            if not cutoff_date:
                error_msg = f"Could not parse time range: {time_range_input}"
                self.console.print(f"❌ {error_msg}", style="red")
                results["errors"].append(error_msg)
                return results
            
            self.console.print(f"📅 Scanning files modified/created since: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Step 2: Scan files in timeframe
            self.console.print("🔍 Scanning Downloads folder...")
            files_metadata = self.scanner.scan_files_in_timeframe(cutoff_date)
            results["files_scanned"] = len(files_metadata)
            
            if not files_metadata:
                self.console.print("✅ No files found in the specified timeframe.", style="green")
                return results
            
            # Step 3: Detect duplicates
            self.console.print("🔗 Detecting duplicate files...")
            files_metadata = self.scanner.detect_duplicates(files_metadata)
            
            duplicates_count = sum(1 for f in files_metadata if f["is_duplicate"])
            results["duplicates_found"] = duplicates_count
            
            # Step 4: Use GPT to classify files
            self.console.print("🧠 Analyzing files with GPT...")
            gpt_results = self.gpt_analyzer.classify_files(files_metadata)
            
            # Step 5: Display results
            self._display_results(files_metadata, gpt_results, results)
            
            # Step 6: Confirm and delete (if not dry run)
            if gpt_results.get("useless_files"):
                deleted_files = self._handle_deletion(gpt_results["useless_files"], files_metadata)
                results["files_deleted"] = len(deleted_files)
                results["space_freed_mb"] = sum(f.get("size_mb", 0) for f in deleted_files)
            
        except Exception as e:
            error_msg = f"Unexpected error during cleanup: {str(e)}"
            self.console.print(f"❌ {error_msg}", style="red")
            results["errors"].append(error_msg)
            self.logger.error(error_msg, exc_info=True)
        
        finally:
            results["end_time"] = datetime.now()
            results["duration_seconds"] = (results["end_time"] - results["start_time"]).total_seconds()
            self._log_results(results)
        
        return results
    
    def _display_results(self, files_metadata: List[Dict], gpt_results: Dict, results: Dict):
        """Display scan results in a formatted way."""
        
        # Summary panel
        summary = gpt_results.get("summary", {})
        total_files = len(files_metadata)
        duplicates = sum(1 for f in files_metadata if f["is_duplicate"])
        flagged_files = len(gpt_results.get("useless_files", []))
        
        results["files_flagged"] = flagged_files
        
        summary_text = f"""
🗂  Found {total_files} files in timeframe
🔗 Detected {duplicates} duplicate files
🧠 Agent flagged {flagged_files} files as likely useless
💾 Potential space to free: {summary.get('potential_space_saved_mb', 'unknown')} MB
"""
        
        self.console.print(Panel(summary_text, title="📊 Scan Results", style="blue"))
        
        # Display flagged files
        if gpt_results.get("useless_files"):
            table = Table(title="🧹 Files Flagged for Deletion")
            table.add_column("Filename", style="cyan")
            table.add_column("Size (MB)", justify="right")
            table.add_column("Modified", style="dim")
            table.add_column("Reason", style="yellow")
            
            for flagged_file in gpt_results["useless_files"]:
                # Find the full metadata for this file
                file_meta = next((f for f in files_metadata if f["name"] == flagged_file["filename"]), None)
                if file_meta:
                    size_mb = round(file_meta["size"] / (1024 * 1024), 2)
                    modified = file_meta["modified_date"].strftime("%Y-%m-%d")
                    table.add_row(
                        flagged_file["filename"],
                        str(size_mb),
                        modified,
                        flagged_file["reason"]
                    )
            
            self.console.print(table)
        else:
            self.console.print("✅ No files flagged for deletion!", style="green")
    
    def _handle_deletion(self, flagged_files: List[Dict], files_metadata: List[Dict]) -> List[Dict]:
        """Handle the file deletion process with user confirmation."""
        deleted_files = []
        
        if self.dry_run:
            self.console.print("🏃 DRY RUN MODE: No files will be deleted", style="yellow")
            return deleted_files
        
        # Ask for confirmation
        if not Confirm.ask("🗑️  Delete these files?"):
            self.console.print("❌ Deletion cancelled by user", style="yellow")
            return deleted_files
        
        # Delete files
        for flagged_file in flagged_files:
            file_meta = next((f for f in files_metadata if f["name"] == flagged_file["filename"]), None)
            if file_meta:
                try:
                    file_path = file_meta["path"]
                    size_mb = round(file_meta["size"] / (1024 * 1024), 2)
                    
                    # Delete the file
                    os.remove(file_path)
                    
                    self.console.print(f"✅ Deleted: {flagged_file['filename']} ({size_mb} MB)", style="green")
                    deleted_files.append({**flagged_file, "size_mb": size_mb})
                    
                except Exception as e:
                    error_msg = f"Failed to delete {flagged_file['filename']}: {str(e)}"
                    self.console.print(f"❌ {error_msg}", style="red")
                    self.logger.error(error_msg)
        
        if deleted_files:
            total_freed = sum(f["size_mb"] for f in deleted_files)
            self.console.print(f"🎉 Successfully deleted {len(deleted_files)} files, freed {total_freed:.2f} MB", style="green bold")
        
        return deleted_files
    
    def _log_results(self, results: Dict):
        """Log the results of the cleanup operation."""
        self.logger.info(f"Cleanup completed: {results}")
    
    def send_macos_notification(self, title: str, message: str):
        """Send a macOS notification using osascript."""
        try:
            os.system(f'''
                osascript -e 'display notification "{message}" with title "{title}"'
            ''')
        except Exception as e:
            self.logger.warning(f"Could not send notification: {e}") 