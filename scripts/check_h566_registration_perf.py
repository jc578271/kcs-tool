"""Bounded registration work-count regression; no AutoCAD, COM or drawing I/O.

Run: uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py
"""

import copy
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("kl_check", ROOT / "scripts/check_kl_export.py")
kl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kl)
ev = kl.ev


def matching(count):
    h, e, _ = kl.drawing_host(kl.Drawing())
    gs, sts, tks = [], [], []
    for i in range(count):
        x = 100.0 + i * 1000.0
        guide = [kl.Ename(f"g{i}"), x, 0.0, x, 90.0]
        label = [kl.Ename(f"s{i}"), x - 0.6, 98.0, x + 0.6, 100.0]
        gs.append([x, guide])
        sts.append([label[0], [(1, f"Km121+{i}.00")], label, x])
        tks.append([x, [kl.Ename(f"tk{i}"), x - 0.6, 45.0, x + 0.6, 47.0]])
    e["*st-ev*"] = [None, ["LYTRINH"], 0.0, 0.0, ["TEXTK"], tks, sts]
    assoc = e["assoc"]
    counts = {"numeric_assoc_steps": 0, "tk_checks": 0,
              "row_band_tests": 0, "tolerance_builds": 0, "label_bound_reads": 0,
              "index_build_bound_reads": 0}
    nth, building = e["nth"], [False]
    h["perf-box-index"] = h.pop("cp-reg-box-index")
    def box_index(items):
        building[0] = True
        try:
            return ev.invoke("perf-box-index", [items], e, h)
        finally:
            building[0] = False
    def counted_nth(index, value):
        if (index in (1, 2, 3, 4) and isinstance(value, list) and value
                and isinstance(value[0], kl.Ename) and str(value[0]).startswith("s")):
            key = "index_build_bound_reads" if building[0] else "label_bound_reads"
            counts[key] += 1
        return nth(index, value)
    e.update({"nth": counted_nth, "cp-reg-box-index": box_index})
    h["perf-band-meet"] = h.pop("kg-band-meet")
    h["perf-near-tab"] = h.pop("kg-near-tab")
    def band_meet(*args):
        counts["row_band_tests"] += 1
        return ev.invoke("perf-band-meet", list(args), e, h)
    def near_tab(*args):
        counts["tolerance_builds"] += 1
        return ev.invoke("perf-near-tab", list(args), e, h)
    e.update({"kg-band-meet": band_meet, "kg-near-tab": near_tab})

    def counted_assoc(key, items):
        if isinstance(key, (int, float)):
            for pair in items or []:
                counts["numeric_assoc_steps"] += 1
                if pair[0] == key:
                    break
        return assoc(key, items)

    h["perf-tk-hit"] = h.pop("cp-st-tk-hit")
    def tk_hit(*args):
        counts["tk_checks"] += 1
        return ev.invoke("perf-tk-hit", list(args), e, h)
    e.update({"assoc": counted_assoc, "cp-st-tk-hit": tk_hit})
    got = ev.invoke("cp-st-resolve", [None, ["LYTRINH"], gs], e, h)
    expected = [[[100.0 + i * 1000.0, 99.0], kl.Ename(f"g{i}"), kl.Ename(f"s{i}")]
                for i in range(count)]
    assert got == expected, got
    first_counts = counts.copy()
    # Identical bands in another resolve must use that call's guide evidence.
    fresh = [[x, [kl.Ename(f"fresh{i}"), *guide[1:]]]
             for i, (x, guide) in enumerate(gs)]
    again = ev.invoke("cp-st-resolve", [None, ["LYTRINH"], fresh], e, h)
    assert again == [[row[0], kl.Ename(f"fresh{i}"), row[2]]
                     for i, row in enumerate(expected)], again
    return first_counts


