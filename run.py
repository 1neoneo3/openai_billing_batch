#!/usr/bin/env python3
"""
Entry point script for OpenAI billing batch processor.
"""
import sys
import os

# Add current directory to path to allow imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from batch_processor import main

if __name__ == "__main__":
    main()