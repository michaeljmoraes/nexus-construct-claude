from pathlib import Path
import re

root = Path('agents')
files = [p for p in root.rglob('api.py') if 'logging.basicConfig' in p.read_text(encoding='utf-8')]

for p in files:
    text = p.read_text(encoding='utf-8')
    orig = text

    multi = 'logging.basicConfig(\n    level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),\n    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",\n)'
    if multi in text:
        text = text.replace(
            multi,
            'if not logging.getLogger().handlers:\n    logging.basicConfig(\n        level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),\n        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",\n    )'
        )

    text = re.sub(
        r'logging\.basicConfig\((level=logging\.INFO, format="[^"]+")\)',
        r'if not logging.getLogger().handlers:\n    logging.basicConfig(\1)',
        text,
    )

    text = re.sub(
        r'^(logger\s*=\s*logging\.getLogger\([^\n]+\))\n(?!logger\.propagate\s*=\s*False)',
        r'\1\nlogger.propagate = False\n',
        text,
        flags=re.M,
    )

    def repl_main(m):
        header = m.group(1)
        indent = m.group(2)
        run_line = m.group(3)
        if 'access_log=' in run_line:
            return m.group(0)
        if run_line.endswith(')'):
            run_line = run_line[:-1] + ', access_log=access_log_enabled)'
        else:
            run_line = run_line + ', access_log=access_log_enabled'
        return f"{header}{indent}access_log_enabled = os.getenv(\"NEXUS_UVICORN_ACCESS_LOG\", \"false\").strip().lower() in {{\"1\", \"true\", \"yes\", \"on\"}}\n{indent}{run_line}"

    text = re.sub(
        r'(if __name__ == "__main__":\n\s*import uvicorn\n)(\s*)(uvicorn\.run\(app,[^\n]*\))',
        repl_main,
        text,
    )

    if text != orig:
        p.write_text(text, encoding='utf-8')
        print(f'updated {p}')
