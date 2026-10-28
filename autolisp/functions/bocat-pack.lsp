(defun bc-in (pt box / lo hi)
  (setq lo (car box) hi (cadr box))
  (and (>= (car pt) (car lo)) (<= (car pt) (car hi))
       (>= (cadr pt) (cadr lo)) (<= (cadr pt) (cadr hi)))
)

;; bc-meet is true when an entity box touches a window. A long wrap line stays
;; even when its midpoint lies outside the window.
(defun bc-meet (it box / lo hi)
  (setq lo (car box) hi (cadr box))
  (not (or (< (nth 3 it) (car lo)) (> (nth 1 it) (car hi))
           (< (nth 4 it) (cadr lo)) (> (nth 2 it) (cadr hi))))
)

(defun bc-grow (box pad)
  (list (list (- (car (car box)) pad) (- (cadr (car box)) pad))
        (list (+ (car (cadr box)) pad) (+ (cadr (cadr box)) pad)))
)

;; bc-ent-box is ent plus minx miny maxx maxy, or nil when the entity has no box.
(defun bc-ent-box (ent / obj ll ur p1 p2)
  (setq obj (vlax-ename->vla-object ent))
  (vla-getboundingbox obj 'll 'ur)
  (setq p1 (vlax-safearray->list ll) p2 (vlax-safearray->list ur))
  (list ent (car p1) (cadr p1) (car p2) (cadr p2))
)

;; bc-keep-p drops a stroke that spans most of the window, such as a sheet frame.
(defun bc-keep-p (it ww wh / bw bh)
  (setq bw (- (nth 3 it) (nth 1 it)) bh (- (nth 4 it) (nth 2 it)))
  (not (or (and (> ww 1e-8) (> bw (* 0.85 ww)))
           (and (> wh 1e-8) (> bh (* 0.85 wh)))))
)

;; bc-mid is the center of one entity box. Axis 0 is X.
(defun bc-mid (it axis)
  (if (= axis 0)
    (/ (+ (nth 1 it) (nth 3 it)) 2.0)
    (/ (+ (nth 2 it) (nth 4 it)) 2.0))
)

;; bc-lo and bc-hi are one side of an entity box. Axis 0 is X.
(defun bc-lo (it axis)
  (if (= axis 0) (nth 1 it) (nth 2 it))
)
(defun bc-hi (it axis)
  (if (= axis 0) (nth 3 it) (nth 4 it))
)

