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

;; cp-u-cell is the section that holds this U. Nil when cells is nil.
(defun cp-u-cell (it cells / pt hit ub best a)
  (setq pt (cp-u-pt it))
  (setq hit (if (and pt cells) (bc-cover pt cells) nil))
  (if hit
    (car hit)
    (progn
      (setq best nil a nil)
      (foreach hit cells
        (setq ub (bc-union hit))
        (if (bc-meet it ub)
          (progn
            (setq ub (bc-area ub))
            (if (or (null a) (< ub a))
              (setq a ub best hit)
            )
          )
        )
      )
      best
    )
  )
)

;; cp-cell-tim is one dóng X for the whole section: the vertical inside the
;; cell closest to its mid-X, else the nearest dóng.
(defun cp-cell-tim (cell xs / ub x0 x1 mid best bd d a)
  (if cell
    (progn
      (setq ub (bc-union cell))
      (setq x0 (car (car ub)) x1 (car (cadr ub)) mid (/ (+ x0 x1) 2.0))
      (setq best nil bd nil)
      (foreach a xs
        (if (and (numberp a) (>= a (- x0 1e-6)) (<= a (+ x1 1e-6)))
          (progn
            (setq d (abs (- a mid)))
            (if (or (null bd) (< d bd))
              (setq bd d best a)
            )
          )
        )
      )
      (if best best (cp-near-tim (list nil mid 0.0 mid 0.0) xs))
    )
  )
)

;; cp-st-tk-hit is T when a local Text TK label confirms this guide X: its
;; alignment X is the sampled guide-minus-TK offset away, exactly. The label is
;; a reference anchor, not a source object, so it is not held to the station
;; circle; zone membership is already applied when the anchors are gathered.
;; Being nearest is not evidence: a guide whose measured distance differs from
;; the sample is rejected, because the user measures that distance directly.
;; Repeated labels are evidence for one guide, not extra picks.
(defun cp-st-tk-hit (dx tkoff tks)
  (if (numberp tkoff)
    (vl-some (function (lambda (tk)
      (<= (abs (- (- dx (car tk)) tkoff)) 1e-6))) tks)))

