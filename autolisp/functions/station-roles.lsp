(defun cp-role-items (box lays recs / items it ed etyp lay pt out)
  (setq out nil)
  (if lays
    (progn
      (setq items nil)
      (foreach it recs
        ;; A nil box means the caller owns the spatial test, e.g. station circles.
        (if (and it (or (null box) (bc-meet it box)))
          (setq items (cons it items))
        )
      )
      ;; restore the reverse-scan order the old gather returned
      (setq items (reverse items))
      (foreach it items
        (setq ed (h566-read (car it) '(0 8)))
        (setq etyp (if ed (cdr (assoc 0 ed)) nil))
        (setq lay (if ed (cdr (assoc 8 ed)) nil))
        (setq pt (if (and lay (cp-source-visible-p (car it)) (bc-lay-has lay lays)
                          (member etyp (list "LWPOLYLINE" "POLYLINE"))
                          (not (tb-closed-p (car it)))
                          (cp-u-span (if (= etyp "LWPOLYLINE")
                                       (tb-lwverts (car it))
                                       (tb-heavyverts (car it)))))
                      (cp-u-pt it)
                    nil))
        (if (and pt (or (null box) (bc-in pt box)))
          (setq out (cons it out))
        )
      )
    )
  )
  (reverse out)
)

;; cp-cell-rec turns bc-ent-box items into (layer minx miny maxx maxy) records.
(defun cp-cell-rec (items / it ed lay out)
  (setq out nil)
  (foreach it items
    (setq ed (h566-read (car it) '(8)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (if lay (setq out (cons (cons lay (cdr it)) out)))
  )
  (reverse out)
)

;; cp-cell-pts is cp-role-pts over every source layer of one role, in layer order.
(defun cp-cell-pts (cell lays / recs out lay)
  (setq recs (cp-cell-rec cell) out nil)
  (foreach lay lays
    (setq out (append out (cp-role-pts recs lay)))
  )
  out
)

;; cp-ask-lays reads one object and returns its layer as a one-item list.
(defun cp-ask-lays (msg / lay)
  (setq lay (cp-gui-pick-layer msg))
  (if lay (list lay) nil)
)

;; cp-near-tim is the tim X closest to the U center.
(defun cp-near-tim (it xs / x best bd d a)
  (setq x (bc-mid it 0) best nil bd nil)
  (foreach a xs
    (if (numberp a)
      (progn
        (setq d (abs (- x a)))
        (if (or (null bd) (< d bd))
          (setq bd d best a)
        )
      )
    )
  )
  best
)

;; cp-lay-segs and cp-under-p were removed with the two retired role surfaces.
;; The role is the horizontal gap from the object to its station TK X.

;; cp-k98-in-circles is T when the source box meets any station circle.
(defun cp-k98-in-circles (it cens rad)
  (vl-some (function (lambda (c) (cpg-disk it c rad))) cens)
)

;; cp-k98-only-in-circles keeps only records that meet an eligible station
;; circle. The union rectangle is a gather bound, never consent to consume it.
(defun cp-k98-only-in-circles (items cens rad / out it)
  (foreach it items
    (if (cp-k98-in-circles it cens rad) (setq out (cons it out)))
  )
  (reverse out)
)

;; cp-k98-gap is the horizontal distance from this object's X extent to the
;; station TK X. Zero when the TK X lies inside the extent. The existing 1e-6
;; tolerance also decides what counts as zero.
(defun cp-k98-gap (x0 x1 tx / d)
  (setq d (cond
            ( (< tx (- x0 1e-6)) (- x0 tx) )
            ( (> tx (+ x1 1e-6)) (- tx x1) )
            ( T 0.0 )))
  (if (<= d 1e-6) 0.0 d)
)

;; cp-k98-has is T when this source identity is already in a list of records.
(defun cp-k98-has (it recs / hit r)
  (foreach r recs
    (if (equal (car it) (car r)) (setq hit T))
  )
  hit
)

;; cp-k98-pick is T when this object is one of the chosen LDXKC records.
(defun cp-k98-pick (it picks / hit p)
  (foreach p picks
    (if (equal (car p) (car it)) (setq hit T))
  )
  hit
)

;; cp-k98-ok validates one source object for the distance rule.
;; A named refusal stops the whole request; an invalid member is never dropped
;; and the reduced population is never classified.
(defun cp-k98-ok (it / segs)
  (cond
    ( (or (not (listp it)) (not (car it)))
      (setq *CP-K98-WHY* "object-khong-hop-le") nil )
    ( (not (and (numberp (nth 1 it)) (numberp (nth 2 it))
                (numberp (nth 3 it)) (numberp (nth 4 it))))
      (setq *CP-K98-WHY* "bien-object-khong-hop-le") nil )
    ( (or (> (nth 1 it) (nth 3 it)) (> (nth 2 it) (nth 4 it)))
      (setq *CP-K98-WHY* "bien-object-dao") nil )
    ( (not (cp-source-visible-p (car it)))
      (setq *CP-K98-WHY* "nguon-dang-an") nil )
    ( (null (setq segs (tb-segs (car it))))
      (setq *CP-K98-WHY* "hinh-hoc-khong-ho-tro") nil )
    ( (tb-closed-p (car it))
      (setq *CP-K98-WHY* "duong-kin-khong-ho-tro") nil )
    ( (and (< (- (nth 3 it) (nth 1 it)) 1e-6) (< (- (nth 4 it) (nth 2 it)) 1e-6))
      (setq *CP-K98-WHY* "hinh-hoc-suy-bien") nil )
    ( T it )
  )
)

;; cp-k98-class is the one role rule shared by CPDG and the bottom extension.
;; items are source-entity records (source minx miny maxx maxy), tx the
;; calibrated station TK X. Returns (role . record) pairs, or nil with
;; *CP-K98-WHY* naming the refusal.
;; More than two objects: the two farthest from TK are LDXKC, the rest TC.
;; Ties wholly inside that pair are kept; a tie across the 2nd/3rd cutoff refuses.
;; Exactly two objects: two positive gaps are both LDXKC, two zero gaps are both
;; TC, and a mixed pair is a refusal.
;; cp-k98-handle is a stable printable identity for the source entity. Entity
;; names are not orderable, so a deterministic tiebreaker needs their text.
(defun cp-k98-handle (it)
  (vl-prin1-to-string (car it))
)

;; cp-k98-geom-before orders two records by their full box then source handle.
;; Every distinct object compares unequal, so vl-sort cannot drop one.
(defun cp-k98-geom-before (a b)
  (cond
    ( (< (nth 1 a) (nth 1 b)) T )
    ( (> (nth 1 a) (nth 1 b)) nil )
    ( (< (nth 3 a) (nth 3 b)) T )
    ( (> (nth 3 a) (nth 3 b)) nil )
    ( (< (nth 2 a) (nth 2 b)) T )
    ( (> (nth 2 a) (nth 2 b)) nil )
    ( (< (nth 4 a) (nth 4 b)) T )
    ( (> (nth 4 a) (nth 4 b)) nil )
    ( T (< (cp-k98-handle a) (cp-k98-handle b)) )
  )
)

;; cp-k98-gap-before orders (gap . record) rows by larger gap, then geometry.
;; A complete order keeps equal gaps as separate rows.
(defun cp-k98-gap-before (a b / ga gb)
  (setq ga (car a) gb (car b))
  (cond
    ( (> ga gb) T )
    ( (< ga gb) nil )
    ( T (cp-k98-geom-before (cadr a) (cadr b)) )
  )
)

(defun cp-k98-class (items tx / out seen rows gaps n cut picks r role it)
  (setq *CP-K98-WHY* nil out nil seen nil rows nil)
  (cond
    ( (not (numberp tx))
      (setq *CP-K98-WHY* "thieu-dong-tk") nil )
    ( T
      (foreach it items
        (if (null *CP-K98-WHY*)
          (if (and (listp it) (car it))
            (if (not (cp-k98-has it seen))
              (progn
                (setq seen (append seen (list it)))
                (if (cp-k98-ok it)
                  (setq rows (append rows (list (list (cp-k98-gap (nth 1 it) (nth 3 it) tx)
                                                      it))))
                )
              )
            )
            (setq *CP-K98-WHY* "object-khong-hop-le")
          )
        )
      )
      (cond
        ( *CP-K98-WHY* nil )
        ( (null rows) (setq *CP-K98-WHY* "khong-co-object") nil )
        ( (< (length rows) 2) (setq *CP-K98-WHY* "it-hon-hai-object") nil )
        ( T
          ;; A complete order, not a bare numeric sort: vl-sort drops elements
          ;; its comparison calls equal, and repeated gaps are real objects.
          (setq rows (vl-sort rows 'cp-k98-gap-before))
          (setq gaps (mapcar 'car rows))
          (cond
            ( (= (length rows) 2)
              (cond
                ( (and (> (car gaps) 0.0) (> (cadr gaps) 0.0)) (setq cut 0.0) )
                ( (and (= (car gaps) 0.0) (= (cadr gaps) 0.0)) (setq cut nil) )
                ( T (setq *CP-K98-WHY* "hai-object-lech-nua") nil )
              ) )
            ( (<= (- (cadr gaps) (nth 2 gaps)) 1e-6)
              (setq *CP-K98-WHY* "dong-hang-khong-xac-dinh") )
            ( T (setq cut (- (cadr gaps) 1e-6)) )
          )
          (if *CP-K98-WHY*
            nil
            (progn
              (if cut
                (foreach r rows
                  (if (>= (car r) cut) (setq picks (cons (cadr r) picks)))
                )
              )
              ;; Stable geometry order: distinct objects with equal extents keep
              ;; their own row through the full box and source-handle order.
              (foreach r (vl-sort (mapcar 'cadr rows) 'cp-k98-geom-before)
                (setq role (if (and picks (cp-k98-pick r picks))
                             "566_CPDG_LDXKC"
                             "566_CPDG_TC"))
                (setq out (append out (list (cons role r))))
              )
              out
            )
          )
        )
      )
    )
  )
)