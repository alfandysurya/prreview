"""Helpers for review.py and serve.py: run git, run Claude once, fill a page template."""
import base64, json, os, re, shutil, subprocess, sys, tempfile, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
# An installed plugin folder is replaced on update, so reviews go to the home folder unless this copy already has out/.
OUT = HERE / "out" if (HERE / "out").is_dir() else Path.home() / "pr-reviews"
CLAUDE = "claude2" if shutil.which("claude2") else "claude"  # claude2: a second login, where it exists
STR = {"type": "string"}


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def git(*args, cwd=None, text=True):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": "ssh -o BatchMode=yes -o ConnectTimeout=15", "GIT_ALLOW_PROTOCOL": "https:ssh"}
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, env=env)
    if r.returncode:
        sys.exit(f"git {args[0]} failed: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout.decode().strip() if text else r.stdout


def link_template(remote, commit, prefix=""):
    """Web link for a file and line, or "" when the host is unknown. Drops any login held in the remote URL."""
    m = re.match(r"(?:\w+://)?(?:[^@/]*@)?([^/:]+)(?::\d+)?[/:](.+?)(?:\.git)?/?$", remote)
    if not m:
        return ""
    host, path = m[1].removeprefix("ssh."), m[2]
    for key, tail in {"github": "blob/{c}/{p}{{file}}#L{{line}}", "gitlab": "-/blob/{c}/{p}{{file}}#L{{line}}",
                      "bitbucket.org": "src/{c}/{p}{{file}}#lines-{{line}}"}.items():
        if key in host:
            return f"https://{host}/{path}/" + tail.format(c=commit, p=prefix)
    return ""


READ_ONLY = ["--safe-mode", "--restricted", "--strict-mcp-config", "--tools", "Read,Grep,Glob"]


def ask(prompt, src, args, say, schema, flags=READ_ONLY, writing="Writing the answer", first=False):
    """Run Claude once in the folder src and return its answer in the shape of schema. flags decide what it may use.
    first: stop at the first answer, for a skill that answers itself. Claude would not see that answer and would run it again."""
    cmd = [args.claude, "-p", *flags, "--no-session-persistence", *(["--model", args.model] if args.model else []),
           "--verbose", "--output-format", "stream-json", "--json-schema", json.dumps(schema)]
    with tempfile.TemporaryFile("w+") as err, subprocess.Popen(
            cmd, cwd=src, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True) as p:
        timer = threading.Timer(1200, p.kill)
        timer.start()
        try:
            p.stdin.write(prompt)
            p.stdin.close()
            out, skills = {}, {None}
            for line in p.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "result":
                    out = event
                elif event.get("type") == "assistant":
                    for c in event["message"]["content"]:
                        if c.get("name") == "Skill":
                            skills.add(c["id"])
                        # Only the skill itself or the main Claude: a helper agent may hold only part of the answer.
                        if first and c.get("name") == "StructuredOutput" and event.get("parent_tool_use_id") in skills and set(schema["required"]) <= set(c["input"]):
                            return c["input"]
                        if c.get("type") == "tool_use":
                            i = c["input"]
                            say({"Read": f"Reading {str(i.get('file_path', '')).removeprefix(str(src.resolve()) + '/')}",
                                 "Grep": f"Searching for {i.get('pattern')}", "Glob": f"Listing {i.get('pattern')}"}
                                .get(c["name"], writing))
        finally:
            timer.cancel()
            p.kill()
        err.seek(0)
        if out.get("is_error") or not out.get("structured_output"):
            sys.exit(f"{args.claude} gave no result: {str(out.get('result') or err.read()[-800:] or 'stopped early')[:800]}")
    return out["structured_output"]


def read_source(src, file):
    path = (src / file).resolve()
    if not file or not path.is_relative_to(src.resolve()) or not path.is_file():
        return None
    return path.read_text(errors="replace").splitlines()


def render(data, template):
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    page = (HERE / template).read_text()
    page = page.replace("__STYLE__", (HERE / "style.css").read_text()).replace("__THEME__", (HERE / "theme.js").read_text())
    for mark, font in {"__INTER__": "inter", "__MONO__": "jetbrains-mono"}.items():
        page = page.replace(mark, base64.b64encode((HERE / "fonts" / f"{font}.woff2").read_bytes()).decode())
    return page.replace("__DATA__", text)  # last, so text from a repo is never searched for marks
