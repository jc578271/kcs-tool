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