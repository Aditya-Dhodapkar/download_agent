#!/usr/bin/env python3
"""
Example script showing how to use the Downloads Cleanup Agent programmatically.
"""

from cleanup_agent import DownloadsCleanupAgent
from rich.console import Console

def main():
    console = Console()
    
    console.print("🧹 Downloads Cleanup Agent - Example Usage", style="blue bold")
    
    # Create agent in dry-run mode for safe testing
    agent = DownloadsCleanupAgent(dry_run=True)
    
    # Run cleanup for files from the last 7 days
    results = agent.run_cleanup("last 7 days")
    
    # Print results summary
    console.print(f"""
📊 Results Summary:
- Files scanned: {results['files_scanned']}
- Duplicates found: {results['duplicates_found']}
- Files flagged: {results['files_flagged']}
- Duration: {results['duration_seconds']:.2f} seconds
    """)

if __name__ == "__main__":
    main()