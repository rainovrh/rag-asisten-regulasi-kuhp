import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(str(PROJECT_ROOT))

import unittest

def main():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    test_files = [
        'tests/test_cleaner_zero_defect.py',
        'tests/test_chunker_hierarchical.py',
        'tests/test_indexing_dual_search.py',
        'tests/test_retrieval_pipeline.py',
        'tests/test_generation.py',
    ]
    
    for test_file in test_files:
        suite.addTests(loader.discover(start_dir='tests', pattern=Path(test_file).name))
    
    runner = unittest.TextTestRunner(verbosity=2)
    start_time = unittest.runner.time.time()
    result = runner.run(suite)
    elapsed = unittest.runner.time.time() - start_time
    
    total = result.testsRun
    passed = total - len(result.failures) - len(result.errors)
    print("\n" + "="*70)
    if result.wasSuccessful():
        print(f"Ran {total} tests in {elapsed:.3f}s - OK ({passed}/{total} PASSED)")
    else:
        print(f"FAILED (failures={len(result.failures)}, errors={len(result.errors)})")
    print("="*70)
    sys.exit(0 if result.wasSuccessful() else 1)

if __name__ == '__main__':
    main()
