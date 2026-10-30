

;; tb-low-bands separates only axis gaps wider than the joining tolerance.
;; No station/radius heuristic: a spanning stroke keeps every possible contact
;; together. Input indices preserve duplicate strokes and the original tie order.
(defun tb-low-bands (items tol axis / indexed i it p lo hi sorted groups acc gmax rec)
  (setq indexed nil i 0)
  (foreach it items
    (if (cadr it)
      (progn
        (setq lo (nth axis (car (cadr it))) hi lo)
        (foreach p (cdr (cadr it))
          (setq lo (min lo (nth axis p)) hi (max hi (nth axis p))))
        (setq indexed (cons (list i lo hi it) indexed))))
    (setq i (1+ i)))
  (setq sorted (vl-sort indexed (function (lambda (a b)
    (if (= (cadr a) (cadr b)) (< (car a) (car b)) (< (cadr a) (cadr b)))))))
  (setq groups nil acc nil)
  (foreach rec sorted
    (if (and acc (> (cadr rec) (+ gmax tol)))
      (progn
        (setq groups (cons (mapcar 'cadddr (vl-sort acc
          (function (lambda (a b) (< (car a) (car b)))))) groups))
        (setq acc nil)))
    (setq gmax (if acc (max gmax (caddr rec)) (caddr rec)))
    (setq acc (cons rec acc)))
  (if acc
    (setq groups (cons (mapcar 'cadddr (vl-sort acc
      (function (lambda (a b) (< (car a) (car b)))))) groups)))
  (reverse groups)
)

;; tb-low-paths connects open chains with the same per-contact CCW rule.
;; Disjoint X/Y bands never interact, so avoid global pair/graph scans across
;; separate cross-sections. Within each band retain the original input order.
(defun tb-low-paths (items tol / col row path out)
  (foreach col (tb-low-bands items tol 0)
    (foreach row (tb-low-bands col tol 1)
      (foreach path (tb-low-one row tol) (setq out (cons path out)))))
  (reverse out)
)

;; ponytail: pairwise splitting stays inside overlapping XY bands; use a spatial
;; index only if a single dense cross-section itself becomes too large.
(defun tb-low-one (items tol / raw it e p q s o u pt params lab segs p0 p1
                           reps got ia ib edges used live seed comp walk path ids forked out minpt maxx)
  (setq raw nil)
  (foreach it items
    (setq e (car it) p nil)
    (foreach q (cadr it)
      (if (and p (> (distance (list (car p) (cadr p)) (list (car q) (cadr q))) 1e-8))
        (setq raw (cons (list p q e) raw))
      )
      (setq p q)
    )
  )
  (setq segs nil)
  (foreach s raw
    (setq params (list 0.0 1.0))
    (foreach o raw
      (if (not (eq s o))
        (progn
          (setq u (tb-param (car s) (cadr s) (car o) tol))
          (if (and u (> u 1e-4) (< u (- 1.0 1e-4))) (setq params (cons u params)))
          (setq u (tb-param (car s) (cadr s) (cadr o) tol))
          (if (and u (> u 1e-4) (< u (- 1.0 1e-4))) (setq params (cons u params)))
          (setq pt (tb-xing (car s) (cadr s) (car o) (cadr o)))
          (if pt
            (progn
              (setq u (tb-param (car s) (cadr s) pt tol))
              (if (and u (> u 1e-4) (< u (- 1.0 1e-4))) (setq params (cons u params)))
            )
          )
        )
      )
    )
    (setq params (tb-uniq-num params))
    (setq lab (distance (car s) (cadr s)))
    (setq u (car params) params (cdr params))
    (while params
      (setq p0 (if (= u 0.0) (car s) (tb-at (car s) (cadr s) (* u lab) lab)))
      (setq p1 (if (= (car params) 1.0) (cadr s)
                 (tb-at (car s) (cadr s) (* (car params) lab) lab)))
      (if (> (distance (list (car p0) (cadr p0)) (list (car p1) (cadr p1))) 1e-8)
        (setq segs (cons (list p0 p1 (caddr s)) segs))
      )
      (setq u (car params) params (cdr params))
    )
  )
  (setq reps nil edges nil)
  (foreach s segs
    (setq got (tb-add-node reps (car s) tol))
    (setq reps (car got) ia (cdr got))
    (setq got (tb-add-node reps (cadr s) tol))
    (setq reps (car got) ib (cdr got))
    (if (/= ia ib)
      (setq edges (cons (list ia ib (car s) (cadr s) (caddr s)) edges))
    )
  )
  ;; No component survives: these bounds describe this selected XY band.
  (if (and *tb-low-diag* (null edges))
    (progn
      (foreach it items
        (foreach p (cadr it)
          (if (or (null minpt) (< (car p) (car minpt))
                  (and (= (car p) (car minpt)) (< (cadr p) (cadr minpt))))
            (setq minpt p))
          (setq maxx (if maxx (max maxx (car p)) (car p)))))
      (if minpt
        (tb-low-refusal (if raw "all-edges-collapsed" "no-nonzero-segments")
                        minpt maxx minpt nil 0))))
  (setq used nil out nil)
  (while (setq live (tb-index-live (length edges) used))
    (setq seed (car live))
    (setq comp (tb-comp edges live seed))
    (setq walk (tb-walk reps edges comp (tb-start reps edges comp) tol))
    (setq path (car walk) ids (cadr walk) forked (caddr walk))
    (if (and path (> (length path) 1))
      (setq out (cons (list path ids) out))
    )
    (setq used (append used comp))
  )
  (reverse out)
)

