;; ---------------------------------------------------------------------------
;; c:DANHCAP walks the picked lines and draws the lower path where they split.
;; Pick order does not matter. At a fork it sweeps counterclockwise from the
;; reverse of the way it came in and keeps the first eligible branch.
;; Nothing is erased. The new polyline is drawn on top of the sources.
;; APPLOAD this file in a drawing you opened yourself, then run đánh cấp.
;; The command never opens a drawing and never writes a drawing to disk.
;; Pick again until Enter. Names stay comma-separated.
;; Then it windows every cross-section, or takes the entire drawing on Enter.
;; ---------------------------------------------------------------------------

;; tb-pick re-prompts only after a genuine missed pick (ERRNO 7). An ordinary
;; Enter returns nil, and Esc raises to the caller's own handler.
(defun tb-pick (msg / sel)
  (setvar "ERRNO" 0)
  (while (and (not (setq sel (entsel msg)))
              (= 7 (getvar "ERRNO")))
    (princ "\nChưa chọn được. Chọn lại.")
    (setvar "ERRNO" 0)
  )
  sel
)

;; tb-triples groups a flat list of doubles into a list of xyz points.
(defun tb-triples (lst / out)
  (setq out '())
  (while (and lst (cdr lst) (cddr lst))
    (setq out (cons (list (car lst) (cadr lst) (caddr lst)) out))
    (setq lst (cdddr lst))
  )
  (reverse out)
)

;; tb-closed-p is T when the entity is a closed polyline or a closed spline.
;; Those are counted and left alone: a single-point break on a closed curve is
;; not a clean split, so the pieces could not be tracked afterwards.
(defun tb-closed-p (ent / obj name)
  (setq obj (vlax-ename->vla-object ent) name (vla-get-ObjectName obj))
  (cond
    ((member name '("AcDb3dPolyline" "AcDbPolygonMesh" "AcDbPolyFaceMesh")) T)
    ((member name '("AcDbPolyline" "AcDb2dPolyline" "AcDbSpline"))
      (= (vla-get-Closed obj) :vlax-true))
    (T nil)))

;; tb-near-p is T when pt sits within fuzz of any curve named in blist.
(defun tb-near-p (pt blist fuzz / hit bp)
  (setq hit nil)
  (foreach b blist
    (if (not hit)
      (progn
        (setq bp (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list b pt)))
        (if (and (not (vl-catch-all-error-p bp)) bp (< (distance pt bp) fuzz))
          (setq hit T)
        )
      )
    )
  )
  hit
)

;; tb-pt forces a 3d point. Missing z uses the fallback.
(defun tb-pt (p z)
  (list (* 1.0 (car p)) (* 1.0 (cadr p))
        (if (and (caddr p) (numberp (caddr p))) (* 1.0 (caddr p)) (* 1.0 z)))
)

;; tb-keep copies one dxf pair into an entmake list.
(defun tb-keep (ed code / a)
  (if (setq a (assoc code ed)) (list (cons (car a) (cdr a))) nil)
)

;; tb-drop removes every pair with this code.
(defun tb-drop (ed code / p)
  (while (setq p (assoc code ed))
    (setq ed (vl-remove p ed))
  )
  ed
)

;; tb-ce-pairs is the current color as dxf pairs. ByLayer is 256.
;; A true color string looks like RGB:r,g,b.
(defun tb-ce-pairs (/ c rest i ch n nums)
  (setq c (strcase (getvar "CECOLOR")))
  (cond
    ((= c "BYLAYER") (list (cons 62 256)))
    ((= c "BYBLOCK") (list (cons 62 0)))
    ((and (> (strlen c) 4) (= (substr c 1 4) "RGB:"))
      (setq rest (substr c 5) i 1 n 0 nums '())
      (while (<= i (strlen rest))
        (setq ch (substr rest i 1))
        (if (= ch ",")
          (progn (setq nums (append nums (list n))) (setq n 0))
          (if (and (>= (ascii ch) 48) (<= (ascii ch) 57))
            (setq n (+ (* n 10) (- (ascii ch) 48)))
          )
        )
        (setq i (1+ i))
      )
      (setq nums (append nums (list n)))
      (if (= (length nums) 3)
        (list (cons 62 7)
              (cons 420 (+ (car nums)
                           (* 256 (cadr nums))
                           (* 65536 (caddr nums)))))
        (list (cons 62 256))
      ))
    ((and (> (atoi c) 0) (< (atoi c) 256))
      (list (cons 62 (atoi c))))
    (T (list (cons 62 256)))
  )
)

;; tb-cur-ed puts the current color onto an entity list.
;; The source color is dropped, so a purple K98 line does not stay purple.
;; The source layer stays. tb-h566-lay renames it when the entity is built.
(defun tb-cur-ed (ed)
  (setq ed (tb-drop (tb-drop ed 62) 420))
  (append ed (tb-ce-pairs))
)

;; tb-h566-lay is H566_ plus the source layer. It creates that layer once.
;; No command changes which layer is current.
(defun tb-h566-lay (lay / name rec col)
  (if (or (null lay) (= lay "")) (setq lay "0"))
  (setq name (if (= (strcase (substr lay 1 5)) "H566_") lay (strcat "H566_" lay)))
  (if (null (tblsearch "LAYER" name))
    (progn
      (setq rec (tblsearch "LAYER" lay))
      ;; H566_BO is always white. Other H566_ layers keep the source color.
      (setq col (if (and rec (/= (strcase name) "H566_BO")) (cdr (assoc 62 rec)) 7))
      (if (not (numberp col)) (setq col 7))
      (setq col (abs col))
      (if (= col 0) (setq col 7))
      (entmake (list (cons 0 "LAYER")
                     (cons 100 "AcDbSymbolTableRecord")
                     (cons 100 "AcDbLayerTableRecord")
                     (cons 2 name)
                     (cons 70 0)
                     (cons 62 col)
                     (cons 6 "Continuous")))
    )
  )
  name
)

;; tb-line-data builds one LINE from a to b on H566_ plus the source layer.
;; No command changes which layer is current.
(defun tb-line-data (ed a b)
  (append
    (list (cons 0 "LINE") (cons 8 (tb-h566-lay (cdr (assoc 8 ed)))) (cons 10 a) (cons 11 b))
    (tb-keep ed 6) (tb-keep ed 62) (tb-keep ed 420) (tb-keep ed 370) (tb-keep ed 48)
  )
)

;; tb-line-split cuts a LINE at interior points. No BREAK command.
;; Returns the new enames and deletes the source, or nil if nothing was cut.
(defun tb-line-split (ent pairs / ed p0 z chain q a b made fail nseg)
  (setq ed (h566-read ent '(8 10 11 6 62 420 370 48)))
  (setq p0 (cdr (assoc 10 ed)))
  (setq z (if (and (caddr p0) (numberp (caddr p0))) (caddr p0) 0.0))
  (setq pairs (vl-sort pairs (function (lambda (a b) (< (car a) (car b))))))
  (setq chain (list (tb-pt p0 z)))
  (foreach q pairs
    (setq q (tb-pt (cdr q) z))
    (if (> (distance q (car chain)) 1e-6)
      (setq chain (cons q chain))
    )
  )
  (setq q (tb-pt (cdr (assoc 11 ed)) z))
  (if (> (distance q (car chain)) 1e-6)
    (setq chain (cons q chain))
  )
  (setq chain (reverse chain))
  (setq nseg (1- (length chain)))
  (if (< (length chain) 3)
    nil
    (progn
      (setq made '() fail nil a (car chain) chain (cdr chain))
      (while chain
        (setq b (car chain) chain (cdr chain))
        (if (> (distance a b) 1e-8)
          (if (entmake (tb-line-data ed a b))
            (setq made (cons (entlast) made))
            (setq fail T)
          )
          (setq nseg (1- nseg))
        )
        (setq a b)
      )
      (if (or fail (/= (length made) nseg) (< (length made) 2))
        (progn (foreach a made (if a (entdel a))) nil)
        (progn (entdel ent) made)
      )
    )
  )
)

;; tb-lwverts reads straight-polyline vertices as point plus bulge.
(defun tb-lwverts (ent)
  (h566-polyverts ent))

;; tb-heavyverts reads a 2d POLYLINE vertex chain. SEQEND stops the walk.
(defun tb-heavyverts (ent)
  (h566-polyverts ent))

;; tb-poly-data builds a straight LWPOLYLINE from pts. cls makes it closed.
;; The new polyline is on H566_ plus the source layer. No command changes the current layer.
(defun tb-poly-data (ed pts cls / elev)
  (setq elev (cdr (assoc 38 ed)))
  (append
    (list (cons 0 "LWPOLYLINE") (cons 100 "AcDbEntity")
          (cons 8 (tb-h566-lay (cdr (assoc 8 ed))))
          (cons 100 "AcDbPolyline")
          (cons 90 (length pts))
          (cons 70 (if cls 1 0)))
    (if elev (list (cons 38 elev)) nil)
    (tb-keep ed 6) (tb-keep ed 62) (tb-keep ed 420) (tb-keep ed 370) (tb-keep ed 43)
    (apply 'append
      (mapcar (function (lambda (p) (list (cons 10 (list (car p) (cadr p))) (cons 42 0.0)))) pts))
  )
)

;; tb-poly-split cuts a straight LWPOLYLINE or 2d POLYLINE at param pairs.
;; Bulged or extruded curves are refused. No BREAK command.
(defun tb-poly-split (ent pairs / ed ex elev verts bad i chain par pt item cur acc hit made pts)
  (setq ed (h566-read ent '(0 8 210 38 6 62 420 370 43)))
  (setq ex (cdr (assoc 210 ed)))
  (if (and ex (or (> (abs (car ex)) 1e-6)
                  (> (abs (cadr ex)) 1e-6)
                  (> (abs (- (caddr ex) 1.0)) 1e-6)))
    nil
    (progn
      (setq verts (if (= "POLYLINE" (cdr (assoc 0 ed))) (tb-heavyverts ent) (tb-lwverts ent)))
      (setq bad nil)
      (foreach v verts (if (> (abs (cadr v)) 1e-8) (setq bad T)))
      (if (or bad (< (length verts) 2))
        nil
        (progn
          (setq elev (cdr (assoc 38 ed)))
          (if (null elev) (setq elev 0.0))
          (setq pairs (vl-sort pairs (function (lambda (a b) (< (car a) (car b))))))
          (setq chain (list (list 0.0 (tb-pt (car (car verts)) elev))))
          (setq i 0)
          (foreach v (cdr verts)
            (setq i (1+ i))
            (foreach par pairs
              (if (and (> (car par) (+ (- i 1) 1e-6)) (< (car par) (- i 1e-6)))
                (progn
                  (setq pt (vl-catch-all-apply 'vlax-curve-getPointAtParam (list ent (car par))))
                  (if (not (vl-catch-all-error-p pt))
                    (setq chain (cons (list (car par) (tb-pt pt elev)) chain))
                  )
                )
              )
            )
            (setq chain (cons (list (* 1.0 i) (tb-pt (car v) elev)) chain))
          )
          (setq chain (reverse chain))
          (setq cur (list (cadr (car chain))) acc '())
          (foreach item (cdr chain)
            (setq cur (append cur (list (cadr item))))
            (setq hit nil)
            (foreach par pairs
              (if (< (abs (- (car item) (car par))) 1e-4) (setq hit T))
            )
            (if hit
              (progn
                (if (> (length cur) 1) (setq acc (cons cur acc)))
                (setq cur (list (cadr item)))
              )
            )
          )
          (if (> (length cur) 1) (setq acc (cons cur acc)))
          (setq acc (reverse acc))
          (if (< (length acc) 2)
            nil
            (progn
              (setq made '())
              (foreach pts acc
                (if (and (> (length pts) 1) (entmake (tb-poly-data ed pts)))
                  (setq made (cons (entlast) made))
                )
              )
              (if (< (length made) 2)
                (progn (foreach pts made (if pts (entdel pts))) nil)
                (progn (entdel ent) made)
              )
            )
          )
        )
      )
    )
  )
)

;; tb-split dispatches a straight cut. Returns new enames, or nil.
(defun tb-split (ent pairs / typ)
  (setq typ (cdr (assoc 0 (h566-read ent '(0)))))
  (cond
    ((= typ "LINE") (tb-line-split ent pairs))
    ((or (= typ "LWPOLYLINE") (= typ "POLYLINE")) (tb-poly-split ent pairs))
    (T nil)
  )
)

(defun tb-v- (a b)
  (list (- (car a) (car b)) (- (cadr a) (cadr b)))
)

(defun tb-dot (a b)
  (+ (* (car a) (car b)) (* (cadr a) (cadr b)))
)

(defun tb-cross (a b)
  (- (* (car a) (cadr b)) (* (cadr a) (car b)))
)

(defun tb-len (a)
  (sqrt (max 0.0 (tb-dot a a)))
)

;; tb-ovl returns the overlap of mud segment a-b with bench segment c-d,
;; measured along a-b. Nil when the segments are not nearly parallel,
;; not within tol, or only touch at a point.
(defun tb-ovl (a b c d tol / ab cd lab lcd allow gc gd axis tc td lo hi o0 o1)
  (setq ab (tb-v- b a) cd (tb-v- d c))
  (setq lab (tb-len ab) lcd (tb-len cd))
  (if (or (< lab 1e-8) (< lcd 1e-8))
    nil
    (progn
      (setq allow (max tol (* 0.02 (min lab lcd))))
      (setq gc (abs (/ (tb-cross (tb-v- c a) ab) lab)))
      (setq gd (abs (/ (tb-cross (tb-v- d a) ab) lab)))
      (if (or (> gc allow) (> gd allow))
        nil
        (progn
          (setq axis (list (/ (car ab) lab) (/ (cadr ab) lab)))
          (setq tc (tb-dot (tb-v- c a) axis))
          (setq td (tb-dot (tb-v- d a) axis))
          (setq lo (min tc td) hi (max tc td))
          (setq o0 (max 0.0 lo) o1 (min lab hi))
          (if (> (- o1 o0) 1e-6) (cons o0 o1) nil)
        )
      )
    )
  )
)

(defun tb-same (a b)
  (< (distance (list (car a) (cadr a)) (list (car b) (cadr b))) 0.001)
)

;; tb-chain-of returns the two free ends and the path length, or nil.
(defun tb-chain-of (ent / typ ed verts bad prev v p0 p1 L)
  (setq typ (cdr (assoc 0 (h566-read ent '(0)))))
  (cond
    ((= typ "LINE")
      (setq ed (h566-read ent '(10 11)))
      (setq p0 (tb-pt (cdr (assoc 10 ed)) 0.0))
      (setq p1 (tb-pt (cdr (assoc 11 ed)) 0.0))
      (setq L (distance p0 p1))
      (if (> L 1e-8) (list p0 p1 L) nil))
    ((or (= typ "LWPOLYLINE") (= typ "POLYLINE"))
      (setq verts (if (= typ "POLYLINE") (tb-heavyverts ent) (tb-lwverts ent)))
      (setq bad nil)
      (foreach prev verts
        (if (> (abs (cadr prev)) 1e-8) (setq bad T))
      )
      (if bad
        nil
        (progn
          (setq p0 nil p1 nil L 0.0 prev nil)
          (foreach v verts
            (setq p1 (tb-pt (car v) 0.0))
            (if prev (setq L (+ L (distance prev p1))))
            (if (null p0) (setq p0 p1))
            (setq prev p1)
          )
          (if (and p0 p1 (> L 1e-8) (> (distance p0 p1) 0.001))
            (list p0 p1 L)
            nil))))
    (T nil)
  )
)

;; tb-link joins chains whose ends touch. Each item is p0 p1 length.
(defun tb-link (cs / changed a b keep merged)
  (setq changed T)
  (while changed
    (setq changed nil keep '())
    (while cs
      (setq a (car cs) cs (cdr cs) merged nil)
      (foreach b keep
        (if (not merged)
          (cond
            ((tb-same (cadr a) (car b))
              (setq a (list (car a) (cadr b) (+ (caddr a) (caddr b))) merged b changed T))
            ((tb-same (cadr a) (cadr b))
              (setq a (list (car a) (car b) (+ (caddr a) (caddr b))) merged b changed T))
            ((tb-same (car a) (car b))
              (setq a (list (cadr a) (cadr b) (+ (caddr a) (caddr b))) merged b changed T))
            ((tb-same (car a) (cadr b))
              (setq a (list (cadr a) (car b) (+ (caddr a) (caddr b))) merged b changed T))
          )
        )
      )
      (if merged (setq keep (vl-remove merged keep)))
      (setq keep (cons a keep))
    )
    (setq cs keep)
  )
  cs
)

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

;; tb-weld-demo checks a reversed middle segment. Silent on success.
(defun tb-weld-demo (/ c pts)
  (setq c (tb-weld-link
            (list
              (list '(a) '((0.0 0.0 0.0) (1.0 0.0 0.0)) 1.0)
              (list '(b) '((2.0 1.0 0.0) (1.0 0.0 0.0)) 1.4)
              (list '(c) '((2.0 1.0 0.0) (3.0 1.0 0.0)) 1.0))
            0.05))
  (setq pts (if (= (length c) 1) (cadr (car c)) nil))
  (if (and pts (= (length pts) 4)
           (or (and (equal (car pts) '(0.0 0.0 0.0) 1e-6)
                    (equal (last pts) '(3.0 1.0 0.0) 1e-6))
               (and (equal (car pts) '(3.0 1.0 0.0) 1e-6)
                    (equal (last pts) '(0.0 0.0 0.0) 1e-6))))
    T
    (princ "\ntb-weld-demo failed"))
  (setq c (tb-weld-link
            (list
              (list '(m) '((0.0 0.0 0.0) (5.0 0.0 0.0)) 5.0 nil)
              (list '(d) '((1.0 0.0 0.0) (4.0 0.0 0.0)) 3.0 T))
            0.05))
  (setq pts (if (= (length c) 1) (cadr (car c)) nil))
  (if (and pts (= (length (car (car c))) 2)
           (equal (car pts) '(0.0 0.0 0.0) 1e-6)
           (equal (last pts) '(5.0 0.0 0.0) 1e-6))
    T
    (princ "\ntb-weld-demo failed"))
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'tb-weld-demo nil))
  (princ "\ntb-weld-demo failed")
)

;; tb-lay-list splits a comma layer string. A layer name never contains a comma.
(defun tb-lay-list (s / out i n ch)
  (setq out nil i 1 n "")
  (if (= (type s) 'STR)
    (while (<= i (strlen s))
      (setq ch (substr s i 1))
      (if (= ch ",")
        (progn
          (if (/= n "") (setq out (append out (list n))))
          (setq n "")
        )
        (setq n (strcat n ch))
      )
      (setq i (1+ i))
    )
  )
  (if (/= n "") (setq out (append out (list n))))
  out
)

;; tb-lay-wild is T when ssget would treat the name as a pattern.
(defun tb-lay-wild (lay / wc hit)
  (setq hit nil)
  (if (= (type lay) 'STR)
    (foreach wc (list "|" "," "*" "?" "`")
      (if (vl-string-search wc lay) (setq hit T))
    )
  )
  hit
)

;; tb-lay-share is T when the two lists name one layer, ignoring case.
(defun tb-lay-share (a b / x y hit)
  (setq hit nil)
  (foreach x a
    (foreach y b
      (if (and x y (= (strcase x) (strcase y))) (setq hit T))
    )
  )
  hit
)

;; tb-lays-wild is T when any name is an ssget pattern.
(defun tb-lays-wild (lays / lay hit)
  (setq hit nil)
  (foreach lay lays
    (if (tb-lay-wild lay) (setq hit T))
  )
  hit
)

;; tb-lays-blocked is T when a mud layer is missing, frozen, or locked,
;; or a bench layer is missing or frozen. A locked bench layer stays readable.
(defun tb-lays-blocked (mlays blays / lay rec f hit)
  (setq hit nil)
  (foreach lay mlays
    (setq rec (tblsearch "LAYER" lay))
    (setq f (if rec (cdr (assoc 70 rec)) nil))
    (if (or (null rec) (not (numberp f))
            (/= 0 (logand 1 f))
            (/= 0 (logand 4 f)))
      (setq hit T)
    )
  )
  (foreach lay blays
    (setq rec (tblsearch "LAYER" lay))
    (setq f (if rec (cdr (assoc 70 rec)) nil))
    (if (or (null rec) (not (numberp f)) (/= 0 (logand 1 f)))
      (setq hit T)
    )
  )
  hit
)

;; tb-but-last drops the last name. One name yields nil.
(defun tb-but-last (lst / out)
  (setq out nil)
  (while (and lst (cdr lst))
    (setq out (append out (list (car lst))))
    (setq lst (cdr lst))
  )
  out
)

;; tb-lay-rest is the names after lay. The layer itself is not included.
(defun tb-lay-rest (lay lays / seen out a)
  (setq seen nil out nil)
  (foreach a lays
    (if seen
      (setq out (append out (list a)))
      (if (and lay a (= (strcase a) (strcase lay))) (setq seen T))
    )
  )
  out
)

;; tb-pick-lays keeps each new layer until Enter. A repeat is not appended.
(defun tb-pick-lays (msg / sel ed lay got)
  (setq got nil)
  (while (setq sel (tb-pick msg))
    (setq ed (h566-read (car sel) '(0 8)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (cond
      ( (and ed (= (cdr (assoc 0 ed)) "INSERT"))
        (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối.") )
      ( (or (null lay) (= lay ""))
        (princ "\nĐối tượng không có layer.") )
      ( (tb-lay-wild lay)
        (alert "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard.") )
      ( (tb-lay-share (list lay) got) )
      ( T (setq got (append got (list lay))) )
    )
  )
  got
)

(defun tb-lay-list-demo ()
  (if (or (tb-lay-list "")
          (tb-lay-list nil)
          (not (equal (tb-lay-list "A") (list "A")))
          (not (equal (tb-lay-list "A,B") (list "A" "B")))
          (tb-lay-share (list "A") (list "B"))
          (not (tb-lay-share (list "a") (list "A")))
          (not (tb-lay-wild "A*"))
          (tb-lay-wild "AB")
          (not (equal (tb-but-last (list "A" "B" "C")) (list "A" "B")))
          (tb-but-last (list "A"))
          (not (equal (tb-lay-rest "B" (list "A" "B" "C")) (list "C")))
          (tb-lay-rest "C" (list "A" "B" "C")))
    (princ "\ntb-lay-list-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'tb-lay-list-demo nil))
  (princ "\ntb-lay-list-demo failed")
)

;; tb-param is 0..1 of p along a-b when p lies within tol of the segment.
(defun tb-param (a b p tol / ab lab u q)
  (setq ab (tb-v- b a) lab (tb-len ab))
  (if (< lab 1e-8)
    nil
    (progn
      (setq u (/ (tb-dot (tb-v- p a) ab) (* lab lab)))
      (setq q (list (+ (car a) (* u (car ab))) (+ (cadr a) (* u (cadr ab)))))
      (if (and (>= u -1e-8) (<= u (+ 1.0 1e-8))
               (< (distance q (list (car p) (cadr p))) tol))
        (max 0.0 (min 1.0 u))
        nil)
    )
  )
)

;; tb-xing is an interior crossing of ab and cd, or nil when they only meet at an end.
(defun tb-xing (a b c d / ab cd den tv uv)
  (setq ab (tb-v- b a) cd (tb-v- d c) den (tb-cross ab cd))
  (if (< (abs den) 1e-12)
    nil
    (progn
      (setq tv (/ (tb-cross (tb-v- c a) cd) den))
      (setq uv (/ (tb-cross (tb-v- c a) ab) den))
      (if (and (> tv 1e-4) (< tv (- 1.0 1e-4)) (> uv 1e-4) (< uv (- 1.0 1e-4)))
        (list (+ (car a) (* tv (car ab))) (+ (cadr a) (* tv (cadr ab))) 0.0)
        nil)
    )
  )
)

(defun tb-uniq-num (lst / s out a)
  (setq s (vl-sort lst '<) out nil)
  (foreach a s
    (if (or (null out) (> (abs (- a (car out))) 1e-6))
      (setq out (cons a out))
    )
  )
  (reverse out)
)

(defun tb-node-at (reps p tol / i hit found r)
  (setq i 0 hit nil found nil)
  (foreach r reps
    (if (and (null found) (tb-hit-p r p tol))
      (setq hit i found T)
    )
    (setq i (1+ i))
  )
  (if found hit nil)
)

(defun tb-add-node (reps p tol / i)
  (setq i (tb-node-at reps p tol))
  ;; 0 is a real node. (if i) would drop it.
  (if (numberp i)
    (cons reps i)
    (cons (append reps (list p)) (length reps))
  )
)

;; tb-out lists unused edges leaving node i. Each item is k, other, p-here, p-there, ent.
(defun tb-out (edges allow i skip / k e out)
  (setq k 0 out nil)
  (foreach e edges
    (if (and (member k allow) (not (member k skip)))
      (cond
        ((= (car e) i)
          (setq out (cons (list k (cadr e) (caddr e) (cadddr e) (nth 4 e)) out)))
        ((= (cadr e) i)
          (setq out (cons (list k (car e) (cadddr e) (caddr e) (nth 4 e)) out)))
      )
    )
    (setq k (1+ k))
  )
  out
)

;; tb-probe is a point a short step from here toward there.
;; The far end of a long chord sits below the first riser of the steps under it.
(defun tb-probe (here there tol / dx dy len f)
  (setq dx (- (car there) (car here))
        dy (- (cadr there) (cadr here))
        len (sqrt (+ (* dx dx) (* dy dy))))
  (if (< len 1e-8)
    here
    (progn
      (setq f (/ (min tol (* 0.5 len)) len))
      (list (+ (car here) (* f dx)) (+ (cadr here) (* f dy)))
    )
  )
)

;; tb-low-p is T when cand a leaves the fork lower than b.
;; Equal height keeps the righter step. a and b are tb-out items.
(defun tb-low-p (a b tol / pa pb)
  (setq pa (tb-probe (caddr a) (cadddr a) tol)
        pb (tb-probe (caddr b) (cadddr b) tol))
  (cond
    ((< (cadr pa) (cadr pb)) T)
    ((> (cadr pa) (cadr pb)) nil)
    ((> (car pa) (car pb)) T)
    ((< (car pa) (car pb)) nil)
    ((< (car a) (car b)) T)
    (T nil)
  )
)

;; tb-best takes the first branch met counterclockwise from the reverse of the
;; actual incoming direction. A branch that turns back left loses when another
;; branch still runs right. tb-low-p only breaks an equal-angle tie.
(defun tb-best (cands dir tol / best bsweep b right fwd dx dy sweep back)
  (setq right nil)
  (foreach b cands
    (setq dx (- (car (cadddr b)) (car (caddr b))))
    (if (> dx 1e-4) (setq right T))
  )
  (setq fwd nil)
  (foreach b cands
    (setq dx (- (car (cadddr b)) (car (caddr b))))
    (if (or (null right) (not (< dx -1e-4)))
      (setq fwd (cons b fwd))
    )
  )
  (if (null fwd) (setq fwd cands))
  (setq back (angle dir '(0.0 0.0)))
  (setq best nil bsweep nil)
  (foreach b fwd
    (setq dx (- (car (cadddr b)) (car (caddr b)))
          dy (- (cadr (cadddr b)) (cadr (caddr b))))
    (setq sweep (- (angle '(0.0 0.0) (list dx dy)) back))
    ;; One wrap at most: sweep sits in (-2*pi, 2*pi).
    (if (< sweep 0.0) (setq sweep (+ sweep (* 2.0 pi))))
    (if (>= sweep (* 2.0 pi)) (setq sweep (- sweep (* 2.0 pi))))
    (if (or (null best)
            (< sweep bsweep)
            (and (= sweep bsweep) (tb-low-p b best tol)))
      (setq best b bsweep sweep)
    )
  )
  best
)

(defun tb-index-live (n used / i out)
  (setq i 0 out nil)
  (while (< i n)
    (if (not (member i used)) (setq out (append out (list i))))
    (setq i (1+ i))
  )
  out
)

(defun tb-comp (edges allow seed / seen stack e n m)
  (setq seen (list seed) stack (list seed))
  (while stack
    (setq seed (car stack) stack (cdr stack))
    (setq e (nth seed edges))
    (foreach n (list (car e) (cadr e))
      (foreach m (tb-out edges allow n nil)
        (if (not (member (car m) seen))
          (progn
            (setq seen (cons (car m) seen))
            (setq stack (cons (car m) stack))
          )
        )
      )
    )
  )
  seen
)

;; tb-start is the free end at the left, or the leftmost node when the group is a loop.
(defun tb-start (reps edges comp / nodes n k e d x y cls best)
  (setq nodes nil)
  (foreach k comp
    (setq e (nth k edges))
    (foreach n (list (car e) (cadr e))
      (if (not (member n nodes)) (setq nodes (cons n nodes)))
    )
  )
  (setq best nil)
  (foreach n nodes
    (setq d 0)
    (foreach k comp
      (setq e (nth k edges))
      (if (or (= (car e) n) (= (cadr e) n)) (setq d (1+ d)))
    )
    (setq x (car (nth n reps)) y (cadr (nth n reps)))
    (setq cls (if (= d 1) 0 1))
    (if (or (null best)
            (< cls (car best))
            (and (= cls (car best)) (< x (cadr best)))
            (and (= cls (car best)) (equal x (cadr best) 1e-9) (< y (caddr best))))
      (setq best (list cls x y n))
    )
  )
  (cadddr best)
)

(defun tb-walk (reps edges comp start tol / cur cands best path ids forked skip ph pt seen keep b dir)
  (setq cur start path nil ids nil forked nil skip nil seen (list start))
  ;; No incoming edge yet: +X gives the reverse -X ray at the start.
  (setq dir (list 1.0 0.0))
  (setq cands (tb-out edges comp cur skip))
  (while cands
    (setq keep nil)
    (foreach b cands
      (if (not (member (cadr b) seen)) (setq keep (cons b keep)))
    )
    (if (null keep)
      (setq cands nil)
      (progn
        (setq cands keep)
        (if (> (length cands) 1) (setq forked T))
        (setq best (tb-best cands dir tol))
        (setq ph (caddr best) pt (cadddr best))
        (setq dir (list (- (car pt) (car ph)) (- (cadr pt) (cadr ph))))
        (if (or (null path) (not (tb-hit-p (last path) ph tol)))
          (setq path (append path (list ph)))
        )
        (if (not (tb-hit-p (last path) pt tol))
          (setq path (append path (list pt)))
        )
        (if (not (member (nth 4 best) ids))
          (setq ids (cons (nth 4 best) ids))
        )
        (setq skip (cons (car best) skip))
        (setq cur (cadr best))
        (setq seen (cons cur seen))
        (setq cands (tb-out edges comp cur skip))
      )
    )
  )
  (list path ids forked)
)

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
                           reps got ia ib edges used live seed comp walk path ids forked out)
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
      (setq p0 (tb-at (car s) (cadr s) (* u lab) lab))
      (setq p1 (tb-at (car s) (cadr s) (* (car params) lab) lab))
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

;; tb-low-demo checks a fork, a mid-edge touch, a plain join, and a lone line.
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
  (if (and pts (tb-low-has pts 0.0 0.0) (tb-low-has pts 4.0 0.0) (not (tb-low-has pts 1.0 -1.0)))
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

(defun h566-op-danhcap ( / olderr osmd cmdch picked work
                     p1 p2 flt ss i e ed lay all-lst
                     txtlay cens keep w1 w2
                     uopen fuzz cnt-closed
                     cnt-skip skip-typ cnt-join
                     items pts path seen paths bad perf)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nđánh cấp dừng vì lỗi: " msg))
    )
    (if (and uopen (= (getvar "CMDACTIVE") 0))
      (progn
        (setq uopen nil)
        (vl-catch-all-apply 'command (list "_.UNDO" "_End"))
        (vl-catch-all-apply 'command (list "_.U"))
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  (cond

    ;; ponytail: one list. Enter ends it. Order does not matter.
    ( (progn
        (setq picked (if *GUI-FROM*
                       (tb-lay-list (gui-lay-get (tb-noi-lab)))
                       (tb-pick-lays "\nNối nét thấp (các nét, không cần thứ tự, Enter để xong): ")))
        (setq work (cp-st-visible-lays picked))
        (null work))
      (princ "\nChưa chọn layer nối. đánh cấp dừng.") )
    ( (tb-lays-wild work)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\nđánh cấp dừng.")) )
    ( (tb-lays-blocked work nil)
      (alert (strcat "Layer đang đóng băng, đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\nđánh cấp dừng.")) )

    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (if *GUI-FROM*
        (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
        (progn
          (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
          (if p1
            (setq p2 (getcorner p1 "\nGóc còn lại: "))
          )
        )
      )
      (if (and p1 (not p2))
        (princ "\nChưa chọn góc thứ hai. đánh cấp dừng.")
        (progn
          (setq perf (h566-perf "bat-dau-danhcap" nil))
          (setq flt (list (cons 0 "LINE,ARC,SPLINE,LWPOLYLINE,POLYLINE")
                          (cons 8 (bc-lay-str work))))
          (if p1
            (setq ss (cp-window-ssget p1 p2
                       '("LINE" "ARC" "SPLINE" "LWPOLYLINE" "POLYLINE") work))
            (setq ss (ssget "X" flt))
          )

          (setq all-lst '() i 0)
          (if ss
            (while (< i (sslength ss))
              (setq e (ssname ss i))
              (if (and (gui-zone-has e) (cp-source-visible-p e))
                (progn
                  (setq lay (cdr (assoc 8 (h566-read e '(0 8)))))
                  (if (bc-lay-has lay work)
                    (setq all-lst (cons e all-lst))
                  )
                )
              )
              (setq i (1+ i))
            )
          )

          (setq perf (h566-perf "quet-net-theo-layer" perf))
          ;; A GUI operation draws only from the captured zone and registered
          ;; station circles with a positive radius; source calibration is not needed.
          (if (and *GUI-FROM* p1 p2)
            (progn
              (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
              (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
              (setq cens
                (if (and txtlay (numberp *CPDG-RAD*) (> *CPDG-RAD* 0.0))
                  (cp-reg-cens
                    (list (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2)))
                          (list (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
                    txtlay)
                  nil))
              (setq perf (h566-perf "doc-tam-da-dang-ky" perf))
              (if (null cens)
                (progn
                  (setq all-lst nil)
                  (princ "\nChưa đủ lý trình và bán kính cho vùng chọn. đánh cấp dừng."))
                (progn
                  (setq keep nil)
                  (foreach e all-lst
                    (setq ed (vl-catch-all-apply 'bc-ent-box (list e)))
                    (if (and (not (vl-catch-all-error-p ed))
                             (cp-k98-in-circles ed cens *CPDG-RAD*))
                      (setq keep (cons e keep))
                    )
                  )
                  (setq all-lst keep)
                )
              )
            )
          )
          (setq perf (h566-perf "loc-vong-tron-va-COM-box" perf))

          (if (null all-lst)
            (princ "\nVùng chọn không có nét nối. đánh cấp dừng.")
            (progn
              (setvar "OSMODE" 0)
              (setvar "CMDECHO" 0)
              (command "_.UNDO" "_Begin")
              (setq uopen T)

              ;; ponytail: 0.05 joins ends. At a fork the first branch CCW from
              ;; the reverse incoming segment wins.
              ;; A wider gap stays open. Source lines are not deleted.
              (setq fuzz 0.05)
              (setq cnt-closed 0 cnt-skip 0 skip-typ nil cnt-join 0)
              (setq items nil seen nil)
              (foreach e all-lst
                (if (and (= (type e) 'ENAME) (h566-live-p e) (not (member e seen)))
                  (progn
                    (setq seen (cons e seen))
                    (cond
                      ((tb-closed-p e)
                        (setq cnt-closed (1+ cnt-closed)))
                      ((tb-blocked-p e)
                        (setq cnt-skip (1+ cnt-skip)))
                      (T
                        (setq pts (tb-open-pts e))
                        (if pts
                          (setq items (cons (list e pts) items))
                          (progn
                            (setq cnt-skip (1+ cnt-skip))
                            (if (null skip-typ)
                              (setq skip-typ (cdr (assoc 0 (h566-read e '(0 8)))))
                            )
                          )
                        ))
                    )
                  )
                )
              )
              (setq perf (h566-perf "doc-dinh-net" perf))
              (setq paths (vl-catch-all-apply 'tb-low-paths (list items fuzz)))
              (setq perf (h566-perf "noi-net" perf))
              (if (vl-catch-all-error-p paths)
                (progn
                  (princ (strcat "\nđánh cấp lỗi nối: " (vl-catch-all-error-message paths)))
                  (setq paths nil)
                )
              )
              (if (null paths)
                (foreach path items
                  (setq paths (cons (list (cadr path) (list (car path))) paths))
                )
              )
              (setq bad nil)
              (foreach path paths
                (setq ed (tb-prefer-ed (cadr path) picked))
                (if (null ed)
                  (setq ed (h566-read (car (cadr path)) '(8 38)))
                )
                (if (tb-red-poly ed (car path) (tb-lay-col (car picked)))
                  (setq cnt-join (1+ cnt-join))
                  (if (null bad)
                    (progn
                      (setq bad T)
                      (princ "\nđánh cấp không tạo được polyline.")
                    )
                  )
                )
              )
              (gui-lay-put (tb-noi-lab) (cp-gui-join picked))
              (gui-snap-save)

              (command "_.UNDO" "_End")
              (setq uopen nil)
              (setvar "OSMODE" osmd)
              (setvar "CMDECHO" cmdch)
              (setq *error* olderr)

              (h566-perf "tao-net-luu-cai-dat-Undo" perf)
              (princ (strcat "\nđánh cấp đã vẽ " (itoa cnt-join)
                             " nét mới từ " (itoa (length items))
                             " nét thẳng, không xóa nét cũ, để lại "
                             (itoa cnt-closed) " đường kín, bỏ qua "
                             (itoa cnt-skip)
                             (if skip-typ (strcat " kiểu " skip-typ) "")
                             "."))
              (princ "\nNét mới nằm trên layer H566_noinetthap. Lệnh không đổi layer hiện hành.")
              (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")
            )
          )
        )
      )
    )
  )
  (setq *error* olderr)
  (princ)
)