;; bc-proj merges boxes that overlap on one axis, so a ground line keeps its section together.
;; ponytail: a gap of half a drawing unit still counts as the same section.
(defun bc-proj (items axis / sorted groups acc gmax it)
  (if (null items)
    '()
    (progn
      (setq sorted (vl-sort (mapcar (function (lambda (a) a)) items)
                            (function (lambda (a b)
                              (< (bc-lo a axis) (bc-lo b axis))))))
      (setq groups '() acc (list (car sorted)) gmax (bc-hi (car sorted) axis))
      (foreach it (cdr sorted)
        (if (<= (bc-lo it axis) (+ gmax 0.5))
          (progn
            (setq acc (cons it acc))
            (if (> (bc-hi it axis) gmax) (setq gmax (bc-hi it axis)))
          )
          (progn
            (setq groups (cons (reverse acc) groups))
            (setq acc (list it) gmax (bc-hi it axis))
          )
        )
      )
      (reverse (cons (reverse acc) groups))
    )
  )
)

(defun bc-widths (items axis / it acc)
  (setq acc nil)
  (foreach it items
    (setq acc (cons (- (bc-hi it axis) (bc-lo it axis)) acc))
  )
  acc
)

(defun bc-median (nums / s)
  (setq s (vl-sort (mapcar (function (lambda (a) a)) nums)
                   (function (lambda (a b) (< a b)))))
  (nth (/ (length s) 2) s)
)

;; bc-seed-span is the usual width of a long stroke, not a line that crosses every section.
(defun bc-seed-span (items axis / ws med big w)
  (setq ws (bc-widths items axis))
  (if (null ws)
    0.0
    (progn
      (setq med (bc-median ws) big nil)
      (foreach w ws
        (if (>= w (* 3.0 med)) (setq big (cons w big)))
      )
      (if big (bc-median big) med)
    )
  )
)

(defun bc-axis-span (items axis / lo hi it)
  (setq it (car items))
  (setq lo (bc-lo it axis) hi (bc-hi it axis))
  (foreach it (cdr items)
    (if (< (bc-lo it axis) lo) (setq lo (bc-lo it axis)))
    (if (> (bc-hi it axis) hi) (setq hi (bc-hi it axis)))
  )
  (- hi lo)
)

;; bc-pack splits one glued row. A stroke wider than one section is left out.
;; ponytail: section width is the median long stroke. One wider stroke is the glue.
(defun bc-pack (items axis seed / kept sorted groups acc glo gmax it lo hi w gspan ov center)
  (setq kept nil)
  (foreach it items
    (if (<= (- (bc-hi it axis) (bc-lo it axis)) (* 1.35 seed))
      (setq kept (cons it kept))
    )
  )
  (if (null kept)
    nil
    (progn
      (setq sorted (vl-sort (mapcar (function (lambda (a) a)) kept)
                            (function (lambda (a b)
                              (< (bc-lo a axis) (bc-lo b axis))))))
      (setq groups nil acc (list (car sorted)))
      (setq glo (bc-lo (car sorted) axis) gmax (bc-hi (car sorted) axis))
      (foreach it (cdr sorted)
        (setq lo (bc-lo it axis) hi (bc-hi it axis))
        (setq w (max (- hi lo) 1e-8))
        (setq gspan (max (- gmax glo) 1e-8))
        (setq ov (- gmax lo))
        (setq center (/ (+ lo hi) 2.0))
        (if (or (<= center (+ gmax (* 0.05 seed)))
                (>= ov (* 0.35 (min w gspan))))
          (progn
            (setq acc (cons it acc))
            (if (< lo glo) (setq glo lo))
            (if (> hi gmax) (setq gmax hi))
          )
          (progn
            (setq groups (cons (reverse acc) groups))
            (setq acc (list it) glo lo gmax hi)
          )
        )
      )
      (reverse (cons (reverse acc) groups))
    )
  )
)

(defun bc-has-wide (items axis seed / it hit)
  (setq hit nil)
  (foreach it items
    (if (>= (- (bc-hi it axis) (bc-lo it axis)) (* 0.75 seed))
      (setq hit T)
    )
  )
  hit
)

;; bc-bands keeps a split only when each part still has its own long stroke.
(defun bc-bands (items axis / orig span seed packed big g)
  (setq orig (bc-proj items axis))
  (if (or (null items) (/= (length orig) 1))
    orig
    (progn
      (setq span (bc-axis-span items axis))
      (setq seed (bc-seed-span items axis))
      (setq packed (if (> seed 1e-8) (bc-pack items axis seed) nil))
      (setq big nil)
      (foreach g packed
        (if (and (> (bc-axis-span g axis) (* 0.2 span))
                 (bc-has-wide g axis seed))
          (setq big (cons g big))
        )
      )
      (if (> (length big) 1) (reverse big) orig)
    )
  )
)

;; bc-cells splits columns on X, then rows on Y.
(defun bc-cells (items / cells col row)
  (setq cells '())
  (foreach col (bc-bands items 0)
    (foreach row (bc-proj col 1)
      (setq cells (cons row cells))
    )
  )
  (reverse cells)
)

(defun bc-union (cell / it x0 y0 x1 y1)
  (setq it (car cell))
  (setq x0 (nth 1 it) y0 (nth 2 it) x1 (nth 3 it) y1 (nth 4 it))
  (foreach it (cdr cell)
    (setq x0 (min x0 (nth 1 it)) y0 (min y0 (nth 2 it)))
    (setq x1 (max x1 (nth 3 it)) y1 (max y1 (nth 4 it)))
  )
  (list (list x0 y0) (list x1 y1))
)

(defun bc-area (box)
  (* (abs (- (car (cadr box)) (car (car box))))
     (abs (- (cadr (cadr box)) (cadr (car box)))))
)

;; bc-cover returns the smallest cell that contains pt, as cell dot box.
(defun bc-cover (pt cells / hit src ha ub it)
  (setq hit nil ha nil)
  (foreach it cells
    (setq ub (bc-union it))
    (if (and (bc-in pt ub) (or (null ha) (< (bc-area ub) ha)))
      (setq hit it src ub ha (bc-area ub))
    )
  )
  (if hit (cons hit src) nil)
)

;; cp-u-near is the U's own box plus every wall that touches it.
;; bc-cells drops a U wider than the median stroke, then the center sits in
;; the gap and bc-cover misses. The U box is that section.
(defun cp-u-near (it recs / ub cell w)
  (if (and (listp it) (numberp (nth 1 it)) (numberp (nth 2 it))
           (numberp (nth 3 it)) (numberp (nth 4 it)))
    (progn
      (setq ub (bc-grow (list (list (nth 1 it) (nth 2 it))
                              (list (nth 3 it) (nth 4 it))) 1.0))
      (setq cell (list it))
      (foreach w recs
        (if (and w (bc-meet w ub)) (setq cell (cons w cell)))
      )
      cell
    )
  )
)

;; bc-map puts pt at the same fraction inside dst as it has inside src.
(defun bc-map (pt src dst / sx sy dx dy rx ry)
  (setq sx (- (car (cadr src)) (car (car src))))
  (setq sy (- (cadr (cadr src)) (cadr (car src))))
  (setq dx (- (car (cadr dst)) (car (car dst))))
  (setq dy (- (cadr (cadr dst)) (cadr (car dst))))
  (setq rx (if (> (abs sx) 1e-8) (/ (- (car pt) (car (car src))) sx) 0.5))
  (setq ry (if (> (abs sy) 1e-8) (/ (- (cadr pt) (cadr (car src))) sy) 0.5))
  (setq rx (max 0.0 (min 1.0 rx)) ry (max 0.0 (min 1.0 ry)))
  (list (+ (car (car dst)) (* rx dx))
        (+ (cadr (car dst)) (* ry dy))
        (if (caddr pt) (caddr pt) 0.0))
)

(defun bc-lay-esc (s / i ch out)
  (setq i 1 out "")
  (while (<= i (strlen s))
    (setq ch (substr s i 1))
    (if (member ch (list "`" "," "*" "?" "~"))
      (setq out (strcat out "`" ch))
      (setq out (strcat out ch))
    )
    (setq i (1+ i))
  )
  out
)