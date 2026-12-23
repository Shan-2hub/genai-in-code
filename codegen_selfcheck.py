import os
import re
import json
import subprocess
import tempfile
import textwrap
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
SANDBOX_IMAGE = "topic5-codegen-sandbox"

def generate(spec):
    response = client.chat.completions.create(
        model=MODEL, temperature=0,
        messages=[
            {"role": "system", "content": "Return only Python source: requested function plus pytest tests. No markdown fences, prose, network access, or package installation."},
            {"role": "user", "content": spec},
        ],
    )
    code = response.choices[0].message.content or ""
    code = re.sub(r"^\s*\x60{3}(?:python)?\s*", "", code)
    code = re.sub(r"\s*\x60{3}\s*$", "", code)
    return textwrap.dedent(code).strip() + "\n"

def run_sandbox(code):
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "test_generated.py"
        source.write_text(code, encoding="utf-8")
        command = [
            "docker", "run", "--rm", "--network", "none", "--read-only",
            "--memory", "256m", "--cpus", "1", "--pids-limit", "64",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--tmpfs", "/tmp:rw,nosuid,size=64m",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{source}:/work/test_generated.py:ro",
            "-w", "/work", SANDBOX_IMAGE,
            "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "/work/test_generated.py",
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=120)
            return result.returncode == 0, (result.stdout + "\n" + result.stderr).strip()[-4000:]
        except subprocess.TimeoutExpired as exc:
            return False, f"Sandbox execution timed out: {exc}"
        except Exception as exc:
            return False, f"Sandbox execution error: {type(exc).__name__}: {exc}"

def main():
    specs = [
        "Implement slugify(text): lowercase, replace whitespace with hyphens, remove punctuation, trim leading/trailing hyphens; include pytest tests.",
        "Implement clamp(value, low, high), returning value restricted to the inclusive range; include pytest tests.",
        "Implement is_even(n), returning True for even integers and False for odd integers; reject non-integer inputs with TypeError; include pytest tests.",
    ]
    check = subprocess.run(["docker", "image", "inspect", SANDBOX_IMAGE, "--format", "{{.Id}}"], capture_output=True, text=True)
    if check.returncode:
        raise SystemExit("Build first: docker build -f Dockerfile.sandbox -t topic5-codegen-sandbox .")
    print("Using sandbox image:", check.stdout.strip())
    results = []
    for index, spec in enumerate(specs, 1):
        print(f"\nGenerating sample {index}/3...")
        try:
            code = generate(spec)
            passed, output = run_sandbox(code)
        except Exception as exc:
            code, passed, output = "", False, f"Generation error: {type(exc).__name__}: {exc}"
        results.append({"sample": index, "spec": spec, "code": code, "passed": passed, "output": output})
        print(f"Sample {index}: {'PASS' if passed else 'FAIL'}")
        print(output or "(No test output)")
    Path("outputs").mkdir(exist_ok=True)
    Path("traces").mkdir(exist_ok=True)
    payload = json.dumps(results, indent=2, ensure_ascii=False)
    Path("outputs/codegen_samples.json").write_text(payload, encoding="utf-8")
    Path("traces/codegen_trace.json").write_text(payload, encoding="utf-8")
    passed = sum(item["passed"] for item in results)
    print(f"\nCODEGEN SUMMARY: {passed}/3 passed; {3-passed} failed")

if __name__ == "__main__":
    main()
