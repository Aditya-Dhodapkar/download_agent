#!/usr/bin/env python3
"""
Intelligent Downloads Folder Cleanup Agent

A Python-based agent that uses GPT-4 to intelligently clean up macOS Downloads folders
by detecting duplicates and identifying likely useless files based on context.
"""

import click
from pathlib import Path
from rich.console import Console
from cleanup_agent import DownloadsCleanupAgent

console = Console()

@click.command()
@click.option(
    '--time-range', '-t',
    prompt='Enter time range (e.g., "last 2 days", "since March 2024")',
    help='Natural language time range to scan files'
)
@click.option(
    '--directory', '-d',
    default=None,
    help='Custom directory to scan (default: ~/Downloads)'
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='Show what would be deleted without actually deleting files'
)
@click.option(
    '--notify',
    is_flag=True,
    help='Send macOS notification when complete'
)
def main(time_range: str, directory: str, dry_run: bool, notify: bool):
    """
    Intelligent Downloads Folder Cleanup Agent
    
    Uses GPT-4 to parse time ranges and classify files for smart cleanup.
    """
    
    # Display banner
    console.print("""
╔══════════════════════════════════════════════════════════════╗
║                🧹 Downloads Cleanup Agent 🧹                 ║
╚══════════════════════════════════════════════════════════════╝
    """, style="blue bold")
    
    if dry_run:
        console.print("🏃 Running in DRY RUN mode - no files will be deleted", style="yellow bold")
    
    # Validate directory if provided
    if directory:
        dir_path = Path(directory).expanduser()
        if not dir_path.exists():
            console.print(f"❌ Directory does not exist: {directory}", style="red")
            return
        if not dir_path.is_dir():
            console.print(f"❌ Path is not a directory: {directory}", style="red")
            return
        console.print(f"📁 Target directory: {dir_path}")
    else:
        console.print("📁 Target directory: ~/Downloads")
    
    try:
        # Create and run the cleanup agent
        agent = DownloadsCleanupAgent(target_directory=directory, dry_run=dry_run)
        results = agent.run_cleanup(time_range)
        
        # Send notification if requested
        if notify and not results.get("errors"):
            files_deleted = results.get("files_deleted", 0)
            space_freed = results.get("space_freed_mb", 0)
            
            if files_deleted > 0:
                message = f"Deleted {files_deleted} files, freed {space_freed:.1f} MB"
            else:
                message = "Scan complete - no files deleted"
            
            agent.send_macos_notification("Downloads Cleanup Complete", message)
        
        # Display final summary
        if results.get("errors"):
            console.print("⚠️  Cleanup completed with errors. Check the log file for details.", style="red")
        elif results.get("files_deleted", 0) > 0:
            console.print("✅ Cleanup completed successfully!", style="green bold")
        else:
            console.print("✅ Scan completed - no action needed!", style="green bold")
    
    except KeyboardInterrupt:
        console.print("\n❌ Cleanup cancelled by user", style="red")
    except Exception as e:
        console.print(f"❌ Unexpected error: {str(e)}", style="red")
        console.print("Check cleanup_agent.log for details")

if __name__ == "__main__":
    main() 