#!/usr/bin/env python3
"""Turns the JSON of rattle-audit and rattle-mutate into a table that a person can read."""

import argparse
import hashlib
import html
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

TEXT = {
    "en": {
        "title": "rattle-explain",
        "cut": "The report is cut here because a comment has a size limit. The full table is in the job summary: {url}",
        "intro": "A proof shows that the code meets its contract. This table shows where the contract may ask for less than it seems to. It points where to read, and the contract itself is still for a person to read.",
        "unofficial": "Unofficial. Not affiliated with Anthropic.",
        "promises": "Promises this change touches",
        "check": "Wrong bodies that the contracts still allow: check these",
        "maybe_same": "Probably no difference: a boundary moved",
        "internal": "In internal functions, whose callers are proved from the same contracts",
        "head_promise": "| Function | Where | What changed |",
        "head_mutant": "| Function | Contract | Where | What it means | Status |",
        "trial": "trial run, not a verdict",
        "needed": "the tool wrote part of the proof: {proof}",
        "nothing_audit": "No promise got weaker, and no definition changed beneath one.",
        "nothing_mutate": "No wrong body survived in the functions that this change touches.",
        "no_mutate": "Mutation was not run.",
        "unproved": "Skipped, since it doesn't prove as it is: {names}",
        "footer": "Every survivor above comes from a trial with the crate's own proofs. To be sure of one, build it with the same change.",
        "weaker": "Promises less than before.",
        "changed": "The contract's text changed, and text alone can't show whether it promises more or less.",
        "meaning": "The {kind} {name} changed, and these contracts rest on it while their own text stayed the same: {affects}.",
        "trust": "Newly trusted without proof: {what} {detail}",
        "removed": "No longer public: {what}",
        "warning": "Warning {check}: {detail}",
        "zeros": "{f} may fill the list with zeros, and the contract still holds.",
        "constant": "{f} may ignore its input: the body {code} meets the contract too.",
        "echo": "{f} may give back {code} without computing anything, and the contract still holds.",
        "statement": "Removing {code} from {f} still meets the contract, so the contract doesn't ask for what that line does.",
        "negated": "Flipping the test {code} in {f} still meets the contract, so the contract doesn't tell the two branches apart.",
        "bool": "Swapping {a} for {b} in {f} still meets the contract.",
        "operator": "Swapping {a} for {b} in {f} still meets the contract, so the contract doesn't pin down this calculation.",
        "number": "Changing {a} to {b} in {f} still meets the contract.",
        "boundary": "Changing {a} to {b} in {f} still meets the contract. That is often harmless, when both branches give the same answer at the boundary; check that they do.",
        "other": "This change to {f} still meets the contract: {what}",
    },
    "ru": {
        "title": "rattle-explain",
        "cut": "Здесь отчет обрезан, потому что у комментария есть предел размера. Полная таблица в сводке задачи: {url}",
        "intro": "Доказательство показывает, что код выполняет свой контракт. Эта таблица показывает, где контракт может требовать меньше, чем кажется. Она подсказывает, что читать, а сам контракт все равно читает человек.",
        "unofficial": "Неофициальный инструмент, с Anthropic не связан.",
        "promises": "Обещания, которые задевает это изменение",
        "check": "Неверные тела функций, которые контракт все равно пропускает: проверить",
        "maybe_same": "Вероятно без разницы: сдвинулась граница",
        "internal": "Во внутренних функциях, чьих вызывающих доказывают по тем же контрактам",
        "head_promise": "| Функция | Где | Что изменилось |",
        "head_mutant": "| Функция | Контракт | Где | Что это значит | Статус |",
        "trial": "пробный прогон, не вердикт",
        "needed": "часть доказательства инструмент дописал сам: {proof}",
        "nothing_audit": "Ни одно обещание не ослабло, и ни одно определение под ними не поменялось.",
        "nothing_mutate": "В функциях, которые задевает это изменение, ни одно неверное тело не прошло.",
        "no_mutate": "Мутации не запускались.",
        "unproved": "Пропущены, потому что не доказываются и без изменений: {names}",
        "footer": "Все найденное выше получено пробным прогоном с доказательствами самого крейта. Чтобы быть уверенным, собери крейт с тем же изменением.",
        "weaker": "Обещает меньше, чем раньше.",
        "changed": "Текст контракта изменился, и по тексту нельзя понять, обещает он больше или меньше.",
        "meaning": "Изменилось {kind} {name}, и на нем стоят контракты, чей собственный текст остался прежним: {affects}.",
        "trust": "Теперь без доказательства, на доверии: {what} {detail}",
        "removed": "Больше не публичное: {what}",
        "warning": "Предупреждение {check}: {detail}",
        "zeros": "{f} может заполнить список нулями, и контракт это пропустит.",
        "constant": "{f} может вообще не смотреть на входные данные: тело {code} тоже проходит контракт.",
        "echo": "{f} может просто вернуть {code}, ничего не вычисляя, и контракт это пропустит.",
        "statement": "Если убрать {code} из {f}, контракт все равно выполняется: он не требует того, что делает эта строка.",
        "negated": "Если перевернуть условие {code} в {f}, контракт все равно выполняется: он не различает две ветки.",
        "bool": "Если заменить {a} на {b} в {f}, контракт все равно выполняется.",
        "operator": "Если заменить {a} на {b} в {f}, контракт все равно выполняется: он не закрепляет это вычисление.",
        "number": "Если заменить {a} на {b} в {f}, контракт все равно выполняется.",
        "boundary": "Если заменить {a} на {b} в {f}, контракт все равно выполняется. Обычно это безвредно, когда на самой границе обе ветки дают один ответ; проверь, что так и есть.",
        "other": "Это изменение {f} все равно проходит контракт: {what}",
    },
}

