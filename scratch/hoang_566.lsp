(vl-load-com)
;; ---------------------------------------------------------------------------
;; c:TRIMBUN - strip mud-layer curve pieces that lie on the fill benches.
;; APPLOAD this file in a drawing you opened yourself, then run TRIMBUN.
;; The command never opens a drawing and never writes a drawing to disk.
;; It picks one mud entity and one bench entity to learn the two layer names,
;; then windows every cross-section, or takes the entire drawing on Enter.
;; ---------------------------------------------------------------------------

;; tb-pick keeps asking until the pick hits an object. Enter still returns nil.
(defun tb-pick (msg / sel)
  (setvar "ERRNO" 0)
  (while (and (not (setq sel (entsel msg))) (/= 52 (getvar "ERRNO")))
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
(defun tb-closed-p (ent / ed typ f70)
  (setq ed (entget ent))
  (setq typ (cdr (assoc 0 ed)))
  (setq f70 (cdr (assoc 70 ed)))
  (if f70
    (cond
      ((= typ "LWPOLYLINE") (= 1 (logand 1 f70)))
      ((= typ "POLYLINE")
        (or (= 1 (logand 1 f70))
            (/= 0 (logand 8 f70))
            (/= 0 (logand 16 f70))
            (/= 0 (logand 64 f70))))
      ((= typ "SPLINE") (= 1 (logand 1 f70)))
      (T nil)
    )
    nil
  )
)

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

;; tb-cur-ed puts the current layer and the current color onto an entity list.
;; The source color is dropped, so a purple K98 line does not stay purple.
(defun tb-cur-ed (ed / lay)
  (setq lay (getvar "CLAYER"))
  (if (assoc 8 ed)
    (setq ed (subst (cons 8 lay) (assoc 8 ed) ed))
    (setq ed (append ed (list (cons 8 lay))))
  )
  (setq ed (tb-drop (tb-drop ed 62) 420))
  (append ed (tb-ce-pairs))
)

;; tb-line-data builds one LINE from a to b on the source layer.
;; No command changes which layer is current.
(defun tb-line-data (ed a b)
  (append
    (list (cons 0 "LINE") (cons 8 (cdr (assoc 8 ed))) (cons 10 a) (cons 11 b))
    (tb-keep ed 6) (tb-keep ed 62) (tb-keep ed 420) (tb-keep ed 370) (tb-keep ed 48)
  )
)

;; tb-line-split cuts a LINE at interior points. No BREAK command.
;; Returns the new enames and deletes the source, or nil if nothing was cut.
(defun tb-line-split (ent pairs / ed p0 z chain q a b made fail nseg)
  (setq ed (entget ent))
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
(defun tb-lwverts (ent / ed vs v)
  (setq ed (entget ent) vs '())
  (foreach pair ed
    (cond
      ((= (car pair) 10)
        (setq vs (cons (list (cdr pair) 0.0) vs)))
      ((and (= (car pair) 42) vs)
        (setq v (car vs))
        (setq vs (cons (list (car v) (cdr pair)) (cdr vs))))
    )
  )
  (reverse vs)
)

;; tb-heavyverts reads a 2d POLYLINE vertex chain. SEQEND stops the walk.
(defun tb-heavyverts (ent / e ed pts bul)
  (setq e (entnext ent) pts '())
  (while (and e (setq ed (entget e)) (/= "SEQEND" (cdr (assoc 0 ed))))
    (if (= "VERTEX" (cdr (assoc 0 ed)))
      (progn
        (setq bul (cdr (assoc 42 ed)))
        (if (null bul) (setq bul 0.0))
        (setq pts (cons (list (cdr (assoc 10 ed)) bul) pts))
      )
    )
    (setq e (entnext e))
  )
  (reverse pts)
)

;; tb-poly-data builds a straight LWPOLYLINE from pts. cls makes it closed.
;; The new polyline stays on the source layer. No command changes the current layer.
(defun tb-poly-data (ed pts cls / elev)
  (setq elev (cdr (assoc 38 ed)))
  (append
    (list (cons 0 "LWPOLYLINE") (cons 100 "AcDbEntity")
          (cons 8 (cdr (assoc 8 ed)))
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
  (setq ed (entget ent))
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
  (setq typ (cdr (assoc 0 (entget ent))))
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
  (setq typ (cdr (assoc 0 (entget ent))))
  (cond
    ((= typ "LINE")
      (setq ed (entget ent))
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
  (setq typ (cdr (assoc 0 (entget ent))))
  (cond
    ((= typ "LINE")
      (setq ed (entget ent))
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
          (setq made '() fail nil ed (entget ent))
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
              ncut
            )
          ))
      )
    )
  )
)

(defun c:TRIMBUN ( / olderr osmd cmdch mud-sel bench-sel mud-ent bench-ent
                     med bed mtyp btyp mlay blay badch wc mtab btab mf70 bf70
                     p1 p2 flt ss i e lay mud-lst bench-lst
                     uopen fuzz cnt-erase cnt-closed
                     m b bench-segs seg ncut
                     pieces made cnt-skip skip-typ)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nTRIMBUN dừng vì lỗi: " msg))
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

    ;; the two sample picks define the two layer names
    ( (not (setq mud-sel (tb-pick "\nChọn một nét vết bùn: ")))
      (princ "\nChưa chọn vết bùn. TRIMBUN dừng.") )
    ( (not (setq bench-sel (tb-pick "\nChọn một nét đánh cấp: ")))
      (princ "\nChưa chọn đánh cấp. TRIMBUN dừng.") )

    ;; gate 3 - both picks must be plain curves, on two different layers
    ( (progn
        (setq mud-ent (car mud-sel) bench-ent (car bench-sel))
        (setq med (entget mud-ent) bed (entget bench-ent))
        (setq mtyp (cdr (assoc 0 med)) btyp (cdr (assoc 0 bed)))
        (setq mlay (cdr (assoc 8 med)) blay (cdr (assoc 8 bed)))
        (or (= mtyp "INSERT") (= btyp "INSERT")))
      (alert "Một đối tượng chọn là BLOCK. Lệnh không phá khối. TRIMBUN dừng.") )
    ( (= mlay blay)
      (alert "Hai đối tượng cùng một layer. TRIMBUN dừng.") )

    ;; gate 4 - a wildcard inside a layer name would make ssget match more
    ;; than the user asked for, and no escaper is written here
    ( (progn
        (setq badch nil)
        (foreach wc (list "|" "," "*" "?" "`")
          (if (or (vl-string-search wc mlay) (vl-string-search wc blay))
            (setq badch wc))
        )
        badch)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\nTRIMBUN dừng.")) )

    ;; gate 5 - a frozen bench layer cannot be edited, and neither can a
    ;; frozen or locked mud layer
    ( (progn
        (setq mtab (tblsearch "LAYER" mlay) btab (tblsearch "LAYER" blay))
        (if (not (and mtab btab))
          T
          (progn
            (setq mf70 (cdr (assoc 70 mtab)) bf70 (cdr (assoc 70 btab)))
            (or (/= 0 (logand 1 mf70))
                (/= 0 (logand 1 bf70))
                (/= 0 (logand 4 mf70)))
          )
        ))
      (alert (strcat "Layer đang đóng băng, layer vết bùn đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\nTRIMBUN dừng.")) )

    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
      (if p1
        (setq p2 (getcorner p1 "\nGóc còn lại: "))
      )
      (if (and p1 (not p2))
        (princ "\nChưa chọn góc thứ hai. TRIMBUN dừng.")
        (progn
          (setq flt (list (cons 0 "LINE,ARC,SPLINE,LWPOLYLINE,POLYLINE")
                          (cons 8 (strcat mlay "," blay))))
          (if p1
            (setq ss (ssget "C" p1 p2 flt))
            (setq ss (ssget "X" flt))
          )

          ;; capture both ename lists before any BREAK touches the drawing
          (setq mud-lst '() bench-lst '() i 0)
          (if ss
            (while (< i (sslength ss))
              (setq e (ssname ss i))
              (setq lay (cdr (assoc 8 (entget e))))
              (if (= lay mlay)
                (setq mud-lst (cons e mud-lst))
                (setq bench-lst (cons e bench-lst))
              )
              (setq i (1+ i))
            )
          )

          (if (or (null mud-lst) (null bench-lst))
            (princ "\nVùng chọn không có vết bùn hoặc không có đánh cấp. TRIMBUN dừng.")
            (progn
              (setvar "OSMODE" 0)
              (setvar "CMDECHO" 0)
              (command "_.UNDO" "_Begin")
              (setq uopen T)

              ;; ponytail: 0.05 drawing units is the floor. A mud edge also matches a
              ;; bench edge out to 2 percent of the shorter one, and a mud curve
              ;; is cut between the two ends of a bench chain.
              (setq fuzz 0.05)
              (setq *tb-gap* nil)
              (setq cnt-erase 0 cnt-closed 0 cnt-skip 0 skip-typ nil)
              (setq bench-segs '() chains '())
              (foreach b bench-lst
                (foreach seg (tb-segs b)
                  (setq bench-segs (cons seg bench-segs))
                )
                (setq seg (tb-chain-of b))
                (if seg (setq chains (cons seg chains)))
              )
              (setq chains (tb-link chains))

              (foreach m mud-lst
                (if (tb-closed-p m)
                  (setq cnt-closed (1+ cnt-closed))
                  (progn
                    (setq ncut (tb-trim-one m bench-segs chains fuzz))
                    (cond
                      ((null ncut)
                        (setq cnt-skip (1+ cnt-skip))
                        (if (null skip-typ)
                          (setq skip-typ (cdr (assoc 0 (entget m))))
                        ))
                      ((> ncut 0)
                        (setq cnt-erase (+ cnt-erase ncut)))
                    )
                  )
                )
              )

              (command "_.UNDO" "_End")
              (setq uopen nil)
              (setvar "OSMODE" osmd)
              (setvar "CMDECHO" cmdch)
              (setq *error* olderr)

              (princ (strcat "\nTRIMBUN đã xóa " (itoa cnt-erase)
                             " đoạn vết bùn trên đánh cấp, để lại "
                             (itoa cnt-closed) " đường kín, bỏ qua "
                             (itoa cnt-skip)
                             (if skip-typ (strcat " kiểu " skip-typ) "")
                             ". Chuỗi đánh cấp " (itoa (length chains))
                             (if *tb-gap*
                               (strcat ", khe gần nhất " (rtos *tb-gap* 2 3))
                               "")
                             "."))
              (princ "\nNét mới giữ layer của nét nguồn. Lệnh không đổi layer hiện hành.")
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

;; ---------------------------------------------------------------------------
;; c:K98BIEN draws an open polyline on the K98 bottom at each side edge,
;; then runs EXTEND so that end lengthens to the next boundary.
;; APPLOAD this file in a drawing you opened yourself, then run K98BIEN.
;; The command never opens a drawing and never writes a drawing to disk.
;; One pick names the K98-bottom layer. Then a window, or Enter for the whole
;; drawing. The source curve stays as it is.
;; ---------------------------------------------------------------------------

;; kb-clusters groups segment items that touch or nearly touch.
;; Two items join when an endpoint of one lies within fuzz of a finite segment
;; of the other, checked both ways in XY. One item alone is its own cluster.
;; Pairwise scan, no spatial index.
(defun kb-clusters (items fuzz / groups a b hit grow out pr sa sb p ab lab u q d)
  (setq groups '())
  (foreach a items
    (setq groups (cons (list a) groups))
  )
  (setq grow T)
  (while grow
    (setq grow nil out '())
    (while groups
      (setq a (car groups) groups (cdr groups) hit nil)
      (foreach b groups
        (if (not hit)
          (progn
            (foreach pr (list (cons a b) (cons b a))
              (foreach sa (car pr)
                (foreach sb (cdr pr)
                  (foreach p (list (car sa) (cadr sa))
                    (setq ab (tb-v- (cadr sb) (car sb)) lab (tb-len ab))
                    (setq u (if (> lab 1e-8)
                              (max 0.0 (min lab (/ (tb-dot (tb-v- p (car sb)) ab) lab)))
                              0.0))
                    (setq q (tb-at (car sb) (cadr sb) u lab))
                    (setq d (if (> lab 1e-8)
                              (distance (list (car p) (cadr p)) (list (car q) (cadr q)))
                              (distance (list (car p) (cadr p))
                                        (list (car (car sb)) (cadr (car sb))))))
                    (if (<= d fuzz) (setq hit b))
                  )
                )
              )
            )
          )
        )
      )
      (if hit
        (progn
          (setq a (append a hit))
          (setq groups (vl-remove hit groups))
          (setq grow T)
        )
      )
      (setq out (cons a out))
    )
    (setq groups out)
  )
  groups
)

;; kb-bottom returns inner then outer of the lowest mostly-horizontal segment.
;; side is -1 for the left end and +1 for the right end.
(defun kb-bottom (segs side / best sa a b dx dy outer inner score)
  (setq best nil)
  (foreach sa segs
    (setq a (car sa) b (cadr sa))
    (setq dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
    (if (and (>= (abs dx) (abs dy)) (> (+ (abs dx) (abs dy)) 1e-8))
      (progn
        (if (< (* side (car a)) (* side (car b)))
          (setq outer b inner a)
          (setq outer a inner b))
        (setq score (list (cadr outer) (* -1.0 side (car outer))))
        (if (or (null best)
                (< (car score) (car (car best)))
                (and (= (car score) (car (car best)))
                     (< (cadr score) (cadr (car best)))))
          (setq best (list score inner outer)))
      )
    )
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

(defun c:K98BIEN ( / olderr osmd cmdch uopen ent ed etyp lay badch wc ltab f70
                     p1 p2 flt ss i e sg segs clusters cl epts lp rp p sa sl
                     sr pr cnt-closed cnt-ns cnt-skip cnt-draw specs
                     todo en mode)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nK98BIEN dừng vì lỗi: " msg))
    )
    (if (/= (getvar "CMDACTIVE") 0)
      (vl-catch-all-apply 'command (list nil))
    )
    (if (numberp mode)
      (vl-catch-all-apply 'setvar (list "TRIMEXTENDMODE" mode))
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

    ;; one pick names the only layer the new curves may land on
    ( (not (setq ent (car (tb-pick "\nChọn một nét đáy K98: "))))
      (princ "\nChưa chọn đáy K98. K98BIEN dừng.") )

    ;; a block would have to be taken apart, and this command does not
    ( (progn
        (setq ed (entget ent))
        (setq etyp (cdr (assoc 0 ed)) lay (cdr (assoc 8 ed)))
        (= etyp "INSERT"))
      (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. K98BIEN dừng.") )

    ;; a wildcard inside the layer name would make ssget match more than the
    ;; user asked for, and no escaper is written here
    ( (progn
        (setq badch nil)
        (foreach wc (list "|" "," "*" "?" "`")
          (if (vl-string-search wc lay)
            (setq badch wc))
        )
        badch)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\nK98BIEN dừng.")) )

    ;; a frozen layer cannot be edited, and neither can a locked one
    ( (progn
        (setq ltab (tblsearch "LAYER" lay))
        (if (not ltab)
          T
          (progn
            (setq f70 (cdr (assoc 70 ltab)))
            (or (/= 0 (logand 1 f70))
                (/= 0 (logand 4 f70)))
          )
        ))
      (alert (strcat "Layer đang đóng băng, đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\nK98BIEN dừng.")) )

    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
      (if p1
        (setq p2 (getcorner p1 "\nGóc còn lại: "))
      )
      (if (and p1 (not p2))
        (princ "\nChưa chọn góc thứ hai. K98BIEN dừng.")
        (progn
          (setq flt (list (cons 0 "LINE,LWPOLYLINE,POLYLINE")
                          (cons 8 lay)))
          (if p1
            (setq ss (ssget "C" p1 p2 flt))
            (setq ss (ssget "X" flt))
          )
          (if (null ss)
            (princ "\nVùng chọn không có nét đáy K98. K98BIEN dừng.")
            (progn
              ;; ponytail: 0.05 joins one bottom. Extend uses every object as a boundary, standard mode only while this command runs.
              ;; one item per straight run, closed curves and odd types counted
              (setq segs '() cnt-closed 0 cnt-ns 0 i 0)
              (while (< i (sslength ss))
                (setq e (ssname ss i))
                (if (tb-closed-p e)
                  (setq cnt-closed (1+ cnt-closed))
                  (progn
                    (setq sg (tb-segs e))
                    (if sg
                      (foreach sa sg (setq segs (cons sa segs)))
                      (setq cnt-ns (1+ cnt-ns))
                    )
                  )
                )
                (setq i (1+ i))
              )

              (setq clusters (kb-clusters segs 0.05))
              (setq specs '() cnt-skip 0)
              (foreach cl clusters
                (setq epts '())
                (foreach sa cl
                  (setq epts (cons (car sa) epts))
                  (setq epts (cons (cadr sa) epts))
                )
                (setq lp (car epts) rp (car epts))
                (foreach p (cdr epts)
                  (if (or (< (car p) (car lp))
                          (and (= (car p) (car lp)) (< (cadr p) (cadr lp))))
                    (setq lp p))
                  (if (or (> (car p) (car rp))
                          (and (= (car p) (car rp)) (< (cadr p) (cadr rp))))
                    (setq rp p))
                )
                (if (< (distance (list (car lp) (cadr lp))
                                 (list (car rp) (cadr rp))) 1e-6)
                  (setq cnt-skip (1+ cnt-skip))
                  (progn
                    (setq sl (kb-bottom cl -1.0) sr (kb-bottom cl 1.0))
                    (cond
                      ((or (null sl) (null sr))
                        (setq cnt-skip (1+ cnt-skip)))
                      ((and (< (distance (cadr sl) (car sr)) 1e-4)
                            (< (distance (car sl) (cadr sr)) 1e-4))
                        (setq specs (cons (list (list (cadr sl) (cadr sr))
                                                (list (cadr sl) (car sl))
                                                (list (cadr sr) (car sr)))
                                          specs)))
                      (T
                        (setq specs (cons (list (list (car sl) (cadr sl))
                                                (list (cadr sl) (car sl)))
                                          specs))
                        (setq specs (cons (list (list (car sr) (cadr sr))
                                                (list (cadr sr) (car sr)))
                                          specs))))
                  )
                )
              )

              (if (null specs)
                (progn
                  (princ (strcat "\nK98BIEN đọc " (itoa (length segs))
                                 " nét đáy trong " (itoa (length clusters))
                                 " cụm, bỏ qua " (itoa cnt-skip)
                                 " biên, bỏ qua "
                                 (itoa cnt-closed) " đường kín, bỏ qua "
                                 (itoa cnt-ns) " nét không thẳng."))
                  (princ "\nKhông có gì để vẽ. Không ghi bản vẽ ra đĩa.")
                )
                (progn
                  (setvar "OSMODE" 0)
                  (setvar "CMDECHO" 0)
                  (setq mode (vl-catch-all-apply 'getvar (list "TRIMEXTENDMODE")))
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" 0))
                  (command "_.UNDO" "_Begin")
                  (setq uopen T)
                  (setq cnt-draw 0 todo '())
                  (foreach pr specs
                    (if (entmake (tb-poly-data (tb-cur-ed ed) (car pr) nil))
                      (progn
                        (setq en (entlast) cnt-draw (1+ cnt-draw))
                        (foreach sa (cdr pr)
                          (setq todo (cons (list en (kb-inpt (car sa) (cadr sa))) todo))
                        )
                      )
                    )
                  )
                  (if todo
                    (progn
                      (command "_.EXTEND" "")
                      (foreach pr todo
                        (command (list (car pr) (cadr pr)))
                      )
                      (command "")
                    )
                  )
                  (command "_.UNDO" "_End")
                  (setq uopen nil)
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" mode))
                  (setq mode nil)
                  (setvar "OSMODE" osmd)
                  (setvar "CMDECHO" cmdch)
                  (setq *error* olderr)
                  (princ (strcat "\nK98BIEN đã đè " (itoa cnt-draw)
                                 " pline lên đáy K98 và Extend các đầu biên, bỏ qua "
                                 (itoa cnt-skip) " biên, bỏ qua "
                                 (itoa cnt-closed) " đường kín, bỏ qua "
                                 (itoa cnt-ns)
                                 " nét không thẳng. Nét mới nằm trên layer hiện hành, màu hiện hành. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
                )
              )
            )
          )
        )
      )
    )
  )
  (setq *error* olderr)
  (princ)
)

;; ---------------------------------------------------------------------------
;; c:HTCU draws the lid of the picked old-road hatch, not the whole outline.
;; APPLOAD this file in a drawing you opened yourself, then run HTCU.
;; The command never opens a drawing and never writes a drawing to disk.
;; The hatch stays. No other layer is turned on. New lines use the current
;; layer and the current color. Y is elevation. A curved edge is its chord.
;; ---------------------------------------------------------------------------

;; hc-take returns value dot rest when the next pair carries code, else nil.
;; A required code that is not the next pair makes a hatch unreadable.
(defun hc-take (code lst)
  (if (and lst (= code (car (car lst))))
    (cons (cdr (car lst)) (cdr lst))
    nil
  )
)

;; hc-codes reads the required pairs named by codes, in order, at the front of
;; lst. Returns a value list dot the remaining list, or nil when one named
;; code is not the next pair.
(defun hc-codes (codes lst / hit r)
  (if (null codes)
    (cons '() lst)
    (progn
      (setq hit (hc-take (car codes) lst))
      (if hit
        (progn
          (setq r (hc-codes (cdr codes) (cdr hit)))
          (if r (cons (cons (car hit) (car r)) (cdr r)))
        )
      )
    )
  )
)

;; hc-loops reads the boundary rings of one HATCH as XY point lists.
;; The first 91 is the loop count and everything before it is skipped, so the
;; elevation point is never taken for a vertex. A polyline loop keeps its
;; chord when the bulge flag is 1. An edge loop keeps the start point of each
;; line or arc, so an arc ring uses the chord to the next start. A spline or
;; an ellipse edge makes the whole hatch unreadable and nil is returned.
;; ponytail: a curved hatch edge is stored as its chord.
(defun hc-loops (ent / ed rest hit nloops flag run vals pflag nv pts i v
                       ne ei etyp ctr rad ang ec out n330 k bad)
  (setq ed (entget ent) rest ed nloops nil bad nil)
  (while (and rest (null nloops))
    (if (= 91 (car (car rest)))
      (setq nloops (cdr (car rest)))
      (setq rest (cdr rest))
    )
  )
  (setq out '())
  (if (null nloops)
    (setq bad T)
    (setq rest (cdr rest))
  )
  (while (and (not bad) rest (> nloops 0))

    ;; every loop starts with 92
    (setq hit (hc-take 92 rest))
    (if (null hit)
      (setq bad T)
      (setq flag (car hit) rest (cdr hit))
    )

    (if (not bad)
      (if (/= 0 (logand flag 2))

        ;; a polyline loop: 72 bulge flag, 73 closed flag, 93 vertex count
        (progn
          (setq run (hc-codes (list 72 73 93) rest))
          (if (null run)
            (setq bad T)
            (setq vals (car run) rest (cdr run)
                  pflag (car vals) nv (caddr vals) pts '() i 0)
          )
          (while (and (not bad) (< i nv))
            (setq hit (hc-take 10 rest))
            (if (null hit)
              (setq bad T)
              (progn
                (setq v (car hit) rest (cdr hit))
                (setq pts (cons (list (car v) (cadr v)) pts))
                (if (= 1 pflag)
                  (progn
                    (setq hit (hc-take 42 rest))
                    (if (null hit) (setq bad T) (setq rest (cdr hit)))
                  )
                )
              )
            )
            (setq i (1+ i))
          )
        )

        ;; an edge loop: 93 edge count, then one 72 type per edge
        (progn
          (setq run (hc-codes (list 93) rest))
          (if (null run)
            (setq bad T)
            (setq vals (car run) rest (cdr run) ne (car vals) ei 0 pts '())
          )
          (while (and (not bad) (< ei ne))
            (setq hit (hc-take 72 rest))
            (if (null hit)
              (setq bad T)
              (progn
                (setq etyp (car hit) rest (cdr hit))
                (cond
                  ((= etyp 1)
                    (setq run (hc-codes (list 10 11) rest))
                    (if (null run)
                      (setq bad T)
                      (progn
                        (setq vals (car run) rest (cdr run) ec (car vals))
                        (setq pts (cons (list (car ec) (cadr ec)) pts))
                      )
                    ))
                  ((= etyp 2)
                    (setq run (hc-codes (list 10 40 50 51 73) rest))
                    (if (null run)
                      (setq bad T)
                      (progn
                        (setq vals (car run) rest (cdr run))
                        (setq ctr (car vals) rad (cadr vals)
                              ang (* pi (/ (caddr vals) 180.0)))
                        (setq pts (cons (list (+ (car ctr) (* rad (cos ang)))
                                              (+ (cadr ctr) (* rad (sin ang))))
                                        pts))
                      )
                    ))
                  (T (setq bad T))
                )
              )
            )
            (setq ei (1+ ei))
          )
        )
      )
    )

    ;; the source object ids follow every loop, including a zero count
    (if (not bad)
      (progn
        (setq run (hc-codes (list 97) rest))
        (if (null run) (setq bad T) (setq vals (car run) rest (cdr run)))
      )
    )
    (if (not bad)
      (progn
        (setq n330 (car vals) k 0)
        (while (and (not bad) (< k n330))
          (setq hit (hc-take 330 rest))
          (if (null hit) (setq bad T) (setq rest (cdr hit)))
          (setq k (1+ k))
        )
      )
    )

    ;; a ring with fewer than 3 points is dropped
    (if (and (not bad) (>= (length pts) 3))
      (setq out (cons (reverse pts) out))
    )
    (setq nloops (1- nloops))
  )
  (if (and (not bad) (> nloops 0)) (setq bad T))
  (if bad nil (reverse out))
)

;; hc-walk collects the ring from i0 to i1. step is 1 or -1.
(defun hc-walk (pts i0 i1 step n / out i)
  (setq out (list (nth i0 pts)) i i0)
  (while (/= i i1)
    (setq i (+ i step))
    (if (>= i n) (setq i 0))
    (if (< i 0) (setq i (1- n)))
    (setq out (append out (list (nth i pts))))
  )
  out
)

;; hc-mean-y is the average elevation of a chain.
(defun hc-mean-y (pts / s k p)
  (setq s 0.0 k 0)
  (foreach p pts
    (setq s (+ s (cadr p)) k (1+ k))
  )
  (if (> k 0) (/ s k) 0.0)
)

;; hc-span is width times height, so the outer ring beats a hole.
(defun hc-span (pts / p minx maxx miny maxy)
  (setq minx (car (car pts)) maxx minx miny (cadr (car pts)) maxy miny)
  (foreach p pts
    (if (< (car p) minx) (setq minx (car p)))
    (if (> (car p) maxx) (setq maxx (car p)))
    (if (< (cadr p) miny) (setq miny (cadr p)))
    (if (> (cadr p) maxy) (setq maxy (cadr p)))
  )
  (* (- maxx minx) (- maxy miny))
)

;; hc-top is the higher chain from the left end to the right end.
;; A tie on X keeps the higher point, so a vertical end starts on the lid.
(defun hc-top (pts / n i p best imin imax up dn)
  (setq n (length pts))
  (if (< n 3)
    nil
    (progn
      (setq i 0 imin 0 best (car pts))
      (foreach p pts
        (if (or (< (car p) (car best))
                (and (equal (car p) (car best) 1e-6) (> (cadr p) (cadr best))))
          (setq imin i best p)
        )
        (setq i (1+ i))
      )
      (setq i 0 imax 0 best (car pts))
      (foreach p pts
        (if (or (> (car p) (car best))
                (and (equal (car p) (car best) 1e-6) (> (cadr p) (cadr best))))
          (setq imax i best p)
        )
        (setq i (1+ i))
      )
      (if (= imin imax)
        nil
        (progn
          (setq up (hc-walk pts imin imax 1 n))
          (setq dn (hc-walk pts imin imax -1 n))
          (if (>= (hc-mean-y up) (hc-mean-y dn)) up dn)
        )
      )
    )
  )
)

;; hc-steep-p is T when an end edge rises or falls at least as much as it runs.
(defun hc-steep-p (a b / dx dy)
  (setq dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
  (>= (abs dy) (abs dx))
)

;; hc-lid drops steep end caps. A kink in the middle of the lid stays.
;; ponytail: 45 degrees at an end counts as a side. A steeper lid needs a picked edge.
(defun hc-lid (pts)
  (while (and (cdr pts) (hc-steep-p (car pts) (cadr pts)))
    (setq pts (cdr pts))
  )
  (setq pts (reverse pts))
  (while (and (cdr pts) (hc-steep-p (car pts) (cadr pts)))
    (setq pts (cdr pts))
  )
  (reverse pts)
)

;; hc-dedup drops a point that sits on the previous one.
(defun hc-dedup (pts / out p)
  (setq out '())
  (foreach p pts
    (if (or (null out) (> (distance p (car out)) 1e-8))
      (setq out (cons p out))
    )
  )
  (reverse out)
)

;; c:HTCU draws one open pline for the lid, on the current layer.
(defun c:HTCU ( / olderr osmd cmdch uopen h-sel h-ent hed htyp
                  loops z ed lo best besta lid p0)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nHTCU dừng vì lỗi: " msg))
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
    ( (not (setq h-sel (tb-pick "\nChọn một hatch đường cũ: ")))
      (princ "\nChưa chọn đường cũ. HTCU dừng.") )
    ( (progn
        (setq h-ent (car h-sel))
        (setq hed (entget h-ent))
        (setq htyp (cdr (assoc 0 hed)))
        (= htyp "INSERT"))
      (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. HTCU dừng.") )
    ( (/= htyp "HATCH")
      (alert "Đường cũ phải là HATCH. HTCU dừng.") )
    ( (null (setq loops (hc-loops h-ent)))
      (alert "Hatch không đọc được. HTCU dừng.") )

    ( T
      (setq p0 (cdr (assoc 10 hed)))
      (setq z (if (and p0 (caddr p0) (numberp (caddr p0))) (caddr p0) 0.0))
      (setq best nil besta -1.0)
      (foreach lo loops
        (if (> (hc-span lo) besta)
          (setq besta (hc-span lo) best lo)
        )
      )
      (setq lid (hc-dedup (hc-lid (hc-top best))))
      (if (< (length lid) 2)
        (princ "\nKhông thấy nắp hatch. Không ghi bản vẽ ra đĩa.")
        (progn
          (setq ed (tb-cur-ed (list (cons 0 "LWPOLYLINE") (cons 8 "0")
                                    (cons 38 z) (cons 6 (getvar "CELTYPE")))))
          (setvar "OSMODE" 0)
          (setvar "CMDECHO" 0)
          (command "_.UNDO" "_Begin")
          (setq uopen T)
          (if (entmake (tb-poly-data ed lid nil))
            (princ "\nHTCU đã vẽ nắp hatch.")
            (princ "\nKhông vẽ được nắp hatch.")
          )
          (command "_.UNDO" "_End")
          (setq uopen nil)
          (setvar "OSMODE" osmd)
          (setvar "CMDECHO" cmdch)
          (setq *error* olderr)
          (princ "\nNét mới nằm trên layer hiện hành, màu hiện hành.")
          (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")
        )
      )
    )
  )
  (setq *error* olderr)
  (princ)
)

;; c:BOCAT runs the command-line boundary command once per cross-section.
;; APPLOAD this file in a drawing you opened yourself, then run BOCAT.
;; The command never opens a drawing and never writes a drawing to disk.
;; One U reverts every new boundary. The source geometry stays.

(defun bc-in (pt box / lo hi)
  (setq lo (car box) hi (cadr box))
  (and (>= (car pt) (car lo)) (<= (car pt) (car hi))
       (>= (cadr pt) (cadr lo)) (<= (cadr pt) (cadr hi)))
)

(defun bc-count (ent / n e)
  (setq n 0)
  (setq e (if ent (entnext ent) (entnext)))
  (while e
    (setq n (1+ n))
    (setq e (entnext e))
  )
  n
)

(defun c:BOCAT ( / olderr osmd cmdch uopen bc-c1 bc-c2 bc-p1 bc-p2 bc-z
                  bc-step bc-box bc-list bc-pt bc-n bc-last bc-err bc-cnt
                  bc-made bc-miss bc-cap bc-hang)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nBOCAT dừng vì lỗi: " msg))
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

  (setq bc-c1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
  (cond
    ( (and bc-c1 (not (setq bc-c2 (getcorner bc-c1 "\nGóc còn lại: "))))
      (princ "\nChưa chọn góc thứ hai. BOCAT dừng.") )
    ( (not (setq bc-p1 (getpoint "\nĐiểm trong mặt cắt đầu: ")))
      (princ "\nChưa chọn đủ hai điểm. BOCAT dừng.") )
    ( (not (setq bc-p2 (getpoint bc-p1 "\nĐiểm cùng vị trí ở mặt cắt kế tiếp: ")))
      (princ "\nChưa chọn đủ hai điểm. BOCAT dừng.") )
    ( (progn
        (setq bc-step (list (- (car bc-p2) (car bc-p1)) (- (cadr bc-p2) (cadr bc-p1))))
        (< (distance bc-step (list 0.0 0.0)) 1e-6) )
      (princ "\nHai điểm trùng nhau. BOCAT dừng.") )

    ( T
      (setq bc-z (if (caddr bc-p1) (caddr bc-p1) 0.0))

      ;; ponytail: two interior points are the step. Enter uses drawing extents as the box.
      ;; The walk does not stop on a miss. Repeated addition can drift past the box edge.
      ;; Cap 2000.
      (setq bc-box
        (if bc-c1
          (list (list (min (car bc-c1) (car bc-c2)) (min (cadr bc-c1) (cadr bc-c2)))
                (list (max (car bc-c1) (car bc-c2)) (max (cadr bc-c1) (cadr bc-c2))))
          (list (list (min (car (getvar "EXTMIN")) (car bc-p1))
                      (min (cadr (getvar "EXTMIN")) (cadr bc-p1)))
                (list (max (car (getvar "EXTMAX")) (car bc-p1))
                      (max (cadr (getvar "EXTMAX")) (cadr bc-p1))))
        )
      )

      (setq bc-list nil bc-pt bc-p1 bc-n 0)
      (while (and (< bc-n 2000) (bc-in bc-pt bc-box))
        (setq bc-list (cons bc-pt bc-list))
        (setq bc-n (1+ bc-n))
        (setq bc-pt (list (+ (car bc-pt) (car bc-step)) (+ (cadr bc-pt) (cadr bc-step)) bc-z))
      )
      (setq bc-cap (and (= bc-n 2000) (bc-in bc-pt bc-box)))
      (setq bc-list (reverse bc-list))

      (if (null bc-list)
        (princ "\nĐiểm đầu nằm ngoài vùng chọn. BOCAT dừng.")
        (progn
          (setvar "OSMODE" 0)
          (setvar "CMDECHO" 0)
          (command "_.UNDO" "_Begin")
          (setq uopen T bc-made 0 bc-miss 0 bc-hang nil)
          (while (and bc-list (not bc-hang))
            (setq bc-pt (car bc-list) bc-list (cdr bc-list))
            (setq bc-last (entlast))
            (setq bc-err (vl-catch-all-apply 'command (list "_.-BOUNDARY" bc-pt "")))
            (setq bc-cnt (if (vl-catch-all-error-p bc-err) 0 (bc-count bc-last)))
            (if (> bc-cnt 0)
              (setq bc-made (+ bc-made bc-cnt))
              (setq bc-miss (1+ bc-miss))
            )
            (if (/= (getvar "CMDACTIVE") 0)
              (progn
                (vl-catch-all-apply 'command (list ""))
                (if (/= (getvar "CMDACTIVE") 0)
                  (setq bc-hang T)
                )
              )
            )
          )
          (command "_.UNDO" "_End")
          (setq uopen nil)
          (setvar "OSMODE" osmd)
          (setvar "CMDECHO" cmdch)
          (setq *error* olderr)
          (princ (strcat "\nBOCAT đã tạo " (itoa bc-made) " đường bao, bỏ qua "
                         (itoa bc-miss) " mặt cắt không kín."))
          (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")
          (if bc-cap (princ "\nĐã dừng ở 2000 mặt cắt."))
          (if bc-hang (princ "\nLệnh bo còn treo. BOCAT dừng phần còn lại."))
        )
      )
    )
  )
  (setq *error* olderr)
  (princ)
)