(defun tb-low-has (pts x y / hit p)
  (setq hit nil)
  (foreach p pts
    (if (and (< (abs (- (car p) x)) 1e-4) (< (abs (- (cadr p) y)) 1e-4))
      (setq hit T)
    )
  )
  hit
)

;; tb-low-demo checks a fork, noding, joins, a dead-end return, and a lone line.
(defun tb-low-demo (/ p pts)
  (setq p (tb-low-paths
            (list
              (list 'hi (list '(0.0 0.0 0.0) '(2.0 0.0 0.0) '(4.0 0.0 0.0)))
              (list 'lo (list '(2.0 0.0 0.0) '(2.0 -1.0 0.0) '(4.0 -1.0 0.0))))
            0.05))
  (setq pts (if (= (length p) 1) (car (car p)) nil))
  (if (and pts (tb-low-has pts 0.0 0.0) (tb-low-has pts 4.0 -1.0) (not (tb-low-has pts 4.0 0.0)))
    T
    (princ "\ntb-low-demo fork failed"))
  (setq p (tb-low-paths
            (list
              (list 'lo (list '(2.0 0.0 0.0) '(2.0 -1.0 0.0) '(4.0 -1.0 0.0)))
              (list 'hi (list '(0.0 0.0 0.0) '(4.0 0.0 0.0))))
            0.05))
  (setq pts (if (= (length p) 1) (car (car p)) nil))
  (if (and pts (tb-low-has pts 0.0 0.0) (tb-low-has pts 2.0 -1.0) (not (tb-low-has pts 4.0 0.0)))
    T
    (princ "\ntb-low-demo tee failed"))
  (setq p (tb-low-paths
            (list
              (list 'a (list '(1.0 0.0 0.0) '(0.0 0.0 0.0)))
              (list 'b (list '(1.0 0.0 0.0) '(2.0 1.0 0.0))))
            0.05))
  (setq pts (if (= (length p) 1) (car (car p)) nil))
  (if (and pts (= (length pts) 3) (tb-low-has pts 0.0 0.0) (tb-low-has pts 2.0 1.0))
    T
    (princ "\ntb-low-demo join failed"))
  (setq p (tb-low-paths
            (list
              (list 'chord (list '(-1.0 0.0 0.0) '(0.0 0.0 0.0) '(4.0 -1.0 0.0) '(5.0 -1.0 0.0)))
              (list 'step (list '(0.0 0.0 0.0) '(0.0 -0.6 0.0) '(2.0 -0.6 0.0)
                                '(2.0 -1.0 0.0) '(4.0 -1.0 0.0))))
            0.05))
  (setq pts (if (= (length p) 1) (car (car p)) nil))
  (if (and pts (tb-low-has pts -1.0 0.0) (tb-low-has pts 0.0 -0.6)
           (tb-low-has pts 2.0 -0.6) (tb-low-has pts 5.0 -1.0))
    T
    (princ "\ntb-low-demo step failed"))
  (setq p (tb-low-paths
            (list
              (list 'main (list '(0.0 0.0 0.0) '(2.0 0.0 0.0) '(4.0 0.0 0.0)))
              (list 'back (list '(2.0 0.0 0.0) '(1.0 -1.0 0.0))))
            0.05))
  (setq pts (if (= (length p) 1) (car (car p)) nil))
  (if (and pts (= (length pts) 5) (tb-low-has pts 1.0 -1.0)
           (tb-low-has pts 4.0 0.0))
    T
    (princ "\ntb-low-demo back failed"))
  (setq p (tb-low-paths (list (list 'a (list '(0.0 0.0 0.0) '(1.0 0.0 0.0)))) 0.05))
  (setq pts (if (= (length p) 1) (car (car p)) nil))
  (if (and pts (tb-low-has pts 0.0 0.0) (tb-low-has pts 1.0 0.0))
    T
    (princ "\ntb-low-demo lone failed"))
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'tb-low-demo nil))
  (princ "\ntb-low-demo failed")
)

;; tb-lay-col is the layer color. A missing layer is white.
(defun tb-lay-col (lay / rec col)
  (setq rec (if lay (tblsearch "LAYER" lay) nil))
  (setq col (if rec (cdr (assoc 62 rec)) 7))
  (if (not (numberp col)) (setq col 7))
  (setq col (abs col))
  (if (= col 0) 7 col)
)

;; tb-red-poly draws an open LWPOLYLINE on H566_noinetthap in col.
;; Color sits in the header; tb-poly-data keeps 62 after AcDbPolyline and fails.
(defun tb-red-poly (ed pts col / lay elev)
  (if (< (length pts) 2)
    nil
    (progn
      (setq lay (tb-h566-lay "H566_noinetthap"))
      (setq elev (if ed (cdr (assoc 38 ed)) nil))
      (if (not (numberp col)) (setq col 7))
      (entmake
        (append
          (list (cons 0 "LWPOLYLINE")
                (cons 100 "AcDbEntity")
                (cons 8 lay)
                (cons 62 col)
                (cons 100 "AcDbPolyline")
                (cons 90 (length pts))
                (cons 70 0))
          (if elev (list (cons 38 elev)) nil)
          (apply 'append
            (mapcar (function (lambda (p)
                                (list (cons 10 (list (car p) (cadr p))) (cons 42 0.0))))
                    pts))))
    )
  )
)

;; Temporary native timing: no host mutation; MILLISECS may wrap signed 32-bit.
(defun h566-perf (label tick / now elapsed)
  (setq now (getvar "MILLISECS"))
  (if (numberp now)
    (progn
      ;; A singleton list is an already accumulated duration, not a start tick.
      (setq elapsed (if (numberp tick) (- (* 1.0 now) (* 1.0 tick)) (car tick)))
      (if (and elapsed (< elapsed 0.0)) (setq elapsed (+ elapsed 4294967296.0)))
      (if label
        (princ (strcat "\n[H566 time] " label
          (if elapsed (strcat ": " (rtos (/ elapsed 1000.0) 2 3) "s") ""))))))
  ;; nil label accumulates nested work silently, using the same wrap rule.
  (if label now (if (numberp elapsed) elapsed 0.0))
)