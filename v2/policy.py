import re

from .creator import OPTIONS, checked, text


def changes(policy):
    permitted = {"hold": [None]}
    for name, opts in OPTIONS.items():
        current = policy[name]
        permitted[name] = [
            v
            for v in opts
            if v != current
            and (
                abs(v - current) == 1
                if isinstance(v, int)
                else (name != "focus" or current == "balanced" or v == "balanced")
            )
        ]
    return permitted


def review(record, ask):
    before = record["before"]
    menu = changes(before)
    turns = {
        f"{p}:{x['turn']}": {
            k: x[k] for k in ("word", "guess", "correct", "support", "donors", "rival")
        }
        for p, trace in record["traces"].items()
        for x in trace
    }

    def decide(r):
        key, v = r["control"], r["value"]
        if key not in menu or v not in menu[key] or type(v) is not type(menu[key][0]):
            raise ValueError("Choose a single allowed move")
        if r["evidence"] not in turns:
            raise ValueError("Cite one existing fan:turn ID")
        after = before.copy()
        if key != "hold":
            after[key] = v
        note = {
            k: text(r[k])
            for k in ("reason", "prediction", "alternative", "risk", "evidence")
        }
        if key == "hold" and re.search(
            r"\b(?:if|when)\b.{0,70}\b(?:chang\w*|shift\w*|increas\w*|decreas\w*|switch\w*)\b",
            note["prediction"],
            re.I,
        ):
            raise ValueError(
                "Hold must forecast unchanged settings, not a hypothetical edit"
            )
        return after, dict(control=key, value=v, **note)

    return checked(
        ask,
        "review",
        "All three fans should solve 5 or 6 entries each. Diagnose the earliest important mismatch. "
        "Compare two explanations. Change exactly one creator setting from the menu or hold with null. "
        "If holding, forecast outcomes with settings unchanged. Put other proposals only in alternative. "
        "Never change player memory, tools, rules or reviewer authority. Predict what will change next. "
        'Return {"control":"hold","value":null,"reason":"...","alternative":"...",'
        '"prediction":"testable outcome","risk":"...","evidence":"sports_fan:1"}.',
        dict(
            controls=before,
            scores=record["scores"],
            menu=menu,
            plans=record["plans"],
            turns=turns,
            entries=record["entries"],
            memory=record.get("memory_tags", {}),
            layout=record.get("layout", {}),
        ),
        decide,
    )
