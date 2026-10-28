;; ---------------------------------------------------------------------------
;; c:GIUAK98 copies a dóng TK onto H566_ plus that layer, then EXTEND
;; lengthens the lower end. The picked text and the picked dóng set the
;; X offset. Each station text then keeps only the nearest dóng at that offset.
;; APPLOAD this file in a drawing you opened yourself, then run GIUAK98.
;; The command never opens a drawing and never writes a drawing to disk.
;; One pick names the dóng layer, one pick names the text layer.
;; Then a window, or Enter for the whole drawing. The source curve stays.
;; ---------------------------------------------------------------------------

;; kg-segs adds the closing edge. tb-segs stops on the last vertex.
(defun kg-segs (ent / segs a b)
  (setq segs (tb-segs ent))
  (if (and segs (tb-closed-p ent))
    (progn
      (setq a (car (car segs)))
      (setq b (cadr (car (reverse segs))))
      (if (> (distance (list (car a) (cadr a)) (list (car b) (cadr b))) 1e-8)
        (setq segs (append segs (list (list b a))))
      )
    )
  )
  segs
)

;; kg-chain is the vertices of straight edges, in order.
(defun kg-chain (segs / pts sa)
  (if (null segs)
    nil
    (progn
      (setq pts (list (car (car segs))))
      (foreach sa segs
        (setq pts (append pts (list (cadr sa))))
      )
      pts
    )
  )
)

;; kg-clip-y keeps one continuous part of an open chain inside [lo hi].
;; No intersection or disconnected pieces refuse instead of inventing a join.
(defun kg-clip-y (pts lo hi / out a b t0 t1 r p q bad)
  (if (and (numberp lo) (numberp hi) (< lo hi))
    (progn
      (while (cdr pts)
        (setq a (car pts) b (cadr pts) pts (cdr pts))
        (setq t0 0.0 t1 1.0)
        (if (< (abs (- (cadr b) (cadr a))) 1e-9)
          (if (or (< (cadr a) lo) (> (cadr a) hi)) (setq t0 1.0 t1 0.0))
          (progn
            (setq t0 (/ (- lo (cadr a)) (- (cadr b) (cadr a))))
            (setq t1 (/ (- hi (cadr a)) (- (cadr b) (cadr a))))
            (if (> t0 t1) (setq r t0 t0 t1 t1 r))
            (if (< t0 0.0) (setq t0 0.0))
            (if (> t1 1.0) (setq t1 1.0))
          )
        )
        (if (<= t0 t1)
          (progn
            (setq p (list (+ (car a) (* t0 (- (car b) (car a))))
                          (+ (cadr a) (* t0 (- (cadr b) (cadr a)))))
                  q (list (+ (car a) (* t1 (- (car b) (car a))))
                          (+ (cadr a) (* t1 (- (cadr b) (cadr a))))))
            (if (null out)
              (setq out (list p))
              (if (> (distance p (car (reverse out))) 1e-8) (setq bad T)))
            (setq out (append out (list q)))
          )
        )
      )
      (if (not bad) out)
    )
  )
)

;; Split overlapping station rows at the midpoint of neighbouring rows on the
;; same guide X. Đăng ký passes no radius: the band is then only the midpoints,
;; so one copy cannot cross another lý trình without any radius input.
(defun kg-row-band (cen rad rows / lo hi row pt y)
  (setq lo (if (numberp rad) (- (cadr cen) rad))
        hi (if (numberp rad) (+ (cadr cen) rad)))
  (foreach row rows
    (setq pt (car row) y (cadr pt))
    (if (equal (car pt) (car cen) 1e-6)
      (cond
        ((< y (- (cadr cen) 1e-6))
          (setq lo (if lo (max lo (/ (+ y (cadr cen)) 2.0))
                       (/ (+ y (cadr cen)) 2.0))))
        ((> y (+ (cadr cen) 1e-6))
          (setq hi (if hi (min hi (/ (+ y (cadr cen)) 2.0))
                       (/ (+ y (cadr cen)) 2.0))))
      )
    )
  )
  (list lo hi)
)

