

;; tb-along returns (gap along) for the closest point of pt on segs.
(defun tb-along (segs pt / best acc seg a b ab lab u q d)
  (setq best nil acc 0.0)
  (foreach seg segs
    (setq a (car seg) b (cadr seg))
    (setq ab (tb-v- b a) lab (tb-len ab))
    (if (> lab 1e-8)
      (progn
        (setq u (max 0.0 (min lab (/ (tb-dot (tb-v- pt a) ab) lab))))
        (setq q (tb-at a b u lab))
        (setq d (distance (list (car q) (cadr q)) (list (car pt) (cadr pt))))
        (if (or (null best) (< d (car best)))
          (setq best (list d (+ acc u)))
        )
      )
    )
    (setq acc (+ acc (distance a b)))
  )
  best
)

;; tb-spans returns along-path intervals that run from one bench-chain end
;; to the other. A slope across the steps is not collinear with a tread.
(defun tb-spans (segs chains / acc c h0 h1 d0 d1 s0 s1 lo hi clen tol span nd)
  (setq acc '())
  (foreach c chains
    (if (> (distance (car c) (cadr c)) 0.001)
      (progn
        (setq h0 (tb-along segs (car c)))
        (setq h1 (tb-along segs (cadr c)))
        (if (and h0 h1)
          (progn
            (setq d0 (car h0) d1 (car h1) s0 (cadr h0) s1 (cadr h1))
            (setq nd (max d0 d1))
            (if (or (null *tb-gap*) (< nd *tb-gap*)) (setq *tb-gap* nd))
            (setq clen (caddr c))
            (setq tol (max 0.05 (* 0.02 clen)))
            (if (and (< d0 tol) (< d1 tol))
              (progn
                (setq lo (min s0 s1) hi (max s0 s1) span (- hi lo))
                (if (and (> span (* 0.15 clen)) (< span (* 1.25 clen)))
                  (setq acc (cons (cons lo hi) acc))
                )
              )
            )
          )
        )
      )
    )
  )
  acc
)

;; tb-merge joins overlapping cut intervals. Each item is lo . hi.
(defun tb-merge (iv / s r a)
  (setq s (vl-sort iv (function (lambda (x y) (< (car x) (car y))))))
  (setq r '())
  (foreach a s
    (if (or (null r) (> (car a) (+ (cdr (car r)) 1e-6)))
      (setq r (cons a r))
      (setq r (cons (cons (car (car r)) (max (cdr (car r)) (cdr a))) (cdr r)))
    )
  )
  (reverse r)
)

;; tb-keep-iv returns the parts of 0..L that are outside the cut intervals.
(defun tb-keep-iv (L cuts / cur out a)
  (setq cur 0.0 out '())
  (foreach a cuts
    (if (> (car a) (+ cur 1e-6))
      (setq out (cons (cons cur (car a)) out))
    )
    (if (> (cdr a) cur) (setq cur (cdr a)))
  )
  (if (< cur (- L 1e-6))
    (setq out (cons (cons cur L) out))
  )
  (reverse out)
)

(defun tb-at (a b dst lab / f)
  (setq f (if (> lab 1e-8) (/ dst lab) 0.0))
  (list (+ (car a) (* f (- (car b) (car a))))
        (+ (cadr a) (* f (- (cadr b) (cadr a))))
        (if (and (caddr a) (numberp (caddr a))) (caddr a) 0.0))
)

;; tb-segs returns straight edges of a LINE or a straight polyline.
;; A bulge or an arc returns nil so the caller leaves that entity alone.
(defun tb-segs (ent / typ ed verts bad segs prev v)
  (setq typ (cdr (assoc 0 (h566-read ent '(0)))))
  (cond
    ((= typ "LINE")
      (setq ed (h566-read ent '(10 11)))
      (list (list (tb-pt (cdr (assoc 10 ed)) 0.0) (tb-pt (cdr (assoc 11 ed)) 0.0))))
    ((or (= typ "LWPOLYLINE") (= typ "POLYLINE"))
      (setq verts (if (= typ "POLYLINE") (tb-heavyverts ent) (tb-lwverts ent)))
      (setq bad nil)
      (foreach prev verts
        (if (> (abs (cadr prev)) 1e-8) (setq bad T))
      )
      (if bad
        nil
        (progn
          (setq segs '() prev nil)
          (foreach v verts
            (if prev
              (setq segs (cons (list (tb-pt (car prev) 0.0) (tb-pt (car v) 0.0)) segs))
            )
            (setq prev v)
          )
          (reverse segs)
        )
      ))
    (T nil)
  )
)

;; tb-trim-one removes the parts of ent that lie along bench segments.
;; Returns the number of removed overlaps, 0 when nothing overlapped,
;; or nil when the entity is not a straight line or straight polyline.
(defun tb-trim-one (ent benches chains fuzz / segs seg a b L cuts iv hit todo ncut made fail ed p0 p1 base spans sp lo2 hi2)
  (setq segs (tb-segs ent))
  (if (null segs)
    nil
    (progn
      (setq todo '() ncut 0 base 0.0 spans (tb-spans segs chains))
      (foreach seg segs
        (setq a (car seg) b (cadr seg) L (distance a b) cuts '())
        (if (> L 1e-8)
          (progn
            (foreach iv benches
              (setq hit (tb-ovl a b (car iv) (cadr iv) fuzz))
              (if hit (setq cuts (cons hit cuts)))
            )
            (foreach sp spans
              (setq lo2 (max 0.0 (- (car sp) base)))
              (setq hi2 (min L (- (cdr sp) base)))
              (if (> (- hi2 lo2) 1e-6)
                (setq cuts (cons (cons lo2 hi2) cuts))
              )
            )
            (setq cuts (tb-merge cuts))
            (if cuts (setq ncut (+ ncut (length cuts))))
            (foreach iv (tb-keep-iv L cuts)
              (setq p0 (tb-at a b (car iv) L) p1 (tb-at a b (cdr iv) L))
              (if (> (distance p0 p1) 1e-8)
                (setq todo (cons (list p0 p1) todo))
              )
            )
          )
        )
        (setq base (+ base L))
      )
      (cond
        ((= ncut 0) 0)
        (T
          (setq made '() fail nil ed (h566-read ent '(8 6 62 420 370 48)))
          (foreach seg todo
            (if (entmake (tb-line-data ed (car seg) (cadr seg)))
              (setq made (cons (entlast) made))
              (setq fail T)
            )
          )
          (if fail
            (progn
              (foreach p0 made (if p0 (entdel p0)))
              nil
            )
            (progn
              (entdel ent)
              (setq *tb-made* (append *tb-made* made))
              ncut
            )
          ))
      )
    )
  )
)

;; tb-hit-p is T when p and q are within tol in XY.
(defun tb-hit-p (p q tol)
  (< (distance (list (car p) (cadr p)) (list (car q) (cadr q))) tol)
)

;; tb-path-len is the length through every vertex.
(defun tb-path-len (pts / p prev L)
  (setq L 0.0 prev nil)
  (foreach p pts
    (if prev (setq L (+ L (distance prev p))))
    (setq prev p)
  )
  L
)

;; tb-cat joins point lists. The end of a meets the start of b.
;; An exact hit drops the repeated vertex. A gap keeps both.
(defun tb-cat (a b)
  (if (tb-hit-p (last a) (car b) 1e-6)
    (append a (cdr b))
    (append a b)
  )
)

;; tb-open-pts is the vertices of an open straight line or polyline, or nil.
(defun tb-open-pts (ent / ed typ verts bad pts p0)
  (setq ed (h566-read ent '(0)))
  (if (or (null ed) (tb-closed-p ent))
    nil
    (progn
      (setq typ (cdr (assoc 0 ed)))
      (cond
        ((= typ "LINE")
          (setq ed (h566-read ent '(10 11)))
          (setq pts (list (tb-pt (cdr (assoc 10 ed)) 0.0)
                          (tb-pt (cdr (assoc 11 ed)) 0.0)))
          (if (> (distance (car pts) (cadr pts)) 1e-8) pts nil))
        ((or (= typ "LWPOLYLINE") (= typ "POLYLINE"))
          (setq verts (if (= typ "POLYLINE") (tb-heavyverts ent) (tb-lwverts ent)))
          (setq bad nil)
          (foreach p0 verts
            (if (> (abs (cadr p0)) 1e-8) (setq bad T))
          )
          (if bad
            nil
            (progn
              (setq pts nil)
              (foreach p0 verts
                (setq pts (cons (tb-pt (car p0) 0.0) pts))
              )
              (setq pts (reverse pts))
              (if (> (length pts) 1) pts nil))))
        (T nil)
      )
    )
  )
)

;; tb-pts-segs is consecutive edges of a point list.
(defun tb-pts-segs (pts / a b s)
  (setq s nil a nil)
  (foreach b pts
    (if a (setq s (cons (list a b) s)))
    (setq a b)
  )
  (reverse s)
)

;; tb-covers-p is T when every guest vertex lies on the host path.
(defun tb-covers-p (host guest tol / p hit ok)
  (setq ok (and host guest))
  (foreach p guest
    (setq hit (if ok (tb-along (tb-pts-segs host) p) nil))
    (if (or (null hit) (> (car hit) tol)) (setq ok nil))
  )
  ok
)

;; tb-twin-p is T when both ends match, so the curves already cover the same span.
;; Joining those would fold one back over the other.
(defun tb-twin-p (ae be tol)
  (or (and (tb-hit-p (car ae) (car be) tol)
           (tb-hit-p (last ae) (last be) tol))
      (and (tb-hit-p (car ae) (last be) tol)
           (tb-hit-p (last ae) (car be) tol)))
)

;; tb-weld-link joins chains whose ends meet. A chain is ents, points, length, lid flag.
;; ponytail: endpoint weld only. A lid that lies on another chain is absorbed. A tee stays a tee.
(defun tb-weld-link (chains tol / changed a b ae be keep merged lid)
  (setq changed T)
  (while changed
    (setq changed nil keep nil)
    (while chains
      (setq a (car chains) chains (cdr chains) merged nil)
      (setq ae (cadr a))
      (foreach b keep
        (if (not merged)
          (progn
            (setq be (cadr b))
            (setq lid (or (cadddr a) (cadddr b)))
            (cond
              ((and lid (tb-covers-p be ae tol))
                (setq a (list (append (car a) (car b)) be (caddr b) lid)
                      merged b changed T))
              ((and lid (tb-covers-p ae be tol))
                (setq a (list (append (car a) (car b)) ae (caddr a) lid)
                      merged b changed T))
              ((tb-twin-p ae be tol) nil)
              ((tb-hit-p (last ae) (car be) tol)
                (setq a (list (append (car a) (car b)) (tb-cat ae be)
                              (+ (caddr a) (caddr b)) lid)
                      merged b changed T))
              ((tb-hit-p (last ae) (last be) tol)
                (setq a (list (append (car a) (car b)) (tb-cat ae (reverse be))
                              (+ (caddr a) (caddr b)) lid)
                      merged b changed T))
              ((tb-hit-p (car ae) (car be) tol)
                (setq a (list (append (car a) (car b)) (tb-cat (reverse ae) be)
                              (+ (caddr a) (caddr b)) lid)
                      merged b changed T))
              ((tb-hit-p (car ae) (last be) tol)
                (setq a (list (append (car a) (car b)) (tb-cat be ae)
                              (+ (caddr a) (caddr b)) lid)
                      merged b changed T))
            )
          )
        )
      )
      (if merged (setq keep (vl-remove merged keep)))
      (setq keep (cons a keep))
    )
    (setq chains keep)
  )
  chains
)

;; tb-lay is the live layer, or the remembered one when the pick was deleted.
(defun tb-lay (ent lab / ed lay)
  (setq ed (if (and ent (= (type ent) 'ENAME)) (h566-read ent '(8)) nil))
  (setq lay (if ed (cdr (assoc 8 ed)) nil))
  (if (or (null lay) (= lay "")) (setq lay (gui-lay-get lab)))
  (if (or (null lay) (= lay "")) nil lay)
)

;; tb-blocked-p is T when the layer is locked, frozen, or missing.
(defun tb-blocked-p (ent / ed lay rec f)
  (setq ed (h566-read ent '(8)))
  (setq lay (if ed (cdr (assoc 8 ed)) nil))
  (setq rec (if lay (tblsearch "LAYER" lay) nil))
  (if (null rec)
    T
    (progn
      (setq f (cdr (assoc 70 rec)))
      (and (numberp f) (/= 0 (logand 5 f)))
    )
  )
)

;; tb-prefer-ed picks a mud-layer source so a mixed chain stays with the mud.
;; lay is one name or a list of names.
(defun tb-prefer-ed (ents lay / e ed name hit one lays)
  (setq hit nil)
  (setq lays (if (and lay (listp lay)) lay (list lay)))
  (foreach e ents
    (if (and (null hit) (setq ed (h566-read e '(8 6 62 420 370 48 38 43))))
      (progn
        (setq name (cdr (assoc 8 ed)))
        (foreach one lays
          (if (and one (or (= name one) (= name (strcat "H566_" one))))
            (setq hit ed)
          )
        )
      )
    )
  )
  hit
)

;; tb-weld replaces each touching run that contains mud with one open polyline.
;; A bench run that never meets the mud is left as it is. Returns the run count.
(defun tb-weld (ents lay tol / items e pts ch n ed)
  (setq items nil)
  (foreach e ents
    (setq pts (if (tb-blocked-p e) nil (tb-open-pts e)))
    (if pts
      (setq items (cons (list (list e) pts (tb-path-len pts)
                              (and *tb-lids* (member e *tb-lids*))) items))
    )
  )
  (setq items (tb-weld-link items tol) n 0)
  (foreach ch items
    (if (and (> (length (car ch)) 1) (> (caddr ch) 1e-8))
      (progn
        (setq ed (tb-prefer-ed (car ch) lay))
        (if (and ed (entmake (tb-poly-data ed (cadr ch) nil)))
          (progn
            (foreach e (car ch)
              (if (h566-live-p e) (entdel e))
            )
            (setq n (1+ n))
          )
        )
      )
    )
  )
  n
)