def tk_sweep():
    import random
    rng = random.Random(566)
    h, e, _ = kl.drawing_host(kl.Drawing())
    worst = 0
    for off in (None, -.125, 0., .125, 5.5, -1000000.):
        for anchors in ([], [0.], [423501.7627580, 423501.7772884, 423501.8137402],
                        [rng.uniform(-100., 100.) for _ in range(64)]):
            xs = [rng.uniform(-100., 100.) for _ in range(32)]
            for x in anchors:
                xs.extend(x + (off or 0.) + delta for delta in
                          (-.0000011, -.000001, -.0000009, 0., .0000009, .000001, .0000011))
            xs += xs[:4]
            for values, points in ((xs, anchors), (list(reversed(xs)), list(reversed(anchors)))):
                tks = [[x, None] for x in points + points[:2]]
                expected = {x for x in values if ev.invoke("cp-st-tk-hit", [x, off, tks], e, h)}
                minus, count = e["-"], [0]
                def counted_minus(*args):
                    count[0] += 1
                    return minus(*args)
                e["-"] = counted_minus
                try:
                    got = ev.invoke("cp-st-tk-xs", [values, off, tks], e, h)
                finally:
                    e["-"] = minus
                assert set(got or []) == expected, (off, got, expected)
                assert count[0] <= 2 * (len(values) + len(tks)), count
                worst = max(worst, count[0])
    values = [100. + 1000. * i for i in range(128)]
    tks = [[x + .125, None] for x in values]
    minus, count = e["-"], [0]
    def counted_minus(*args):
        count[0] += 1
        return minus(*args)
    e["-"] = counted_minus
    try:
        expected = [x for x in values if ev.invoke("cp-st-tk-hit", [x, -.125, tks], e, h)]
        old_ops, count[0] = count[0], 0
        assert ev.invoke("cp-st-tk-xs", [values, -.125, tks], e, h) == expected
        new_ops = count[0]
    finally:
        e["-"] = minus
    assert old_ops == 16512 and new_ops <= 512, (old_ops, new_ops)
    return {"128_guides_old": old_ops, "128_guides_sweep": new_ops,
            "random_edge_fixture_max": worst}


