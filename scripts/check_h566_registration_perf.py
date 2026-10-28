"""Bounded H566 registration/export work counts; no AutoCAD, COM or drawing I/O.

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
              "*cpdg-off*": 0., "*cpdg-tk-off*": 0., "*cpdg-rad*": 3.125})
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
    h["h566-op-giuak98"] = ev.read_form(kl.without_defun(kl.load_source()("h566-op-giuak98"), "*error*"))
    kl.run_body("h566-op-giuak98", e, h)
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
    # The surviving command-local marker index equals the standalone reader.
    for indexed in (False, True):
        site = kl.Drawing()
        for i, x in enumerate((100., 200.)):
            site.add(f"g{i}", "LINE", "DONG", (x, 0., x, 100.))
            site.add(f"s{i}", "TEXT", "LYTRINH", (x - .6, 98., x + .6, 100.),
                     text=f"Km121+{i}.00", text_x=x)
        assert kl.register_guide(site, "g0", "s0")
        original = copy.deepcopy({n: ent for n, ent in site.ents.items()
                                  if not ent["lay"].startswith("H566_")})
        h, e, out = kl.drawing_host(site)
        e.update({"*reg-batch*": indexed, "*cpdg-rad*": 3.125})
        e["*reg-marks*"] = ev.invoke("cp-reg-marks", [], e, h)
        for g, s in (("g0", "s0"), ("g1", "s1"), ("g0", "s0")):
            assert ev.invoke("cp-reg-one", [kl.Ename(g), kl.Ename(s)], e, h)
            marks = ev.invoke("cp-reg-marks", [], e, h)
            if indexed:
                assert sorted(e["*reg-marks*"]) == sorted(marks)
        assert len(marks) == 6 and sum(m[1] == "TAG" for m in marks) == 2
        assert all(site.ents[n] == ent for n, ent in original.items())


def indexed_clearance():
    # Spatial/obstacle predicates remain independent, not registration prerequisites.
    kl.case_registration_clearance_reads()
    kl.case_registration_proxy_evidence()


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
    # A failed circle read-back precedes retirement; old output stays exact.
    site = kl.Drawing()
    site.add("g", "LINE", "DONG", (100., 0., 100., 100.))
    site.add("s", "TEXT", "LYTRINH", (99.4, 98., 100.6, 100.),
             text="Km121+0.00", text_x=100.)
    assert kl.register_guide(site, "g", "s")
    before = copy.deepcopy(site.ents)
    h, e, out = kl.drawing_host(site)
    e.update({"*reg-batch*": True, "*cpdg-rad*": 3.125})
    e["*reg-marks*"] = ev.invoke("cp-reg-marks", [], e, h)
    original_index = copy.deepcopy(e["*reg-marks*"])
    make = e["entmake"]
    def fail_circle(pairs):
        result = make(pairs)
        if any(p[0] == 0 and p[1] == "CIRCLE" for p in pairs):
            out.xdata_modes[out.created[-1]] = "error"
        return result
    e["entmake"] = fail_circle
    assert not ev.invoke("cp-reg-one", [kl.Ename("g"), kl.Ename("s")], e, h)
    assert not out.created and site.ents == before
    assert e["*reg-marks*"] == original_index


def export_drawing(count, background):
    site = kl.Drawing()
    for i in range(count):
        x, y = 100. + 200. * (i % 3), 200. * (i // 3)
        site.add(f"s{i}", "TEXT", "LYTRINH", (x - .6, y + 98., x + .6, y + 100.),
                 text=f"Km35+{i * 20}.00", text_x=x)
        site.add(f"g{i}", "LINE", "DONG", (x, y, x, y + 90.))
        for suffix, height, value in (("low", 60., "999.99"), ("high", 70., "201.32")):
            site.add(f"tk{i}:{suffix}", "TEXT", "TEXTK",
                     (x - .35, y + height, x + .85, y + height + 2.),
                     text=value, text_x=x + .25)
        site.add(f"q{i}", "LWPOLYLINE", "KL", (x - 2., y + 86., x + 2., y + 90.),
                 closed=True, area=12.)
        site.ents[f"q{i}"]["pairs"].extend((10, p) for p in
            ([x - 2., y + 86.], [x + 2., y + 87.],
             [x + 2., y + 90.], [x - 2., y + 89.]))
    for i in range(count):
        assert kl.register_guide(site, f"g{i}", f"s{i}", tkoff=-.25)
    for i in range(background):
        site.add(f"bg{i}", "LINE", "OTHER", (10000. + i, -40., 10001. + i, -39.))
    return site


def export_work(check=True):
    """Exercise both complete exports, including the normally stubbed cell gather."""
    from collections import Counter
    import csv

    def observe(command, count, background, radius):
        site = export_drawing(count, background)
        before = copy.deepcopy(site.ents)
        h, e, out = kl.drawing_host(site)
        # The ordinary CSV checker stubs this expensive native path. Evaluate it here.
        h["cpg-sects"] = ev.read_form(kl.load_source()("cpg-sects"))
        e.update({"*cpdg-off*": 0., "*cpdg-tk-off*": -.25,
                  "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                                ("Text TK", "TEXTK")]})
        out.vars["MILLISECS"] = 1000  # A synthetic clock, never a speed measurement.
        ops = kl.host_ops(e, h)
        calls, boxes, selects, native = Counter(), Counter(), [], Counter()
        for name in ("vlax-ename->vla-object", "vlax-erased-p", "ssname", "ssnamex",
                     "sslength", "handent", "tblsearch", "tblnext", "trans", "getvar",
                     "vl-registry-read", "getfiled", "findfile", "open", "close", "write-line",
                     "vl-load-com", "vlax-variant-value", "vlax-safearray->list", "vlax-release-object"):
            original = e[name]
            def tracked(*args, name=name, original=original):
                native[name] += 1
                out.vars["MILLISECS"] += {"getfiled": 5000, "write-line": 7, "close": 3}.get(name, 0)
                return original(*args)
            e[name] = tracked
        evaluate, catch, select = ev.evaluate, e["vl-catch-all-apply"], e["ssget"]
        traced = {"cpg-sects", "bc-gather", "bc-cells", "cp-wall-drop", "tb-segs",
                  "cpg-off", "ltq-tk-for", "ltq-st-col", "ltq-shape", "cp-reg-same-space",
                  "ltq-tk-top", "ltq-tknum", "cpg-station-m", "h566-polyverts"}
        def counted(form, env, helpers):
            if isinstance(form, list) and form and isinstance(form[0], str) and form[0] in traced:
                calls[form[0]] += 1
            return evaluate(form, env, helpers)
        def counted_catch(fn, args=None):
            if fn == "bc-ent-box":
                boxes[str(args[0])] += 1
            if fn == "vlax-curve-getarea":
                calls[fn] += 1
            return catch(fn, args)
        def counted_select(mode, *args):
            got = select(mode, *args)
            selects.append((mode, args, len(got or [])))
            return got
        e.update({"vl-catch-all-apply": counted_catch, "ssget": counted_select})
        ev.evaluate = counted
        try:
            box = [[0., -10.], [600., 110.]]  # Later rows still constrain TK ownership.
            args = [["LYTRINH"], ["KL"], box, radius]
            if command == "ltq-report":
                args = [["LYTRINH"], ["KL"], ["TEXTK"], box, -.25, radius]
            ev.invoke(command, args, e, h)
        finally:
            ev.evaluate = evaluate
        assert site.ents == before and not out.created and not out.edmods
        assert not out.store_writes and not out.commands, (out.store_writes, out.commands)
        assert out.closed == 1 and len(out.lines) == 5, (out.lines, out.notes)
        if check:
            prefix = "XH" if command == "ltq-report" else "KL"
            timings = [n for n in out.notes if isinstance(n, str) and "[H566 time]" in n]
            for label, seconds in (("tong-truoc-hop-file", "0.000"),
                                   ("hop-chon-file", "5.000"),
                                   ("tong-gom-hop-file", "5.038")):
                assert any(n.endswith(f"[H566 time] {prefix}/{label}: {seconds}s")
                           for n in timings), timings
            assert not e["*ltq-spaces*"] and not e["*ltq-hits*"], "report evidence leaked"
        data = list(csv.reader(out.lines[1:]))
        if command == "ltq-report":
            assert len(data[0]) == 12 and "Htim raw" not in data[0], data[0]
            for i, row in enumerate(data[1:]):
                assert len(row) == 12 and row[0] == f"Km35+{i * 20}.00", row
                assert row[3:8] == ["-2.000", "200.320", "2.000", "201.320", "OK"], row
                assert row[9:] == ["201.320", f"{100. + 200. * i:.3f}", "90.000"], row
        else:
            assert data[0] == ["Ly trinh", "Ly trinh (m)", "DT KL (m2)"], data
            assert data[1:] == [[f"Km35+{i * 20}.00", f"{35000. + i * 20:.3f}", "12.000"]
                                for i in range(3)], data
        props = Counter(api for api, _ in out.com_reads)
        source_align = Counter(str(n) for api, n in out.com_reads if api == "Alignment")
        details = {"host": ops.copy(), "calls": dict(calls), "properties": dict(props),
                   "native": dict(native),
                   "background_boxes": sum(v for n, v in boxes.items() if n.startswith("bg")),
                   "station_alignment_max": max((v for n, v in source_align.items()
                                                 if n.startswith("s")), default=0),
                   "selections": list(selects)}
        diagnostics = [n for n in out.notes if not isinstance(n, str) or "[H566 time]" not in n]
        lines = list(out.lines)
        if check and command == "ltq-report":
            # Same evaluator session, edited evidence: nothing may survive a report.
            for owners, height in ((["Other"], "999.990"), (["Other", "Other"], "")):
                for suffix, owner in zip(("high", "low"), owners):
                    site.ents[f"tk0:{suffix}"]["owner"] = owner
                snapshot = copy.deepcopy(site.ents)
                out.lines.clear()
                ev.invoke(command, args, e, h)
                data = list(csv.reader(out.lines[1:]))
                assert data[1][9] == height, data[1]
                assert data[1][7] == ("OK" if height else "không có Text TK cục bộ"), data[1]
                assert data[2][9] == "201.320", data[2]
                assert site.ents == snapshot and not e["*ltq-spaces*"] and not e["*ltq-hits*"]
            # A cached nil is unknown/empty evidence, not a cache miss or a retry.
            reads = len(out.com_reads)
            e["*ltq-spaces*"] = [[kl.Ename("tk0:high")]]
            assert not ev.truth(ev.invoke("ltq-space-of", [kl.Ename("tk0:high")], e, h))
            assert len(out.com_reads) == reads
            e["*ltq-spaces*"] = None
            registered = ev.invoke("cp-reg-dongs", [None, ["LYTRINH"]], e, h)
            top = ev.invoke("cp-reg-tdot", [registered[0][1]], e, h)
            e["*ltq-hits*"] = [[top]]
            scans = calls["ltq-st-col"]
            assert not ev.truth(ev.invoke("ltq-tk-for", [registered[0], registered, [],
                                                       -.25, [], None, "Model"], e, h))
            assert calls["ltq-st-col"] == scans, "empty hits were recomputed"
            e["*ltq-hits*"] = None
            out.xdata_modes[str(top)] = "error"
            out.lines.clear()
            try:
                ev.invoke(command, args, e, h)
            except RuntimeError as exc:
                assert str(exc) == "H566 stopped"
            else:
                raise AssertionError("unreadable marker evidence did not stop report")
            assert not out.lines and not e["*ltq-spaces*"] and not e["*ltq-hits*"]
        return details, lines, diagnostics

    results = {}
    for command, count, background, radius in (("cpg-export", 3, 32, 3.125),
                                               ("cpg-export", 3, 0, None),
                                               ("ltq-report", 12, 32, 3.125)):
        detail, lines, diagnostics = observe(command, count, background, radius)
        key = f"{command} radius={radius} rows={count} background={background}"
        results[key] = (detail, lines, diagnostics)
        print("Export work:", key, detail)
    if check:
        positive, unlimited, quad = [value[0] for value in results.values()]
        assert positive["calls"].get("cpg-sects", 0) == positive["background_boxes"] == 0, positive
        assert unlimited["calls"]["cpg-sects"] == 1, unlimited  # No-radius geometry stays.
        assert positive["host"]["ssget_x"] == 4 and positive["host"]["bbox"] == 6, positive
        assert quad["host"]["ssget_x"] == 4 and quad["host"]["bbox"] == 48, quad
        assert not quad["calls"].get("cpg-off") and not quad["calls"].get("tb-segs"), quad
        assert quad["calls"]["ltq-st-col"] == 12, quad  # One match scan for EVERY row.
        assert quad["station_alignment_max"] == 1, quad  # Reuse the current station snapshot.
        assert quad["properties"]["OwnerID"] <= 108, quad
        for radius in (0., -1., 1e-12, "invalid"):
            detail, _, _ = observe("cpg-export", 3, 0, radius)
            assert detail["calls"].get("cpg-sects", 0) == int(radius != 1e-12), (radius, detail)
        print("PASS: complete export CSV/diagnostics, radius-boundary cell scope, command-local "
              "read bounds and synthetic pre-dialog/dialog/write/total accounting")
    return results


def fixed_export_work(count=81, selected=1, check=True, command="ltq-report", mutate=None):
    """Whole-drawing cost with a fixed picked window, not synthetic wall time."""
    from collections import Counter
    site = export_drawing(count, 2048)
    for i in range(count * 12):
        x, y = 10000. + i * 10., 50000.
        site.add(f"extra-tk{i}", "TEXT", "TEXTK", (x, y, x + 1., y + 2.),
                 text="not a datum" if i % 2 else "999.99", text_x=x)
        site.add(f"extra-kl{i}", "LWPOLYLINE", "KL", (x, y, x + 1., y + 2.),
                 closed=True, area=2.)
    for i in range(count):
        x = 20000. + i * 10.
        site.add(f"heading{i}", "MTEXT", "LYTRINH", (x, 100., x + 1., 102.),
                 text=f"Km36+{i}.00", text_x=x)
    snapshot = copy.deepcopy(site.ents)
    h, e, out = kl.drawing_host(site)
    if mutate:
        name, old, new = {
            "tk-full-scan": ("ltq-tk-xs", "(and *LTQ-TK-INDEX*", "(and nil"),
            "duplicate-read": ("h566-read", "(h566-object en)",
                               "(progn (h566-live-p en) (vlax-ename->vla-object en))"),
            "duplicate-visible": ("cp-source-visible-p", "(and en (setq ed",
                                  "(and en (h566-live-p en) (setq ed"),
            "duplicate-alignment": ("ltq-tks", "'kg-text-x-read", "'kg-text-x"),
            "large-owner-alist": ("ltq-report", "(foreach row all\n        (setq en (cp-reg-tdot (cadr row)))",
                "(foreach en (append (mapcar (function (lambda (r) (cp-reg-tdot (cadr r)))) all) "
                "(mapcar 'caddr tks))"),
        }[mutate]
        text = kl.load_source()(name).replace("\r\n", "\n")
        assert text.count(old) == 1, (name, old)
        h[name] = ev.read_form(text.replace(old, new))
    e.update({"*cpdg-off*": 0., "*cpdg-tk-off*": -.25,
              "*gui-lay*": [("Lý trình", "LYTRINH"), ("Dóng TK", "DONG"),
                            ("Text TK", "TEXTK")]})
    out.vars["MILLISECS"] = 1000
    counts, phases, stack = Counter(), {}, []
    invoke, evaluate, catch = ev.invoke, ev.evaluate, e["vl-catch-all-apply"]
    def counted_evaluate(form, env, helpers):
        name = form[0] if isinstance(form, list) and form and isinstance(form[0], str) else None
        if name in helpers:
            stack.append(name)
            counts["defun:" + name] += 1
            try:
                result = evaluate(form, env, helpers)
                if name == "ltq-tk-xs" and len(stack) > 1:
                    counts["visits:" + stack[-2] + ":tk"] += len(result or [])
                return result
            finally:
                stack.pop()
        if isinstance(form, list) and form:
            if form[:3] in (["foreach", "tk", "tks"], ["foreach", "st", "sts"]):
                counts["visits:" + stack[-1] + ":" + form[1]] += len(env[form[2]] or [])
            if len(form) == 3 and form[0] == "assoc" and form[2] == "*ltq-spaces*":
                key = evaluate(form[1], env, helpers)
                for pair in env.get("*ltq-spaces*") or []:
                    counts["space_assoc_steps"] += 1
                    if pair[0] == key:
                        break
        return evaluate(form, env, helpers)
    def counted_catch(fn, args=None):
        if fn == "bc-ent-box":
            counts["bbox"] += 1
            if str(args[0]).startswith("bg"):
                counts["background_bbox"] += 1
        return catch(fn, args)
    for name in ("ssget", "ssname", "sslength", "tblsearch", "tblnext",
                 "vlax-ename->vla-object", "vlax-erased-p", "trans"):
        original = e[name]
        def tracked(*args, name=name, original=original):
            counts[name] += 1
            return original(*args)
        e[name] = tracked
    clock = h.pop("h566-perf")
    h["fixed-clock"] = clock
    def clocked(label, tick):
        if label:
            phases[label] = (counts.copy(), Counter(api for api, _ in out.com_reads))
        return invoke("fixed-clock", [label, tick], e, h)
    e.update({"h566-perf": clocked, "vl-catch-all-apply": counted_catch})
    ev.evaluate = counted_evaluate
    try:
        # The first selected rows are contiguous by Y; one row also clips X.
        box = [[0., -10.], [150., 110. + 200. * (selected - 1)]]
        args = [["LYTRINH"], ["KL"], box, 3.125]
        if command == "ltq-report":
            args = [["LYTRINH"], ["KL"], ["TEXTK"], box, -.25, 3.125]
        ev.invoke(command, args, e, h)
    finally:
        ev.evaluate = evaluate
    assert site.ents == snapshot and not out.created and not out.edmods
    assert not out.store_writes and not out.commands
    assert not e["*ltq-spaces*"] and not e["*ltq-hits*"]
    properties = Counter(api for api, _ in out.com_reads)
    diagnostics = [n for n in out.notes if not isinstance(n, str) or "[H566 time]" not in n]
    if check:
        assert len(out.lines) >= 3 and out.closed == 1, (out.lines, diagnostics)
        assert properties["GetXData"] == 3 * count, properties
        assert counts["background_bbox"] == 0, counts
        if command == "ltq-report":
            assert counts["defun:ltq-st-col"] == count, counts
            assert counts["defun:ltq-shape"] == len(out.lines) - 2, counts
            assert counts["space_assoc_steps"] < 16 * count * count, counts
            assert counts["visits:ltq-tk-for:tk"] <= count * count, counts
            assert counts["defun:cp-source-visible-p"] == 29 * count, counts
            assert counts["vlax-ename->vla-object"] <= 112 * count + 3 * selected, counts
    return counts, properties, phases, ("\r\n".join(out.lines)).encode("utf-8"), diagnostics


def export_equivalence_digest():
    """Include every existing CSV/refusal scenario, not just the driving fixture."""
    import contextlib
    import hashlib
    import io
    hosts, factory = [], kl.drawing_host
    def observed(*args, **kwargs):
        h, e, out = factory(*args, **kwargs)
        hosts.append(out)
        return h, e, out
    kl.drawing_host = observed
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            kl.main()
    finally:
        kl.drawing_host = factory
    result = [(out.lines, [n for n in out.notes
                          if not isinstance(n, str) or "[H566 time]" not in n]) for out in hosts]
    return len(hosts), hashlib.sha256(repr(result).encode("utf-8")).hexdigest()


def fixed_export_checks():
    import hashlib
    # Captured from the exact continuation input (before these reader/index changes);
    # re-captured after the native-scale collinear cases in check_kl_export.py,
    # then after calibration recovery and the accepted 179-degree cutoff.
    # Re-captured once more for the generalized-outline policy: 656 -> 792
    # synthetic hosts from the genuine 3/5/6-corner rotation x winding x closing-
    # repeat matrix (116), the new native five-corner, negative-dot spike,
    # late-duplicate, late-cross, seam-touch, reduction-hidden-cross,
    # all-collinear and too-few fixtures (8), the heavy unfitted 2D POLYLINE
    # pentagon (1) and the direct ltq-norm degeneracy call (1). The additional
    # 12 sharp-triangle rotation/winding/closing cases ensure a real acute corner
    # is never mistaken for collinear backtracking. Valid nonquad outlines that
    # used to refuse by corner count now emit OK rows, and every refusal reason
    # is geometric, so the CSV and diagnostic bytes moved.
    # Recaptured for the shared cp-bo-run worker and the bo k98 button. The
    # frozen 792 had already drifted to 795 on the unchanged tree (re-ran the
    # same tree and got 795 / fe0d5702...), so that three-host difference is not
    # from this change. case_bo_k98 adds 12 synthetic hosts: five direct floor
    # probes, three registered station fixtures, and four shared-worker runs
    # (K98 with CPDG/space/role exclusions, the real button, repeated K98, and
    # CPDG after K98). case_bo_k98_colors adds five: the retag/layer colour host
    # and one registration-plus-export host per K98 result layer. The independent
    # work/CSV/diagnostic hashes below are unchanged and still checked. The K98
    # completion diagnostic now names K98 (rather than CPDG), changing only the
    # aggregate diagnostic digest; sloped-floor probes reuse the same hosts.
    equivalence = export_equivalence_digest()
    assert equivalence == (
        812, "33be0418fdcc7ef5d239461b6084fd8372a3ca76fa8920e9ce9a30a0d6c7ad36"), equivalence
    results = {}
    for count, selected in ((27, 1), (81, 1), (81, 19)):
        c, p, phases, data, notes = fixed_export_work(count, selected)
        assert c["bbox"] == 29 * count, c  # No authoritative candidates were dropped.
        assert c["defun:ltq-shape"] == selected, c
        assert p["GetBulge"] == 4 * selected and p["Coordinates"] == selected, p
        assert c["defun:ltq-st-col"] == count, c  # ALL registrations still own TK.
        # The exact one-row CSV and diagnostic bytes match the old command.
        if selected == 1:
            assert hashlib.sha256(data).hexdigest() == (
                "2c82d2139152b3ab8aa41ff424f4c3791c0b83c0232eac11915f7aa36325a698")
            expected = {27: "35f643c69415df2a124da4312d5f715ff6a98d72fb3be6c59ced46fdd72ee210",
                        81: "6a9fff34f5a873f203a6675e6a3bb5f9f2cedeac156e34dc9e03204d6f216de6"}
            assert hashlib.sha256(repr(notes).encode()).hexdigest() == expected[count]
        else:
            assert hashlib.sha256(data).hexdigest() == (
                "b90a071292b0db61c0617d3540fc9feb6e99aaa7fff20744682632ebc6c36f1d")
            assert hashlib.sha256(repr(notes).encode()).hexdigest() == (
                "663965f11f46b70b21eba95eae29a0d08b838b9ff6642891475db24f7ae28c73")
        summary = {k: c[k] for k in ("space_assoc_steps", "visits:ltq-tk-for:tk",
                   "visits:ltq-st-col:st", "vlax-ename->vla-object", "tblsearch", "bbox",
                   "defun:ltq-shape")}
        print("Fixed export work:", count, selected, summary, dict(p))
        results[count, selected] = (c, p, phases)
    one, many = results[81, 1], results[81, 19]
    for phase in ("XH/doc-TextTK", "XH/doc-ly-trinh", "XH/marker-va-hieu-chuan-du-phong"):
        assert one[2][phase] == many[2][phase], phase
    for selected, csv_hash, note_hash in (
            (1, "f2b11564622f042a6cabe3fa4e810bdb1ae656ff16d3a619225d268ae5c82d6e",
             "052314af13380cfddf6b6b3af818e47a960936d2fa61b7263832ae8e7cd7c502"),
            (19, "7883493fbb27a50631da161d37658433215ba21dec6b6e243fa66c99120ab6cf",
             "88febec7f44f81d200370eacb3eadb09bec1fb0ff97739e553ea38f76c180877")):
        c, p, _, data, notes = fixed_export_work(81, selected, command="cpg-export")
        assert hashlib.sha256(data).hexdigest() == csv_hash
        assert hashlib.sha256(repr(notes).encode()).hexdigest() == note_hash
        assert c["vlax-ename->vla-object"] == 5265, c
        print("Large KL work:", selected, "conversions", c["vlax-ename->vla-object"],
              "boxes", c["bbox"], "GetXData", p["GetXData"])
    for mutant in ("tk-full-scan", "duplicate-read", "duplicate-visible",
                   "duplicate-alignment", "large-owner-alist"):
        try:
            fixed_export_work(27, 1, mutate=mutant)
        except AssertionError as exc:
            assert exc.args and isinstance(exc.args[0], dict), (mutant, exc)
        else:
            raise AssertionError("fixed-work mutant survived: " + mutant)
    fixed_export_work(27, 1)  # Reapply in memory: the same driving check greens.
    print("PASS: fixed drawing work is independent of picked rows; all 812 "
          "CSV/diagnostic scenarios and large X/KL byte oracles match; five "
          "redundant-work mutants killed and optimized definitions reconfirmed")


def nested_clock_accounting():
    """Artificial costs test attribution and signed wrap, never native speed."""
    import re
    logs = []
    for start in (1000, 2147483600):
        site = export_drawing(3, 0)
        h, e, out = kl.drawing_host(site)
        out.vars["MILLISECS"] = start
        def advance(ms):
            out.vars["MILLISECS"] = (out.vars["MILLISECS"] + ms + 2**31) % 2**32 - 2**31
        costs = {"ssget": 50, "vla-get-layer": 2, "vla-get-visible": 3,
                 "vla-get-objectname": 5, "vla-get-alignment": 7,
                 "vla-get-insertionpoint": 11, "vla-get-textstring": 13,
                 "vla-get-handle": 17, "vla-get-ownerid": 23,
                 "vla-get-coordinates": 29, "vla-getbulge": 31,
                 "getfiled": 5000, "write-line": 7, "close": 3}
        for name, ms in costs.items():
            original = e[name]
            def charged(*args, original=original, ms=ms):
                advance(ms)
                return original(*args)
            e[name] = charged
        catch = e["vl-catch-all-apply"]
        def charged_catch(fn, args=None):
            if fn == "bc-ent-box":
                advance(19)
            return catch(fn, args)
        e["vl-catch-all-apply"] = charged_catch
        ev.invoke("ltq-report", [["LYTRINH"], ["KL"], ["TEXTK"],
                                 [[0., -10.], [150., 110.]], -.25, 3.125], e, h)
        times = dict(re.findall(r"\[H566 time\] ([^:]+): ([0-9.]+)s",
                                " ".join(str(n) for n in out.notes)))
        for label, seconds in {"selection": ".050", "visibility-layer": ".030",
                               "alignment": ".138", "bbox": ".114",
                               "text-handle": ".180"}.items():
            assert times["XH/TextTK/" + label] == "0" + seconds, times
        assert times["XH/doc-TextTK"] == "0.512", times
        assert times["XH/hop-chon-file"] == "5.000", times
        assert times["XH/KL/shape-validation"] == "0.168", times
        assert times["XH/nguon/KL-metadata-bbox-hinh"] == "0.297", times
        assert abs(float(times["XH/tong-gom-hop-file"]) -
                   float(times["XH/tong-truoc-hop-file"]) - 5.024) < 1e-9, times
        logs.append(times)
    assert logs[0] == logs[1], logs
    print("PASS: artificial substage costs partition Text-TK/geometry and separate "
          "file-dialog/write waits identically across signed MILLISECS wrap")


def tk_index_edges():
    """Conservative index vs the original signed residual, including neighbours."""
    import random
    rng = random.Random(566)
    h, e, _ = kl.drawing_host(kl.Drawing())
    for ax in (0., 100., 423501.762758, 445245.7542094, 1e12, -1e12):
        for off in (None, -.25, 0., .25, 1e6, -1e6):
            x = ax - (off or 0.)
            xs = [x + delta for delta in (-2e-6, -1.000001e-6, -1e-6, -.999999e-6,
                                          0., .999999e-6, 1e-6, 1.000001e-6, 2e-6)]
            xs += [x + rng.uniform(-100., 100.) for _ in range(48)]
            xs += xs[:3]  # Equal positions must not lose labels or change order.
            for values in ([], xs, list(reversed(xs)), [x]):
                tks = [[v, [kl.Ename(f"t{i}"), v - 50., 0., v + 50., 1.],
                        kl.Ename(f"t{i}"), [(1, "2"), (5, str(i))], "Model"]
                       for i, v in enumerate(values)]
                exact = lambda items: [tk for tk in items or [] if off is not None
                                       and abs((ax - tk[0]) - off) <= 1e-6]
                e["*ltq-tk-index*"] = [True, ev.invoke("cp-reg-box-index",
                    [[[tk, tk[0], 0., tk[0], 0.] for tk in tks]], e, h)]
                got = ev.invoke("ltq-tk-xs", [ax, tks, off], e, h)
                assert exact(got) == exact(tks), (ax, off, values, got)
    print("PASS: indexed TK candidates retain order/duplicates and signed residual "
          "at tolerance neighbours, both signs, zero/empty and large coordinates")


def main():
    export_work()
    fixed_export_checks()
    tk_index_edges()
    nested_clock_accounting()
    thresholds()
    different_bands()
    box_index()
    indexed_registration()
    indexed_clearance()
    pairs = [(n, matching(n)) for n in (12, 24, 96)]
    tags = registration(16, 512)
    print("Matching work:", pairs)
    print("Registration placement work (must be zero):", tags)
    for n, counts in pairs:
        assert counts["numeric_assoc_steps"] <= 4 * n * n, counts
        assert counts["tk_checks"] == 0, counts
        assert counts["row_band_tests"] <= n, counts
        assert counts["tolerance_builds"] <= 2, counts
        assert counts["label_bound_reads"] <= 64 * n, counts
    assert all(v == 0 for v in tags.values()), tags
    assert tags["disjoint_checks"] == 0, tags
    assert tags["source_cache_visits"] <= 4 * 512, tags
    assert tags["background_box_tests"] <= 4 * 512, tags
    print("Measured-box broad phase:", broad_phase())
    print("Exact TK sweep max bounded subtraction calls:", tk_sweep())
    print("PASS: indexed boxes/axis queries equal ordered flat oracles with duplicates; "
          "owned-marker index replacement/failure outputs match the persisted reader; "
          "circle registration performs no obstacle-placement work; "
          "whole-zone per-row copies removed; exact first blocker/padding/contact and "
          "source immutability preserved")
    print("OFFLINE ONLY: bounded operation counts, not native timings or Undo acceptance")


if __name__ == "__main__":
    main()
