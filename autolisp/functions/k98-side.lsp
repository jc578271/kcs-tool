
;; ---------------------------------------------------------------------------
;; c:BIENK98 draws an open polyline on the K98 bottom at each side edge,
;; then runs EXTEND so that end lengthens to the next boundary.
;; APPLOAD this file in a drawing you opened yourself, then run mở rộng đáy k98.
;; The command never opens a drawing and never writes a drawing to disk.
;; One K98 layer list is shared with CPDG. Then a window, or Enter for the whole
;; drawing. Every source entity is one object; the horizontal gap from that
;; object to the station TK X chooses LDXKC, and only an outward end is extended.
;; The source curve stays as it is.
;; ---------------------------------------------------------------------------

;; kb-clusters was removed: joining source objects before classification both
;; destroyed the object count the role rule needs and made off-station K98
;; geometry pay for an all-drawing pairwise scan. Each source entity is one
;; object now.

;; kb-floors returns flat segments with no other flat segment below their
;; middle, or every flat segment when none is uncovered. Segment order follows
;; the input scan (reversed), exactly as kb-bottom consumed it.
(defun kb-floors (segs / hors sa a b dx dy xm ym cover sb x0 x1 yq out)
  (setq hors nil)
  (foreach sa segs
    (setq a (car sa) b (cadr sa))
    (setq dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
    (if (and (>= (abs dx) (abs dy)) (> (+ (abs dx) (abs dy)) 1e-8))
      (setq hors (cons sa hors))
    )
  )
  (setq out nil)
  (foreach sa hors
    (setq a (car sa) b (cadr sa))
    (setq xm (/ (+ (car a) (car b)) 2.0))
    (setq ym (/ (+ (cadr a) (cadr b)) 2.0))
    (setq cover nil)
    (foreach sb hors
      (if (and (null cover) (not (eq sa sb)))
        (progn
          (setq x0 (min (car (car sb)) (car (cadr sb))))
          (setq x1 (max (car (car sb)) (car (cadr sb))))
          (if (and (>= xm (- x0 1e-8)) (<= xm (+ x1 1e-8)) (> (- x1 x0) 1e-8))
            (progn
              (setq yq (+ (cadr (car sb))
                          (* (/ (- xm (car (car sb))) (- (car (cadr sb)) (car (car sb))))
                             (- (cadr (cadr sb)) (cadr (car sb))))))
              (if (< yq (- ym 1e-4)) (setq cover T))
            )
          )
        )
      )
    )
    (if (null cover) (setq out (cons sa out)))
  )
  (if out out hors)
)

;; kb-bottom returns inner then outer of the edge bottom on this side.
;; side is -1 for the left end and +1 for the right end.
;; The chosen floor is the one farthest toward that side, then the lower one.
(defun kb-bottom (segs side / floors best sa a b score inner outer)
  (setq floors (kb-floors segs))
  (setq best nil)
  (foreach sa floors
    (setq a (car sa) b (cadr sa))
    (if (< (* side (car a)) (* side (car b)))
      (setq outer b inner a)
      (setq outer a inner b))
    (setq score (list (* -1.0 side (car outer)) (cadr outer)))
    (if (or (null best)
            (< (car score) (car (car best)))
            (and (= (car score) (car (car best)))
                 (< (cadr score) (cadr (car best)))))
      (setq best (list score inner outer)))
  )
  (if best (cdr best) nil)
)

;; kb-inpt is a point on the segment, near outer and toward inner, so Extend
;; picks that end and not the far end.
(defun kb-inpt (outer inner / vx vy ln back)
  (setq vx (- (car inner) (car outer)))
  (setq vy (- (cadr inner) (cadr outer)))
  (setq ln (distance (list (car outer) (cadr outer))
                     (list (car inner) (cadr inner))))
  (if (< ln 1e-8)
    outer
    (progn
      (setq back (min 0.5 (* 0.25 ln)))
      (list (+ (car outer) (* (/ back ln) vx))
            (+ (cadr outer) (* (/ back ln) vy))
            (if (and (caddr outer) (numberp (caddr outer))) (caddr outer) 0.0))
    )
  )
)

;; kb-k98-lays is the one K98 layer list, each name once.
(defun kb-k98-lays (/ a out)
  (setq out nil)
  (foreach a (tb-lay-list (gui-lay-get "K98"))
    (if (and (= (type a) 'STR) (/= a "") (not (member a out)))
      (setq out (append out (list a)))
    )
  )
  out
)

;; kb-src-segs is one source entity's straight segments with its own layer.
;; No segment from another entity is joined in: one source object is one bottom.
(defun kb-src-segs (it / ed lay out s)
  (setq ed (h566-read (car it) '(8)))
  (setq lay (if ed (cdr (assoc 8 ed)) nil))
  (setq out nil)
  (foreach s (if (cp-source-visible-p (car it)) (tb-segs (car it)))
    (setq out (cons (list (car s) (cadr s) lay) out))
  )
  (reverse out)
)

;; Decimal drawing coordinates avoid 32-bit integer overflow at survey offsets.
;; DIMZIN may omit zeroes, but does not change the reported numeric value.
(defun kb-side-num (v)
  (rtos v 2 8)
)

;; kb-side-read is one source's ordered segments plus layer, elevation and
;; handle, or nil with *CP-K98-WHY* set for a real failure. Floor-only sources
;; are valid here; the caller decides whether they can carry a side. Read only.
(defun kb-side-read (it / en ed typ normal elev obj segs)
  (setq en (car it)
        ed (if en (h566-read en '(0 5 8 210 38)))
        typ (if ed (cdr (assoc 0 ed)))
        normal (if ed (cdr (assoc 210 ed))))
  (cond
    ((not (member typ '("LWPOLYLINE" "POLYLINE")))
      (setq *CP-K98-WHY* "bien-nguon-khong-phai-polyline"))
    ((tb-closed-p en)
      (setq *CP-K98-WHY* "bien-nguon-dang-dong"))
    ((and normal (not (equal normal '(0.0 0.0 1.0) 1e-9)))
      (setq *CP-K98-WHY* "bien-nguon-khong-cung-mat-phang-XY"))
    (T
      (setq elev
        (cond
          ((= typ "LWPOLYLINE") (if (assoc 38 ed) (cdr (assoc 38 ed)) 0.0))
          (T
            (setq obj (h566-object en))
            (if obj (vl-catch-all-apply 'vla-get-Elevation (list obj))))))
      (if (or (not (numberp elev)) (vl-catch-all-error-p elev))
        (setq *CP-K98-WHY* "bien-khong-doc-duoc-cao-do"))))
  (if (null *CP-K98-WHY*)
    (progn
      (setq segs (kb-src-segs it))
      (if (null segs) (setq *CP-K98-WHY* "bien-khong-tim-thay-day-noi"))))
  (if (null *CP-K98-WHY*)
    (list segs (cdr (assoc 8 ed)) elev (cdr (assoc 5 ed)))
    nil)
)

;; kb-side-floor-p is T for a floor-like edge: the same test kb-floors uses.
(defun kb-side-floor-p (sa / a b dx dy)
  (setq a (car sa) b (cadr sa)
        dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
  (and (>= (abs dx) (abs dy)) (> (+ (abs dx) (abs dy)) 1e-8))
)

;; kb-side-bearing is T when the source has a floor-like edge and at least one
;; edge that could be a side. An all-floor stroke carries no side at all.
(defun kb-side-bearing (segs / nf n sa)
  (setq nf 0 n 0)
  (foreach sa segs
    (setq n (1+ n))
    (if (kb-side-floor-p sa) (setq nf (1+ nf))))
  (and (> nf 0) (< nf n))
)

;; kb-side-sign is -1 when the source lies entirely left of the calibrated TK,
;; +1 when entirely right, nil when it spans. Same rule as kb-out-sides.
(defun kb-side-sign (it tx / x0 x1)
  (setq x0 (nth 1 it) x1 (nth 3 it))
  (cond
    ((<= x1 (+ tx 1e-6)) -1.0)
    ((>= x0 (- tx 1e-6)) 1.0)
    (T nil))
)

;; kb-side-same is an exact endpoint match between two source points.
(defun kb-side-same (p q)
  (equal (list (car p) (cadr p)) (list (car q) (cadr q)))
)

;; kb-side-out is the outward, floor-adjacent side spec of one source:
;; ((layer elevation) (outer next) ((next outer))). kb-bottom finds the outward
;; end of this source's own floor; the copied edge is the real source segment
;; incident to that end, never a terminal edge near the top. Only the upper end
;; of the two-vertex copy is extended. None or several candidates refuse.
(defun kb-side-out (vs side / segs lay elev hd fb outer hit nxt a b sa why)
  (setq segs (car vs) lay (cadr vs) elev (caddr vs) hd (cadddr vs)
        fb (kb-bottom segs side))
  (setq why (strcat " [en=" (if hd hd "?") " layer=" (if lay lay "?")
                    " side=" (if (< side 0.0) "-1" "+1")
                    (if fb (strcat " floor=(" (kb-side-num (car (cadr fb))) ","
                                             (kb-side-num (cadr (cadr fb))) ")") "")
                    "]"))
  (if (null fb)
    (setq *CP-K98-WHY* (strcat "bien-khong-tim-thay-day-noi" why))
    (progn
      (setq outer (cadr fb) hit 0 nxt nil)
      (foreach sa segs
        (if (and (not (kb-side-floor-p sa))
                 (or (kb-side-same (car sa) outer)
                     (kb-side-same (cadr sa) outer)))
          (progn
            (setq hit (1+ hit) a (car sa) b (cadr sa)
                  nxt (if (kb-side-same a outer) b a))))
      )
      (cond
        ((= hit 0)
         (setq *CP-K98-WHY* (strcat "bien-khong-co-canh-goc-day" why)) nil)
        ((> hit 1)
         (setq *CP-K98-WHY* (strcat "bien-nhieu-canh-goc-day" why)) nil)
        ((<= (cadr nxt) (cadr outer))
         (setq *CP-K98-WHY* (strcat "bien-canh-goc-day-khong-huong-len" why)) nil)
        (T (list (list lay elev) (list outer nxt) (list (list nxt outer)))))))
)

;; kb-side-copy-check returns 0 for unchanged, 1 for a positive upward extension,
;; and nil for any invalid readback. Only the last vertex may move.
(defun kb-side-copy-check (en spec / ed expected pts lay elev normal i good high adj end dx dy mx my len2 along cross)
  (setq ed (h566-read en '(0 8 210 38 62 420))
        expected (cadr spec)
        lay (cdr (assoc 8 ed))
        elev (if (assoc 38 ed) (cdr (assoc 38 ed)) 0.0)
        normal (cdr (assoc 210 ed))
        pts (if ed (kg-chain (tb-segs en)))
        good (and ed pts (= (cdr (assoc 0 ed)) "LWPOLYLINE")
                  ;; One fixed result layer and visible ACI, never a source layer
                  ;; or an inherited TrueColor.
                  (= (type lay) 'STR)
                  (= (strcase lay) "H566_BIENK98")
                  (equal (cdr (assoc 62 ed)) 6)
                  (null (assoc 420 ed))
                  (equal elev (cadr (car spec)) 1e-9)
                  (or (null normal) (equal normal '(0.0 0.0 1.0) 1e-9))
                  (not (tb-closed-p en))
                  (= (length pts) (length expected))))
  (if good
    (progn
      (setq i 0)
      (while (and good (< i (1- (length expected))))
        (if (not (equal (list (car (nth i pts)) (cadr (nth i pts)))
                        (list (car (nth i expected)) (cadr (nth i expected)))
                        1e-8))
          (setq good nil))
        (setq i (1+ i)))
      (if good
        (progn
          (setq high (car (reverse expected)) adj (cadr (reverse expected))
                end (car (reverse pts))
                dx (- (car high) (car adj)) dy (- (cadr high) (cadr adj))
                mx (- (car end) (car high)) my (- (cadr end) (cadr high)))
          (if (equal end high 1e-8)
            0
            (progn
              (setq len2 (+ (* dx dx) (* dy dy))
                    along (/ (+ (* mx dx) (* my dy)) len2)
                    cross (- (* mx dy) (* my dx)))
              (if (and (> my 1e-8) (> along 0.0)
                       (<= (abs cross) (* 1e-6 (sqrt len2))))
                1)))))))
)

;; A floor-only source is an internal lift only when every endpoint meets a
;; real vertex of one side-bearing profile on the same layer and in the same
;; space, and every segment is covered by a lower floor of that profile.
;; Exact XYZ contacts: matching extents or a shared gap prove nothing.
(defun kb-lift-p (it segs sources / lift row ps attached sa sb a b ha hb floors)
  (setq lift nil)
  ;; ponytail: per-station pairwise scan; index endpoints if large buckets warrant it.
  (foreach row sources
    (setq ps (cadr row))
    (if (and (null lift) (not (equal (car it) (car (car row))))
             (equal (caddr (car segs)) (caddr (car ps)))
             (cp-reg-same-space (car it) (car (car row)))
             (kb-side-bearing ps))
      (progn
        (setq attached T)
        (foreach sa segs
          (setq a (car sa) b (cadr sa) ha nil hb nil)
          (foreach sb ps
            (if (or (equal a (car sb)) (equal a (cadr sb))) (setq ha T))
            (if (or (equal b (car sb)) (equal b (cadr sb))) (setq hb T)))
          (if (not (and ha hb)) (setq attached nil)))
        (if attached
          (progn
            (setq floors (kb-floors (append ps segs)) lift T)
            (foreach sa segs
              (if (member sa floors) (setq lift nil)))))
      )
    )
  )
  lift
)

;; kb-out-sides returns each classed LDXKC source's own segments and outward side.
;; Validate every member first. Skip floorless strokes and proven internal lifts,
;; not independent sources sharing a layer, side or gap. Standalone flat bottoms
;; and tim-crossing TC objects still participate in the unchanged role rule.
(defun kb-out-sides (items cens rad rows / out b sources row elig ldx it tx x0 x1 segs has sa)
  (setq out nil *CP-K98-WHY* nil)
  (foreach b (cp-k98-buckets items cens rad rows)
    ;; A later station must never clear a refusal and leave partial sides behind.
    (if (null *CP-K98-WHY*)
      (progn
        (setq sources nil elig nil ldx nil tx (cadr b))
        (foreach it (cddr b)
          (if (and (null *CP-K98-WHY*) (cp-k98-ok it))
            (progn
              (setq segs (kb-src-segs it) has nil)
              (foreach sa segs
                (if (kb-side-floor-p sa) (setq has T)))
              (if has (setq sources (append sources (list (list it segs))))))
          )
        )
        (if (null *CP-K98-WHY*)
          (foreach row sources
            (if (or (kb-side-bearing (cadr row))
                    (not (kb-lift-p (car row) (cadr row) sources)))
              (setq elig (append elig (list (car row)))))))
        (if (and (null *CP-K98-WHY*) elig)
          (foreach it (cp-k98-class elig tx)
            (if (= (car it) "566_CPDG_LDXKC")
              (setq ldx (append ldx (list it)))))
        )
        (if (null *CP-K98-WHY*)
          (foreach it ldx
            (setq x0 (nth 1 (cdr it)) x1 (nth 3 (cdr it)))
            (cond
              ((<= x1 (+ tx 1e-6))
               (setq out (cons (list (kb-src-segs (cdr it)) -1.0) out)))
              ((>= x0 (- tx 1e-6))
               (setq out (cons (list (kb-src-segs (cdr it)) 1.0) out)))
              (T (setq *CP-K98-WHY* "ldxkc-khong-huong-ra-ngoai"))))
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse out))
)
