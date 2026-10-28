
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

;; kb-out-sides is the outward end of each classed LDXKC bottom, per station.
;; items are source-entity records (ename minx miny maxx maxy).
;; A pair is (segment-list side): side -1.0 extends toward smaller X, +1.0 toward
;; larger X. Every LDXKC object is processed, so two on one side both extend.
;; An object that spans the tim X is not outward and refuses the request.
(defun kb-out-sides (items cens rad rows / out b ldx it tx x0 x1)
  (setq out nil *CP-K98-WHY* nil)
  (foreach b (cp-k98-buckets items cens rad rows)
    ;; One refusal refuses the whole request: a later station must never clear
    ;; the reason and leave partial outward sides behind.
    (if (null *CP-K98-WHY*)
      (progn
        (setq ldx nil tx (cadr b))
        (foreach it (cp-k98-class (cddr b) tx)
          (if (= (car it) "566_CPDG_LDXKC")
            (setq ldx (append ldx (list it)))
          )
        )
        (if (null *CP-K98-WHY*)
          (foreach it ldx
            (setq x0 (nth 1 (cdr it)) x1 (nth 3 (cdr it)))
            (cond
              ( (<= x1 (+ tx 1e-6))
                (setq out (cons (list (kb-src-segs (cdr it)) -1.0) out)) )
              ( (>= x0 (- tx 1e-6))
                (setq out (cons (list (kb-src-segs (cdr it)) 1.0) out)) )
              ( T (setq *CP-K98-WHY* "ldxkc-khong-huong-ra-ngoai") )
            )
          )
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse out))
)