BOUNDARY = {("<", "<="), ("<=", "<"), (">", ">="), (">=", ">")}
# WHY: the order in which a reader should look; bodies that do no work say the most about a weak contract.
RANK = {"zeros": 0, "echo": 0, "constant": 0, "statement": 1, "negated": 2, "bool": 3, "operator": 4, "number": 5, "other": 6, "boundary": 7}
SWAP = re.compile(r"`(.+?)` is `(.+?)`")


def code(text):
    # WHY: contract text and code come from the pull request's author, so nothing in them may become markup.
    flat = " ".join(str(text).split())
    return "<code>" + html.escape(flat).replace("|", "&#124;") + "</code>"


def plain(text):
    return html.escape(" ".join(str(text).split())).replace("|", "&#124;")


@dataclass
class Survivor:
    function: str
    file: str
    line: int
    what: str
    public: bool
    proof: str
    kind: str = ""
    contract: str = ""

    def key(self):
        return (not self.public, RANK[self.kind], self.file, self.line)


def classify(what):
    if what.startswith("the whole body is "):
        body = what[len("the whole body is "):]
        if re.search(r"fill\(0\)|vec!\[0;", body):
            return "zeros"
        if re.fullmatch(r"(Some\()?[a-z_]\w*\)?", body) and body not in ("true", "false", "empty", "None"):
            return "echo"
        return "constant"
    if what.startswith("without `"):
        return "statement"
    if what.startswith("`if ") and what.endswith("is negated"):
        return "negated"
    if m := SWAP.fullmatch(what):
        a, b = m[1], m[2]
        if (a, b) in BOUNDARY:
            return "boundary"
        if {a, b} == {"true", "false"}:
            return "bool"
        if re.fullmatch(r"\d[\d_]*\w*", a):
            return "number"
        return "operator"
    return "other"


def phrase(s, t):
    what = s.what
    if s.kind in ("zeros", "echo", "constant"):
        return t[s.kind].format(f=code(s.function), code=code(what[len("the whole body is "):]))
    if s.kind == "statement":
        return t["statement"].format(f=code(s.function), code=code(what[len("without `"):-1]))
    if s.kind == "negated":
        return t["negated"].format(f=code(s.function), code=code(what[1:-len("` is negated")]))
    if s.kind in ("bool", "operator", "number", "boundary"):
        m = SWAP.fullmatch(what)
        return t[s.kind].format(f=code(s.function), a=code(m[1]), b=code(m[2]))
    return t["other"].format(f=code(s.function), what=code(what))


