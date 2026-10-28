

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