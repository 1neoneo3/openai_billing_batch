#!/usr/bin/env python3
"""
Entry point script for OpenAI billing batch processor.
"""
import sys
import os

# Add project root to path to allow imports
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.core.batch_processor import main

if __name__ == "__main__":
    main()