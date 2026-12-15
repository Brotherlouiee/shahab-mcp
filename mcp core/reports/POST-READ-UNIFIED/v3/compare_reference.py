"""R16 and U13. Run from mcp core with an extracted owner reference directory and a verbose regression log."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qsl


def require(value, check):
    if not value:
        raise ValueError(check)


def read_pinned(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected, path.name)
    return data


def compare(pairs, entry):
    fields = entry["form_fields"]
    require(len(pairs) == len(fields) == 57, "field count")
    require(len(set(name for name, value in pairs)) == 56, "unique names")
    hidden = {}
    for i, (field, (key, value)) in enumerate(zip(fields, pairs, strict=True)):
        require((field["name"], field["length"]) == (key, len(value)), ("field", i))
        if field["value"] == "[REDACTED]":
            hidden[i] = len(value)
        else:
            require(value == field["value"], ("visible value", i))
    require(hidden == {47:0, 50:0, 51:10, 52:26, 53:128, 54:296, 55:5, 56:5}, "redactions")
    form = entry["branch_form"]
    require((form["name"], form["id"]) == ("content_search_form_210660", None), "form identity")
    table = entry["html_structure"]["tables"][0]
    require(table["rows"] == 21 and table["parent"]["id"] == "no-more-tables", "table")
    require(table["headers"] == ["ردیف","عنوان","نوع مرکز","استان/شهر","توضیحات","بارکد دوبعدی"], "headers")
    return dict(index=entry["index"], pairs=len(pairs), visible=57-len(hidden),
                redacted_lengths=hidden, form_id=form["id"], table_rows=table["rows"])


def inventory(ids, actual):
    require(len(ids) == len(set(ids)) == 147, "baseline inventory")
    require(len(actual) == len(set(actual)) == 147 and set(ids) == set(actual), "regression ids")


def negative(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise AssertionError("difference was missed")


def main(ref, log):
    witness = read_pinned(ref/"POST-CONTRACT-EVIDENCE.json",
                          "204eb1b8da69931ae3c030d5787f0c831fc199b5dd13c53036024cfe6572beee")
    ids = read_pinned(ref/"historical-regression-ids.txt",
                      "1ff4f07d1911aebb2d14907c27fbbb6256ef639bdd292fe3e56fe315701144a5").decode().splitlines()
    doc = json.loads(witness)
    require((doc["har_entries"], doc["post_count"]) == (111, 3), "capture counts")
    posts = [e for e in doc["relevant_entries"] if e["method"] == "POST"]
    require([e["index"] for e in posts] == [2,38,75], "indices")
    raw = Path("tests_candidate/reference/catalogue.form").read_bytes()
    pairs = parse_qsl(raw.decode("ascii"), keep_blank_values=True, strict_parsing=True)
    checked = [compare(pairs, post) for post in posts]
    rejected = sum(negative(compare, bad, posts[0]) for bad in
                   (pairs[:-1], pairs[1:2]+pairs[:1]+pairs[2:],
                    pairs[:47]+[(pairs[47][0],"X")]+pairs[48:],
                    pairs[:-1]+[("Other","SND02")]))
    actual = re.findall(r"^test_\w+ \(([^)]+)\) \.\.\.", log.read_text(), re.M)
    inventory(ids, actual)
    rejected += sum(negative(inventory, ids, bad) for bad in
                    (actual[:-1], actual[:-1]+actual[:1], actual[:-1]+["unexpected"]))
    print(json.dumps(dict(har_entries=111, synthetic_sha256=sha256(raw).hexdigest(),
                          posts=checked, exact_id_set=True, order_equal=ids==actual,
                          negative_checks=rejected, actual_historical_ids=actual), indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
