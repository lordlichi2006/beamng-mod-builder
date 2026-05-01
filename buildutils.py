"""
Common utilities for my scripts
"""
from datetime import datetime
import json
import sys

BUILD_START = datetime.now()


class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def printh(outputText: str):
    """
    Format Header Messages
    
    Args:
        outputText (str): The text to display
    """
    if not len(outputText) % 2:
        outputText += " "


    barLength = 60
    spaceLength = int((barLength - len(outputText))/2)
    print(f"\n{bcolors.HEADER}{bcolors.BOLD}┌{'─' * (barLength - 2)}┐")
    print(f"│{' ' * spaceLength}{outputText}{' ' * (spaceLength - 1)}│")
    print(f"└{'─' * (barLength - 2)}┘{bcolors.ENDC}\n")

def printf(outputText:str,type ="INFO"):
    """
    Format Log Messages
    
    Args:
        outputText (str): The text to display
        type (str, optional): log Type - "INFO", "WARNING", "ERROR", or "SUCCESS"

    """
    
    color = bcolors.ENDC
    match type.upper():
        case "WARN":
            color = bcolors.WARNING
        case "ERROR":
            color = bcolors.FAIL
        case "SUCCESS": 
            color = bcolors.OKGREEN
        case "DEBUG":
            color = bcolors.OKBLUE


    formattedText = f"{bcolors.HEADER} {elapsedTime()} │ {color}{bcolors.BOLD}[{type.capitalize()}]{color} {outputText} {bcolors.ENDC}"

    print(formattedText)

def elapsedTime():
    elapsed = datetime.now() - BUILD_START
    seconds = elapsed.total_seconds()
    if seconds < 10:
        return f"{seconds:.2f}s"
    elif seconds < 100:
        return f"{seconds:.1f}s"
    else:
        return f"{seconds:.0f}s"

def readJSON(jsonFile: str = "build.json") -> dict:
    """
    Read and parse a JSON configuration file.
    
    Args:
        jsonFile: Path to the JSON file to read
        
    Returns:
        dict: Parsed JSON data
    """
    printf(f"Loading '{jsonFile}'")
    
    try:
        with open(jsonFile, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        printf(f"{jsonFile} not found in current directory", "ERROR")
        sys.exit(1)
    except json.JSONDecodeError as e:
        printf(f"Invalid JSON in {jsonFile}: {e}", "ERROR")
        sys.exit(1)
    except PermissionError:
        printf(f"Permission denied reading {jsonFile}", "ERROR")
        sys.exit(1)
    except Exception as e:
        printf(f"Failed to read {jsonFile}: {e}", "ERROR")
        sys.exit(1)
    
    printf(f"Loaded '{jsonFile}'", "SUCCESS")
    return data    