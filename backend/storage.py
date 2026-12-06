"""Local storage paths. An explicit workspace subfolder isolates integration tests."""
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA_DIR=Path(os.environ.get('JAMJAR_DATA_DIR',str(ROOT/'data'))).resolve()
if not DATA_DIR.is_relative_to(ROOT/'data'):
    raise ValueError('JAMJAR_DATA_DIR must be in the local data directory')