;; Match sorted X lists with the identical signed residual, not tx+offset.
;; A matching anchor stays available for the next guide; duplicates add no role.
(defun cp-st-tk-xs (xs tkoff tks / out d)
  (if (numberp tkoff)
    (progn
      (setq xs (vl-sort xs '<) tks (vl-sort (mapcar 'car tks) '<))
      (while (and xs tks)
        (setq d (- (- (car xs) (car tks)) tkoff))
        (cond
          ((<= (abs d) 1e-6) (setq out (cons (car xs) out) xs (cdr xs)))
          ((> d 0.0) (setq tks (cdr tks)))
          (T (setq xs (cdr xs)))))
      (reverse out))))

;; kg-st-band is the radius-free row of one station text: the Y span from the
;; midpoint to the neighbouring station texts. Đăng ký reads no radius, so this
;; band is what keeps a copied guide inside its own mặt cắt. A nil side is
;; open, and a source guide spanning several rows still meets each of them.
(defun kg-st-band (y ys / lo hi a)
  (foreach a ys
    (cond
      ( (< a (- y 1e-6)) (if (or (null lo) (> a lo)) (setq lo a)) )
      ( (> a (+ y 1e-6)) (if (or (null hi) (< a hi)) (setq hi a)) )
    )
  )
  (list (if lo (/ (+ lo y) 2.0)) (if hi (/ (+ hi y) 2.0)))
)

;; kg-band-meet is T when a record box meets the band on the Y axis.
(defun kg-band-meet (it band)
  (and (or (null (car band)) (>= (nth 4 it) (car band)))
       (or (null (cadr band)) (<= (nth 2 it) (cadr band))))
)

;; cp-st-gs pairs every finite guide with its own X. A closed or curved guide
;; has no chain and is not a station guide, so it never reaches the resolver.
(defun cp-st-gs (recs / gs it dx)
  (foreach it recs
    (setq dx (vl-catch-all-apply 'cpg-dong-x (list (car it))))
    (if (and (not (vl-catch-all-error-p dx)) (numberp dx))
      (setq gs (cons (list dx it) gs))
    )
  )
  gs
)

;; cp-st-ev reads the resolver's evidence once: the Text TK anchors and the
;; station-like labels inside the captured zone, each measured once. Both the
;; window test and the zone test run here, so a drawing with many registered
;; sections pays one broad TEXT scan instead of one per section. The result is
;; (box tlay off tkoff tklay tks sts); sts keeps selection order and each station
;; record is (en ed it tx).
(defun cp-st-ev (box tlay / off tkoff tklay tks sts sel i en ed it tx lay)
  (setq tlay (cp-st-visible-lays tlay))
  (setq off (cpg-off))
  (setq tklay (cp-st-visible-lays (tb-lay-list (gui-lay-get "Text TK"))))
  (setq tkoff (cpg-tk-off))
  (if (and (numberp off) tlay tklay (numberp tkoff))
    (progn
      ;; Text TK anchors are local evidence only; they never become stations.
      (foreach lay tklay
        (setq sel (ssget "X" (list (cons 0 "TEXT,MTEXT") (cons 8 (bc-lay-str (list lay))))))
        (setq i 0)
        (if sel
          (while (< i (sslength sel))
            (setq en (ssname sel i))
            (if (and (gui-zone-has en) (cp-source-visible-p en))
              (progn
                (setq tx (vl-catch-all-apply 'kg-text-x (list en)))
                (setq it (vl-catch-all-apply 'bc-ent-box (list en)))
                (if (and (not (vl-catch-all-error-p tx)) (numberp tx)
                         (not (vl-catch-all-error-p it)) (listp it))
                  (setq tks (cons (list tx it) tks))
                )
              )
            )
            (setq i (1+ i))
          )
        )
      )
      (setq sel (ssget "X" (list (cons 0 "TEXT,MTEXT")
                                 (cons 8 (bc-lay-str tlay)))))
      (setq i 0)
      (if sel
        (while (< i (sslength sel))
          (setq en (ssname sel i))
          (if (and (gui-zone-has en) (cp-source-visible-p en))
            (progn
              (setq ed (h566-read en '(1)))
              (setq it (vl-catch-all-apply 'bc-ent-box (list en)))
              (setq tx (vl-catch-all-apply 'kg-text-x (list en)))
              (if (and (not (vl-catch-all-error-p it)) (listp it)
                       (or (null box) (bc-meet it box))
                       (not (vl-catch-all-error-p tx)) (numberp tx)
                       (cpg-station-m (cdr (assoc 1 ed))))
                (setq sts (cons (list en ed it tx) sts))
              )
            )
          )
          (setq i (1+ i))
        )
      )
    )
  )
  (list box tlay off tkoff tklay tks (reverse sts))
)

;; cp-st-resolve is one resolved station row per lý trình text: (center guide).
;; center keeps the station-label box mid Y, never the TK text Y, and guide is
;; the actual guide entity. A guide is a candidate for a text only inside that
;; text's own row band; the band is section-local, split at the midpoints of the
;; labels that share this label's column (their boxes always overlap on the
;; alignment X), so a label in another column can never narrow it. The X slack
;; is then half the distance to its nearest different guide X, so a remote tight
;; pair never tightens this row. Every survivor must also be confirmed by the
;; independent signed TK relationship; the TK label itself is an annotation and
;; may sit outside the geometry. A station with no qualified guide is skipped;
;; failed TK evidence or a tied ambiguity refuses the request instead of
;; choosing by enumeration order. No radius is read here: Đăng ký, Vẽ hình and
;; Tính KL share one resolver.
(defun cp-st-resolve (box tlay gs / off tkoff tklay tks ev sts mrec y
                        ys band col g d dx cand pre out hit amb tkbad nst lay a
                        keep keep2 rowxs rowgs tab near tkres gtab tkx en ed it tx
                        allxs tkxs nearxs lastband coltree)
  ;; Evidence is built once per command by cp-reg-dongs, or here for a single
  ;; resolve. A reused cache must describe the same window and layer set.
  (setq ev (if (and *ST-EV* (equal box (car *ST-EV*)) (equal tlay (cadr *ST-EV*)))
             *ST-EV*
             (cp-st-ev box tlay)))
  (setq off (nth 2 ev) tkoff (nth 3 ev) tklay (nth 4 ev)
        tks (nth 5 ev) sts (nth 6 ev))
  (if (and (numberp off) tlay tklay (numberp tkoff))
    (progn
      ;; The station rows are read first: their Y midpoints split each column
      ;; into its own row band. Only a label that carries its own calibrated X
      ;; and TK evidence may split the column: a frontage/canal label with no
      ;; guide of its own must not evict a neighbouring row. Keeping the whole
      ;; label box is what lets the second pass tell a same-column label from
      ;; one in another section.
      (setq allxs (mapcar 'car gs) gtab (kg-near-tab allxs) tkxs nil)
      ;; Both X sequences advance monotonically; keep the original residual.
      (setq tkxs (cp-st-tk-xs allxs tkoff tks))
      (setq ys nil nst (length sts))
      (foreach mrec sts
        (setq it (caddr mrec) tx (cadddr mrec) hit nil)
        (foreach dx (kg-near-xs allxs gtab tx off)
          (if (member dx tkxs) (setq hit T)))
        (if hit (setq ys (cons it ys)))
      )
      ;; When no label has ownership evidence at all, keep the old banding so
      ;; a rejected label still reports its own row instead of a global scan.
      (if (and (null ys) sts) (setq ys (mapcar 'caddr sts)))
      (setq coltree (cp-reg-box-index ys))
      (setq out nil amb nil tkbad 0)
      (foreach mrec sts
        (setq en (car mrec) ed (cadr mrec) it (caddr mrec) tx (cadddr mrec))
        (progn
                  ;; Column membership is horizontal box overlap: labels of one
                  ;; section share the alignment X, so their boxes always meet
                  ;; there, while another section's label never does. Only this
                  ;; column's Y midpoints may bound this station's row.
                  (setq y (bc-mid it 1) col nil)
                  (foreach a (cp-reg-box-band coltree 0 (nth 1 it) (nth 3 it))
                    (setq col (cons (bc-mid a 1) col)))
                  (setq band (kg-st-band y col) cand nil)
                  ;; ponytail: reuse only the last exact band; index more bands
                  ;; only if measured churn warrants it. Evidence is call-local.
                  (if (not (equal band lastband))
                    (progn
                      (setq rowxs nil rowgs nil)
                      (foreach g gs
                        (if (kg-band-meet (cadr g) band)
                          (setq rowxs (cons (car g) rowxs) rowgs (cons g rowgs))))
                      (setq tab (kg-near-tab rowxs) lastband band)))
                  (setq nearxs (kg-near-xs rowxs tab tx off))
                  (foreach g (reverse rowgs)
                    (if (member (car g) nearxs) (setq cand (cons g cand))))
                  ;; The retry diagnostic names the nearest guide and whether
                  ;; the row band, not the X relation, rejected it.
                  (if (and *GUI-FROM* (null cand))
                    (progn
                      (setq near nil)
                      (foreach g gs
                        (setq d (abs (- (car g) (+ tx off))))
                        (if (or (null near) (< d (car near)))
                          (setq near (list d (cadr g)))
                        )
                      )
                      (princ (strcat "\nBỏ qua lý trình " (cdr (assoc 1 ed))
                        (if near
                          (strcat ": dóng gần nhất lệch X " (rtos (car near) 2 7)
                            ", cần X " (rtos (+ tx off) 2 7)
                            (if (kg-band-meet (cadr near) band)
                              ", khớp dải Y nhưng khác X."
                              ", ngoài dải Y của mặt cắt."))
                          ": không có dóng trong vùng chọn.")))
                    )
                  )
                  ;; Every candidate must also satisfy the sampled signed TK
                  ;; distance exactly. A label whose only candidates fail it is
                  ;; not eligible; it never licenses a guide by proximity.
                  (if cand
                    (progn
                      (setq pre cand keep nil)
                      (foreach g pre
                        (if (member (car g) tkxs)
                          (setq keep (cons g keep))
                        )
                      )
                      (setq cand keep)
                      (if (null cand)
                        (progn
                          (setq tkbad (1+ tkbad))
                          ;; Report the smallest signed TK residual, or that no
                          ;; anchor survived the zone: a native retry can then
                          ;; tell a wrong sample from a missing label.
                          (if *GUI-FROM*
                            (progn
                              (setq tkres nil tkx nil)
                              (foreach g pre
                                (foreach a tks
                                  (setq d (abs (- (- (car g) (car a)) tkoff)))
                                  (if (or (null tkres) (< d tkres))
                                    (setq tkres d tkx (car a))
                                  )
                                )
                              )
                              (princ (strcat "\nBỏ qua lý trình "
                                (cdr (assoc 1 ed))
                                ;; Seven decimals: the rejection threshold is
                                ;; 1e-6, so a 3-decimal print would show "0.000"
                                ;; for exactly the near-miss this message is for.
                                (if (numberp tkres)
                                  (strcat ": lệch X Text TK gần nhất "
                                          (rtos tkres 2 7)
                                          " (mẫu tkoff " (rtos tkoff 2 7)
                                          ", Text TK X " (rtos tkx 2 7) ").")
                                  ": không có chữ Text TK trong vùng chọn.")))
                            )
                          )
                        )
                      )
                    )
                  )
                  ;; The same guide X may come from another row whose band is
                  ;; also open. It is one identity, so keep the copy nearest
                  ;; this label's Y instead of calling it an ambiguity.
                  (if (> (length cand) 1)
                    (progn
                      (setq keep nil)
                      (foreach g cand
                        (setq hit nil)
                        (foreach a keep
                          (if (equal (car a) (car g) 1e-6) (setq hit a))
                        )
                        (cond
                          ( (null hit) (setq keep (cons g keep)) )
                          ;; Overlapping Y is the same row: two entities there
                          ;; are a real ambiguity, so both stay.
                          ( (and (<= (nth 2 (cadr g)) (nth 4 (cadr hit)))
                                 (<= (nth 2 (cadr hit)) (nth 4 (cadr g))))
                            (setq keep (cons g keep)) )
                          ( (< (abs (- (bc-mid (cadr g) 1) y))
                               (abs (- (bc-mid (cadr hit) 1) y)))
                            (setq keep2 nil)
                            (foreach a keep
                              (setq keep2 (cons (if (equal a hit) g a) keep2)))
                            (setq keep (reverse keep2)) )
                        )
                      )
                      (setq cand keep)
                    )
                  )
                  (cond
                    ( (> (length cand) 1) (setq amb T) )
                    ( cand
                      (setq g (car cand))
                      (foreach d cand
                        (if (<= (abs (- (car d) (+ tx off)))
                                (abs (- (car g) (+ tx off))))
                          (setq g d)
                        )
                      )
                      (setq dx (car g) hit nil)
                      (foreach a out
                        (if (and (equal (car (car a)) dx 1e-6)
                                 (equal (cadr (car a)) y 1e-6))
                          (setq hit T)
                        )
                      )
                      (if (not hit)
                        ;; Keep the matched station text with the row: Đăng ký
                        ;; persists it as the durable half of the pair key.
                        (setq out (cons (list (list dx y) (car (cadr g)) en) out))
                      )
                    )
                  )
                )
        )
      (cond
        ( amb
          (if *GUI-FROM* (princ "\nNhiều dóng cùng khớp lý trình và Text TK."))
          nil )
        ( (null out)
          (if *GUI-FROM*
            (princ (cond
                     ( (= 0 nst) "\nKhông thấy chữ lý trình trong vùng chọn." )
                     ( (> tkbad 0)
                       "\nDóng tim không khớp khoảng X Text TK hiện tại." )
                     ( T "\nKhông có dóng tim khớp X lý trình trong vùng chọn." ))))
          nil )
        ( T (reverse out) )
      )
    )
    (progn
      (if *GUI-FROM*
        (princ
          (cond
            ( (not (numberp off))
              "\nChưa đo được khoảng X giữa lý trình và dóng TK." )
            ( (null tklay)
              "\nThiếu mẫu Text TK. dóng TK dừng." )
            ( T "\nChưa đo được khoảng X giữa dóng TK và Text TK." )
          )))
      nil
    )
  )
)

;; Source visibility is not editability: a visible LOCKED layer is readable.
;; Never change layer state, and never apply this gate to H566REG metadata.
(defun cp-lay-visible-p (lay / rec flags color)
  (setq rec (if lay (tblsearch "LAYER" lay))
        flags (cdr (assoc 70 rec)) color (cdr (assoc 62 rec)))
  (and rec (numberp flags) (= 0 (logand 1 flags))
       (or (null color) (and (numberp color) (>= color 0))))
)

;; An H566 output layer is a role rule, not a visibility fact: an entity on it is
;; refused as a sample because it is a marker, never because the source is hidden.
(defun cp-output-layer-p (lay)
  (and (= (type lay) 'STR) (= (strcase lay) "H566_VONGTRON"))
)

;; A refused pick that must be re-asked, not cancelled. A layer name cannot hold
;; a wildcard, so this marker can never collide with a real layer.
(defun cp-retry-p (lay)
  (equal lay "*CPDG-RETRY*")
)

(defun cp-source-visible-p (en / ed)
  (and en (setq ed (h566-read en '(8 60)))
       (= 0 (cdr (assoc 60 ed)))
       (not (cp-output-layer-p (cdr (assoc 8 ed))))
       (cp-lay-visible-p (cdr (assoc 8 ed)))))

;; Filter layer lists before ssget X. T means all current visible layer names;
;; nil stays empty so a refused source list never widens to the whole drawing.
(defun cp-st-visible-lays (lays / out lay rec)
  (if (eq lays T)
    (progn
      (setq lays nil rec (tblnext "LAYER" T))
      (while rec
        (setq lays (cons (cdr (assoc 2 rec)) lays) rec (tblnext "LAYER")))
      (setq lays (reverse lays)))
  )
  (foreach lay lays
    (if (and (not (cp-output-layer-p lay)) (cp-lay-visible-p lay))
      (setq out (cons lay out))))
  (reverse out)
)

;; cp-st-dongs is Đăng ký's own scan of visible source Dóng TK layers.
(defun cp-st-dongs (box tlay dlay / recs gs rows perf *ST-EV*)
  (setq *ST-EV* nil tlay (cp-st-visible-lays tlay) dlay (cp-st-visible-lays dlay))
  (if dlay
    (progn
      (setq perf (getvar "MILLISECS") recs (bc-records dlay))
      (setq perf (h566-perf "doc-hop-dong-goc" perf))
      (setq gs (cp-st-gs recs))
      (setq perf (h566-perf "doc-truc-dong-goc" perf))
      (setq *ST-EV* (cp-st-ev box tlay))
      (setq perf (h566-perf "doc-ly-trinh-va-TextTK" perf))
      (setq rows (cp-st-resolve box tlay gs))
      (h566-perf "ghep-bang-chung-thuan" perf)
      rows)
  )
)

;; cp-reg-recs decodes one validated registration per station/source key. Both
;; endpoint dots must carry the same V2 payload and correct roles; a duplicate,
;; missing or mismatched role invalidates that key, never another one. Legacy
;; TK-only copies carry no schema version and are ignored. The source Dóng TK
;; layer is never read, so it may be layed off. A registration is admitted when
;; either endpoint lies in the captured zone: the counterpart is recovered from
;; the drawing, which never widens source selection. Decode only the supplied
;; marker index; even an empty index must not trigger another database scan.
(defun cp-reg-recs (marks / sorted pos first key grp m role top bot tag gl n bad
                      stag sguide olay tlay ident axis en
                      x0 y0 x1 y1 out)
  ;; Sort once by key and input index. The unique index keeps duplicate roles
  ;; from being dropped by vl-sort; those must still invalidate their key.
  (setq sorted nil pos 0 out nil)
  (foreach m marks
    (setq sorted (cons (list pos m) sorted) pos (1+ pos)))
  (setq sorted (vl-sort sorted (function (lambda (a b)
    (if (= (car (cadr a)) (car (cadr b)))
      (< (car a) (car b))
      (< (car (cadr a)) (car (cadr b))))))))
  (while sorted
    (setq key (car (cadr (car sorted))) first (car (car sorted)) grp nil)
    (while (and sorted (= (car (cadr (car sorted))) key))
      (setq grp (cons (cadr (car sorted)) grp) sorted (cdr sorted)))
        (setq top nil bot nil tag nil gl nil bad nil)
        ;; cp-reg-marks already refused a role whose entity type is wrong, so
        ;; one entity read per marker here would only repeat that check.
        (foreach n grp
          (setq role (cadr n))
          (cond
            ( (= role "TOP") (if top (setq bad T) (setq top n)) )
            ( (= role "BOTTOM") (if bot (setq bad T) (setq bot n)) )
            ( (= role "TAG") (if tag (setq bad T) (setq tag n)) )
            ( (= role "GUIDE") (if gl (setq bad T) (setq gl n)) )
            ( T (setq bad T) )
          )
        )
        (if (and (not bad) top bot)
          (progn
            (setq stag (nth 3 top) sguide (nth 4 top)
                  olay (nth 5 top) tlay (nth 6 top) ident (nth 7 top)
                  axis (nth 10 top))
            ;; Pair decoded payloads without rereading the drawing. Live
            ;; consumers check every present role with cp-reg-space-p.
            (foreach n grp
            (if (or (not (equal stag (nth 3 n)))
                    (not (equal sguide (nth 4 n)))
                    (not (equal olay (nth 5 n)))
                    (not (equal tlay (nth 6 n)))
                    (not (equal ident (nth 7 n)))
                    (not (equal axis (nth 10 n) 1e-9))
                    (not (cp-reg-pt-eq (nth 8 top) (nth 8 n)))
                    (not (cp-reg-pt-eq (nth 9 top) (nth 9 n))))
              (setq bad T)
            ))
            (if (not bad)
              (progn
                (setq en (caddr top))
                (if (or (gui-zone-has en) (gui-zone-has (caddr bot)))
                  (progn
                    (setq x0 (min axis (car (nth 8 top)) (car (nth 9 top)))
                          x1 (max axis (car (nth 8 top)) (car (nth 9 top)))
                          y0 (min (cadr (nth 8 top)) (cadr (nth 9 top)))
                          y1 (max (cadr (nth 8 top)) (cadr (nth 9 top))))
                    (setq out (cons (cons first (list en x0 y0 x1 y1
                                          (nth 8 top) (nth 9 top) axis
                                          olay tlay stag sguide ident
                                          (if tag (caddr tag))
                                          (caddr top) (caddr bot)
                                          (if gl (caddr gl))))
                                    out))
                  )
                )
              )
            )
          )
        )
  )
  ;; Consumers keep the first-seen registration order, not lexical key order.
  (mapcar 'cdr (vl-sort out (function (lambda (a b) (< (car a) (car b))))))
)

;; cp-reg-dongs projects validated persisted registrations into consumer rows:
;; centre at the original upper endpoint, the durable source station handle
;; while it still exists and the calibrated axis X kept separately. Nothing
;; here reads source Dóng TK, station geometry, a remembered sample or the
;; resolver: registration is the only place that discovers and calibrates TK.
;; Each registration is projected on its own, so two station texts on one guide
;; stay two identities instead of an ambiguous duplicate. box nil means the
;; whole drawing; tlay filters by registered station-layer identity, never by
;; the current layer state, and nil tlay refuses rather than widening.
;; Validate live owning spaces separately from the data-only pair decoder.
(defun cp-reg-space-p (rec / top tag guide)
  (setq top (cp-reg-tdot rec) tag (cp-reg-tag rec) guide (nth 16 rec))
  (and (cp-reg-same-space top (cp-reg-bdot rec))
       (or (null tag) (cp-reg-same-space top tag))
       (or (null guide) (cp-reg-same-space top guide))))

(defun cp-reg-dongs (box tlay / out rec c marks recs perf)
  (if tlay
    (progn
      (setq marks (cp-reg-marks))
      (setq perf (h566-perf "bat-dau-ghep-cap" nil))
      (setq recs (cp-reg-recs marks))
      (setq perf (h566-perf (strcat "ghep-cap-va-zone ("
                           (itoa (length recs)) ")") perf))
      (foreach rec recs
        (setq c (cp-reg-xy (cp-reg-top rec)))
        (if (and (cp-reg-space-p rec) (or (eq tlay T)
                     (member (strcase (cp-reg-tlay rec))
                             (mapcar 'strcase tlay)))
                 (or (null box)
                     (cp-reg-pt-in c
                                   (car (car box)) (cadr (car box))
                                   (car (cadr box)) (cadr (cadr box)))))
          (setq out (cons (list c rec (handent (cp-reg-stag rec))
                                (cp-reg-axis rec))
                          out))
        )
      )
      (h566-perf "chieu-tam-da-dang-ky" perf)
    )
  )
  (reverse out)
)

;; cp-reg-cens projects only the upper-endpoint centres. Two station texts on
;; one guide share one circle, so a repeated centre is listed once.
(defun cp-reg-cens (box tlay / rows out r)
  (setq rows (cp-reg-dongs box tlay))
  (foreach r rows
    (if (not (member (car r) out)) (setq out (cons (car r) out)))
  )
  (reverse out)
)

;; cp-reg-axis-at resolves a circle centre to its calibrated axis X. The same
;; centre with two different axes is a conflict, never an enumeration choice.
(defun cp-reg-axis-at (rows c / hit a bad r)
  (foreach r rows
    (if (equal (car r) c)
      (progn
        (setq a (nth 3 r))
        (if hit
          (if (not (equal hit a 1e-9)) (setq bad T))
          (setq hit a)
        )
      )
    )
  )
  (if bad nil hit)
)

;; cp-reg-cen-at is the registered upper-endpoint centre whose axis is dx and
;; whose Y is nearest pt. Export rows stay one per axis X.
(defun cp-reg-cen-at (rrows dx pt / best bd d c r)
  (foreach r rrows
    (if (equal (nth 3 r) dx 1e-9)
      (progn
        (setq c (car r) d (distance c pt))
        (if (or (null bd) (< d bd)) (setq bd d best c))
      )
    )
  )
  best
)

;; cp-reg-same-space requires both endpoints in one drawing space.
(defun cp-reg-same-space (a b / owner)
  (and (setq owner (ltq-space-of a))
       (equal owner (ltq-space-of b))))

;; cp-reg-in-zone is the captured window (GUI) or crossing set (command line).
(defun cp-reg-in-zone (en zone)
  (if *GUI-FROM*
    (gui-zone-has en)
    (and zone (ssmemb en zone))
  )
)

;; c:H566DONGTK draws one LINE between each selected registered endpoint pair.
;; It reads only persisted markers: no source scan, no guide rediscovery and no
;; extension. Both dots must be selected in one drawing space. Repeating the
;; command replaces that key's owned GUIDE instead of duplicating it.
(defun h566-op-dongtk (/ olderr osmd cmdch uopen p1 p2 zone recs n done made
                        old en key ustate keys marks m layer)
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nVẽ dóng TK dừng vì lỗi: " msg)))
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nlệnh còn bận; chưa tự hủy.")
      (if uopen
        (progn
          (setq ustate (cp-undo-close uopen T nil) uopen (car ustate))
          (if uopen
            (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra nét mới.")))))
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )
  (if *GUI-FROM*
    (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
    (progn
      (setq p1 (getpoint "\nGóc thứ nhất của vùng vẽ dóng TK: "))
      (if p1 (setq p2 (getcorner p1 "\nGóc còn lại: ")))
    )
  )
  (cond
    ( (or (null p1) (null p2))
      (princ "\nChưa chọn vùng. Vẽ dóng TK dừng.") )
    ( T
      (if (not *GUI-FROM*) (setq zone (cp-window-ssget p1 p2 nil nil)))
      ;; A lone dot or tag is not a pair; diagnose instead of pairing by
      ;; proximity. Only complete V2 keys become lines. One decoded scan serves
      ;; both this diagnostic and every key's previous guide lookup below.
      (setq marks (cp-reg-marks))
      (setq recs (cp-reg-recs marks))
      (setq keys nil)
      (foreach m marks
        (if (and (cp-reg-in-zone (caddr m) zone)
                 (not (member (car m) keys)))
          (setq keys (cons (car m) keys))))
      (if (< (length recs) (length keys))
        (princ (strcat "\nBỏ qua " (itoa (- (length keys) (length recs)))
                       " marker thiếu cặp hoặc trùng vai.")))
      (cond
        ( (null recs)
          (princ "\nKhông thấy marker đăng ký hợp lệ. Vẽ dóng TK dừng.") )
        ( T
          (setq made 0 done T)
          (setq uopen (and (member "COMMAND-S" (atoms-family 1))
                           (cp-undo-ready (getvar "UNDOCTL"))
                           (= (getvar "CMDACTIVE") 0)
                           (cp-cmd (list "_.UNDO" "_Begin"))
                           (= (getvar "CMDACTIVE") 0)
                           (= 8 (logand (getvar "UNDOCTL") 8))))
          (if (null uopen)
            (princ "\nChưa mở được nhóm hoàn tác riêng. Vẽ dóng TK dừng, chưa tạo nét.")
            (progn
              (cp-reg-app)
              (foreach en recs
                (if (and (cp-reg-in-zone (cp-reg-tdot en) zone)
                         (cp-reg-in-zone (cp-reg-bdot en) zone)
                         (cp-reg-space-p en))
                  (progn
                    (setq key (strcat (cp-reg-stag en) "|" (cp-reg-sguide en)))
                    (setq old (cp-reg-owned-of marks key "GUIDE"))
                    (setq layer (tb-h566-lay (cp-reg-olay en)))
                    (if (and (not (cp-lay-bad layer)) (entmake
                          (append
                            (tb-line-data (list (cons 8 (cp-reg-olay en)))
                                          (cp-reg-top en) (cp-reg-bot en))
                            (cp-reg-xdata "GUIDE" (cp-reg-stag en)
                                          (cp-reg-sguide en) (cp-reg-olay en)
                                          (nth 9 en) (nth 12 en)
                                          (cp-reg-top en) (cp-reg-bot en)
                                          (cp-reg-axis en)))))
                      (progn
                        (setq made (1+ made))
                        (foreach n old
                          (if (and (h566-live-p n) (/= n (entlast))) (entdel n)))
                      )
                      (setq done nil)
                    )
                  )
                )
              )
              (setq ustate (cp-undo-close uopen (> made 0) nil))
              (setq uopen (car ustate))
              (if (not done)
                (princ "\nMột số cặp marker không vẽ được; kiểm tra nét còn lại."))
              (if uopen
                (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra nét mới."))
            )
          )
          (setvar "OSMODE" osmd)
          (setvar "CMDECHO" cmdch)
          (setq *error* olderr)
          (princ (strcat "\nVẽ dóng TK đã kẻ " (itoa made)
                         " nét trên layer H566_ cộng layer gốc, chỉ từ marker đã Đăng ký. Không đọc lại hình nguồn, không Extend. Một lệnh U hoàn tác cả nhóm."))
        )
      )
    )
  )
  (setq *error* olderr)
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (princ)
)

;; cp-cens-box is the union of the selected station circles, grown for the
;; boundary wall gather. It never decides which U belongs to a station.
(defun cp-cens-box (cens rad / boxes c)
  (setq boxes nil)
  (foreach c cens
    (setq boxes (cons (list nil (- (car c) rad) (- (cadr c) rad)
                            (+ (car c) rad) (+ (cadr c) rad))
                      boxes))
  )
  (if boxes (bc-grow (bc-union boxes) 0.0))
)

;; cp-k98-buckets assigns each source object to the nearest station circle its
;; box touches. The circle, not the work rectangle or a cell, decides the
;; candidate. Without a positive radius no group is built and cpg-disk is not
;; called. Two circles equally near one object refuse the whole request rather
;; than letting enumeration order own it. A bucket is (centre tx it ...):
;; centre is (x y), tx the dóng X.
(defun cp-k98-buckets (items cens rad rows / groups it keep seen c g hit out bd d near best tx)
  (setq *CP-K98-WHY* nil)
  (if (and (numberp rad) (> rad 0.0) cens)
    (progn
      (setq groups nil)
      (foreach it items
        (if (and (listp it) (car it) (not (cp-k98-has it seen)))
          (progn
            (setq seen (append seen (list it)))
            (setq keep nil)
            (foreach c cens
              (if (cpg-disk it c rad)
                (setq keep (cons c keep))
              )
            )
            (setq keep (reverse keep))
            (if keep
              (progn
                (setq bd nil)
                (foreach c keep
                  (setq d (distance (list (bc-mid it 0) (bc-mid it 1)) c))
                  (if (or (null bd) (< d bd)) (setq bd d))
                )
                (setq near 0 best nil)
                (foreach c keep
                  (setq d (distance (list (bc-mid it 0) (bc-mid it 1)) c))
                  (if (<= (abs (- d bd)) 1e-6)
                    (progn
                      (setq near (1+ near))
                      (if (null best) (setq best c))
                    )
                  )
                )
                (cond
                  ( (= near 1)
                    (setq c best)
                    ;; The centre is the original upper endpoint; classification
                    ;; and outward sides use the calibrated axis X, never it.
                    (setq tx (if rows (cp-reg-axis-at rows c) (car c)))
                    (if (and rows (not (numberp tx)))
                      (if (null *CP-K98-WHY*)
                        (setq *CP-K98-WHY* "so-huu-tram-khong-xac-dinh"))
                      (progn
                        (setq hit nil out nil)
                        (foreach g groups
                          (if (equal (car g) c 1e-6)
                            (progn
                              (setq hit T)
                              (setq out (cons (cons (car g)
                                                    (cons (cadr g) (append (cddr g) (list it))))
                                              out))
                            )
                            (setq out (cons g out))
                          )
                        )
                        (setq groups (if hit out (cons (list c tx it) groups)))
                      )
                    )
                  )
                  ( (> near 1)
                    (setq *CP-K98-WHY* "so-huu-tram-khong-xac-dinh") )
                )
              )
            )
          )
        )
      )
      (if *CP-K98-WHY* nil (reverse groups))
    )
  )
)

;; cp-k98-jobs is CPDG's half of the one role contract. The role comes from the
;; bucket's calibrated TK X; a classified object with no U seed refuses the run
;; instead of being silently dropped from a smaller population.
(defun cp-k98-jobs (items cens rad rows / b seed jobs pair tx pairs)
  (setq jobs nil *CP-K98-WHY* nil)
  (setq b (cp-k98-buckets items cens rad rows))
  (if (null b)
    (if (null *CP-K98-WHY*) (setq jobs nil))
    (foreach b b
      ;; One refusal refuses the whole request: a later station must never
      ;; clear the reason and leave partial jobs behind.
      (if (null *CP-K98-WHY*)
        (progn
          (setq tx (cadr b) pairs (cp-k98-class (cddr b) tx))
          (if (null pairs)
            (if (null *CP-K98-WHY*) (setq *CP-K98-WHY* "khong-phan-loai"))
            (foreach pair pairs
              (if (setq seed (cp-u-pt (cdr pair)))
                (setq jobs (cons (list (car pair) seed (cdr pair)) jobs))
                (setq *CP-K98-WHY* "thieu-diem-u")
              )
            )
          )
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse jobs))
)

;; cp-k98-map-lay renames only the K98 output; the role rule stays shared.
(defun cp-k98-map-lay (role)
  (if (equal role "566_CPDG_LDXKC") "566_K98_LDXKC" "566_K98_TC")
)

;; cp-k98-bot moves the actual floor at its horizontal midpoint by the signed
;; utility offset off. Production K98 reads the unshifted floor (0.0). A connected
;; floor may be sloped or have intermediate vertices. Separate or overlapping
;; floors refuse; vertex direction never selects a different seed.
(defun cp-k98-bot (it off / fl i sa a b x0 x1 prev bad xm yy)
  (setq i 0)
  (foreach sa (kb-floors (if it (tb-segs (car it))))
    (setq fl (cons (list (min (car (car sa)) (car (cadr sa))) i sa) fl)
          i (1+ i)))
  ;; The index keeps vl-sort from dropping competing equal-X floors.
  (setq fl (mapcar 'caddr (vl-sort fl '(lambda (a b)
             (or (< (car a) (car b))
                 (and (= (car a) (car b)) (< (cadr a) (cadr b))))))))
  (foreach sa fl
    (if (< (car (car sa)) (car (cadr sa)))
      (setq a (car sa) b (cadr sa))
      (setq a (cadr sa) b (car sa)))
    (if (and prev (not (equal a prev 1e-6))) (setq bad T))
    (if (null x0) (setq x0 (car a)))
    (setq x1 (car b) prev b)
  )
  (if (and bad (null *CP-K98-WHY*))
    (setq *CP-K98-WHY* "day-k98-khong-duy-nhat"))
  (if (and fl (not bad))
    (progn
      (setq xm (/ (+ x0 x1) 2.0))
      (foreach sa fl
        (setq a (car sa) b (cadr sa))
        (if (and (<= (min (car a) (car b)) xm)
                 (>= (max (car a) (car b)) xm)
                 (> (abs (- (car b) (car a))) 1e-12))
          (setq yy (+ (cadr a) (* (/ (- xm (car a)) (- (car b) (car a)))
                                  (- (cadr b) (cadr a))))))
      )
      (if (numberp yy) (list xm (+ yy (if (numberp off) off 0.1)) 0.0))
    )
  )
)

;; Private per-run cache: (station CPDG-role record OwnerID actual-edges).
;; Only pre-run, visible, straight closed CPDG contours in the marker's space
;; supply floors. Unknown ownership/geometry refuses, never licenses a fallback.
(defun cp-k98-cpdg-cache (outrows rows / out row it sp segs bad tail sa sb i j n)
  (if (and (null rows) (null *CP-K98-WHY*))
    (setq *CP-K98-WHY* "so-huu-tram-khong-xac-dinh"))
  (foreach row rows
    (if (and (null *CP-K98-WHY*) (null (ltq-space-of (cp-reg-tdot (cadr row)))))
      (setq *CP-K98-WHY* "khong-doc-duoc-owner-tram-k98")))
  (foreach row outrows
    (if (and (null *CP-K98-WHY*)
             (member (cadr row) '("566_CPDG_LDXKC" "566_CPDG_TC")))
      (progn
        (setq it (caddr row) sp (ltq-space-of (car it)))
        (cond
          ((null sp) (setq *CP-K98-WHY* "khong-doc-duoc-owner-cpdg"))
          ((not (numberp (cp-reg-axis-at rows (car row))))
            (setq *CP-K98-WHY* "so-huu-tram-khong-xac-dinh"))
          ((and (cp-dap-owner-p it (car row) rows)
                (cp-source-visible-p (car it)) (tb-closed-p (car it)))
            (setq segs (kg-segs (car it)) bad (or (null segs) (< (length segs) 3))
                  tail segs i 0 n (length segs))
            ;; ponytail: validate each local contour once; index edges if large outlines need it.
            (foreach sa segs
              (if (<= (distance (car sa) (cadr sa)) 1e-8) (setq bad T))
              (setq tail (cdr tail) j (1+ i))
              (foreach sb tail
                (cond
                  ((= j (1+ i))
                    (if (or (cp-hit (cadr sb) (list sa) 1e-8)
                            (cp-hit (car sa) (list sb) 1e-8)) (setq bad T)))
                  ((and (= i 0) (= j (1- n)))
                    (if (or (cp-hit (car sb) (list sa) 1e-8)
                            (cp-hit (cadr sa) (list sb) 1e-8)) (setq bad T)))
                  ((cp-reg-seg-cross (car sa) (cadr sa) (car sb) (cadr sb))
                    (setq bad T)))
                (setq j (1+ j)))
              (setq i (1+ i)))
            (if bad
              (setq *CP-K98-WHY* "hinh-hoc-cpdg-khong-xac-dinh")
              (setq out (cons (list (car row) (cadr row) it sp segs) out))))
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse out))
)

;; Probe from below EVERY real vertex, not from inside the contour at K98.
;; Only edges whose actual X range contains pt participate (no chord/bbox Y).
(defun cp-k98-cpdg-floor (pt segs / low sa pairs origin hit)
  (foreach sa segs
    (setq low (if low (min low (cadr (car sa)) (cadr (cadr sa)))
                    (min (cadr (car sa)) (cadr (cadr sa)))))
    (if (and (<= (min (car (car sa)) (car (cadr sa))) (car pt))
             (<= (car pt) (max (car (car sa)) (car (cadr sa)))))
      (setq pairs (cons (cons T sa) pairs))))
  (if (and low pairs)
    (progn
      (setq origin (list (car pt) (- low 1.0) 0.0)
            hit (cp-ray-at origin (/ pi 2.0) pairs 0.0))
      (if hit (list (car pt) (+ (cadr origin) (cadr hit)) 0.0))))
)

;; Rank eligible actual bottoms BEFORE the signed-gap gate. The upward ray
;; from K98 only detects blockers; its exit is never used as bottom evidence.
(defun cp-k98-midgap (pt it cen role cache rad rows / sp pool row hit d best near gap mid blocked pairs sa)
  (setq sp (ltq-space-of (car it)))
  (cond
    ((null sp) (setq *CP-K98-WHY* "khong-doc-duoc-owner-k98"))
    ((and (or (null rows) (cp-dap-owner-p it cen rows))
          (cp-dap-point-p pt cen rad))
      (foreach row cache
        (if (and (equal (car row) cen 1e-6) (equal (cadr row) role)
                 (equal (nth 3 row) sp))
          (progn
            (setq hit (cp-k98-cpdg-floor pt (nth 4 row)))
            (if (and hit (cp-dap-point-p hit cen rad))
              (progn
                (setq d (abs (- (cadr hit) (cadr pt))))
                (setq pool (cons (list d hit row) pool))
                (if (or (null best) (< d best)) (setq best d)))))))
      (setq near 0)
      (foreach row pool
        (if (<= (abs (- (car row) best)) 1e-6)
          (setq near (1+ near) hit (cadr row))))
      (cond
        ((> near 1) (setq *CP-K98-WHY* "day-cpdg-khong-duy-nhat"))
        ((= near 1)
          (setq gap (- (cadr hit) (cadr pt)))
          (if (> gap 2e-6)
            (progn
              (setq mid (list (car pt) (/ (+ (cadr pt) (cadr hit)) 2.0) 0.0)
                    blocked (or (not (cp-dap-point-p mid cen rad))
                                (cp-hit mid (tb-segs (car it)) 1e-6)))
              (foreach row cache
                (if (and (equal (car row) cen 1e-6) (equal (cadr row) role)
                         (equal (nth 3 row) sp))
                  (progn
                    (setq pairs nil)
                    (foreach sa (nth 4 row) (setq pairs (cons (cons T sa) pairs)))
                    (setq hit (cp-ray-at pt (/ pi 2.0) pairs 0.0))
                    (if (or (cp-inside pt (nth 4 row)) (cp-hit pt (nth 4 row) 1e-6)
                            (cp-hit mid (nth 4 row) 1e-6)
                            (and hit (< (cadr hit) (- gap 1e-6))))
                      (setq blocked T)))))
              (if (not blocked) mid)))))))
)

;; Classify the full U population, then skip local misses. Jobs retain the
;; public (K98-layer midpoint record owner-centre CPDG-role) contract.
(defun cp-k98-bot-jobs (items cens rad rows outrows / jobs b seed pairs pair tx cache)
  (if (null *CP-K98-WHY*)
    (progn
      (setq b (cp-k98-buckets items cens rad rows))
      (if (null *CP-K98-WHY*) (setq cache (cp-k98-cpdg-cache outrows rows)))
      (foreach b b
        (if (null *CP-K98-WHY*)
          (progn
            (setq tx (cadr b) pairs (cp-k98-class (cddr b) tx))
            (if (null pairs)
              (if (null *CP-K98-WHY*) (setq *CP-K98-WHY* "khong-phan-loai"))
              (foreach pair pairs
                (if (null *CP-K98-WHY*)
                  (progn
                    (setq seed (cp-k98-bot (cdr pair) 0.0))
                    (if seed
                      (setq seed (cp-k98-midgap seed (cdr pair) (car b) (car pair)
                                               cache rad rows)))
                    (if seed
                      (setq jobs (cons (list (cp-k98-map-lay (car pair)) seed
                                             (cdr pair) (car b) (car pair)) jobs))
                      (if (null *CP-K98-WHY*)
                        (princ (strcat "\nBỏ qua K98 " (cp-k98-handle (cdr pair))
                                       ": thiếu đáy hoặc không có khe CPDG dương an toàn, tiếp tục."))))))
              )
            )
          )
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse jobs))
)

;; cp-dap-items keeps one scanned curve on a listed source layer when real
;; straight edges can be read. There is no U or role gate: the fill layer is any
;; open straight source on the list, not one of the two K98 role objects. A
;; bottom list may also be closed; kg-segs then keeps its closing edge.
