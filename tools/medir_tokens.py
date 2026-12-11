"""Token use per subagent of one Claude Code session, numbers only.

Usage, from the task folder (tareas/<name>): python -I ../../tools/medir_tokens.py [session-folder]

With no argument it takes the most recent Claude Code session whose graders
were given this task folder's path, started in the workspace root (the usual
case) or in the task folder (the logs are found from the two folders' own
paths, on any computer); failing that, the most recent session of either. For
each subagent it prints whether it is a first- or second-pass grader, the
model, the codes named in the first line of its prompt, turns, cache written,
cache read, fresh input and output, and a cost at API prices (cache writes at
1.25 x input). It never prints any other text from the logs. The prices are
API list prices: under a subscription they only rank the costs.
"""
import glob
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves tools/ off the path
import espacio
import tablas

PRICES = {"opus": (4.0, 20.0, 0.20), "sonnet": (2.0, 10.0, 0.20)}  # in, out, cache read; $/MTok


def price(model):
    for k, v in PRICES.items():
        if k in (model or ""):
            return v
    return None


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    espacio.check_options(sys.argv[1:])
    if len(sys.argv) > 1:
        folder = sys.argv[1]
    else:
        folder = espacio.newest_session(os.getcwd())
        if not folder:
            sys.exit("No session with subagents yet in the logs of this task folder or of the workspace (%s)."
                     % espacio.WORKSPACE)
    files = glob.glob(os.path.join(folder, "subagents", "*.jsonl"))
    print(f"{len(files)} subagents in {os.path.basename(folder)}")
    rows = []
    for f in files:
        seen, models, codes, tools, kind = set(), set(), "", {}, "other"
        u = dict(turns=0, cw=0, cr=0, inp=0, out=0)
        for line in open(f, encoding="utf-8"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            m = e.get("message") or {}
            if e.get("type") == "assistant":
                for x in m.get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use":
                        tools[x.get("name")] = tools.get(x.get("name"), 0) + 1
            if not codes and e.get("type") == "user":
                c = m.get("content")
                t = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                codes = ",".join(dict.fromkeys(tablas.CODE.findall(t.split("\n")[0])))
                kind = "final" if ("<TAREA>" in t or "tarea.json" in t) else ("first" if codes else "other")
            if e.get("type") != "assistant" or m.get("id") in seen:
                continue
            seen.add(m.get("id"))
            models.add(m.get("model"))
            us = m.get("usage") or {}
            u["turns"] += 1
            u["cw"] += us.get("cache_creation_input_tokens", 0)
            u["cr"] += us.get("cache_read_input_tokens", 0)
            u["inp"] += us.get("input_tokens", 0)
            u["out"] += us.get("output_tokens", 0)
        model = "/".join(sorted(x for x in models if x))
        p = price(model)
        cost = None if p is None else (u["inp"] * p[0] + u["cw"] * p[0] * 1.25 + u["cr"] * p[2] + u["out"] * p[1]) / 1e6
        n = max(1, len(codes.split(","))) if codes else 1
        rows.append((model, codes, u, cost, n, kind))
        print(f"{kind:5s} {model:22s} {codes:15s} turns={u['turns']:3d} cw={u['cw']:8d} cr={u['cr']:9d} "
              f"in={u['inp']:6d} out={u['out']:7d} cost={'?' if cost is None else f'${cost:.2f}'} "
              f"tools={','.join(f'{k}:{v}' for k, v in sorted(tools.items()))}")
    for k in ("first", "final"):
        runs = [r for r in rows if r[3] is not None and r[1] and r[5] == k]
        by_code = {}                      # a copy's cost includes every rerun of its grader
        for r in runs:
            for code in r[1].split(","):
                by_code[code] = by_code.get(code, 0.0) + r[3] / r[4]
        if by_code:
            print(f"{k} pass: {len(runs)} grader runs for {len(by_code)} copies; per copy, reruns "
                  f"included: median ${statistics.median(by_code.values()):.2f}, "
                  f"total ${sum(by_code.values()):.2f}")
    total = sum(r[3] for r in rows if r[3] is not None)
    print(f"all subagents: ${total:.2f}")
    main_log = folder.rstrip("\\/") + ".jsonl"
    if os.path.exists(main_log):
        seen, models = set(), set()
        u = dict(turns=0, cw=0, cr=0, inp=0, out=0)
        for line in open(main_log, encoding="utf-8"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            m = e.get("message") or {}
            if e.get("type") != "assistant" or m.get("id") in seen:
                continue
            seen.add(m.get("id"))
            models.add(m.get("model"))
            us = m.get("usage") or {}
            u["turns"] += 1
            u["cw"] += us.get("cache_creation_input_tokens", 0)
            u["cr"] += us.get("cache_read_input_tokens", 0)
            u["inp"] += us.get("input_tokens", 0)
            u["out"] += us.get("output_tokens", 0)
        model = "/".join(sorted(x for x in models if x and not x.startswith("<")))
        p = price(model)
        cost = None if p is None else (u["inp"] * p[0] + u["cw"] * p[0] * 1.25 + u["cr"] * p[2] + u["out"] * p[1]) / 1e6
        print(f"main session ({model}): turns={u['turns']} cw={u['cw']} cr={u['cr']} out={u['out']} "
              f"cost={'?' if cost is None else f'${cost:.2f}'}")


if __name__ == "__main__":
    espacio.guard(main)
