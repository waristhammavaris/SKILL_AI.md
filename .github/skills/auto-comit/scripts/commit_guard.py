"""Offline checks for one proposed GitHub text commit. No network or Git writes."""
import base64
import hashlib
import json
import re
import sys
import unicodedata
from urllib.parse import urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key or path")
    return obj


def oid(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value)
            and value != "0" * 40, "expected a full Git object ID")
    return value


def blob(raw):
    header = b"blob %d\0" % len(raw)
    return hashlib.sha1(header + raw, usedforsecurity=False).hexdigest()


def path_key(path):
    return unicodedata.normalize("NFC", path).casefold()


def prefixes(path):
    parts = path.split("/")
    return ["/".join(parts[:i]) for i in range(1, len(parts))]


def check_file(path, text):
    require(isinstance(path, str) and isinstance(text, str), "expected text and path")
    parts = path_key(path).split("/")
    require(all(p.strip() and p == p.strip() and p not in (".", "..", ".git")
                and not p.endswith(".") for p in parts), "unsafe path component")
    require(not re.search(r"[\\:\x00-\x1f\x7f]", path), "unsafe path character")
    require(parts[:2] != [".github", "workflows"], "workflow needs a separate review")
    require(not any(p == ".env" or p.startswith(".env.") or p in
                    (".ssh", ".aws", ".netrc", ".npmrc", "id_rsa", "id_ed25519")
                    or p.endswith((".pem", ".key", ".p12", ".pfx")) for p in parts),
            "sensitive path")
    require("\0" not in text, "binary input")
    require(not re.search(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
                          r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}|"
                          r"(?i:authorization:\s*bearer\s+\S{10,})|"
                          r"(?i:https?://[^/\s@]+:[^/\s@]+@)", text),
            "possible credential")
    return text.encode("utf-8")


def index(commit, tree, repo):
    require(tree["truncated"] is False, "incomplete tree")
    require(oid(commit["tree"]["sha"]) == tree["sha"], "wrong tree")
    for item, kind in ((commit, "commits"), (tree, "trees")):
        if "url" in item:
            path = urlsplit(item["url"]).path
            require(path.endswith(f"/repos/{repo}/git/{kind}/{item['sha']}"),
                    "inconsistent repository or revision")
    require(isinstance(tree["tree"], list), "missing tree entries")
    return unique([(e["path"], (e["mode"], e["type"], oid(e["sha"])))
                   for e in tree["tree"]])


def prepare(request):
    repo, branch = request["repository"], request["branch"]
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repo)
            and repo.split("/")[1] not in (".", ".."), "invalid repository")
    require(branch and not branch.startswith(("-", "refs/")) and branch not in ("HEAD", "@")
            and not branch.endswith(".") and ".." not in branch and "@{" not in branch
            and all(t and not t.startswith(".") and not t.endswith(".lock")
                    for t in branch.split("/"))
            and not re.search(r"[\\\s~^:?*\[\x00-\x1f\x7f]", branch), "invalid branch")
    base = request["base"]
    before = index(base, request["tree"], repo)
    files = request["files"]
    require(isinstance(files, list) and files, "select files")
    aliases = {path_key(p): p for p in before}
    changes, same = [], []
    expected = before.copy()
    selected = set()
    for item in files:
        path, old = item["path"], item["previous"]
        data = check_file(path, item["content"])
        require(path not in selected, "duplicate selection")
        selected.add(path)
        for name in prefixes(path) + [path]:
            require(aliases.setdefault(path_key(name), name) == name, "path alias")
        for name in prefixes(path):
            entry = expected.setdefault(name, ("040000", "tree", None))
            require(entry[:2] == ("040000", "tree"), "parent is a file or link")
        mode, kind, current = expected.get(path, ("100644", "blob", None))
        require(kind == "blob" and mode in ("100644", "100755"), "non-regular target")
        digest = hashlib.sha256(data).hexdigest()
        if "sha256" in item:
            require(item["sha256"] == digest, "source SHA-256 mismatch")
        if old is not None:
            oid(old)
        new = blob(data)
        if current == new:
            same.append(path)
            continue
        require(current == old, "existing file or stale baseline")
        expected[path] = (mode, "blob", new)
        changes.append(dict(path=path, mode=mode, previous=current, blob=new,
                            bytes=len(data), sha256=digest))
    result = dict(repository=repo, branch=branch, base=oid(base["sha"]),
                  base_tree=base["tree"]["sha"], changes=changes, unchanged=same,
                  result="READY" if changes else "UNCHANGED")
    return result, expected


def verify(request):
    plan, expected = prepare(request)
    require(plan["changes"], "unchanged input needs no commit")
    candidate = request["candidate"]
    sha = oid(candidate["sha"])
    require(sha != plan["base"] and [p["sha"] for p in candidate["parents"]]
            == [plan["base"]], "wrong parent")
    actual = index(candidate, request["candidate_tree"], plan["repository"])
    require(actual.keys() == expected.keys(), "unexpected paths in candidate")
    for name, entry in expected.items():
        if entry[1] == "tree":
            require(entry[:2] == actual[name][:2], "directory changed type")
        else:
            require(entry == actual[name], "tree content or mode mismatch")
    read = unique([(f["path"], f) for f in request["readback"]])
    require(read.keys() == {c["path"] for c in plan["changes"]}, "readback scope mismatch")
    originals = {f["path"]: f["content"] for f in request["files"]}
    for change in plan["changes"]:
        f = read[change["path"]]
        require(f.get("git_lfs_pointer", False) is False, "LFS pointer")
        require(f["encoding"] == "base64" and f["sha"] == change["blob"], "wrong blob")
        data = base64.b64decode("".join(f["content"].split()), validate=True)
        require(data == originals[change["path"]].encode("utf-8"), "byte mismatch")
    result = "CANDIDATE_MATCH"
    if "published" in request:
        target = request["published"]
        require((target["repository"], target["branch"], target["head"])
                == (plan["repository"], plan["branch"], sha), "branch readback mismatch")
        result = "PUBLISHED_MATCH"
    return dict(plan, result=result, commit=sha)


def main():
    try:
        require(sys.argv[1:] in (["plan"], ["verify"]), "choose plan or verify")
        data = json.loads(sys.stdin.buffer.read(), object_pairs_hook=unique)
        result = prepare(data)[0] if sys.argv[1] == "plan" else verify(data)
        print(json.dumps(result, ensure_ascii=True, sort_keys=True))
        return 0
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        reason = str(exc) if type(exc) is ValueError else "invalid or missing field"
        print(json.dumps({"result": "STOP", "reason": reason[:120]}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