;; Only newly created straight LWPOLYLINE copies reach this helper. Keep their
;; native identity/style, but bound the final geometry after EXTEND too: a
;; boundary box touching a circle does not bound its actual intersection.
(defun kg-limit-copy (en band / obj pts cut coords i)
  (setq pts (mapcar '(lambda (p) (list (car p) (cadr p)))
                   (kg-chain (tb-segs en))))
  (setq cut (kg-clip-y pts (if (car band) (car band) -1e12)
                            (if (cadr band) (cadr band) 1e12)))
  (if (and cut (cdr cut))
    (if (equal pts cut 1e-8)
      T
      (progn
        (setq obj (vlax-ename->vla-object en)
              coords (vlax-make-safearray vlax-vbDouble (cons 0 (1- (* 2 (length cut))))))
        (vlax-safearray-fill coords (apply 'append cut))
        (vla-put-Coordinates obj (vlax-make-variant coords))
        (setq i 0)
        (repeat (length cut)
          (vla-SetBulge obj i 0.0)
          (setq i (1+ i)))
        T))))

;; kg-bnd-set is the Extend boundary set for one station: only zone curves that
;; already existed and whose box meets that station's row band, never this run's
;; own copies or a resolved source guide. A nil band side stays open. The final
;; copy is still clipped, since a box test alone cannot bound native EXTEND.
(defun kg-bnd-set (recs band skip / ss a en lo hi)
  (if (and recs band)
    (progn
      (setq lo (car band) hi (cadr band))
      (setq ss (ssadd))
      (foreach a recs
        (setq en (car a))
        (if (and (not (member en skip))
                 (or (null lo) (>= (nth 4 a) lo))
                 (or (null hi) (<= (nth 2 a) hi)))
          (ssadd en ss)
        )
      )
      (if (> (sslength ss) 0) ss)
    )
  )
)

;; kg-low-end is (outer inner) at the lower end, so Extend picks that end.
(defun kg-low-end (pts / a n)
  (setq a (car pts))
  (setq n (reverse pts))
  (if (<= (cadr a) (cadr (car n)))
    (list a (cadr pts))
    (list (car n) (cadr n))
  )
)

(defun kg-low-end-demo (/ a b)
  (setq a (kg-low-end (list (list 0 5 0) (list 0 1 0))))
  (setq b (kg-low-end (list (list 1 0 0) (list 1 4 0))))
  (if (and (equal (car a) (list 0 1 0) 1e-6)
           (equal (cadr a) (list 0 5 0) 1e-6)
           (equal (car b) (list 1 0 0) 1e-6)
           (equal (cadr b) (list 1 4 0) 1e-6))
    T
    (progn (princ "\nkg-low-end-demo failed") nil)
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'kg-low-end-demo nil))
  (princ "\nkg-low-end-demo failed")
)

;; kg-chain-x is the X at the middle of the chain. A vertical dóng keeps that X.
(defun kg-chain-x (pts)
  (/ (+ (car (car pts)) (car (car (reverse pts)))) 2.0)
)

;; kg-sep is the smallest gap between two different dóng X values.
(defun kg-sep (xs / s a b d best)
  (setq s (vl-sort (mapcar '(lambda (z) z) xs) '<))
  (setq best nil a nil)
  (foreach b s
    (if (and (numberp a) (> (abs (- b a)) 1e-6))
      (progn
        (setq d (abs (- b a)))
        (if (or (null best) (< d best)) (setq best d))
      )
    )
    (setq a b)
  )
  best
)

;; kg-keep keeps a dóng only when (dóng X - text X) equals the picked offset.
;; The slack is half the closest pair of dóng, so a side dóng cannot pass.
(defun kg-keep (xs txs off / sep tol keep x tx ok)
  (setq sep (kg-sep xs))
  (setq tol (if (numberp sep) (* 0.5 sep) 1e-3))
  (setq keep nil)
  (foreach x xs
    (setq ok nil)
    (foreach tx txs
      (if (<= (abs (- (- x tx) off)) tol)
        (setq ok T)
      )
    )
    (if ok (setq keep (cons x keep)))
  )
  keep
)

;; kg-near-tab maps each row X to the distance to its nearest DIFFERENT X.
;; The list is sorted once per row and vl-sort drops exact duplicates, so the
;; only possible nearest neighbours of an element are its immediate sorted
;; predecessor and successor. One adjacent-pair pass covers every candidate,
;; which keeps the bulk scan near linear instead of all-pairs per station.
(defun kg-near-tab (xs / a x b d out)
  (setq xs (vl-sort xs '<))
  (while xs
    (setq x (car xs) b (cadr xs) xs (cdr xs))
    (setq d (cond ((and a b) (min (- x a) (- b x)))
                  (a (- x a))
                  (b (- b x))))
    (if d (setq out (cons (cons x d) out)))
    (setq a x)
  )
  (reverse out)
)

;; kg-near is the per-candidate station-X test on a resolved row. The slack is
;; half the distance to the nearest DIFFERENT guide X on that row, because a
;; wider slack could license that neighbour; a remote tight pair in another
;; column never tightens this candidate. With no distinct neighbour only
;; numerical noise is allowed, never a second guide. The exact Text TK
;; relation still owns the final identity.
(defun kg-near (x tab tx off / d)
  (if (numberp off)
    (<= (abs (- (- x tx) off))
        (if (setq d (cdr (assoc x tab))) (* 0.5 d) 1e-3))
  )
)

;; Test the tolerance table directly once, not assoc for every candidate.
;; The single-X fallback and signed arithmetic are identical to kg-near.
(defun kg-near-xs (xs tab tx off / out a)
  (if (numberp off)
    (if tab
      (foreach a tab
        (if (<= (abs (- (- (car a) tx) off)) (* 0.5 (cdr a)))
          (setq out (cons (car a) out))))
      (if (and xs (<= (abs (- (- (car xs) tx) off)) 1e-3))
        (setq out (list (car xs))))))
  (reverse out))

;; kg-hit is true when x is one of the kept dóng X values.
(defun kg-hit (x xs / hit a)
  (setq hit nil)
  (foreach a xs
    (if (and (numberp a) (<= (abs (- x a)) 1e-6))
      (setq hit T)
    )
  )
  hit
)

(defun kg-keep-demo (/ k far)
  (setq k (kg-keep (list -5.0 0.0 5.0 95.0 100.0 105.0) (list 0.0 100.0) 0.0))
  (setq far (kg-keep (list 10.0 12.0) (list 0.0) 0.0))
  (if (and (= (length k) 2) (kg-hit 0.0 k) (kg-hit 100.0 k) (not (kg-hit 5.0 k))
           (null far))
    T
    (progn (princ "\nkg-keep-demo failed") nil)
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'kg-keep-demo nil))
  (princ "\nkg-keep-demo failed")
)

;; kg-text-x is the alignment X. A long label must not move this point.
;; Justified TEXT uses group 11. Left TEXT and MTEXT use group 10.
(defun kg-text-x (ent)
  (if (and (= (type ent) 'ENAME) (cp-source-visible-p ent))
    (kg-text-x-read ent)))

;; Caller has just proven visibility; keep the identical alignment/OCS rule.
(defun kg-text-x-read (ent / obj name p)
      (setq obj (vlax-ename->vla-object ent) name (vla-get-ObjectName obj))
      (cond
        ((= name "AcDbMText") (setq p (cp-reg-com-val (vla-get-InsertionPoint obj))))
        ((= name "AcDbText")
          ;; ActiveX gives WCS; preserve the TEXT OCS convention used here.
          (setq p (trans (cp-reg-com-val
                           (if (= (vla-get-Alignment obj) 0)
                             (vla-get-InsertionPoint obj)
                             (vla-get-TextAlignmentPoint obj))) 0 ent))))
      (if (and p (numberp (car p))) (car p)))

;; kg-text-xs is the alignment X of each station text on lay inside the window.
;; p1 nil means the whole drawing.
(defun kg-text-xs (lay p1 p2 / flt ss i e x xs)
  (setq flt (list (cons 0 "TEXT,MTEXT") (cons 8 (bc-lay-str (list lay)))))
  (if (cp-lay-visible-p lay)
    (if p1
      (setq ss (cp-window-ssget p1 p2 '("TEXT" "MTEXT") (list lay)))
      (setq ss (ssget "X" flt))))
  (setq xs nil i 0)
  (if ss
    (while (< i (sslength ss))
      (setq e (ssname ss i))
      (if (and (gui-zone-has e) (cp-source-visible-p e))
        (progn
          (setq x (kg-text-x e))
          (if (numberp x) (setq xs (cons x xs)))
        )
      )
      (setq i (1+ i))
    )
  )
  xs
)