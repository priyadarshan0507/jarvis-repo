import pathlib
import py_compile
import sys

p = pathlib.Path(__file__).parent
# Exclude virtual environments and common build/cache directories
exclude_dirs = {'.venv', 'venv', '__pycache__', '.git', 'build', 'dist', '.egg-info', 'node_modules', '.pytest_cache'}

# Only check files in the main project directories
source_dirs = ['actions', 'agent', 'config', 'core', 'database', 'memory']
files = []
for d in source_dirs:
    dir_path = p / d
    if dir_path.exists():
        files.extend([f for f in dir_path.rglob('*.py') if not any(part in exclude_dirs for part in f.parts)])

# Add root-level Python files
files.extend([f for f in p.glob('*.py') if f.name not in ['check_errors.py']])

print(f'Checking {len(files)} project files...')

errors = []
for f in sorted(files):
    try:
        py_compile.compile(str(f), doraise=True)
    except Exception as e:
        errors.append((f.relative_to(p), str(e)))

if errors:
    print(f'\n{len(errors)} ERRORS FOUND:\n')
    for f, err in errors:
        print(f'❌ {f}')
        print(f'   {err}\n')
else:
    print('✓ All source files compiled successfully!')