def contract_of(crate, file, line, function):
    path = Path(crate, file)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    name = function.split("::")[-1]
    start = next((i for i in range(min(line, len(lines)) - 1, -1, -1) if re.search(rf"\bfn\s+{re.escape(name)}\b", lines[i])), None)
    if start is None:
        return ""
    clauses = []
    for text in lines[start + 1:]:
        if text.strip().startswith("{"):
            break
        clauses.append(text.strip())
    return " ".join(c for c in clauses if c)


def survivors(mutate, crate):
    found = [Survivor(m["function"], m["file"], m["line"], m["what"], m["public"], m.get("proof", ""))
             for m in mutate.get("mutants", []) if m.get("status") == "survived"]
    for s in found:
        s.kind = classify(s.what)
        s.contract = contract_of(crate, s.file, s.line, s.function)
    return sorted(found, key=Survivor.key)


def promise_rows(audit, t):
    rows = []
    for c in audit:
        for x in c.get("contracts", []):
            if x["verdict"] == "stronger":
                continue
            reasons = "<br>".join(code(r["text"]) for r in x.get("reasons", []) if r["verdict"] != "stronger")
            rows.append((x["name"], f'{x["file"]}:{x["line"]}', t[x["verdict"]] + (f"<br>{reasons}" if reasons else "")))
        for m in c.get("meanings", []):
            affects = ", ".join(code(a) for a in m.get("affects", []))
            rows.append((m["name"], f'{m["file"]}:{m["line"]}', t["meaning"].format(kind=plain(m["kind"]), name=code(m["name"]), affects=affects)))
        for x in c.get("trust", []):
            rows.append((x["what"], x["where"], t["trust"].format(what=code(x["what"]), detail=plain(x.get("detail") or ""))))
        for x in c.get("removed", []):
            rows.append((x["what"], x["where"], t["removed"].format(what=code(x["what"]))))
        for w in c.get("warnings", []):
            if w["severity"] == "warning":
                rows.append((w["name"], f'{w["file"]}:{w["line"]}', t["warning"].format(check=code(w["check"]), detail=plain(w["detail"]))))
    return rows


def needs_review(audit):
    return any(c.get("needs_review") for c in audit)


def report(audit, mutate, crate, lang):
    t = TEXT[lang]
    out = [f"### {t['title']}", "", t["intro"], ""]
    if audit is not None:
        out += [f"#### {t['promises']}", ""]
        rows = promise_rows(audit, t)
        if rows:
            out += [t["head_promise"], "|---|---|---|"]
            out += [f"| {code(n)} | {plain(w)} | {d} |" for n, w, d in rows]
        else:
            out.append(t["nothing_audit"])
        out.append("")
    if mutate is None:
        out += [t["no_mutate"], ""]
    else:
        found = survivors(mutate, crate)
        groups = (
            (t["check"], [s for s in found if s.public and s.kind != "boundary"]),
            (t["maybe_same"], [s for s in found if s.public and s.kind == "boundary"]),
            (t["internal"], [s for s in found if not s.public]),
        )
        if not found:
            out += [t["nothing_mutate"], ""]
        for title, group in groups:
            if not group:
                continue
            out += [f"#### {title}", "", t["head_mutant"], "|---|---|---|---|---|"]
            for s in group:
                status = t["trial"] + (f"; {t['needed'].format(proof=plain(s.proof))}" if s.proof else "")
                out.append(f"| {code(s.function)} | {code(s.contract) if s.contract else ''} | {plain(s.file)}:{plain(s.line)} | {phrase(s, t)} | {status} |")
            out.append("")
        if mutate.get("unproved"):
            out += [t["unproved"].format(names=", ".join(code(n) for n in mutate["unproved"])), ""]
        if found:
            out += [t["footer"], ""]
    out.append(f"_{t['unofficial']}_")
    return "\n".join(out) + "\n"


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
LISTED = re.compile(r"^(\S+)  (\S+):(\d+)  ")