def different_bands():
    # Consecutive equal bands may reuse evidence; changing/returning bands may not.
    for order in ((0, 1, 2, 3, 4, 5), (0, 2, 1, 3, 4, 5)):
        h, e, _ = kl.drawing_host(kl.Drawing())
        gs, sts, tks, expected = [], [], [], []
        for i in range(6):
            x, y = 100. + 1000. * (i % 2), 200. * (i // 2)
            guide = [kl.Ename(f"g{i}"), x, y, x, y + 90.]
            label = [kl.Ename(f"s{i}"), x - .6, y + 98., x + .6, y + 100.]
            gs.append([x, guide])
            sts.append([label[0], [(1, f"Km121+{i}.00")], label, x])
            tks.append([x, [kl.Ename(f"tk{i}"), x - .6, y + 45., x + .6, y + 47.]])
            expected.append([[x, y + 99.], guide[0], label[0]])
        e["*st-ev*"] = [None, ["LYTRINH"], 0., 0., ["TEXTK"], tks,
                         [sts[i] for i in order]]
        got = ev.invoke("cp-st-resolve", [None, ["LYTRINH"], gs], e, h)
        assert got == [expected[i] for i in order], (order, got)


def registration(count, background):
    site = kl.Drawing()
    for i in range(count):
        x = 100.0 + i * 1000.0
        site.add(f"s{i}", "TEXT", "LYTRINH", (x - .6, 98., x + .6, 100.),
                 text=f"Km121+{i}.00", text_x=x)
        site.add(f"g{i}", "LINE", "DONG", (x, 0., x, 90.))
        site.add(f"tk{i}", "TEXT", "TEXTK", (x - .6, 45., x + .6, 47.),
                 text="TK", text_x=x)
    for i in range(background):
        site.add(f"bg{i}", "HATCH", "OTHER", (i * 2., -40., i * 2. + 1., -39.))
    before = copy.deepcopy(site.ents)
    h, e, out = kl.drawing_host(site)
    out.vars.update({"CMDACTIVE": 0, "UNDOCTL": 1, "OSMODE": 0,
                     "CMDECHO": 1, "MILLISECS": 1000})
    e.update({"*gui-from*": True, "*gui-zone*": [kl.Ename(n) for n in site.ents],
              "*gui-win*": [[0., -50.], [count * 1000., 200.]],
              "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                            ("Text TK", "TEXTK")],
              "*gui-rows*": [("Lý trình", kl.Ename("s0")), ("Dóng TK", kl.Ename("g0")),
                             ("Text TK", kl.Ename("tk0"))],
              "*cpdg-off*": 0., "*cpdg-tk-off*": 0.})
    counts = {"obstacle_assoc_steps": 0, "obstacle_checks": 0, "disjoint_checks": 0,
              "source_cache_visits": 0, "background_box_tests": 0}
    car, meet = e["car"], h.pop("bc-meet")
    h["perf-bc-meet"] = meet
    def counted_car(value):
        if (isinstance(value, list) and len(value) == 6
                and isinstance(value[0], kl.Ename) and value[0] == value[1]):
            counts["source_cache_visits"] += 1
        return car(value)
    def counted_meet(item, window):
        if item and isinstance(item[0], kl.Ename) and str(item[0]).startswith("bg"):
            counts["background_box_tests"] += 1
        return ev.invoke("perf-bc-meet", [item, window], e, h)
    e.update({"car": counted_car, "bc-meet": counted_meet})
    obstacle = e["cp-reg-obst-p"]
    def checked_obstacle(item, box, pad):
        counts["obstacle_checks"] += 1
        if (isinstance(item, list) and len(item) >= 5
                and (item[1] > box[3] + pad or item[3] < box[1] - pad
                     or item[2] > box[4] + pad or item[4] < box[2] - pad)):
            counts["disjoint_checks"] += 1
        return obstacle(item, box, pad)
    e["cp-reg-obst-p"] = checked_obstacle
    assoc = e["assoc"]
    def counted_assoc(key, items):
        if (isinstance(key, kl.Ename) and items and isinstance(items[0], list)
                and len(items[0]) == 6 and isinstance(items[0][0], kl.Ename)):
            for pair in items:
                counts["obstacle_assoc_steps"] += 1
                if pair[0] == key:
                    break
        return assoc(key, items)
    e["assoc"] = counted_assoc
    h.pop("cp-cmd")
    def command(args):
        if args == ["_.UNDO", "_Begin"]:
            out.vars["UNDOCTL"] |= 8
        elif args == ["_.UNDO", "_End"]:
            out.vars["UNDOCTL"] &= ~8
        else:
            raise AssertionError(args)
        return True
    e["cp-cmd"] = command
    h["c:giuak98"] = ev.read_form(kl.without_defun(kl.load_source()("c:GIUAK98"), "*error*"))
    kl.run_body("c:giuak98", e, h)
    assert len(out.created) == 3 * count, (out.created, out.notes)
    assert all(site.ents[name] == ent for name, ent in before.items())
    for key in ("*reg-tags*", "*reg-tree*", "*reg-added*", "*reg-drop*", "*reg-skip*"):
        assert not e.get(key), f"batch cache survived command completion: {key}"
    return counts


def broad_phase():
    """The measured-box prefilter must keep the original first exact blocker."""
    site = kl.Drawing()
    site.add("frame", "LWPOLYLINE", "FRAME", (90., 90., 200., 200.), closed=True)
    site.ents["frame"]["pairs"].extend((10, p) for p in
        ([90., 90.], [200., 90.], [200., 200.], [90., 200.]))
    site.add("wide", "HATCH", "FILL", (-10000., 101., 102., 102.))
    site.add("other", "INSERT", "BLOCK", (101., 101., 140., 140.))
    site.add("touch", "HATCH", "FILL", (103.25, 100., 104., 110.))
    for i in range(256):
        site.add(f"far{i}", "HATCH", "FAR", (i * 2., -40., i * 2. + 1., -39.))
    before = copy.deepcopy(site.ents)
    h, e, out = kl.drawing_host(site)
    item = lambda name: [kl.Ename(name), *site.ents[name]["box"]]
    far = [item(f"far{i}") for i in range(256)]
    candidates = [None, [], [kl.Ename("short"), 0., 0.]]
    obstacles = candidates + far + [item("frame"), item("wide"), item("other")]
    # Original predicate is an independent ordered oracle, not the prefilter.
    for box in ([None, 101., 101., 103., 102.], [None, 210., 210., 211., 211.],
                [None, 90., 110., 91., 111.]):
        for pad in (0., .25, 2.):
            for obs in (obstacles, list(reversed(obstacles)), [item("touch")]):
                expected = next((it for it in obs if e["cp-reg-obst-p"](it, box, pad)), None)
                actual = ev.invoke("cp-reg-blocker", [box, obs, pad], e, h)
                assert actual == expected, (box, pad, actual, expected)
    counts = {"geometry_checks": 0}
    obstacle = e["cp-reg-obst-p"]
    def counted(*args):
        counts["geometry_checks"] += 1
        return obstacle(*args)
    e["cp-reg-obst-p"] = counted
    box = [None, 101., 101., 103., 102.]
    assert ev.invoke("cp-reg-blocker", [box, obstacles, .25], e, h) == item("wide")
    # Two intersecting boxes: the frame's interior clears, then the wide fill blocks.
    assert counts["geometry_checks"] == 2, counts
    assert ev.invoke("cp-reg-blocker", [box, [item("touch")], .25], e, h) == item("touch")
    assert ev.invoke("cp-reg-blocker", [box, [item("touch")], .2499999], e, h) is None
    assert site.ents == before and not out.created
    return counts


def box_index():
    import random
    rng = random.Random(566)
    h, e, _ = kl.drawing_host(kl.Drawing())
    h["perf-box-mid"] = h.pop("bc-mid")
    mids = [0]
    def counted_mid(*args):
        mids[0] += 1
        return ev.invoke("perf-box-mid", list(args), e, h)
    e["bc-mid"] = counted_mid
    items = []
    for i in range(96):
        x, y = rng.randrange(-100, 101), rng.randrange(-100, 101)
        w, height = rng.choice((0., 1., 10., 200.)), rng.choice((0., 1., 10., 200.))
        items.append([kl.Ename(f"b{i}"), x, y, x + w, y + height])
    items += [items[0], items[0], [kl.Ename("wide"), -10000., -10000., 10000., 10000.]]
    for sequence in (items, list(reversed(items))):
        mids[0] = 0
        tree = ev.invoke("cp-reg-box-index", [sequence], e, h)
        assert mids[0] <= 2 * len(sequence), (len(sequence), mids[0])
        for i in range(48):
            it = sequence[i]
            windows = [[[it[1], it[2]], [it[3], it[4]]],
                       [[it[3], it[4]], [it[3], it[4]]]]
            for win in windows:
                expected = [b for b in sequence if not
                            (b[3] < win[0][0] or b[1] > win[1][0]
                             or b[4] < win[0][1] or b[2] > win[1][1])]
                got = ev.invoke("cp-reg-box-query", [tree, win], e, h)
                assert (got or []) == expected, (win, got, expected)
        for axis in (0, 1):
            for lo, hi in ((None, None), (0., None), (None, 0.), (0., 0.), (50., 80.)):
                expected = [b for b in sequence if
                            (lo is None or b[3 + axis] >= lo)
                            and (hi is None or b[1 + axis] <= hi)]
                got = ev.invoke("cp-reg-box-band", [tree, axis, lo, hi], e, h)
                assert (got or []) == expected, (axis, lo, hi, got)
    assert ev.invoke("cp-reg-box-index", [None], e, h) is None
    assert not ev.invoke("cp-reg-box-query", [None, [[0., 0.], [1., 1.]]], e, h)
    try:
        ev.invoke("cp-reg-box-index", [[[kl.Ename("bad"), 10., 0., 1., 1.]]], e, h)
    except RuntimeError as exc:
        assert str(exc) == "H566 stopped"
    else:
        raise AssertionError("invalid measured box was silently indexed")


def indexed_registration():
    # Compare the indexed path to the unchanged flat-cache path, including
    # a wide retired tag whose old box would block another source station.
    for blocked in (False, True):
        baseline = kl.Drawing()
        for i, x in enumerate((100., 200.)):
            baseline.add(f"g{i}", "LINE", "DONG", (x, 0., x, 100.))
            baseline.add(f"s{i}", "TEXT", "LYTRINH", (x - .6, 98., x + .6, 100.),
                         text=f"Km121+{i}.00", text_x=x)
        assert kl.register_guide(baseline, "g0", "s0")
        old_tags = [name for name, ent in baseline.ents.items()
                    if ent["typ"] == "TEXT" and ent["lay"].startswith("H566_")]
        assert len(old_tags) == 1
        baseline.ents[old_tags[0]]["box"] = (201., 101., 240., 140.)
        if blocked:
            baseline.add("fill", "HATCH", "FILL", (101., 101., 140., 140.))
        results = []
        for indexed in (False, True):
            site = copy.deepcopy(baseline)
            original = {n: copy.deepcopy(ent) for n, ent in site.ents.items()
                        if not ent["lay"].startswith("H566_")}
            h, e, out = kl.drawing_host(site)
            e.update({"*gui-from*": True, "*reg-batch*": True,
                      "*gui-zone*": [kl.Ename(n) for n in site.ents]})
            e["*reg-marks*"] = ev.invoke("cp-reg-marks", [], e, h)
            e["*reg-tags*"] = ev.invoke("cp-reg-tag-boxes", [e["*reg-marks*"]], e, h)
            e["*reg-obs*"] = [[kl.Ename(n), kl.Ename(n), *ent["box"]]
                              for n, ent in site.ents.items()]
            if indexed:
                items = [row[1:] for row in reversed(e["*reg-obs*"])]
                e["*reg-tree*"] = [True, ev.invoke("cp-reg-box-index", [items], e, h)]
            outcomes = [ev.invoke("cp-reg-one", [kl.Ename(g), kl.Ename(s)], e, h)
                        for g, s in (("g0", "s0"), ("g1", "s1"), ("g0", "s0"))]
            assert all(site.ents[n] == ent for n, ent in original.items())
            assert all(str(row[0]) in site.ents for row in e.get("*reg-added*") or [])
            assert all(str(row[0]) in site.ents for row in e["*reg-tags*"][1:])
            if indexed and not blocked:
                assert kl.Ename(old_tags[0]) in e["*reg-drop*"]
            assert e.get("*reg-skip*") is None, "row exclusions escaped dynamic scope"
            results.append((site.ents, out.created, outcomes,
                            [str(n) for n in out.notes if "Bỏ qua đăng ký" in str(n)]))
        assert results[0] == results[1], (blocked, results)


def indexed_clearance():
    # Reuse all four 32-attempt, geometry-change and Escape oracles with the
    # flat obstacle list replaced by the actual measured-box index.
    host = kl.drawing_host
    def indexed_host(site):
        h, e, out = host(site)
        put = e["cp-reg-tag-put"]
        def indexed_put(*args):
            values = list(args)
            tree, skip = e.get("*reg-tree*"), e.get("*reg-skip*")
            e["*reg-tree*"] = [True, ev.invoke("cp-reg-box-index", [values[3]], e, h)]
            e["*reg-skip*"] = [kl.Ename("own-guide")]
            values[3] = None
            try:
                return put(*values)
            finally:
                e["*reg-tree*"], e["*reg-skip*"] = tree, skip
        e["cp-reg-tag-put"] = indexed_put
        return h, e, out
    kl.drawing_host = indexed_host
    try:
        kl.case_registration_clearance_reads()
    finally:
        kl.drawing_host = host


def thresholds():
    h, e, _ = kl.drawing_host(kl.Drawing())
    for xs in ([], [100.0], [100.0, 100.0], [-5., 0., 5., 95., 100., 105.],
               [423501.7627580, 423501.7772884, 423501.8137402]):
        tab = ev.invoke("kg-near-tab", [xs], e, h)
        queries = list(xs)
        for x in xs:
            queries.extend(x + delta for delta in (-.0010001, -.001, .001, .0010001))
        for a, b in zip(sorted(set(xs)), sorted(set(xs))[1:]):
            queries.extend((a + b) / 2 + delta for delta in (-1e-7, 0., 1e-7))
        for off in (-.125, 0., 5.5):
            for target in queries:
                tx = target - off
                expected = {x for x in xs if ev.invoke("kg-near", [x, tab, tx, off], e, h)}
                actual = ev.invoke("kg-near-xs", [xs, tab, tx, off], e, h)
                assert set(actual or []) == expected, (xs, tx, off, actual, expected)
    # A missing old tag box must stop, not silently stop blocking other labels.
    site = kl.Drawing()
    site.add("old", "TEXT", "H566_lytrinh", (10., 20., 110., 24.), text="H566")
    h, e, out = kl.drawing_host(site)
    marks = [["key", "TAG", kl.Ename("old")]]
    got = ev.invoke("cp-reg-tag-boxes", [marks], e, h)
    assert got == [True, [kl.Ename("old"), kl.Ename("old"), 10., 20., 110., 24.]], got
    catch = e["vl-catch-all-apply"]
    e["vl-catch-all-apply"] = lambda fn, args: (kl.CatchError() if fn == "bc-ent-box"
                                               else catch(fn, args))
    try:
        ev.invoke("cp-reg-tag-boxes", [marks], e, h)
    except RuntimeError as exc:
        assert str(exc) == "H566 stopped"
    else:
        raise AssertionError("unreadable old tag was silently omitted")
    assert not out.created
    # A failed NEW cache read happens before retirement: the old set survives.
    site = kl.Drawing()
    site.add("g", "LINE", "DONG", (100., 0., 100., 100.))
    site.add("s", "TEXT", "LYTRINH", (99.4, 98., 100.6, 100.),
             text="Km121+0.00", text_x=100.)
    assert kl.register_guide(site, "g", "s")
    before = copy.deepcopy(site.ents)
    h, e, out = kl.drawing_host(site)
    e.update({"*gui-from*": True, "*gui-zone*": [kl.Ename(n) for n in site.ents],
              "*reg-batch*": True})
    e["*reg-marks*"] = ev.invoke("cp-reg-marks", [], e, h)
    e["*reg-tags*"] = ev.invoke("cp-reg-tag-boxes", [e["*reg-marks*"]], e, h)
    e["*reg-obs*"] = [[kl.Ename(n), kl.Ename(n), *ent["box"]] for n, ent in site.ents.items()]
    e["*reg-tree*"] = [True, ev.invoke("cp-reg-box-index",
                                      [[row[1:] for row in reversed(e["*reg-obs*"])]], e, h)]
    catch, measured = e["vl-catch-all-apply"], []
    def fail_new_box(fn, args=None):
        if (fn == "bc-ent-box" and args[0] in out.created
                and site.ents[args[0]]["typ"] == "TEXT"):
            measured.append(args[0])
            if len(measured) == 2:
                return kl.CatchError()
        return catch(fn, args)
    e["vl-catch-all-apply"] = fail_new_box
    assert not ev.invoke("cp-reg-one", [kl.Ename("g"), kl.Ename("s")], e, h)
    assert len(measured) == 2 and not out.created, (measured, out.created)
    assert site.ents == before, "failed cache measurement retired the old registration"


def main():
    thresholds()
    different_bands()
    box_index()
    indexed_registration()
    indexed_clearance()
    pairs = [(n, matching(n)) for n in (12, 24, 96)]
    tags = registration(16, 512)
    print("Matching work:", pairs)
    print("Owned-tag obstacle lookup work:", tags)
    for n, counts in pairs:
        assert counts["numeric_assoc_steps"] <= 4 * n * n, counts
        assert counts["tk_checks"] == 0, counts
        assert counts["row_band_tests"] <= n, counts
        assert counts["tolerance_builds"] <= 2, counts
        assert counts["label_bound_reads"] <= 64 * n, counts
    assert tags["obstacle_assoc_steps"] <= 2 * 16 * 16, tags
    assert tags["disjoint_checks"] == 0, tags
    assert tags["source_cache_visits"] <= 4 * 512, tags
    assert tags["background_box_tests"] <= 4 * 512, tags
    print("Measured-box broad phase:", broad_phase())
    print("Exact TK sweep max bounded subtraction calls:", tk_sweep())
    print("PASS: indexed boxes/axis queries equal ordered flat oracles with duplicates; "
          "registration replacement, retired-wide-tag and failure outputs match the flat path; "
          "all 32 attempts/geometry-change/Escape checks pass through the index; "
          "whole-zone per-row copies removed; exact first blocker/padding/contact and "
          "source immutability preserved")
    print("OFFLINE ONLY: bounded operation counts, not native timings or Undo acceptance")


if __name__ == "__main__":
    main()
