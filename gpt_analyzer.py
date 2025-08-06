import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class GPTAnalyzer:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables. Please check your .env file.")
        self.client = OpenAI(api_key=api_key)
    
    def parse_time_range(self, natural_language_input: str) -> Optional[datetime]:
        """
        Parse natural language time input and return a datetime object representing the cutoff date.
        """
        prompt = f"""
        Convert the following natural language time range into a Python datetime calculation.
        Current date/time is: {datetime.now().isoformat()}
        
        User input: "{natural_language_input}"
        
        You must respond with ONLY a valid JSON object in this exact format (no additional text):
        {{
            "cutoff_date": "YYYY-MM-DD HH:MM:SS",
            "description": "human readable description of the time range"
        }}
        
        Examples:
        - "Last 2 days" -> cutoff would be 2 days ago from now
        - "Last 3 months" -> cutoff would be 3 months ago from now  
        - "Since March 2024" -> cutoff would be March 1, 2024
        - "This week" -> cutoff would be beginning of current week
        - "in the last 1 month" -> cutoff would be 1 month ago from now
        
        If the input is unclear or invalid, set cutoff_date to null.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            
            response_content = response.choices[0].message.content.strip()
            
            # Debug: print what GPT returned (commented out for cleaner output)
            # print(f"GPT Response: {response_content}")
            
            # Try to extract JSON from the response if it's wrapped in markdown
            if "```json" in response_content:
                start = response_content.find("```json") + 7
                end = response_content.find("```", start)
                response_content = response_content[start:end].strip()
            elif "```" in response_content:
                start = response_content.find("```") + 3
                end = response_content.find("```", start)
                response_content = response_content[start:end].strip()
            
            result = json.loads(response_content)
            if result.get("cutoff_date"):
                return datetime.fromisoformat(result["cutoff_date"])
            return None
            
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Raw response: {response.choices[0].message.content}")
            return None
        except Exception as e:
            print(f"Error parsing time range: {e}")
            return None
    
    def classify_files(self, file_metadata: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Use GPT to classify files as likely useless or worth keeping.
        """
        if not file_metadata:
            return {"useless_files": [], "reasoning": {}}
        
        # Prepare file data for GPT
        files_summary = []
        for file_info in file_metadata:
            files_summary.append({
                "filename": file_info["name"],
                "extension": file_info["extension"],
                "size_mb": round(file_info["size"] / (1024 * 1024), 2),
                "modified_date": file_info["modified_date"].strftime("%Y-%m-%d %H:%M:%S"),
                "is_duplicate": file_info.get("is_duplicate", False),
                "duplicate_group": file_info.get("duplicate_group", None)
            })
        
        prompt = f"""
        You are an intelligent file cleanup assistant for a student's macOS Downloads folder.
        
        Analyze the following files and determine which ones are likely safe to delete.
        Consider these factors:
        - Duplicate files (especially numbered copies like "file (1).pdf")
        - Old installer files (.dmg, .pkg that are likely already installed)
        - Temporary/cache files
        - Very old lecture materials or assignments (context: current date is {datetime.now().strftime("%Y-%m-%d")})
        - Files with "final", "copy", "old" in names that might be outdated versions
        
        File list:
        {json.dumps(files_summary, indent=2)}
        
        Respond with ONLY a JSON object in this format:
        {{
            "useless_files": [
                {{
                    "filename": "exact_filename_here",
                    "reason": "brief reason why it's likely useless"
                }}
            ],
            "summary": {{
                "total_files": {len(files_summary)},
                "flagged_for_deletion": "number_of_files_flagged",
                "potential_space_saved_mb": "estimated_MB_that_could_be_freed"
            }}
        }}
        
        Be conservative - only flag files you're confident are safe to delete.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            print(f"Error classifying files: {e}")
            return {"useless_files": [], "summary": {"total_files": len(file_metadata), "flagged_for_deletion": 0}} 