def changed_lines(diff, crate):
    prefix = "" if Path(crate).as_posix() in ("", ".") else Path(crate).as_posix().rstrip("/") + "/"
    touched, current = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            name = line[4:].strip()
            name = name[2:] if name.startswith("b/") else None if name == "/dev/null" else name
            current = name[len(prefix):] if name and name.startswith(prefix) else None
        elif current and (m := HUNK.match(line)):
            first, count = int(m[1]), int(m[2]) if m[2] is not None else 1
            # WHY: a hunk that only deletes has count 0, and still touches the line where the text was.
            touched.setdefault(current, set()).update(range(first, first + max(count, 1)))
    return touched


def touched_functions(listing, diff, crate):
    spans = {}
    for line in listing.splitlines():
        if m := LISTED.match(line):
            key = (m[1], m[2])
            n = int(m[3])
            low, high = spans.get(key, (n, n))
            spans[key] = (min(low, n), max(high, n))
    lines = changed_lines(diff, crate)
    return sorted({f for (f, file), (low, high) in spans.items() if any(low <= n <= high for n in lines.get(file, ()))})


# WHY: GitHub rejects a comment body over 65536 characters.
COMMENT_LIMIT = 60000


def comment_marker(crate):
    return "<!-- rattle-explain:%s -->" % hashlib.sha256(crate.encode("utf-8")).hexdigest()[:12]


def comment_body(text, crate, lang, url):
    # WHY: a pull request comment notifies every @name in it, and names in the report come from the crate's author.
    text = text.replace("@", "&#64;")
    if len(text) > COMMENT_LIMIT:
        text = text[:COMMENT_LIMIT].rsplit("\n", 1)[0] + "\n\n" + TEXT[lang]["cut"].format(url=url) + "\n"
    return comment_marker(crate) + "\n" + text


def load(path):
    if not path:
        return None
    text = Path(path).read_text(encoding="utf-8").strip()
    return json.loads(text) if text else None


def main(argv=None):
    p = argparse.ArgumentParser(prog="rattle-explain", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("report", help="write the table as Markdown")
    r.add_argument("--audit", help="the JSON of rattle-audit --against")
    r.add_argument("--mutate", help="the JSON of rattle-mutate")
    r.add_argument("--crate", default=".", help="the crate, to quote its contracts")
    r.add_argument("--lang", choices=sorted(TEXT), default="en")
    r.add_argument("--out", help="the file to write; by default, standard output")
    r.add_argument("--strict", action="store_true", help="exit with 1 if a promise needs a person")
    w = sub.add_parser("touched", help="list the functions that a diff touches")
    w.add_argument("--list", required=True, help="the output of rattle-mutate --list")
    w.add_argument("--diff", required=True, help="the output of git diff -U0")
    w.add_argument("--crate", default=".")
    c = sub.add_parser("comment", help="turn the report into the body of a pull request comment")
    c.add_argument("--report", required=True, help="the file that report wrote")
    c.add_argument("--crate", default=".")
    c.add_argument("--lang", choices=sorted(TEXT), default="en")
    c.add_argument("--url", default="", help="where the full report is")
    c.add_argument("--out", required=True)
    args = p.parse_args(argv)

    if args.command == "comment":
        Path(args.out).write_text(comment_body(Path(args.report).read_text(encoding="utf-8"), args.crate, args.lang, args.url), encoding="utf-8")
        print(comment_marker(args.crate))
        return 0

    if args.command == "touched":
        found = touched_functions(Path(args.list).read_text(encoding="utf-8"), Path(args.diff).read_text(encoding="utf-8", errors="replace"), args.crate)
        print("\n".join(found))
        return 0
    audit, mutate = load(args.audit), load(args.mutate)
    if audit and any("contracts" not in c for c in audit):
        print("rattle-explain: --audit wants the JSON of rattle-audit --against, which compares two versions", file=sys.stderr)
        return 2
    text = report(audit, mutate, args.crate, args.lang)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 1 if args.strict and audit and needs_review(audit) else 0


if __name__ == "__main__":
    sys.exit(main())
