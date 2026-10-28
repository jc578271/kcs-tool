(vl-load-com)

;; Read only requested fields. These pairs are algorithm inputs, never a full
;; entity definition to pass to entmod. All entity edits use native setters.
;; Callers hold main entities. On conversion failure only, distinguish a
;; deleted remembered sample from a live object that must not be skipped.
(defun h566-object (en / obj ss)
  (if en
    (progn
      (setq obj (vl-catch-all-apply 'vlax-ename->vla-object (list en)))
      (if (vl-catch-all-error-p obj)
        (progn
          (setq ss (ssget "X"))
          (if (and ss (ssmemb en ss))
            (h566-stop "không đọc được đối tượng còn tồn tại; không bỏ qua nguồn.")))
        (if (and obj (not (vlax-erased-p obj))) obj)))))

(defun h566-live-p (en)
  (if (h566-object en) T))

(defun h566-stop (msg)
  (princ (strcat "\nH566 dừng an toàn: " msg))
  (exit))

(defun h566-kind (obj / name hit)
  (setq name (vla-get-ObjectName obj))
  (setq hit (assoc name
    (list (cons "AcDbLine" "LINE") (cons "AcDbPolyline" "LWPOLYLINE")
          (cons "AcDb2dPolyline" "POLYLINE") (cons "AcDb3dPolyline" "POLYLINE")
          (cons "AcDbPolygonMesh" "POLYLINE") (cons "AcDbPolyFaceMesh" "POLYLINE")
          (cons "AcDbText" "TEXT") (cons "AcDbMText" "MTEXT")
          (cons "AcDbBlockReference" "INSERT") (cons "AcDbMInsertBlock" "INSERT")
          (cons "AcDbArc" "ARC") (cons "AcDbCircle" "CIRCLE")
          (cons "AcDbSpline" "SPLINE") (cons "AcDbEllipse" "ELLIPSE")
          (cons "AcDbSolid" "SOLID") (cons "AcDbTrace" "TRACE")
          (cons "AcDbHatch" "HATCH"))))
  (if hit (cdr hit) name))

(defun h566-rgb (obj / col rgb)
  (setq col (vla-get-TrueColor obj))
  (if (= (vla-get-ColorMethod col) 194)
    (setq rgb (+ (* 65536 (vla-get-Red col)) (* 256 (vla-get-Green col))
                 (vla-get-Blue col))))
  (vlax-release-object col)
  rgb)

;; ConstantWidth legitimately fails for nonuniform widths. GetWidth confirms
;; that case; an unrelated failure on a uniform-width curve must still stop.
(defun h566-width (obj / value coords i sw ew first varied)
  (setq value (vl-catch-all-apply 'vla-get-ConstantWidth (list obj)))
  (if (vl-catch-all-error-p value)
    (progn
      (setq coords (cp-reg-com-val (vla-get-Coordinates obj)) i 0)
      (while coords
        (vla-GetWidth obj i 'sw 'ew)
        (if (null first) (setq first sw))
        (if (or (/= sw first) (/= ew first)) (setq varied T))
        (setq coords (cddr coords) i (1+ i)))
      (if (not varied) (h566-stop "không đọc được bề rộng polyline.")))
    value))

(defun h566-read (en codes / obj out code val xd)
  ;; The liveness check already obtained this object; do not marshal it twice.
  (if (setq obj (h566-object en))
    (progn
          (foreach code codes
            (setq val
              (cond
                ((= code 0) (h566-kind obj))
                ((= code 1) (vla-get-TextString obj))
                ((= code 5) (vla-get-Handle obj))
                ((= code 6) (vla-get-Linetype obj))
                ((= code 8) (vla-get-Layer obj))
                ((= code 10) (cp-reg-com-val (vla-get-StartPoint obj)))
                ((= code 11) (cp-reg-com-val (vla-get-EndPoint obj)))
                ((= code 38)
                  (if (= (h566-kind obj) "LWPOLYLINE") (vla-get-Elevation obj)))
                ((= code 40) (vla-get-Height obj))
                ((= code 43)
                  (if (= (h566-kind obj) "LWPOLYLINE") (h566-width obj)))
                ((= code 48) (vla-get-LinetypeScale obj))
                ((= code 60) (if (= (vla-get-Visible obj) :vlax-false) 1 0))
                ((= code 62) (vla-get-Color obj))
                ((= code 210)
                  (if (member (vla-get-ObjectName obj) '("AcDbPolyline" "AcDb2dPolyline"))
                    (cp-reg-com-val (vla-get-Normal obj))))
                ((= code 370) (vla-get-Lineweight obj))
                ((= code 420) (h566-rgb obj))
                ((= code -3)
                  (setq xd (cp-reg-com-data obj))
                  (if (null xd) (h566-stop "không đọc được H566REG của nguồn."))
                  (if (cadr xd) (list (cadr xd))))
                (T (h566-stop "mã trường đọc không được hỗ trợ."))))
            (if val (setq out (cons (cons code val) out))))
          (reverse out))))

;; LW vertices are XY OCS; heavy 2D vertices are XYZ-shaped OCS (Z ignored).
;; Fitted polylines expose control points, so never treat them as straight edges.
(defun h566-polyverts (en / obj name coords stride i p bul out)
  (setq obj (vlax-ename->vla-object en) name (vla-get-ObjectName obj))
  (if (and (member name '("AcDbPolyline" "AcDb2dPolyline" "AcDb3dPolyline"))
           (or (= name "AcDbPolyline") (= (vla-get-Type obj) 0)))
    (progn
      (setq coords (cp-reg-com-val (vla-get-Coordinates obj))
            stride (if (= name "AcDbPolyline") 2 3) i 0)
      (if (/= (* (/ (length coords) stride) stride) (length coords))
        (h566-stop "mảng tọa độ polyline không đầy đủ."))
      (while coords
        (setq p (if (= stride 2) (list (car coords) (cadr coords))
                  (list (car coords) (cadr coords)
                        (if (= name "AcDb3dPolyline") (caddr coords) 0.0)))
              bul (if (= name "AcDb3dPolyline") 0.0 (vla-GetBulge obj i))
              out (cons (list p bul) out)
              coords (if (= stride 2) (cddr coords) (cdddr coords)) i (1+ i)))
      (reverse out))))

;; Main entities only: a native pickset excludes VERTEX/SEQEND/ATTRIB. The
;; exact entnext tail bounds membership, including outputs in another layout.
;; ponytail: one native main-entity set per tail query; no per-entity COM scan.
(defun h566-tail (from / en names main out)
  (if (h566-live-p from)
    (progn
      (setq en (entnext from))
      (while en (setq names (cons en names) en (entnext en)))
      (if names
        (progn
          (setq main (ssget "X"))
          (if (null main) (h566-stop "không đọc được tập entity chính sau bo."))
          (foreach en names
            (if (and main (ssmemb en main)) (setq out (cons en out))))))))
  out)

;; cp-mat-aci is the visible color of one material result layer.
(defun cp-mat-aci (layer)
  (cond
    ( (member layer '("566_CPDG_LDXKC" "566_CPDG_TC")) 4 )
    ( (member layer '("566_K98_LDXKC" "566_K98_TC")) 6 )
    ( (member layer '("566_LOPDAP")) 3 )
    ( T 7 )))

;; h566-retag is the one output setter. A material result keeps its own ACI
;; even when the new entity inherited a TrueColor; H566_BO stays white.
;; Setting the ACI clears any inherited TrueColor, so the visible color cannot
;; keep a stale RGB value even on an already-existing layer.
(defun h566-retag (en layer / obj)
  (setq obj (vlax-ename->vla-object en))
  (vla-put-Layer obj layer)
  (vla-put-Color obj (cp-mat-aci layer)))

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

(defun c:DANHCAP ( / olderr osmd cmdch picked work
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

;; ---------------------------------------------------------------------------
;; c:BIENK98 draws an open polyline on the K98 bottom at each side edge,
;; then runs EXTEND so that end lengthens to the next boundary.
;; APPLOAD this file in a drawing you opened yourself, then run mở rộng đáy k98.
;; The command never opens a drawing and never writes a drawing to disk.
;; One K98 layer list is shared with CPDG. Then a window, or Enter for the whole
;; drawing. Every source entity is one object; the horizontal gap from that
;; object to the station TK X chooses LDXKC, and only an outward end is extended.
;; The source curve stays as it is.
;; ---------------------------------------------------------------------------

;; kb-clusters was removed: joining source objects before classification both
;; destroyed the object count the role rule needs and made off-station K98
;; geometry pay for an all-drawing pairwise scan. Each source entity is one
;; object now.

;; kb-floors returns flat segments with no other flat segment below their
;; middle, or every flat segment when none is uncovered. Segment order follows
;; the input scan (reversed), exactly as kb-bottom consumed it.
(defun kb-floors (segs / hors sa a b dx dy xm ym cover sb x0 x1 yq out)
  (setq hors nil)
  (foreach sa segs
    (setq a (car sa) b (cadr sa))
    (setq dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
    (if (and (>= (abs dx) (abs dy)) (> (+ (abs dx) (abs dy)) 1e-8))
      (setq hors (cons sa hors))
    )
  )
  (setq out nil)
  (foreach sa hors
    (setq a (car sa) b (cadr sa))
    (setq xm (/ (+ (car a) (car b)) 2.0))
    (setq ym (/ (+ (cadr a) (cadr b)) 2.0))
    (setq cover nil)
    (foreach sb hors
      (if (and (null cover) (not (eq sa sb)))
        (progn
          (setq x0 (min (car (car sb)) (car (cadr sb))))
          (setq x1 (max (car (car sb)) (car (cadr sb))))
          (if (and (>= xm (- x0 1e-8)) (<= xm (+ x1 1e-8)) (> (- x1 x0) 1e-8))
            (progn
              (setq yq (+ (cadr (car sb))
                          (* (/ (- xm (car (car sb))) (- (car (cadr sb)) (car (car sb))))
                             (- (cadr (cadr sb)) (cadr (car sb))))))
              (if (< yq (- ym 1e-4)) (setq cover T))
            )
          )
        )
      )
    )
    (if (null cover) (setq out (cons sa out)))
  )
  (if out out hors)
)

;; kb-bottom returns inner then outer of the edge bottom on this side.
;; side is -1 for the left end and +1 for the right end.
;; The chosen floor is the one farthest toward that side, then the lower one.
(defun kb-bottom (segs side / floors best sa a b score inner outer)
  (setq floors (kb-floors segs))
  (setq best nil)
  (foreach sa floors
    (setq a (car sa) b (cadr sa))
    (if (< (* side (car a)) (* side (car b)))
      (setq outer b inner a)
      (setq outer a inner b))
    (setq score (list (* -1.0 side (car outer)) (cadr outer)))
    (if (or (null best)
            (< (car score) (car (car best)))
            (and (= (car score) (car (car best)))
                 (< (cadr score) (cadr (car best)))))
      (setq best (list score inner outer)))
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

;; kb-k98-lays is the one K98 layer list, each name once.
(defun kb-k98-lays (/ a out)
  (setq out nil)
  (foreach a (tb-lay-list (gui-lay-get "K98"))
    (if (and (= (type a) 'STR) (/= a "") (not (member a out)))
      (setq out (append out (list a)))
    )
  )
  out
)

;; kb-src-segs is one source entity's straight segments with its own layer.
;; No segment from another entity is joined in: one source object is one bottom.
(defun kb-src-segs (it / ed lay out s)
  (setq ed (h566-read (car it) '(8)))
  (setq lay (if ed (cdr (assoc 8 ed)) nil))
  (setq out nil)
  (foreach s (if (cp-source-visible-p (car it)) (tb-segs (car it)))
    (setq out (cons (list (car s) (cadr s) lay) out))
  )
  (reverse out)
)

;; kb-out-sides is the outward end of each classed LDXKC bottom, per station.
;; items are source-entity records (ename minx miny maxx maxy).
;; A pair is (segment-list side): side -1.0 extends toward smaller X, +1.0 toward
;; larger X. Every LDXKC object is processed, so two on one side both extend.
;; An object that spans the tim X is not outward and refuses the request.
(defun kb-out-sides (items cens rad rows / out b ldx it tx x0 x1)
  (setq out nil *CP-K98-WHY* nil)
  (foreach b (cp-k98-buckets items cens rad rows)
    ;; One refusal refuses the whole request: a later station must never clear
    ;; the reason and leave partial outward sides behind.
    (if (null *CP-K98-WHY*)
      (progn
        (setq ldx nil tx (cadr b))
        (foreach it (cp-k98-class (cddr b) tx)
          (if (= (car it) "566_CPDG_LDXKC")
            (setq ldx (append ldx (list it)))
          )
        )
        (if (null *CP-K98-WHY*)
          (foreach it ldx
            (setq x0 (nth 1 (cdr it)) x1 (nth 3 (cdr it)))
            (cond
              ( (<= x1 (+ tx 1e-6))
                (setq out (cons (list (kb-src-segs (cdr it)) -1.0) out)) )
              ( (>= x0 (- tx 1e-6))
                (setq out (cons (list (kb-src-segs (cdr it)) 1.0) out)) )
              ( T (setq *CP-K98-WHY* "ldxkc-khong-huong-ra-ngoai") )
            )
          )
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse out))
)

(defun c:BIENK98 ( / olderr osmd cmdch uopen lay lays badch wc ltab f70
                     p1 p2 w1 w2 whole box cl sa
                     items it txtlay cens rrows sides pr sb
                     cnt-skip cnt-draw specs done
                     todo en mode ustate)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nmở rộng đáy k98 dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nlệnh còn bận; chưa tự hủy. Kiểm tra bản sao trước khi tiếp tục.")
      (progn
        (if (numberp mode)
          (vl-catch-all-apply 'setvar (list "TRIMEXTENDMODE" mode))
        )
        ;; Only a group this run opened, and only once the host is idle.
        (if uopen
          (progn
            (setq ustate (cp-undo-close uopen T nil) uopen (car ustate))
            (if uopen
              (princ "\nChưa xác nhận đóng nhóm hoàn tác của lệnh; kiểm tra bản sao."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  (cond

    ;; GUI and command line read the one K98 layer list.
    ( (progn
        (setq lays nil)
        (if *GUI-FROM*
          (setq lays (kb-k98-lays))
          (setq lays (tb-pick-lays "\nChọn layer K98 (Enter để xong): "))
        )
        (null lays))
      (princ "\nChưa chọn layer K98. mở rộng đáy k98 dừng.") )

    ;; a wildcard inside the layer name would make ssget match more than the
    ;; user asked for, and no escaper is written here
    ( (progn
        (setq badch nil)
        (foreach lay lays
          (foreach wc (list "|" "," "*" "?" "`")
            (if (and lay (vl-string-search wc lay))
              (setq badch wc))
          )
        )
        badch)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\nmở rộng đáy k98 dừng.")) )

    ;; a frozen layer cannot be edited, and neither can a locked one
    ( (progn
        (setq badch nil)
        (foreach lay lays
          (setq ltab (tblsearch "LAYER" lay))
          (if (not ltab)
            (setq badch T)
            (progn
              (setq f70 (cdr (assoc 70 ltab)))
              (if (or (not (numberp f70))
                      (/= 0 (logand 1 f70))
                      (/= 0 (logand 4 f70)))
                (setq badch T))
            )
          )
        )
        badch)
      (alert (strcat "Layer đang đóng băng, đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\nmở rộng đáy k98 dừng.")) )

    ;; CPDG radius and the PLD sample pair decide every candidate. No radius
    ;; means no geometry and no whole-drawing gather.
    ( (or (not (numberp *CPDG-RAD*)) (<= *CPDG-RAD* 0.0))
      (princ "\nChưa nhập bán kính CPDG. mở rộng đáy k98 dừng.") )

    ( (progn
        (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
        (null txtlay))
      (princ "\nChưa chọn chữ lý trình. mở rộng đáy k98 dừng.") )


    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (if (null txtlay)
        (princ "\nChưa chọn chữ lý trình. mở rộng đáy k98 dừng.")
        (progn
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
        (princ "\nChưa chọn góc thứ hai. mở rộng đáy k98 dừng.")
        (progn
          ;; The picked window selects station anchors in WCS, as in c:CPDG.
          ;; Source bottoms are filtered by those station circles, not the window.
          (setq whole (null p1) box nil)
          (if whole
            (progn
              (setq p1 (getvar "EXTMIN") p2 (getvar "EXTMAX"))
              (setq box (list
                          (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2))))))
            (progn
              (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
              (setq box (list
                          (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2)))
                          (list (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))))
          )
          ;; One station circle owns each bottom; the window only chose which
          ;; lý trình anchors are in play. Anchors come first so source objects
          ;; are filtered by circle (bounding box only) before any detailed work.
          (setq specs '() sides '() cnt-skip 0)
          (setq rrows (cp-reg-dongs box txtlay))
          (setq cens (if rrows (mapcar 'car rrows)))
          (if (null cens)
            (princ "\nKhông thấy lý trình khớp dóng trong cửa sổ. mở rộng đáy k98 dừng.")
            (progn
              ;; One source entity is one object: no join, no pairwise scan.
              (setq items '())
              (foreach it (bc-records lays)
                (if (cp-k98-in-circles it cens *CPDG-RAD*)
                  (setq items (cons it items))
                  (setq cnt-skip (1+ cnt-skip))
                )
              )
              (if (null items)
                (princ "\nVùng chọn không có nét đáy K98. mở rộng đáy k98 dừng.")
                (progn
                  (setq sides (kb-out-sides items cens *CPDG-RAD* rrows))
                  (if (and (null sides) *CP-K98-WHY*)
                    (princ (strcat "\nKhông phân loại được đáy K98: " *CP-K98-WHY*
                                   ". mở rộng đáy k98 dừng, chưa sửa hình học."))
                    (foreach pr sides
                      (setq cl (car pr) sb (kb-bottom cl (cadr pr)))
                      (if sb
                        (setq specs (cons (list (caddr (car cl))
                                                (list (car sb) (cadr sb))
                                                (list (cadr sb) (car sb)))
                                          specs))
                      )
                    )
                  )
                  (setq cnt-skip (- (length items) (length specs)))
                )
              )
            )
          )

          (if (null specs)
            (progn
              (princ (strcat "\nmở rộng đáy k98 đọc " (itoa (length items))
                             " đáy K98, bỏ qua " (itoa cnt-skip) " biên."))
              (princ "\nKhông có gì để vẽ. Không ghi bản vẽ ra đĩa.")
            )
                (progn
                  (setvar "OSMODE" 0)
                  (setvar "CMDECHO" 0)
                  (setq mode (vl-catch-all-apply 'getvar (list "TRIMEXTENDMODE")))
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" 0))
                  (setq cnt-draw 0 todo '() done nil)
                  ;; Both the owned group and one complete noninteractive
                  ;; EXTEND stream are required before the first entity exists.
                  (setq uopen (and (member "COMMAND-S" (atoms-family 1))
                                   (cp-undo-ready (getvar "UNDOCTL"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (cp-cmd (list "_.UNDO" "_Begin"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (= 8 (logand (getvar "UNDOCTL") 8))))
                  (if (null uopen)
                    (princ "\nChưa mở được nhóm hoàn tác riêng. mở rộng đáy k98 dừng, chưa sửa hình học.")
                    (progn
                      (foreach pr specs
                        (if (entmake (tb-poly-data
                                       (tb-cur-ed (list (cons 8 (car pr))))
                                       (cadr pr) nil))
                          (progn
                            (setq en (entlast) cnt-draw (1+ cnt-draw))
                            ;; EXTEND takes one (ename pick-point) selection pair
                            ;; per object; the WCS pick becomes a UCS token here.
                            (foreach sa (cddr pr)
                              (setq todo (append todo
                                (list (list en (trans (kb-inpt (car sa) (cadr sa)) 0 1)))))
                            )
                          )
                        )
                      )
                      ;; EXTEND takes one complete stream: empty boundary
                      ;; selection, then every new entity and its pick point.
                      (setq done (if todo (cp-cmd (append (list "_.EXTEND" "") todo (list "")))))
                      (setq ustate (cp-undo-close uopen (> cnt-draw 0) nil))
                      (setq uopen (car ustate))
                      (if (and todo (not done))
                        (princ "\nExtend không xác nhận hoàn tất; kiểm tra các pline mới."))
                      (if uopen
                        (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra bản sao."))
                    )
                  )
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" mode))
                  (setq mode nil)
                  (setvar "OSMODE" osmd)
                  (setvar "CMDECHO" cmdch)
                  (setq *error* olderr)
                  (princ (strcat "\nmở rộng đáy k98 đã đè " (itoa cnt-draw)
                                 " pline lên đáy K98 và Extend các đầu biên ngoài, bỏ qua "
                                 (itoa cnt-skip)
                                 " biên. Nét mới nằm trên layer H566_ cộng layer nguồn, màu hiện hành. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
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

;; c:BOCAT runs the command-line boundary command once per cross-section.
;; APPLOAD this file in a drawing you opened yourself, then run BOCAT.
;; The command never opens a drawing and never writes a drawing to disk.
;; One U reverts every new boundary. The source geometry stays.
;; Pick the interior point while zoomed in. The closed loop is detected from that point.
;; Then window the other sections. Each one is zoomed in before the same boundary.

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

(defun bc-lay-has (lay lays / a hit)
  (setq hit nil)
  (foreach a lays
    (if (and lay a (= (strcase a) (strcase lay))) (setq hit T))
  )
  hit
)

(defun bc-lay-str (lays / s a)
  (setq s "")
  (foreach a lays
    (setq s (if (= s "") (bc-lay-esc a) (strcat s "," (bc-lay-esc a))))
  )
  s
)

;; bc-tail-first is the first entity created after from. entlast returns the
;; last main entity, so a heavy POLYLINE's VERTEX/SEQEND records (and an
;; INSERT's ATTRIB) still follow it in the chain and predate the command.
;; Skip only leading subentities, not a new main entity or its own subentities.
;; A missing or already-erased marker means there is no tail at all: a bare
;; (entnext) starts at the drawing's first entity, so an unanchored walk would
;; count and retag every pre-existing entity. Never walk from a nil or dead one.
(defun bc-tail-first (from)
  (car (h566-tail from)))

;; bc-count counts every entity created after ent. It never edits or deletes geometry.
(defun bc-count (ent)
  (length (h566-tail ent)))

;; bc-pts repeats the first vertex so a fence follows a closed polyline.
(defun bc-pts (e / pts)
  (if (= (cdr (assoc 0 (h566-read e '(0)))) "LWPOLYLINE")
    (setq pts (mapcar '(lambda (v) (list (car (car v)) (cadr (car v))))
                     (tb-lwverts e))))
  (if (cdr pts) (append pts (list (car pts)))))

;; bc-hit-lays is the layers of objects touching the new boundary.
;; ponytail: a small box at each vertex. A line that misses every vertex is ignored.
;; These micro Crossings are the one remaining viewport-limited selection: they
;; only refine the gather, the caller falls back to every visible stroke, and a
;; view fit per vertex would cost more than the refinement is worth.
(defun bc-hit-lays (from / e lays news ss i en lay pts p tol it)
  (setq lays nil news nil)
  (setq news (reverse (h566-tail from)))
  (foreach e news
    (setq pts (bc-pts e))
    (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
    (if (vl-catch-all-error-p it) (setq it nil))
    (setq tol (if it
                (* 0.002 (max (- (nth 3 it) (nth 1 it)) (- (nth 4 it) (nth 2 it))))
                1e-4))
    (if (< tol 1e-6) (setq tol 1e-4))
    (if (and pts (> (length pts) 2))
      (foreach p pts
        (setq ss (vl-catch-all-apply 'ssget
                  (list "C"
                        (list (- (car p) tol) (- (cadr p) tol))
                        (list (+ (car p) tol) (+ (cadr p) tol)))))
        (if (vl-catch-all-error-p ss) (setq ss nil))
        (if ss
          (progn
            (setq i 0)
            (while (< i (sslength ss))
              (setq en (ssname ss i))
              (setq lay (cdr (assoc 8 (h566-read en '(8)))))
              (if (and lay (cp-source-visible-p en)
                       (not (member en news)) (not (bc-lay-has lay lays)))
                (setq lays (cons lay lays))
              )
              (setq i (1+ i))
            )
          )
        )
      )
    )
  )
  lays
)

;; bc-gather keeps curves inside the window. lays nil means every layer.
(defun bc-gather (box lays / flt ss i e it items all ww wh)
  (setq ww (- (car (cadr box)) (car (car box))))
  (setq wh (- (cadr (cadr box)) (cadr (car box))))
  (setq lays (cp-st-visible-lays (if lays lays T)))
  (setq flt (list (cons 0 "LINE,LWPOLYLINE,POLYLINE,ARC,CIRCLE,ELLIPSE,SPLINE")
                  (cons 8 (bc-lay-str lays))))
  (setq ss (if lays (ssget "X" flt)))
  (setq items nil all nil i 0)
  (if ss
    (while (< i (sslength ss))
      (setq e (ssname ss i))
      ;; The captured GUI zone is authoritative before any metadata/box work.
      (if (and (gui-zone-has e) (cp-source-visible-p e))
        (progn
          (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
          (if (vl-catch-all-error-p it) (setq it nil))
          (if (and it (bc-meet it box))
            (progn
              (setq all (cons it all))
              (if (bc-keep-p it ww wh) (setq items (cons it items)))
            )
          )
        )
      )
      (setq i (1+ i))
    )
  )
  (if (null items) (setq items all))
  (list items all)
)

;; bc-records is one drawing-wide pass for the given layers, without a window test.
;; CPDG filters these records per cell instead of repeating ssget "X" and a
;; bounding box for every seed. A nil layer list returns nil, never every layer.
(defun bc-records (lays / flt ss i e it out)
  (setq lays (cp-st-visible-lays lays))
  (if lays
    (progn
      (setq flt (append (list (cons 0 "LINE,LWPOLYLINE,POLYLINE,ARC,CIRCLE,ELLIPSE,SPLINE"))
                        (list (cons 8 (bc-lay-str lays)))))
      (setq ss (ssget "X" flt))
      (setq out nil i 0)
      (if ss
        (while (< i (sslength ss))
          (setq e (ssname ss i))
          (if (and (gui-zone-has e) (cp-source-visible-p e))
            (progn
              (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
              (if (not (vl-catch-all-error-p it))
                (setq out (cons it out))
              )
            )
          )
          (setq i (1+ i))
        )
      )
      out
    )
  )
)

;; bc-loop-box is the tight box of a new boundary that contains the picked point.
(defun bc-loop-box (from pt / e it box best area a)
  (setq best nil area nil)
  (foreach e (h566-tail from)
    (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
    (if (vl-catch-all-error-p it) (setq it nil))
    (if it
      (progn
        (setq box (list (list (nth 1 it) (nth 2 it)) (list (nth 3 it) (nth 4 it))))
        (if (bc-in pt box)
          (progn
            (setq a (bc-area box))
            (if (or (null area) (< a area))
              (setq area a best box)
            )
          )
        )
      )
    )
  )
  best
)

;; bc-retag moves each new boundary onto layer H566_BO, color white (7).
(defun bc-retag (from / e rec)
  (foreach e (h566-tail from)
    (h566-retag e (tb-h566-lay "BO")))
  (setq rec (tblsearch "LAYER" "H566_BO"))
  (if rec (entmod (append (tb-drop (tb-drop rec 62) 420) (list (cons 62 7))))))

;; bc-bo runs one plain boundary at an interior point. bc-hang is set when it stays open.
(defun bc-bo (pt / last)
  (setq last (entlast))
  (command "_.-BOUNDARY" pt "")
  (if (/= (getvar "CMDACTIVE") 0) (command ""))
  (if (/= (getvar "CMDACTIVE") 0)
    (progn (command nil) (setq bc-hang T))
  )
  (if (not bc-hang) (bc-retag last))
  (if bc-hang 0 (bc-count last))
)

;; bc-lay-only leaves the detected layers, plus the current layer, visible.
(defun bc-lay-only (lays / on)
  (setq on lays)
  (if (not (bc-lay-has (getvar "CLAYER") on))
    (setq on (cons (getvar "CLAYER") on))
  )
  (if (= (getvar "LAYERPMODE") 0) (setvar "LAYERPMODE" 1))
  (command "_.-LAYER" "_OFF" "*" "_Y" "_ON" (bc-lay-str on) "")
  (if (/= (getvar "CMDACTIVE") 0)
    (progn (command nil) nil)
    T
  )
)

(defun c:BOCAT ( / olderr osmd cmdch uopen bc-c1 bc-c2 bc-p1
                  bc-box bc-list bc-pt bc-n bc-last bc-cnt
                  bc-made bc-miss bc-cap bc-hang bc-got
                  bc-it bc-items bc-all bc-groups bc-hit bc-src bc-ub
                  bc-lays bc-lay bc-pair bc-pad bc-zbox bc-iso)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nBOCAT dừng vì lỗi: " msg))
    )
    (if uopen
      (progn
        (setq uopen nil)
        (if (/= (getvar "CMDACTIVE") 0) (command nil))
        (command "_.UNDO" "_End")
        (command "_.U")
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  ;; osnap off so the interior pick does not land on a line
  (setvar "OSMODE" 0)
  (setvar "CMDECHO" 0)
  (cond
    ( (not (setq bc-p1 (if *GUI-FROM* (gui-mid (car *GUI-WIN*) (cadr *GUI-WIN*)) (getpoint "\nĐiểm trong vùng kín của mặt cắt: "))))
      (princ "\nChưa chọn điểm bo. BOCAT dừng.") )
    ( T
      (command "_.UNDO" "_Begin")
      (setq uopen T bc-hang nil bc-made 0 bc-miss 0 bc-cap nil bc-iso nil)
      (setq bc-last (entlast))
      (setq bc-cnt (bc-bo bc-p1))
      (setq bc-made bc-cnt)
      (if (or bc-hang (< bc-cnt 1))
        (progn
          (command "_.UNDO" "_End")
          (command "_.U")
          (setq uopen nil)
          (princ "\nKhông thấy vùng kín. Bấm vào khoảng trống bên trong, zoom sát rồi chạy lại.")
        )
        (progn
          (setq bc-lays (bc-hit-lays bc-last))
          (if bc-lays
            (progn
              (princ "\nĐã thấy nét bọc trên layer ")
              (princ (car bc-lays))
              (foreach bc-lay (cdr bc-lays)
                (princ ", ")
                (princ bc-lay)
              )
            )
            (princ "\nKhông tách được nét bọc. Bo theo mọi nét đang thấy.")
          )
          (cond
            ( (and (not *GUI-FROM*)
                   (setq bc-c1 (getpoint "\nZoom ra. Góc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
                   (not (setq bc-c2 (getcorner bc-c1 "\nGóc còn lại: "))))
              (command "_.UNDO" "_End")
              (command "_.U")
              (setq uopen nil)
              (princ "\nChưa chọn góc thứ hai. BOCAT dừng.") )
            ( T
              (if *GUI-FROM*
                (setq bc-c1 (car *GUI-WIN*) bc-c2 (cadr *GUI-WIN*))
              )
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
              (setq bc-got (bc-gather bc-box bc-lays))
              (if (and bc-lays (null (car bc-got)) (null (cadr bc-got)))
                (progn
                  (princ "\nNét vừa thấy không nằm trong vùng chọn. Bo theo mọi nét đang thấy.")
                  (setq bc-lays nil)
                  (setq bc-got (bc-gather bc-box nil))
                )
              )
              (setq bc-items (car bc-got) bc-all (cadr bc-got))
              (setq bc-groups (bc-cells bc-items))
              (setq bc-ub (bc-cover bc-p1 bc-groups))
              (if (and (null bc-ub) bc-all (not (eq bc-items bc-all)))
                (progn
                  (setq bc-groups (bc-cells bc-all))
                  (setq bc-ub (bc-cover bc-p1 bc-groups))
                )
              )
              (setq bc-hit (if bc-ub (car bc-ub) nil))
              (setq bc-src (if bc-ub (cdr bc-ub) nil))
              (if (null bc-src)
                (progn
                  (setq bc-zbox (bc-loop-box bc-last bc-p1))
                  (if bc-zbox
                    (progn
                      (setq bc-pad (* 0.1 (max (abs (- (car (cadr bc-zbox)) (car (car bc-zbox))))
                                               (abs (- (cadr (cadr bc-zbox)) (cadr (car bc-zbox)))))))
                      (if (< bc-pad 1e-6) (setq bc-pad 1.0))
                      (setq bc-got (bc-gather (bc-grow bc-zbox bc-pad) bc-lays))
                      (setq bc-ub (bc-cover bc-p1 (bc-cells (car bc-got))))
                      (setq bc-src (if bc-ub (cdr bc-ub) bc-zbox))
                    )
                  )
                )
              )
              (setq bc-list nil bc-n 1)
              (if bc-src
                (foreach bc-it bc-groups
                  (if (and (not (eq bc-it bc-hit))
                           (>= (bc-area (bc-union bc-it)) (* 0.2 (bc-area bc-src))))
                    (if (< bc-n 2000)
                      (progn
                        (setq bc-list (cons (cons (bc-map bc-p1 bc-src (bc-union bc-it))
                                                  (bc-union bc-it))
                                            bc-list))
                        (setq bc-n (1+ bc-n))
                      )
                      (setq bc-cap T)
                    )
                  )
                )
              )
              (setq bc-list (reverse bc-list))
              (if (and bc-lays bc-list)
                (setq bc-iso (bc-lay-only bc-lays))
              )
              (while (and bc-list (not bc-hang))
                (setq bc-pair (car bc-list) bc-list (cdr bc-list))
                (setq bc-pt (car bc-pair))
                (setq bc-ub (cdr bc-pair))
                (setq bc-pad (* 0.1 (max (abs (- (car (cadr bc-ub)) (car (car bc-ub))))
                                         (abs (- (cadr (cadr bc-ub)) (cadr (car bc-ub)))))))
                (if (< bc-pad 1e-6) (setq bc-pad 1.0))
                (setq bc-zbox (bc-grow bc-ub bc-pad))
                (command "_.ZOOM" "_W" (car bc-zbox) (cadr bc-zbox))
                (setq bc-cnt (bc-bo bc-pt))
                (command "_.ZOOM" "_P")
                (if (> bc-cnt 0)
                  (setq bc-made (+ bc-made bc-cnt))
                  (setq bc-miss (1+ bc-miss))
                )
              )
              (if bc-iso (command "_.LAYERP"))
              (if (/= (getvar "CMDACTIVE") 0) (command nil))
              (command "_.UNDO" "_End")
              (setq uopen nil)
              (princ (strcat "\nBOCAT thấy " (itoa bc-n) " mặt cắt, tạo "
                             (itoa bc-made) " đường bao, bỏ qua "
                             (itoa bc-miss) " mặt cắt không kín."))
              (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")
              (if bc-cap (princ "\nĐã dừng ở 2000 mặt cắt."))
              (if bc-hang (princ "\nLệnh bo còn treo. BOCAT dừng phần còn lại."))
            )
          )
        )
      )
    )
  )
  (setq *error* olderr)
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (princ)
)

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

;; cp-reg-app creates the H566REG app id once. regapp itself errors when the
;; id already exists, so the table is checked first.
;; One rule for the shared radius: finite and positive, with no size cutoff.
(defun h566-radius-p (v / ok)
  (and (numberp v) (> v 0.0)
       (not (vl-catch-all-error-p
              (setq ok (vl-catch-all-apply '- (list v v)))))
       (= ok 0.0)))

(defun cp-reg-app ()
  (if (not (tblsearch "APPID" "H566REG"))
    (regapp "H566REG")
  )
  T
)

;; cp-reg-xdata marks one owned output entity: the two endpoint dots, the H566
;; tag and the optional drawn guide. The payload is the durable identity:
;; schema, role, station/source handles (the pair key), original layer, station
;; layer and text, both original endpoints and the calibrated axis X. A
;; registered marker survives save/reopen because it is only XDATA on entities
;; this tool owns.
;; One (-3 ...) pair, ready to be appended to an entmake list as one element.
(defun cp-reg-xdata (role stag sguide olay tlay ident top bot axis)
  (list (list -3 (list "H566REG"
                       (cons 1000 "V2")
                       (cons 1000 role)
                       (cons 1000 stag)
                       (cons 1000 sguide)
                       (cons 1000 olay)
                       (cons 1000 tlay)
                       (cons 1000 ident)
                       (cons 1010 top)
                       (cons 1010 bot)
                       (cons 1040 axis))))
)

;; cp-reg-app-of returns the H566REG xdata list of one entity, or nil. Native
;; The decoded reader wraps the app list one level deeper than the entmake data does.
(defun cp-reg-app-of (ed / xd apps hit a)
  (setq xd (assoc -3 ed))
  (if (and xd (listp (cdr xd)))
    (progn
      (setq apps (if (= (type (car (cdr xd))) 'STR)
                     (list (cdr xd))
                     (cdr xd)))
      (foreach a apps
        (if (and (listp a) (= (car a) "H566REG")) (setq hit a))
      )
    )
  )
  hit
)

;; cp-reg-pt-p is a finite XY point from XDATA.
(defun cp-reg-pt-p (p)
  (and (listp p) (numberp (car p)) (numberp (cadr p)))
)

;; cp-reg-xy drops Z from a stored endpoint.
(defun cp-reg-xy (p)
  (list (car p) (cadr p))
)

;; GetXData returns SafeArrays, sometimes wrapped in Variants; points are arrays.
(defun cp-reg-com-val (v)
  (cond
    ((= (type v) 'VARIANT) (cp-reg-com-val (vlax-variant-value v)))
    ((= (type v) 'SAFEARRAY) (vlax-safearray->list v))
    (T v)))

;; Read only owned-marker metadata, not source geometry. Nil means the caller
;; must stop the operation; a successful no-app read still returns type/layer.
(defun cp-reg-com-data (obj / codes vals app bad)
  (vla-GetXData obj "H566REG" 'codes 'vals)
  (setq codes (cp-reg-com-val codes) vals (cp-reg-com-val vals))
  (if (and (listp codes) (listp vals) (= (length codes) (length vals))
           (or (null codes) (and (= (car codes) 1001)
                                (= (cp-reg-com-val (car vals)) "H566REG"))))
    (progn
      (if codes
        (progn
          (setq app (list "H566REG") codes (cdr codes) vals (cdr vals))
          (while codes
            (if (numberp (car codes))
              (setq app (cons (cons (car codes) (cp-reg-com-val (car vals))) app))
              (setq bad T))
            (setq codes (cdr codes) vals (cdr vals)))
          (setq app (reverse app))))
      (if (not bad) (list T app)))))

(defun cp-reg-com-ed (en / obj xd etyp layer)
  (setq obj (vlax-ename->vla-object en) xd (cp-reg-com-data obj)
        etyp (vla-get-ObjectName obj)
        etyp (cond ((= etyp "AcDbText") "TEXT")
                   ;; SOLID shares AcDbTrace metadata; ssget excludes TRACE.
                   ((or (= etyp "AcDbSolid") (= etyp "AcDbTrace")) "SOLID")
                   ((= etyp "AcDbLine") "LINE")
                   ((= etyp "AcDbCircle") "CIRCLE"))
        layer (vla-get-Layer obj))
  (if (and xd etyp (= (type layer) 'STR))
    (append (list (cons 0 etyp) (cons 8 layer))
            (if (cadr xd) (list (list -3 (cadr xd)))))))

;; Record accessors. A record is:
;; (top-dot minx miny maxx maxy top bot axis olay tlay stag sguide ident
;;  tag bottom-dot guide-line)
(defun cp-reg-top (r) (nth 5 r))
(defun cp-reg-bot (r) (nth 6 r))
(defun cp-reg-axis (r) (nth 7 r))
(defun cp-reg-olay (r) (nth 8 r))
(defun cp-reg-tlay (r) (nth 9 r))
(defun cp-reg-stag (r) (nth 10 r))
(defun cp-reg-sguide (r) (nth 11 r))
(defun cp-reg-tag (r) (nth 13 r))
(defun cp-reg-tdot (r) (nth 14 r))
(defun cp-reg-bdot (r) (nth 15 r))
(defun cp-reg-gl (r) (nth 16 r))

;; cp-reg-marks decodes every V2 marker in the drawing. Legacy TK-only copies
;; carry no schema version and are not eligible. Select by type/layer only;
;; Read only H566REG; wildcard retrieval did not improve native runtime.
;; Only H566_LYTRINH or H566_ plus the stored original layer can pass validation.
;; ssget "X" still includes off/frozen marker layers and out-of-zone duplicates.
(defun cp-reg-marks (/ ss n i en ed app role stag sguide olay tlay ident top bot axis out layer etyp perf names raw row)
  (setq perf (h566-perf "bat-dau-doc-marker [GetXData]" nil))
  (setq ss (ssget "X" (list (cons 0 "TEXT,SOLID,LINE,CIRCLE")
                            (cons 8 "H566_*"))))
  (setq n (if ss (sslength ss) 0))
  (setq perf (h566-perf (strcat "chon-marker-theo-layer ("
                       (itoa n) ")") perf))
  ;; Enumerate once; an incomplete bulk result must not omit a duplicate role.
  (if ss
    (progn
      (setq row (vl-catch-all-apply 'ssnamex (list ss)))
      (if (and (not (vl-catch-all-error-p row)) (listp row))
        (foreach ed row
          (if (and (listp ed) (= (type (cadr ed)) 'ENAME))
            (setq names (cons (cadr ed) names)))))
      (if (/= (length names) n)
        (progn
          (princ "\n[H566 time] ssnamex-fallback")
          (setq names nil i 0)
          (while (< i n)
            (setq names (cons (ssname ss i) names) i (1+ i)))))))
  (setq perf (h566-perf "lay-ten-marker" perf))
  ;; Keep native reads separate from pure decoding; this is not a drawing cache.
  ;; Never drop a candidate on COM failure: it may be a duplicate/counterpart.
  (foreach en (reverse names)
    (setq ed (vl-catch-all-apply 'cp-reg-com-ed (list en)))
    (if (or (vl-catch-all-error-p ed) (null ed))
      (h566-stop "không đọc được một marker H566REG; hủy toàn bộ lượt đọc, không bỏ ứng viên."))
    (setq raw (cons (cons en ed) raw)))
  (setq perf (h566-perf "lay-XDATA-tho [GetXData]" perf))
  (foreach row (reverse raw)
    (setq en (car row) ed (cdr row) app (cp-reg-app-of ed))
    (if (and app (= (cdr (nth 1 app)) "V2"))
      (progn
        (setq role (cdr (nth 2 app))
              stag (cdr (nth 3 app))
              sguide (cdr (nth 4 app))
              olay (cdr (nth 5 app))
              tlay (cdr (nth 6 app))
              ident (cdr (nth 7 app))
              top (cdr (nth 8 app))
              bot (cdr (nth 9 app))
              axis (cdr (nth 10 app)))
        (setq layer (if (and (= (type olay) 'STR) (/= olay ""))
                      (if (= (strcase (substr olay 1 5)) "H566_")
                        olay (strcat "H566_" olay))))
        (setq etyp (cdr (assoc 0 ed)))
        (if (and (member role (list "TOP" "BOTTOM" "TAG" "GUIDE"))
                 (= (type stag) 'STR) (/= stag "")
                 (= (type sguide) 'STR) (/= sguide "")
                 (= (type tlay) 'STR) (= (type ident) 'STR)
                 layer
                 ;; Old V2 markers remain readable until re-registration.
                 (or (and (= role "TAG") (= etyp "CIRCLE")
                          (= (strcase (cdr (assoc 8 ed))) "H566_VONGTRON"))
                     (and (/= (strcase (cdr (assoc 8 ed))) "H566_VONGTRON")
                          (= etyp (cond ((= role "TAG") "TEXT")
                                        ((= role "GUIDE") "LINE") (T "SOLID")))
                          (or (equal (strcase (cdr (assoc 8 ed))) (strcase layer))
                              (and (/= role "GUIDE")
                                   (= (strcase (cdr (assoc 8 ed))) "H566_LYTRINH")))))
                 (cp-reg-pt-p top) (cp-reg-pt-p bot)
                 (> (- (cadr top) (cadr bot)) 1e-8) (numberp axis))
          (setq out (cons (list (strcat stag "|" sguide) role en
                                stag sguide olay tlay ident top bot axis)
                          out))
        )
      )
    )
  )
  (h566-perf (strcat "giai-ma-XDATA-marker (" (itoa (length out)) ")") perf)
  (reverse out)
)

;; cp-reg-owned-of selects one pair key's owned markers from a scan that was
;; already decoded. A batch reuses one cp-reg-marks result instead of rescanning
;; the whole database per station.
(defun cp-reg-owned-of (marks key role / out m)
  (foreach m marks
    (if (and (= (car m) key) (or (null role) (= role (cadr m))))
      (setq out (cons (caddr m) out))
    )
  )
  out
)

;; cp-reg-owned is every owned marker for one pair key, optionally one role.
(defun cp-reg-owned (key role)
  (cp-reg-owned-of (cp-reg-marks) key role)
)

;; cp-reg-marks-set applies one successful registration to a live marker index:
;; the retired entities leave and the three new ones enter with the same record
;; shape cp-reg-marks decodes. It is the batch equivalent of a full rescan.
(defun cp-reg-marks-set (marks drop key stag sguide olay tlay ident top bot axis
                         dt db tg / out m)
  (foreach m marks
    (if (not (member (caddr m) drop)) (setq out (cons m out)))
  )
  (if dt (setq out (cons (list key "TOP" dt stag sguide olay tlay ident
                              top bot axis) out)))
  (if db (setq out (cons (list key "BOTTOM" db stag sguide olay tlay ident
                              top bot axis) out)))
  (if tg (setq out (cons (list key "TAG" tg stag sguide olay tlay ident
                              top bot axis) out)))
  (reverse out)
)

;; cp-reg-pt-eq compares two stored endpoints on XY.
(defun cp-reg-pt-eq (a b)
  (and (cp-reg-pt-p a) (cp-reg-pt-p b)
       (equal (car a) (car b) 1e-9) (equal (cadr a) (cadr b) 1e-9))
)

;; cp-reg-pt-in is T when a 2d point is inside or on the box.
(defun cp-reg-pt-in (p x0 y0 x1 y1)
  (and (listp p) (numberp (car p)) (numberp (cadr p))
       (>= (car p) x0) (<= (car p) x1)
       (>= (cadr p) y0) (<= (cadr p) y1))
)

;; cp-reg-seg-cross is T when two 2d segments intersect or touch. No division.
(defun cp-reg-seg-cross (a b c d / d1 d2 d3 d4)
  (setq d1 (- (* (- (car b) (car a)) (- (cadr c) (cadr a)))
               (* (- (cadr b) (cadr a)) (- (car c) (car a))))
        d2 (- (* (- (car b) (car a)) (- (cadr d) (cadr a)))
               (* (- (cadr b) (cadr a)) (- (car d) (car a))))
        d3 (- (* (- (car d) (car c)) (- (cadr a) (cadr c)))
               (* (- (cadr d) (cadr c)) (- (car a) (car c))))
        d4 (- (* (- (car d) (car c)) (- (cadr b) (cadr c)))
               (* (- (cadr d) (cadr c)) (- (car b) (car c)))))
  (and (<= (min (car a) (car b)) (max (car c) (car d)))
       (<= (min (car c) (car d)) (max (car a) (car b)))
       (<= (min (cadr a) (cadr b)) (max (cadr c) (cadr d)))
       (<= (min (cadr c) (cadr d)) (max (cadr a) (cadr b)))
       (or (and (>= d1 0.0) (<= d2 0.0)) (and (<= d1 0.0) (>= d2 0.0)))
       (or (and (>= d3 0.0) (<= d4 0.0)) (and (<= d3 0.0) (>= d4 0.0))))
)

;; cp-reg-seg-box-hit is T when a 2d segment meets the padded tag box.
(defun cp-reg-seg-box-hit (a b x0 y0 x1 y1)
  (if (or (cp-reg-pt-in a x0 y0 x1 y1) (cp-reg-pt-in b x0 y0 x1 y1))
    T
    (or (cp-reg-seg-cross a b (list x0 y0) (list x1 y0))
        (cp-reg-seg-cross a b (list x1 y0) (list x1 y1))
        (cp-reg-seg-cross a b (list x1 y1) (list x0 y1))
        (cp-reg-seg-cross a b (list x0 y1) (list x0 y0)))
  )
)

;; cp-reg-item-name names one observed object for a refusal log.
(defun cp-reg-item-name (it / ent ed)
  (setq ent (car it))
  (setq ed (if (= (type ent) 'ENAME) (h566-read ent '(5 0 8)) nil))
  (strcat (if ed (cdr (assoc 5 ed)) "?")
          "/" (if ed (cdr (assoc 0 ed)) "?")
          " layer " (if ed (cdr (assoc 8 ed)) "?"))
)

;; cp-reg-say prints one reason-coded refusal for one station/source pair.
;; A native retry then names a branch instead of reporting only zero successes.
(defun cp-reg-say (why sguide stag txt)
  (princ (strcat "\nBỏ qua đăng ký dóng "
                 (if (= (type sguide) 'STR) sguide "?")
                 " / lý trình "
                 (if (= (type stag) 'STR) stag "?")
                 (if (and (= (type txt) 'STR) (/= txt ""))
                   (strcat " (" txt ")") "")
                 ": " why))
)

;; cp-reg-obst-p is T when one observed object really blocks the padded tag
;; box. A straight LINE or straight open/closed polyline is only its own
;; strokes: the empty interior of a sheet frame or border does not block, but a
;; stroke crossing the box does. Text, filled areas, arcs, blocks and any
;; geometry that is not a straight chain keep the whole box as conservative
;; evidence. Size or mere containment never waives an unsupported object.
(defun cp-reg-obst-p (it box pad / x0 y0 x1 y1 ent ed typ segs rec)
  (setq x0 (- (nth 1 box) pad) y0 (- (nth 2 box) pad)
        x1 (+ (nth 3 box) pad) y1 (+ (nth 4 box) pad))
  (if (not (and (listp it) (>= (length it) 5)
                (<= (nth 1 it) x1) (>= (nth 3 it) x0)
                (<= (nth 2 it) y1) (>= (nth 4 it) y0)))
    nil
    (progn
      (setq ent (car it) rec (if *REG-GEOM* (assoc ent *REG-GEOM*)))
      (if (null rec)
        (progn
          (setq ed (if (= (type ent) 'ENAME) (h566-read ent '(0)) nil))
          (setq typ (if ed (cdr (assoc 0 ed)) ""))
          (setq segs (if (member typ (list "LINE" "LWPOLYLINE" "POLYLINE"))
                         (vl-catch-all-apply 'tb-segs (list ent))))
          ;; Decode an overlapping obstacle only once per tag-placement call.
          ;; Empty/unsupported/failed geometry remains a conservative blocker.
          (if (and segs (not (vl-catch-all-error-p segs)) (cdr segs)
                   (/= typ "LINE") (tb-closed-p ent))
            (setq segs (append segs (list (list (cadr (car (reverse segs)))
                                               (car (car segs)))))))
          (setq rec (list ent segs))
          (if *REG-GEOM* (setq *REG-GEOM* (cons rec *REG-GEOM*)))
        )
      )
      (setq segs (cadr rec))
      (if (or (null segs) (vl-catch-all-error-p segs))
        T
        ;; One crossing is enough, even on a long geological polyline.
        (vl-some (function (lambda (a)
          (cp-reg-seg-box-hit (car a) (cadr a) x0 y0 x1 y1))) segs)
      )
    )
  )
)

;; A batch indexes measured boxes only, never decoded geometry. Unique input
;; ordinals preserve duplicates and restore the original first-blocker order.
(defun cp-reg-box-index (items / rows n it)
  (setq n 0)
  (foreach it items
    (if (not (and (listp it) (>= (length it) 5)
                  (numberp (nth 1 it)) (numberp (nth 2 it))
                  (numberp (nth 3 it)) (numberp (nth 4 it))
                  (<= (nth 1 it) (nth 3 it)) (<= (nth 2 it) (nth 4 it))))
      (h566-stop "hộp vật cản không hợp lệ; không bỏ qua nguồn."))
    ;; Cache only the same measured-box sort keys, not source geometry.
    (setq rows (cons (list n it (bc-mid it 0) (bc-mid it 1)) rows) n (1+ n)))
  (if rows (cp-reg-box-node rows 0 n)))

(defun cp-reg-box-node (rows axis n / a half left right key)
  (if (<= n 8)
    (list (cons nil (cp-item-box (mapcar 'cadr rows))) rows)
    (progn
      (setq key (+ 2 axis))
      (setq rows (vl-sort rows (function (lambda (a b)
        (if (= (nth key a) (nth key b))
          (< (car a) (car b))
          (< (nth key a) (nth key b)))))))
      (setq half (/ n 2))
      (repeat half (setq a (cons (car rows) a) rows (cdr rows)))
      (setq left (cp-reg-box-node a (- 1 axis) half)
            right (cp-reg-box-node rows (- 1 axis) (- n half)))
      (list (cons nil (cp-union-flat (cdr (car left)) (cdr (car right))))
            left right))))

(defun cp-reg-box-hits (tree win / out row)
  (if (and tree (bc-meet (car tree) win))
    (if (cddr tree)
      (append (cp-reg-box-hits (cadr tree) win)
              (cp-reg-box-hits (caddr tree) win))
      (progn
        (foreach row (cadr tree)
          (if (bc-meet (cadr row) win) (setq out (cons row out))))
        out))))

(defun cp-reg-box-query (tree win)
  (mapcar 'cadr (vl-sort (cp-reg-box-hits tree win)
    (function (lambda (a b) (< (car a) (car b)))))))

;; Query one axis with open ends represented by the index's own full extent.
(defun cp-reg-box-band (tree axis lo hi / b)
  (if tree
    (progn
      (setq b (car tree))
      (cp-reg-box-query tree
        (if (= axis 0)
          (list (list (if lo lo (nth 1 b)) (nth 2 b))
                (list (if hi hi (nth 3 b)) (nth 4 b)))
          (list (list (nth 1 b) (if lo lo (nth 2 b)))
                (list (nth 3 b) (if hi hi (nth 4 b)))))))))

;; Reject disjoint measured boxes before entering the geometry reader. Hoist
;; the padded window once per actual tag attempt; keep first-blocker order.
(defun cp-reg-blocker (box obs pad / win hit)
  (setq win (list (list (- (nth 1 box) pad) (- (nth 2 box) pad))
                  (list (+ (nth 3 box) pad) (+ (nth 4 box) pad))))
  (setq hit (vl-some (function (lambda (it)
    (if (and (listp it) (>= (length it) 5) (bc-meet it win)
             (cp-reg-obst-p it box pad)) it))) obs))
  (if (and (null hit) *REG-TREE* *REG-SKIP*)
    (setq hit (vl-some (function (lambda (it)
      (if (and (not (member (car it) *REG-SKIP*))
               (not (member (car it) *REG-DROP*))
               (cp-reg-obst-p it box pad)) it)))
      (cp-reg-box-query (cadr *REG-TREE*) win))))
  hit)

;; A separate tag-only box list avoids looking every tag up in all zone boxes
;; for every row. The T sentinel distinguishes an enabled empty batch cache.
(defun cp-reg-tag-boxes (marks / out m it)
  (foreach m marks
    (if (= (cadr m) "TAG")
      (progn
        (setq it (vl-catch-all-apply 'bc-ent-box (list (caddr m))))
        (if (or (vl-catch-all-error-p it) (not (listp it)) (< (length it) 5))
          (h566-stop "không đo được hộp nhãn H566 cũ; không bỏ qua vật cản."))
        (setq out (cons (cons (caddr m) it) out)))))
  (cons T (reverse out)))

;; cp-reg-dot draws one yellow SOLID dot centred on an original endpoint.
(defun cp-reg-dot (layer pt half stag sguide olay tlay ident top bot axis role
                  / x y en xd)
  (setq x (car pt) y (cadr pt))
  (if (entmake (append
        (list (cons 0 "SOLID") (cons 8 layer) (cons 62 2)
              (cons 10 (list (- x half) (- y half) 0.0))
              (cons 11 (list (+ x half) (- y half) 0.0))
              (cons 12 (list (- x half) (+ y half) 0.0))
              (cons 13 (list (+ x half) (+ y half) 0.0)))
        (cp-reg-xdata role stag sguide olay tlay ident top bot axis)))
    (progn
      (setq en (entlast))
      ;; Keep durable read-back verification, using the same GetXData backend.
      (setq xd (vl-catch-all-apply 'cp-reg-com-ed (list en)))
      (if (and (not (vl-catch-all-error-p xd)) xd
               (= (cdr (assoc 0 xd)) "SOLID")
               (= (strcase (cdr (assoc 8 xd))) (strcase layer))
               (equal (cp-reg-app-of xd)
                 (cadr (car (cp-reg-xdata role stag sguide olay tlay ident top bot axis)))))
        en
        (progn (entdel en) nil))
    )
  )
)

;; cp-reg-tag-put writes the shared-radius registration circle at the upper end.
(defun cp-reg-tag-put (layer top rad stag sguide olay tlay ident bot axis
                       / en xd made obj ctr size)
  ;; Overlap is intentional: one native circle, no clearance work or search.
  (if (h566-radius-p rad)
    (progn
      (setq made (vl-catch-all-apply (quote entmake) (list (append
        (list (cons 0 "CIRCLE") (cons 8 layer) (cons 62 2)
              (cons 10 (list (car top) (cadr top) 0.0)) (cons 40 rad))
        (cp-reg-xdata "TAG" stag sguide olay tlay ident top bot axis)))))
      (if (vl-catch-all-error-p made)
        (h566-stop "tạo vòng tròn bị hủy/lỗi."))
      (if made
        (progn
          (setq en (entlast) xd (vl-catch-all-apply (quote cp-reg-com-ed) (list en)))
          (if (and (not (vl-catch-all-error-p xd)) xd)
            (progn
              (setq obj (vl-catch-all-apply (quote vlax-ename->vla-object) (list en)))
              (if (not (vl-catch-all-error-p obj))
                (setq ctr (vl-catch-all-apply (quote cp-reg-com-val)
                            (list (vl-catch-all-apply (quote vla-get-Center) (list obj))))
                      size (vl-catch-all-apply (quote vla-get-Radius) (list obj))))))
          (if (and (not (vl-catch-all-error-p xd)) xd
                   (not (vl-catch-all-error-p ctr)) (not (vl-catch-all-error-p size))
                   (equal ctr (list (car top) (cadr top) 0.0)) (equal size rad)
                   (= (cdr (assoc 0 xd)) "CIRCLE")
                   (= (strcase (cdr (assoc 8 xd))) "H566_VONGTRON")
                   (equal (cp-reg-app-of xd)
                     (cadr (car (cp-reg-xdata "TAG" stag sguide olay tlay ident
                                              top bot axis)))))
            en
            (progn (entdel en) nil)))))))

;; cp-reg-one replaces one station's marker set. It reads the original guide's
;; first/last endpoints only, orders them by Y, and refuses a degenerate or
;; non-unique-upper guide. New dots and tag are created before the previous
;; valid set for the same pair key is retired; a failed attempt removes only
;; its own entities. No source entity is modified. Every refusal prints one
;; reason-coded line with the pair handles, so a native retry names the branch.
(defun cp-reg-one (guide station / ed ted segs pts a b top bot axis olay tlay
                   stag sguide ident hb it layer clayer key old en made
                   tagh dhalf dt db tg done txt marks roles safe fault)
  (if (and (h566-radius-p *CPDG-RAD*)
           (cp-source-visible-p guide) (cp-source-visible-p station)
           (cp-reg-same-space guide station))
    (progn
  (setq ed (h566-read guide '(0 5 8 -3)))
  (setq ted (if (= (type station) 'ENAME) (h566-read station '(1 5 8 40)) nil))
  (setq txt (if ted (cdr (assoc 1 ted))))
  (setq segs (if (and (cp-source-visible-p guide) (cp-source-visible-p station)
                      (not (cp-reg-app-of ed))) (tb-segs guide)))
  (setq pts (if segs (kg-chain segs)))
  (if (or (null pts) (null (cdr pts)))
    (progn
      (cp-reg-say "gốc dóng không có chuỗi thẳng hai đầu (block, cung hoặc đa giác cong)"
                  (cdr (assoc 5 ed)) (if ted (cdr (assoc 5 ted))) txt)
      nil)
    (progn
      (setq a (car pts) b (car (reverse pts)))
      (if (> (cadr a) (cadr b)) (setq top a bot b) (setq top b bot a))
      (setq axis (kg-chain-x pts))
      (setq olay (cdr (assoc 8 ed))
            tlay (cdr (assoc 8 ted))
            stag (cdr (assoc 5 ted))
            sguide (cdr (assoc 5 ed))
            ident (cdr (assoc 1 ted)))
      (if (or (null olay) (null tlay)
              (null stag) (null sguide)
              (not (= (type stag) 'STR)) (not (= (type sguide) 'STR))
              (not (numberp axis))
              (<= (abs (- (cadr top) (cadr bot))) 1e-8)
              (<= (distance (cp-reg-xy top) (cp-reg-xy bot)) 1e-8))
        (progn
          (cp-reg-say "thiếu handle/X trục hoặc dóng trùng đầu"
                      sguide stag txt)
          nil)
        (progn
          ;; Dot size follows the station text: half its positive DXF 40,
          ;; else half its box height, else half TEXTSIZE (2.5 fallback).
          (setq hb (cdr (assoc 40 ted)))
          (if (not (and (numberp hb) (> hb 0.0)))
            (progn
              (setq it (vl-catch-all-apply 'bc-ent-box (list station)))
              (if (and (not (vl-catch-all-error-p it)) (listp it))
                (setq hb (- (nth 4 it) (nth 2 it))))
            )
          )
          (if (not (and (numberp hb) (> hb 0.0)))
            (setq hb (getvar "TEXTSIZE")))
          (if (not (and (numberp hb) (> hb 0.0))) (setq hb 2.5))
          (setq tagh (/ hb 2.0) dhalf (* 0.02 tagh))
          (setq layer (tb-h566-lay "lytrinh")
                clayer (tb-h566-lay "vongtron"))
          (setq key (strcat stag "|" sguide))
          ;; One decoded marker scan per row, or the batch index when the
          ;; command already owns one. The scan is the expensive database read,
          ;; so it must not happen twice here or once per row in a batch.
          (setq marks (if *REG-BATCH* *REG-MARKS* (cp-reg-marks)))
          (setq old (cp-reg-owned-of marks key nil))
          ;; The global index includes remote contradictions. Never retire by
          ;; proximity/layer alone, across spaces, or from protected layers.
          (setq roles nil safe T)
          (foreach m marks
            (if (= (car m) key)
              (progn
                (if (or (member (cadr m) roles)
                        (not (cp-reg-same-space guide (caddr m)))
                        (cp-lay-bad (cdr (assoc 8 (h566-read (caddr m) (quote (8)))))))
                  (setq safe nil))
                (setq roles (cons (cadr m) roles)))))
          ;; Create the replacement set first.
          (setq made nil done (and safe (not (cp-lay-bad layer))
                                   (not (cp-lay-bad clayer))))
          (if (not done)
            (cp-reg-say
              (strcat "layer đầu ra không dùng được (khóa/đóng băng/không có): "
                      (if (= (type layer) 'STR) layer "nil"))
              sguide stag txt)
          )
          (if done
            (progn
              (setq dt (vl-catch-all-apply (quote cp-reg-dot)
                         (list layer top dhalf stag sguide olay tlay ident top bot axis "TOP")))
              (if (vl-catch-all-error-p dt) (setq fault dt dt nil))
              (if dt (setq made (cons dt made)))
              (setq db (vl-catch-all-apply (quote cp-reg-dot)
                         (list layer bot dhalf stag sguide olay tlay ident top bot axis "BOTTOM")))
              (if (vl-catch-all-error-p db) (setq fault db db nil))
              (if db (setq made (cons db made)))
              (setq done (and dt db))
              (if (not done)
                (cp-reg-say
                  (strcat "entmake/XDATA chấm "
                          (if (null dt) "trên" "dưới") " thất bại")
                  sguide stag txt)
              )
            )
          )
          (if done
            (progn
              (setq tg (vl-catch-all-apply (quote cp-reg-tag-put)
                         (list clayer top *CPDG-RAD* stag sguide olay tlay ident bot axis)))
              (if (vl-catch-all-error-p tg) (setq fault tg tg nil))
              (if tg (setq made (cons tg made)) (setq done nil))
            )
          )
          ;; entmake uses the current drawing space. A mismatch removes only
          ;; this attempt, without switching layouts or touching the old set.
          (if done
            (foreach en made
              (if (not (cp-reg-same-space guide en)) (setq done nil))))
          (if done
            (progn
              ;; Retire only this key's previous owned set, and only now.
              (foreach en old
                (if (and (h566-live-p en) (not (member en made))) (entdel en))
              )
              ;; A batch keeps its one index current with the set just written,
              ;; so the next row does not rescan the whole database.
              (if *REG-BATCH*
                (progn
                  (setq *REG-MARKS* (cp-reg-marks-set *REG-MARKS* old key
                                       stag sguide olay tlay ident top bot axis
                                       dt db tg))

                )
              )
              T)
            (progn
              (foreach en made (if (h566-live-p en) (entdel en)))
              (if fault (h566-stop "tạo marker bị hủy/lỗi; đã bỏ bộ mới, giữ bộ cũ."))
              nil)
          )
        )
      )
    )
  )
    )
    (progn (cp-reg-say "bán kính chưa hợp lệ hoặc nguồn không hiển thị" nil nil nil) nil))
)

(defun c:GIUAK98 ( / olderr osmd cmdch uopen ent ed etyp lay badch wc ltab f70
                     p1 p2 flt ss i e sg pts ends cnt-ns cnt-skip
                     cnt-off cnt-draw done en ustate tent ted ttyp tlay txs dx
                     off rows keep row srows w1 w2 ob perf started
                     *REG-BATCH* *REG-MARKS*)

  (setq perf (h566-perf "bat-dau-dang-ky [doc-it-lap] [tra-bang-1-luot] [loc-hop-do-thuc] [chi-muc-zone] [khoa-hop-quet-TK]" nil) started perf)
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *REG-BATCH* nil *REG-MARKS* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\ndóng TK dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nlệnh còn bận; chưa tự hủy. Kiểm tra marker trước khi tiếp tục.")
      (progn
        ;; Only a group this run opened, and only once the host is idle.
        (if uopen
          (progn
            (setq ustate (cp-undo-close uopen T nil) uopen (car ustate))
            (if uopen
              (princ "\nChưa xác nhận đóng nhóm hoàn tác của lệnh; kiểm tra marker."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  ;; A live sample still wins. After a restart the remembered sample layers
  ;; plus the validated cpg-off are enough for the GUI scan; the command line
  ;; keeps its explicit picks.
  (setq ent (car (if *GUI-FROM*
                     (gui-picked "Dóng TK")
                     (tb-pick "\nChọn một dóng TK (dóng với tim tuyến): "))))
  (setq ed (if ent (h566-read ent '(0 8)) nil))
  (setq etyp (if ed (cdr (assoc 0 ed)) ""))
  (setq lay (if ed (cdr (assoc 8 ed))
              (if *GUI-FROM* (car (tb-lay-list (gui-lay-get "Dóng TK"))))))

  (cond
    ( (not (h566-radius-p *CPDG-RAD*))
      (princ "
Chưa nhập bán kính dương hữu hạn. Đăng ký dừng, chưa tạo marker.") )
    ( (or (null lay) (and (null *GUI-FROM*) (null ent)))
      (princ "\nChưa chọn dóng TK. dóng TK dừng.") )
    ( (null (cp-st-visible-lays (list lay)))
      (princ "\nLayer dóng TK đang tắt/đóng băng hoặc không có. Hãy LAYON/THAW trước khi Đăng ký.") )
    ( (and ed (= etyp "INSERT"))
      (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. dóng TK dừng.") )
    ( (progn
        (setq badch nil)
        (foreach wc (list "|" "," "*" "?" "`")
          (if (vl-string-search wc lay) (setq badch wc))
        )
        badch)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\ndóng TK dừng.")) )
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
                     "\ndóng TK dừng.")) )
    ( T
      (setq tent (car (if *GUI-FROM*
                          (gui-picked "Lý trình")
                          (tb-pick "\nChọn một chữ lý trình: "))))
      (setq ted (if tent (h566-read tent '(0 8)) nil))
      (setq ttyp (if ted (cdr (assoc 0 ted)) ""))
      (setq tlay (if ted (cdr (assoc 8 ted))
                  (if *GUI-FROM* (car (tb-lay-list (gui-lay-get "Lý trình"))))))
      (setq badch nil)
      (foreach wc (list "|" "," "*" "?" "`")
        (if (and tlay (vl-string-search wc tlay)) (setq badch wc))
      )
      (cond
        ( (or (null tlay) (and (null *GUI-FROM*) (null tent)))
          (princ "\nChưa chọn chữ lý trình. dóng TK dừng.") )
        ( (and ted (not (member ttyp (list "TEXT" "MTEXT"))))
          (princ "\nĐối tượng chọn không phải chữ lý trình. dóng TK dừng.") )
        ( badch
          (alert (strcat "Tên layer chữ chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                         "\ndóng TK dừng.")) )
        ( (not (numberp (setq off (if *GUI-FROM* (cpg-off)
                                              (cpg-offset tent ent)))))
          (princ "\nKhông đo được lệch X giữa chữ lý trình và dóng TK. dóng TK dừng.") )
        ( T
      ;; Seven decimals: the calibration test is exact to 1e-6, so a 3-decimal
      ;; print hides the near-miss a retry needs to see.
      (princ (strcat "\nKhoảng cách X giữa chữ và dóng đã chọn: " (rtos off 2 7)))
      (if *GUI-FROM*
        (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
        (progn
          (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
          (if p1 (setq p2 (getcorner p1 "\nGóc còn lại: ")))
        )
      )
      (if (and p1 (not p2))
        (princ "\nChưa chọn góc thứ hai. dóng TK dừng.")
        (progn
          (setq perf (h566-perf "doc-mau-va-hieu-chuan" perf))
          (setq srows '() cnt-skip 0 cnt-ns 0 cnt-off 0)
          (if *GUI-FROM*
            ;; GUI: resolve only the guides this zone owns, independently
            ;; of radius; only marker drawing needs the accepted value.
            (progn
              (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
              (setq srows
                (cp-st-dongs
                  (list (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2)))
                        (list (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
                  (if tlay (list tlay)) (list lay)))
              (if (null srows)
                (princ "\nKhông xác định được dóng tim trong vùng chọn. dóng TK dừng."))
            )
            ;; Command line keeps its explicit picks and drawing-wide scan.
            (progn
              (setq txs (kg-text-xs tlay p1 p2))
              (if (null txs)
                (princ "\nVùng chọn không có chữ lý trình. dóng TK dừng.")
                (progn
                  (setq flt (list (cons 0 "LINE,LWPOLYLINE,POLYLINE") (cons 8 lay)))
                  (if p1
                    (setq ss (cp-window-ssget p1 p2
                               '("LINE" "LWPOLYLINE" "POLYLINE") (list lay)))
                    (setq ss (ssget "X" flt))
                  )
                  (if (null ss)
                    (princ "\nVùng chọn không có dóng TK. dóng TK dừng.")
                    (progn
                      (setq rows '() i 0)
                      (while (< i (sslength ss))
                        (setq e (ssname ss i))
                        (cond
                          ((not (cp-source-visible-p e)) (setq cnt-skip (1+ cnt-skip)))
                          ((tb-closed-p e)
                            (setq cnt-skip (1+ cnt-skip)))
                          ((null (setq sg (tb-segs e)))
                            (setq cnt-ns (1+ cnt-ns)))
                          ((or (null (setq pts (kg-chain sg))) (null (cdr pts)))
                            (setq cnt-ns (1+ cnt-ns)))
                          (T
                            (setq dx (kg-chain-x pts))
                            (setq ends (kg-low-end pts))
                            (if (> (distance (car ends) (cadr ends)) 1e-8)
                              (setq rows (cons (list dx e) rows))
                              (setq cnt-skip (1+ cnt-skip))
                            ))
                        )
                        (setq i (1+ i))
                      )
                      (setq keep (kg-keep (mapcar 'car rows) txs off))
                      (foreach row rows
                        (if (kg-hit (car row) keep)
                          (setq srows (cons (list (list (car row) 0.0)
                                                  (cadr row) tent)
                                            srows))
                          (setq cnt-off (1+ cnt-off))
                        )
                      )
                    )
                  )
                )
            )
          )
        )
      )
      )
          (setq perf (h566-perf (strcat "ghep-ly-trinh-dong-TextTK ("
                                       (itoa (length srows)) ")") perf))
          (if (null srows)
                (progn
                  (princ (strcat "\ndóng TK đọc " (itoa (if ss (sslength ss) 0))
                                 " nét, bỏ qua " (itoa cnt-off)
                                 " dóng lệch lý trình, bỏ qua " (itoa cnt-skip)
                                 " dóng không có đầu dưới, bỏ qua "
                                 (itoa cnt-ns) " nét không thẳng."))
                  (princ "\nKhông có gì để đăng ký. Không ghi bản vẽ ra đĩa.")
                )
                (progn
                  (setq cnt-draw 0 done T)
                  ;; One owned group around marker creation only.
                  (setq uopen (and (member "COMMAND-S" (atoms-family 1))
                                   (cp-undo-ready (getvar "UNDOCTL"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (cp-cmd (list "_.UNDO" "_Begin"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (= 8 (logand (getvar "UNDOCTL") 8))))
                  (if (null uopen)
                    (princ "\nChưa mở được nhóm hoàn tác riêng. dóng TK dừng, chưa tạo marker.")
                    (progn
                      (cp-reg-app)
                      ;; One decoded owned-marker index for the batch.
                      (setq *REG-MARKS* (cp-reg-marks) *REG-BATCH* T)
                      (setq perf (h566-perf "doc-marker-cu" perf))
                      (foreach row srows
                        (if (cp-reg-one (cadr row) (caddr row))
                          (setq cnt-draw (1+ cnt-draw))
                          (setq done nil)
                        )
                      )
                      (setq perf (h566-perf "tao-cham-va-vong-tron" perf))
                      (setq *REG-BATCH* nil *REG-MARKS* nil)
                      (setq ustate (cp-undo-close uopen (> cnt-draw 0) nil))
                      (setq uopen (car ustate))
                      (if (not done)
                        (princ "\nMột số dóng chưa đăng ký được; kiểm tra marker còn lại."))
                      (if uopen
                        (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra marker."))
                    )
                  )
                  (setvar "OSMODE" osmd)
                  (setvar "CMDECHO" cmdch)
                  (setq *error* olderr)
                  (h566-perf "dong-Undo-va-tra-cai-dat" perf)
                  (h566-perf "tong-dang-ky" started)
                  (princ (strcat "\ndóng TK đã đăng ký " (itoa cnt-draw)
                                 " mặt cắt: hai chấm vàng ở hai đầu gốc và một vòng tròn H566_vongtron."
                                 ;; The skip counters are only updated by the
                                 ;; command-line scan. GUI mode prints them as
                                 ;; not measured instead of a misleading zero.
                                 (if *GUI-FROM*
                                   " Xem từng dòng \"Bỏ qua ...\" ở trên cho lý trình bị từ chối;"
                                   (strcat " Bỏ qua " (itoa cnt-skip)
                                           " dóng không có đầu dưới, bỏ qua "
                                           (itoa cnt-ns) " nét không thẳng, bỏ qua "
                                           (itoa cnt-off) " dóng lệch lý trình;"))
                                 " Không sửa hình nguồn, không Extend. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
                )
              )
        )
      )
        )
      )
  (setq *error* olderr)
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (princ)
)

;; ---------------------------------------------------------------------------
;; c:H566 opens one of three pages from hoang_566.dcl: Ly trinh, Ve hinh, Tinh KL.
;; They share one station selection, radius and X distance; multi-layer fields
;; show a count and open one modal layer list. Values stay in memory and in
;; H566_GUI_SETTINGS_V1 after the dialog closes.
;; APPLOAD this file in a drawing you opened yourself, then run H566.
;; The command never opens a drawing and never writes a drawing to disk.
;; The dialog is C:/h566/hoang_566.dcl, else a findfile of the dcl name, or the lisp APPLOAD stored for this product.
;; ponytail: the three pages are three dialogs over the same globals. This command draws nothing.
;; ---------------------------------------------------------------------------

(defun gui-path (/ lsp dcl key prof n raw hit)
  (setq dcl (findfile "C:/h566/hoang_566.dcl"))
  (if dcl
    dcl
    (progn
  (setq lsp (findfile "hoang_566.lsp"))
  (if lsp
    (setq dcl (findfile (strcat (vl-filename-directory lsp) "/hoang_566.dcl")))
  )
  (if (null dcl)
    (setq dcl (findfile "hoang_566.dcl"))
  )
  (if dcl
    dcl
    (progn
      (setq key (vlax-product-key))
      (setq prof (getvar "CPROFILE"))
      (if (and key prof)
        (progn
          (setq key (strcat "HKEY_CURRENT_USER\\" key "\\Profiles\\" prof "\\Dialogs\\Appload\\History"))
          (setq n 0)
          (setq hit nil)
          (setq raw (vl-registry-read key (strcat "File" (itoa n))))
          (while (and raw (null hit))
            (if (and
                  (= (type raw) 'STR)
                  (= (strcase (vl-filename-base raw)) "HOANG_566")
                  (vl-filename-extension raw)
                  (= (strcase (vl-filename-extension raw)) ".LSP")
                  (setq hit (findfile raw))
                )
              T
              (progn
                (setq n (1+ n))
                (setq raw (vl-registry-read key (strcat "File" (itoa n))))
              )
            )
          )
          (if hit
            (findfile (strcat (vl-filename-directory hit) "/hoang_566.dcl"))
          )
        )
      )
    )
  )
    )
  )
)

;; tb-noi-lab is the nối nét thấp row. The string is the saved layer-list key.
(defun tb-noi-lab () "Nối nét thấp")

(defun gui-common-keys ()
  (list "Đường tự nhiên" (tb-noi-lab) "K98" "Taluy" "Đáy đắp" "Dóng TK" "Lý trình" "Text TK")
)

;; Text TK is the independently picked label beside the centreline guide. It is
;; a single-layer field like Lý trình and does not replace the station sample.
(defun gui-text-keys ()
  (list "Lý trình" "Dóng TK" "Text TK")
)

(defun gui-multi-keys ()
  (list (tb-noi-lab) "K98" "Taluy" "Đáy đắp")
)

;; gui-seed folds the two old row names onto the canonical keys and drops unsafe
;; payloads. It never creates a display row and never arms an operation.
(defun gui-seed (/ keep old)
  (setq keep nil)
  (foreach pair *GUI-LAY*
    (if (and (listp pair) (= (type (car pair)) 'STR)
             (or (null (cdr pair)) (= (type (cdr pair)) 'STR)))
      (setq keep (cons pair keep))
    )
  )
  (setq *GUI-LAY* (reverse keep))
  (foreach old (list "Vết bùn" "Nối" "Đánh cấp" "Nối đánh cấp (nét bị cắt trước)"
                     "Nối đánh cấp (nét bị cắt - nét chính - các nét nối)")
    (if (assoc old *GUI-LAY*)
      (progn
        (gui-lay-add (tb-noi-lab) (gui-lay-get old))
        (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
      )
    )
  )
  ;; The two old K98 role lists fold onto the one K98 list, LDXKC first.
  (foreach old (list "K98 LDXKC" "K98 TC")
    (if (assoc old *GUI-LAY*)
      (progn
        (gui-lay-add "K98" (gui-lay-get old))
        (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
      )
    )
  )
  ;; The two retired role surfaces never come back into a live session.
  (foreach old (list "Lề GC" "Mặt đường")
    (if (assoc old *GUI-LAY*)
      (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
    )
  )
)

(defun gui-row-put (lab en / old)
  (setq old (assoc lab *GUI-ROWS*))
  (setq *GUI-ROWS*
    (if old
      (subst (cons lab en) old *GUI-ROWS*)
      (append *GUI-ROWS* (list (cons lab en)))
    )
  )
  en
)

(defun gui-field-layers (lab)
  (if (= lab "KL")
    (cp-gui-names *LT-KL*)
    (tb-lay-list (gui-lay-get lab))
  )
)

;; A count is display only. The stored value stays the layer-name list.
(defun gui-lay-count (lab)
  (itoa (length (gui-field-layers lab)))
)

;; The count is the single clickable item in its value list. Rebuilding the
;; list unselected is what lets a later single click fire the f_* action again.
(defun gui-lay-count-fill (key lab)
  (start_list key)
  (add_list (gui-lay-count lab))
  (end_list)
  (set_tile key "")
)

(defun gui-dx-text (/ dx)
  (setq dx (vl-catch-all-apply 'gui-dong-dx nil))
  (if (not (numberp dx)) (setq dx *CPDG-OFF*))
  (if (numberp dx) (rtos dx 2 3) "")
)

(defun gui-lay-get (lab / pair)
  (setq pair (assoc lab *GUI-LAY*))
  (if (and pair (= (type (cdr pair)) 'STR) (/= (cdr pair) "")) (cdr pair) "")
)

(defun gui-lay-put (lab lay / old)
  (if (and (= (type lab) 'STR) (= (type lay) 'STR) (/= lay ""))
    (progn
      (setq old (assoc lab *GUI-LAY*))
      (setq *GUI-LAY*
        (if old
          (subst (cons lab lay) old *GUI-LAY*)
          (cons (cons lab lay) *GUI-LAY*)))
    )
  )
  lay
)

;; gui-lay-add appends layer names onto a row. A repeat is skipped.
(defun gui-lay-add (lab more / cur x)
  (setq cur (tb-lay-list (gui-lay-get lab)))
  (foreach x (tb-lay-list more)
    (if (not (tb-lay-share (list x) cur))
      (setq cur (append cur (list x)))
    )
  )
  (if cur (gui-lay-put lab (cp-gui-join cur)))
  cur
)

;; A field pick is one transaction. Cancellation keeps the previous accepted
;; value, and a new station/dóng pair invalidates the old calibration.
(defun gui-field-pick (lab / got lay sel ed)
  (cond
    ( (member lab (gui-text-keys))
      (setq got (vl-catch-all-apply 'cpg-pick
                  (list (strcat "\nChọn mẫu " lab ": ")
                        (cond
                          ( (= lab "Lý trình") T )
                          ( (= lab "Text TK") "tk" )
                          ( T nil )))))
      (if (or (vl-catch-all-error-p got) (null got))
        (progn (princ "\nHủy chọn. Giữ nguyên.") nil)
        (progn
          (setq lay (car got))
          (gui-lay-put lab lay)
          (gui-row-put lab (cadr got))
          ;; Each calibration owns its own invalidation: a new guide or TK
          ;; sample invalidates the TK relationship, a new station sample only
          ;; the station offset.
          (cond
            ( (= lab "Lý trình") (setq *CPDG-OFF* nil) )
            ( (= lab "Dóng TK") (setq *CPDG-OFF* nil *CPDG-TK-OFF* nil) )
            ( T (setq *CPDG-TK-OFF* nil) )
          )
          T
        )
      ) )
    ( (= lab "Bán kính")
      (initget 6)
      (setq got (vl-catch-all-apply 'getreal
                  (list "\nNhập bán kính CPDG dương. Enter giữ nguyên: ")))
      (if (or (vl-catch-all-error-p got) (not (h566-radius-p got)))
        (progn (princ "\nHủy nhập. Giữ nguyên.") nil)
        (progn (setq *CPDG-RAD* got) T)
      ) )
    ( (member lab (gui-common-keys))
      (setq sel (vl-catch-all-apply 'entsel (list (strcat "\nChọn nét cho " lab ": "))))
      (if (or (vl-catch-all-error-p sel) (null sel))
        (progn (princ "\nHủy chọn. Giữ nguyên.") nil)
        (progn
          (setq ed (h566-read (car sel) '(8)))
          (setq lay (if ed (cdr (assoc 8 ed)) nil))
          (if lay
            (if (member lab (gui-multi-keys))
              (gui-lay-add lab lay)
              (gui-lay-put lab lay)))
          (gui-row-put lab (car sel))
          T
        )
      ) )
    ( T (princ "\nDòng không hỗ trợ. Giữ nguyên.") nil )
  )
)

(defun gui-field-bind (lab)
  (if (member lab (cons "Bán kính" (gui-common-keys)))
    (gui-field-pick lab)
    (progn (princ "\nDòng không hỗ trợ. Giữ nguyên.") nil)
  )
)

;; Add is one transaction: candidates are local until Enter finishes the loop.
;; An Esc raises out of the loop, so nothing from that Add is committed.
(defun gui-lay-add-live (lab / cur sel lay done)
  (setq cur (gui-field-layers lab) done nil)
  (while (and (null done)
              (not (vl-catch-all-error-p
                     (setq sel (vl-catch-all-apply 'tb-pick
                                 (list (strcat "\nChọn một layer " lab " (Enter để xong): ")))))))
    (if (null sel)
      (setq done T)
      (progn
        (setq lay (vl-catch-all-apply 'cp-gui-lay-of (list sel)))
        (if (and (not (vl-catch-all-error-p lay)) lay (not (cp-retry-p lay))
                 (not (tb-lay-share (list lay) cur)))
          (setq cur (append cur (list lay)))
        )
      )
    )
  )
  (if done
    (progn
      (if cur
        (if (= lab "KL")
          (setq *LT-KL* cur)
          (gui-lay-put lab (cp-gui-join cur))
        )
      )
      T
    )
  )
)

;; A field clear removes that one value. The old value, its sample and the X
;; offset return if the store write fails. A multi-layer count never becomes a
;; layer name.
(defun gui-clear-field (lab / old lay rows off tko)
  (if (= lab "KL")
    (progn
      (setq old *LT-KL* *LT-KL* nil)
      (if (gui-snap-save)
        T
        (progn
          (setq *LT-KL* old)
          (princ "\nXóa trường KL thất bại: chưa ghi được cài đặt. Giữ nguyên.")
          nil
        )
      )
    )
    (progn
      (setq lay *GUI-LAY* rows *GUI-ROWS* off *CPDG-OFF* tko *CPDG-TK-OFF*)
      (setq *GUI-LAY* (vl-remove (assoc lab *GUI-LAY*) *GUI-LAY*))
      (if (member lab (gui-text-keys))
        (setq *GUI-ROWS* (vl-remove (assoc lab *GUI-ROWS*) *GUI-ROWS*))
      )
      ;; Lý trình owns the station offset; Text TK owns the TK offset; the
      ;; shared guide invalidates both.
      (cond
        ( (= lab "Lý trình") (setq *CPDG-OFF* nil) )
        ( (= lab "Dóng TK") (setq *CPDG-OFF* nil *CPDG-TK-OFF* nil) )
        ( (= lab "Text TK") (setq *CPDG-TK-OFF* nil) )
      )
      (if (gui-snap-save)
        T
        (progn
          (setq *GUI-LAY* lay *GUI-ROWS* rows
                *CPDG-OFF* off *CPDG-TK-OFF* tko)
          (princ "\nXóa trường thất bại: chưa ghi được cài đặt. Giữ nguyên.")
          nil
        )
      )
    )
  )
)

;; gui-dong-dx is the picked dóng X minus the picked station-text X.
;; nil until both rows are registered.
(defun gui-dong-dx (/ den ten sg pts sdx stx)
  (setq den (gui-src "Dóng TK"))
  (setq ten (gui-src "Lý trình"))
  (setq sg (if den (tb-segs den) nil))
  (setq pts (if sg (kg-chain sg) nil))
  (setq sdx (if (and pts (cdr pts)) (kg-chain-x pts) nil))
  (setq stx (if ten (kg-text-x ten) nil))
  (if (and (numberp sdx) (numberp stx)) (- sdx stx) nil)
)

;; gui-tk-dx is the picked dóng X minus the picked Text TK alignment X. It is a
;; second, independent calibration: Text TK is not a lý trình label.
(defun gui-tk-dx (/ den ken)
  (setq den (gui-src "Dóng TK") ken (gui-src "Text TK"))
  (if (and den ken) (cpg-tk-offset ken den) nil)
)

(defun gui-tk-dx-text (/ dx)
  (setq dx (vl-catch-all-apply 'gui-tk-dx nil))
  (if (not (numberp dx)) (setq dx *CPDG-TK-OFF*))
  (if (numberp dx) (rtos dx 2 3) "")
)

(defun gui-stat (row / lab)
  (setq lab (car row))
  (cond
    ( (= lab "Khoảng cách X") (gui-dx-text) )
    ( (= lab "Bán kính") (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) "") )
    ( (= lab "KL") (gui-lay-count "KL") )
    ( (member lab (gui-multi-keys)) (gui-lay-count lab) )
    ( T (gui-lay-get lab) )
  )
)

(defun gui-stat-demo (/ old)
  (setq old *GUI-LAY* *GUI-LAY* nil)
  (gui-lay-put (tb-noi-lab) "BUN")
  (gui-lay-put "K98" "CAP")
  (if (or (/= (gui-stat (cons (tb-noi-lab) nil)) "1")
          (/= (gui-stat (cons "K98" nil)) "1")
          (/= (tb-lay nil (tb-noi-lab)) "BUN")
          (/= (tb-lay nil "K98") "CAP"))
    (princ "\ngui-stat-demo failed")
  )
  (gui-lay-put "K98" "CAP,CAP2")
  (if (/= (gui-stat (cons "K98" nil)) "2")
    (princ "\ngui-stat-demo failed")
  )
  (setq *GUI-LAY* old)
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'gui-stat-demo nil))
  (princ "\ngui-stat-demo failed")
)

;; One literal request per callback keeps field names out of executable text.
(defun gui-request (page field act)
  (setq *GUI-REQ* (list page field act))
  (done_dialog 5)
)

(defun gui-page (page)
  (if (member page (list "station" "pld" "kl"))
    (setq *GUI-PAGE* page)
  )
  (setq *GUI-REQ* nil)
  (done_dialog 4)
)

(defun gui-tabs ()
  (action_tile "tab_station" "(gui-page \"station\")")
  (action_tile "tab_pld" "(gui-page \"pld\")")
  (action_tile "tab_kl" "(gui-page \"kl\")")
  (action_tile "clear_all" "(gui-request \"\" \"\" \"clear\")")
  (action_tile "close" "(done_dialog 0)")
)

(defun gui-actions ()
  (gui-tabs)
  (action_tile "f_noinet" "(gui-request \"pld\" \"Nối nét thấp\" \"layers\")")
  (action_tile "f_k98" "(gui-request \"pld\" \"K98\" \"layers\")")
  (action_tile "f_taluy" "(gui-request \"pld\" \"Taluy\" \"layers\")")
  (action_tile "f_daydap" "(gui-request \"pld\" \"Đáy đắp\" \"layers\")")
  (action_tile "op_bienk98" "(gui-request \"pld\" \"bienk98\" \"op\")")
  (action_tile "op_danhcap" "(gui-request \"pld\" \"danhcap\" \"op\")")
  (action_tile "op_bok98" "(gui-request \"pld\" \"bok98\" \"op\")")
  (action_tile "op_bolopdap" "(gui-request \"pld\" \"bolopdap\" \"op\")")
  (action_tile "op_cpdg" "(gui-request \"pld\" \"cpdg\" \"op\")")
  (action_tile "op_dongtk" "(gui-request \"pld\" \"dongtk\" \"op\")")
)

(defun station-gui-actions ()
  (gui-tabs)
  (action_tile "f_lytrinh" "(gui-request \"station\" \"Lý trình\" \"pick\")")
  (action_tile "c_lytrinh" "(gui-request \"station\" \"Lý trình\" \"field-clear\")")
  (action_tile "f_dong" "(gui-request \"station\" \"Dóng TK\" \"pick\")")
  (action_tile "c_dong" "(gui-request \"station\" \"Dóng TK\" \"field-clear\")")
  (action_tile "f_texttk" "(gui-request \"station\" \"Text TK\" \"pick\")")
  (action_tile "c_texttk" "(gui-request \"station\" \"Text TK\" \"field-clear\")")
  (action_tile "f_rad" "(gui-request \"station\" \"Bán kính\" \"pick\")")
  (action_tile "op_dangky" "(gui-request \"station\" \"giuak98\" \"op\")")
)

(defun lt-gui-actions ()
  (gui-tabs)
  (action_tile "f_kl" "(gui-request \"kl\" \"KL\" \"layers\")")
  (action_tile "run" "(gui-request \"kl\" \"\" \"run\")")
  (action_tile "op_quad_coords" "(gui-request \"kl\" \"\" \"quad\")")
)

(defun gui-fill ()
  (gui-lay-count-fill "f_noinet" (tb-noi-lab))
  (gui-lay-count-fill "f_k98" "K98")
  (gui-lay-count-fill "f_taluy" "Taluy")
  (gui-lay-count-fill "f_daydap" "Đáy đắp")
)

(defun station-gui-fill ()
  (set_tile "v_lytrinh" (gui-lay-get "Lý trình"))
  (set_tile "v_dong" (gui-lay-get "Dóng TK"))
  (set_tile "v_texttk" (gui-lay-get "Text TK"))
  (set_tile "v_rad" (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) ""))
  (set_tile "v_dx" (gui-dx-text))
  (set_tile "v_dx_tk" (gui-tk-dx-text))
)

(defun gui-show (/ path id rc dlg)
  (gui-seed)
  (gui-mig-classify)
  (setq path (gui-path))
  (if (null path)
    (progn
      (princ "\nKhông thấy hoang_566.dcl. H566 dừng.")
      0
    )
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        (progn
          (princ "\nKhông mở được hộp thoại. H566 dừng.")
          0
        )
        (progn
          (setq dlg (cond
                      ( (= *GUI-PAGE* "station") "station_gui" )
                      ( (= *GUI-PAGE* "kl") "lt_gui" )
                      ( T "kcs_gui" )))
          (if (not (new_dialog dlg id))
            (progn
              (unload_dialog id)
              (princ "\nKhông mở được hộp thoại. H566 dừng.")
              0
            )
            (progn
              (cond
                ( (= *GUI-PAGE* "station") (station-gui-fill) (station-gui-actions) )
                ( (= *GUI-PAGE* "kl") (lt-gui-fill) (lt-gui-actions) )
                ( T (gui-fill) (gui-actions) )
              )
              (setq rc (start_dialog))
              (unload_dialog id)
              rc
            )
          )
        )
      )
    )
  )
)

(defun gui-src (lab / row)
  (setq row (assoc lab *GUI-ROWS*))
  (if (and row (= (type (cdr row)) 'ENAME) (cp-source-visible-p (cdr row)))
    (cdr row) nil)
)

(defun gui-picked (lab / en)
  (setq en (gui-src lab))
  (if en (list en (list 0 0 0)) nil)
)

;; Source geometry must belong to the captured visible selection. There is no
;; database/window fallback for hidden TK guides; LAYON before registration.
(defun gui-zone-has (en)
  (or (not *GUI-FROM*)
      (and *GUI-ZONE* (= (type en) 'ENAME) (ssmemb en *GUI-ZONE*)))
)

(defun gui-mid (a b)
  (list (/ (+ (car a) (car b)) 2.0) (/ (+ (cadr a) (cadr b)) 2.0) 0.0)
)

;; gui-capture is the one authoritative zone selection. A native Crossing
;; selection only sees geometry visible in the drawing area, so a large window
;; can silently miss every section that is off screen. Bring the window into
;; view, capture the same UCS crossing, then restore the opening view. Zooming
;; moves the view only: the zone is still exactly the crossing result for
;; these corners, never a widened drawing-wide scan. A capture without a
;; confirmed zoom is refused. Guard native view/selection calls, restore the
;; saved view even after an unconfirmed zoom, and restore object snap mode.
;; Zoom Previous is a fallback only after a confirmed zoom, never a failed one.
;; flt is the caller's ssget filter, or nil for every entity in the window.
(defun gui-capture (p1 p2 flt / w1 w2 box osmd snap zok back zone perf)
  (setq perf (h566-perf "bat-dau-quet-vung" nil))
  (setq osmd (getvar "OSMODE"))
  (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
  (setq box (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2))
                  (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
  (setq snap (vl-catch-all-apply 'cp-view-get nil))
  (setq zok (vl-catch-all-apply 'cp-zoom-box (list box)))
  (setq perf (h566-perf "ZOOM-Window" perf))
  (if (and (not (vl-catch-all-error-p zok)) zok)
    (setq zone (vl-catch-all-apply 'ssget (list "C" p1 p2 flt)))
  )
  (setq perf (h566-perf "quet-vung-Crossing" perf))
  (if (and snap (not (vl-catch-all-error-p snap)))
    (setq back (vl-catch-all-apply 'cp-view-put (list snap)))
  )
  (if (and (not (vl-catch-all-error-p zok)) zok
           (or (vl-catch-all-error-p back) (null back)))
    (setq back (vl-catch-all-apply 'cp-zoom-back nil))
  )
  (if (and (numberp osmd) (/= (getvar "OSMODE") osmd))
    (setvar "OSMODE" osmd)
  )
  (h566-perf "ZOOM-tra-view" perf)
  (if (or (vl-catch-all-error-p zone)
          (vl-catch-all-error-p back) (null back)) nil zone)
)

;; cp-window-ssget is the one point-window selection the commands may use. A
;; native Crossing only returns geometry the drawing area shows, so a window
;; larger than the view silently loses its off-screen part. Inside a GUI
;; operation the captured zone is already view-independent: re-apply the same
;; type/layer filter to it and select nothing again. Outside it, fit the same
;; box into view, select, then restore. typs and lays are exact names; nil for
;; either means every entity.
(defun cp-window-ssget (p1 p2 typs lays / out i en ed wt want tf a)
  (if *GUI-FROM*
    (progn
      (setq out (ssadd) i 0 wt (mapcar 'strcase typs) want (mapcar 'strcase lays))
      (if *GUI-ZONE*
        (while (< i (sslength *GUI-ZONE*))
          (setq en (ssname *GUI-ZONE* i) ed (h566-read en '(0 8)))
          (if (and ed
                   (or (null typs) (member (strcase (cdr (assoc 0 ed))) wt))
                   (or (null lays) (member (strcase (cdr (assoc 8 ed))) want)))
            (ssadd en out))
          (setq i (1+ i))
        )
      )
      ;; An empty set is truthy in AutoLISP; callers must see nil.
      (if (> (sslength out) 0) out)
    )
    (progn
      (foreach a typs (setq tf (if tf (strcat tf "," a) a)))
      (gui-capture p1 p2
        (append (if tf (list (cons 0 tf)) nil)
                (if lays (list (cons 8 (bc-lay-str lays))) nil))
      )
    )
  )
)

;; One button, one operation. The window is complete before the flags are set,
;; so a cancelled pick cannot start a command on a half-built window. Only the
;; window prompts are guarded; the native command owns its own *error* cleanup,
;; so a native failure propagates instead of being claimed as success here.
(defun gui-op (key / p1 p2 zone *GUI-ZONE*)
  (if (not (member key (list "giuak98" "bienk98" "danhcap" "cpdg" "dongtk"
                             "bok98" "bolopdap")))
    (princ "\nThao tác không hợp lệ. Không chạy lệnh.")
    (progn
      (setq p1 (vl-catch-all-apply 'getpoint
                  (list "\nGóc thứ nhất của vùng quét: ")))
      (if (or (vl-catch-all-error-p p1) (null p1))
        (princ "\nChưa chọn vùng. Không kẻ.")
        (progn
          (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
          (if (or (vl-catch-all-error-p p2) (null p2))
            (princ "\nChưa chọn góc thứ hai. Không kẻ.")
            (progn
              ;; Capture the native crossing selection once, with the window in
              ;; view. This exact set, not a later global ssget, is the
              ;; authoritative source scope.
              (setq zone (gui-capture p1 p2 nil))
              (if (or (vl-catch-all-error-p zone) (null zone)
                      (= 0 (sslength zone)))
                (princ "\nVùng chọn rỗng hoặc không đưa được vào màn hình. Không kẻ.")
                (progn
                  (setq *GUI-FROM* T)
                  (setq *GUI-WIN* (list p1 p2))
                  (setq *GUI-ZONE* zone)
                  (cond
                    ( (= key "giuak98") (c:GIUAK98) )
                    ( (= key "bienk98") (c:BIENK98) )
                    ( (= key "danhcap") (c:DANHCAP) )
                    ( (= key "dongtk") (c:H566DONGTK) )
                    ( (= key "bok98") (c:BOK98) )
                    ( (= key "bolopdap") (c:BOLOPDAP) )
                    ( T (c:CPDG) )
                  )
                  (setq *GUI-ZONE* nil)
                  (setq *GUI-FROM* nil)
                  (setq *GUI-WIN* nil)
                )
              )
            )
          )
        )
      )
    )
  )
  (princ)
)

;; The layer subdialog reads one whitelisted field. Add, remove and field-clear
;; close it first; the caller then acts and reopens it on the same page. Remove
;; captures the selected raw index before the dialog closes.
(defun gui-lay-show (field / path id rc dlg x sel)
  (setq path (gui-path))
  (if (null path)
    (progn
      (princ "\nKhông thấy hoang_566.dcl. H566 dừng.")
      (list 0 nil)
    )
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        (progn
          (princ "\nKhông mở được hộp thoại. H566 dừng.")
          (list 0 nil)
        )
        (progn
          (if (not (new_dialog "layers_gui" id))
            (progn
              (unload_dialog id)
              (princ "\nKhông mở được hộp thoại. H566 dừng.")
              (list 0 nil)
            )
            (progn
              (set_tile "lay_title" (strcat "Layer: " field))
              (start_list "layers" 3)
              (foreach x (gui-field-layers field)
                (add_list x)
              )
              (end_list)
              (set_tile "layers" "")
              (action_tile "remove"
                "(progn (setq sel (get_tile \"layers\")) (done_dialog 3))")
              (action_tile "add" "(done_dialog 1)")
              (action_tile "clear" "(done_dialog 2)")
              (action_tile "close" "(done_dialog 0)")
              (setq rc (start_dialog))
              (unload_dialog id)
              (list rc sel)
            )
          )
        )
      )
    )
  )
)

(defun gui-lay-loop (req / field rc res sel names n keep i x old)
  (setq field (cadr req))
  (if (not (or (= field "KL") (member field (gui-multi-keys))))
    (princ "\nDòng layer không hợp lệ.")
    (progn
      (setq rc 1)
      (while (and rc (/= rc 0))
        (setq res (gui-lay-show field) rc (car res) sel (cadr res))
        (cond
          ( (= rc 1) (if (gui-lay-add-live field) (gui-snap-save)) )
          ( (= rc 2) (gui-clear-field field) )
          ( (= rc 3)
            (setq names (gui-field-layers field))
            (setq n (if (= (type sel) 'STR) (atoi sel) -1))
            (if (and (= (type sel) 'STR) (/= sel "") (= (itoa n) sel)
                     (>= n 0) (< n (length names)))
              (progn
                (setq keep nil i 0)
                (foreach x names
                  (if (/= i n) (setq keep (append keep (list x))))
                  (setq i (1+ i))
                )
                (if keep
                  (progn
                    (setq old (if (= field "KL") *LT-KL* (gui-lay-get field)))
                    (if (= field "KL")
                      (setq *LT-KL* keep)
                      (gui-lay-put field (cp-gui-join keep))
                    )
                    (if (not (gui-snap-save))
                      (progn
                        (if (= field "KL")
                          (setq *LT-KL* old)
                          (gui-lay-put field old)
                        )
                        (princ "\nXóa layer thất bại: chưa ghi được cài đặt. Giữ nguyên.")
                      )
                    )
                  )
                  (gui-clear-field field)
                )
              )
            )
          )
        )
      )
    )
  )
  (if (member (car req) (list "station" "pld" "kl"))
    (setq *GUI-PAGE* (car req))
  )
)

;; Main Clear all is an input operation: no command, entity or file edge.
(defun gui-clear-all (/ old page)
  (setq old (list *GUI-LAY* *GUI-ROWS* *CPDG-RAD* *CPDG-OFF* *LT-KL*
                  *LT-TEXT* *LT-DONG* *LT-RAD* *LT-TEXT-SAMPLE* *LT-DONG-SAMPLE*
                  *GUI-PICK* *GUI-REQ* *GUI-FROM* *GUI-WIN* *GUI-TICK* *LT-PICK*
                  *H566-MIG* *H566-GUI-VER* *CPDG-TK-OFF*))
  (setq page *GUI-PAGE*)
  (setq *GUI-LAY* nil *GUI-ROWS* nil *CPDG-RAD* nil *CPDG-OFF* nil *CPDG-TK-OFF* nil
        *LT-KL* nil *LT-TEXT* nil *LT-DONG* nil *LT-RAD* nil
        *LT-TEXT-SAMPLE* nil *LT-DONG-SAMPLE* nil
        *GUI-PICK* nil *GUI-REQ* nil *GUI-FROM* nil *GUI-WIN* nil
        *GUI-TICK* nil *LT-PICK* nil *H566-MIG* nil *H566-GUI-VER* 1)
  (if (not (member page (list "station" "pld" "kl")))
    (setq page "station")
  )
  (setq *GUI-PAGE* page)
  (if (gui-snap-save)
    T
    (progn
      (setq *GUI-LAY* (nth 0 old) *GUI-ROWS* (nth 1 old)
            *CPDG-RAD* (nth 2 old) *CPDG-OFF* (nth 3 old)
            *LT-KL* (nth 4 old) *LT-TEXT* (nth 5 old)
            *LT-DONG* (nth 6 old) *LT-RAD* (nth 7 old)
            *LT-TEXT-SAMPLE* (nth 8 old) *LT-DONG-SAMPLE* (nth 9 old)
            *GUI-PICK* (nth 10 old) *GUI-REQ* (nth 11 old)
            *GUI-FROM* (nth 12 old) *GUI-WIN* (nth 13 old)
            *GUI-TICK* (nth 14 old) *LT-PICK* (nth 15 old)
            *H566-MIG* (nth 16 old) *H566-GUI-VER* (nth 17 old)
            *CPDG-TK-OFF* (nth 18 old))
      (princ "\nXóa tất cả thất bại: chưa ghi được cài đặt. Đã giữ nguyên giá trị.")
      nil
    )
  )
)

(defun cp-gui-names (lst / ok s)
  (if (listp lst)
    (progn
      (setq ok T)
      (foreach s lst
        (if (not (and (= (type s) 'STR) (/= s "")))
          (setq ok nil)
        )
      )
      (if ok lst nil)
    )
  )
)

;; cp-gui-join is the comma format for the layer lists shown on the dialog.
(defun cp-gui-join (lst / out s)
  (setq out "")
  (foreach s lst
    (setq out (if (= out "") s (strcat out "," s)))
  )
  out
)

;; ---------------------------------------------------------------------------
;; GUI settings persist as one data-only env string, H566_GUI_SETTINGS_V1.
;; Loading reads the text, never evaluates it, and accepts only named keys with
;; their allowed shapes. APPLOAD loads once; a dialog return or an accepted
;; registration saves. A missing or rejected snapshot leaves the session as is.
;; ---------------------------------------------------------------------------

;; gui-snap-lay normalizes one comma layer string, or nil when it is not safe.
(defun gui-snap-lay (raw / names)
  (setq names (if (= (type raw) 'STR) (cp-gui-names (tb-lay-list raw)) nil))
  (if names (cp-gui-join names))
)

;; gui-snap-lt-ok accepts nil, or one or many non-empty layer names.
(defun gui-snap-lt-ok (val one / names)
  (cond
    ( (null val) T )
    ( T
      (setq names (cp-gui-names val))
      (if names (if one (= (length names) 1) T))
    )
  )
)

;; gui-mig-classify normalizes the one old store without prompting. It sets the
;; session-ready marker; a conflict keeps both complete candidate sets in
;; *H566-MIG* until the user chooses in the product.
(defun gui-mig-classify (/ t1 d1 r1 t2 d2 r2 same)
  (if (null *H566-GUI-VER*)
    (progn
      (setq t1 (tb-lay-list (gui-lay-get "Lý trình")))
      (setq d1 (tb-lay-list (gui-lay-get "Dóng TK")))
      (setq t2 (cp-gui-names *LT-TEXT*))
      (setq d2 (cp-gui-names *LT-DONG*))
      (setq r1 (if (h566-radius-p *CPDG-RAD*) *CPDG-RAD* nil))
      (setq r2 (if (h566-radius-p *LT-RAD*) *LT-RAD* nil))
      (if (/= (length t1) 1) (setq t1 nil))
      (if (/= (length d1) 1) (setq d1 nil))
      (if (/= (length t2) 1) (setq t2 nil))
      (if (/= (length d2) 1) (setq d2 nil))
      (setq same
        (and
          (or (null t1) (null t2) (= (strcase (car t1)) (strcase (car t2))))
          (or (null d1) (null d2) (= (strcase (car d1)) (strcase (car d2))))
          (or (null r1) (null r2) (equal r1 r2))))
      (if same
        (progn
          (if (null t1) (setq t1 t2))
          (if (null d1) (setq d1 d2))
          (if (null r1) (setq r1 r2))
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if t1 (gui-lay-put "Lý trình" (car t1)))
          (if d1 (gui-lay-put "Dóng TK" (car d1)))
          (setq *CPDG-RAD* r1)
          (setq *LT-TEXT* t1 *LT-DONG* d1 *LT-RAD* r1)
          (setq *H566-MIG* nil))
        (setq *H566-MIG* (list t1 d1 r1 t2 d2 r2))
      )
      (setq *H566-GUI-VER* 1))
  )
)

(defun gui-mig-text (i / m)
  (setq m *H566-MIG*)
  (if m
    (strcat "Ly trinh: " (if (nth i m) (car (nth i m)) "(trong)")
            " / Dong TK: "
            (if (nth (1+ i) m) (car (nth (1+ i) m)) "(trong)")
            " / Ban kinh: "
            (if (nth (+ i 2) m) (rtos (nth (+ i 2) m) 2 3) "(trong)"))
  )
)

;; Apply the explicit choice; the store is written by the caller on success.
(defun gui-mig-apply (side / m)
  (setq m *H566-MIG*)
  (if m
    (progn
      (if (= side "pld")
        (progn
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if (nth 0 m) (gui-lay-put "Lý trình" (car (nth 0 m))))
          (if (nth 1 m) (gui-lay-put "Dóng TK" (car (nth 1 m))))
          (setq *CPDG-RAD* (nth 2 m)))
        (progn
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if (nth 3 m) (gui-lay-put "Lý trình" (car (nth 3 m))))
          (if (nth 4 m) (gui-lay-put "Dóng TK" (car (nth 4 m))))
          (setq *CPDG-RAD* (nth 5 m))
          ;; A remembered offset belongs only to the pair it was measured on.
          (if (or (not (equal (nth 3 m) (nth 0 m)))
                  (not (equal (nth 4 m) (nth 1 m))))
            (setq *CPDG-OFF* nil))))
      ;; A legacy station set cannot invent a TK calibration, and its rows were
      ;; measured on a guide that may just have been superseded.
      (setq *GUI-ROWS* (vl-remove (assoc "Text TK" *GUI-ROWS*) *GUI-ROWS*))
      (setq *CPDG-TK-OFF* nil)
      (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
      (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
      (setq *LT-RAD* *CPDG-RAD*)
      (setq *H566-MIG* nil)
      (setq *H566-GUI-VER* 1)
      T)
  )
)

(defun gui-conflict-show (/ path id rc)
  (setq path (gui-path))
  (if (null path)
    0
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        0
        (progn
          (if (not (new_dialog "common_conflict" id))
            (progn (unload_dialog id) 0)
            (progn
              (set_tile "c_pld" (strcat "PLD: " (gui-mig-text 0)))
              (set_tile "c_lt" (strcat "Ly trinh cu: " (gui-mig-text 3)))
              (action_tile "use_pld" "(done_dialog 1)")
              (action_tile "use_lt" "(done_dialog 2)")
              (action_tile "cancel" "(done_dialog 0)")
              (setq rc (start_dialog))
              (unload_dialog id)
              rc))))
    )
  )
)

;; gui-snap-save writes one canonical snapshot with explicit nil for cleared
;; fields. T only follows a successful native store write.
(defun gui-snap-save (/ out key val res)
  (gui-mig-classify)
  (if *H566-MIG*
    (progn
      (princ "\nCó lựa chọn lý trình cũ chưa giải quyết. Chưa ghi đè H566_GUI_SETTINGS_V1.")
      nil
    )
    (progn
      (setq out (list (list "h566-ver" 1)))
      (foreach key (gui-common-keys)
        (setq val (gui-snap-lay (gui-lay-get key)))
        (setq out (append out (list (list key (if val val nil)))))
      )
      (setq out (append out (list (list "cpg-rad"
        (if (h566-radius-p *CPDG-RAD*) *CPDG-RAD* nil)))))
      ;; The X calibration is a scalar, never an ENAME. A live measurement
      ;; seeds the in-session memory when no value is recorded yet, so a later
      ;; hidden or off source still shows and stores the last accepted pair.
      ;; Only an explicit pick or clear replaces that memory, with nil.
      (setq val (vl-catch-all-apply 'gui-dong-dx nil))
      (if (numberp val)
        (if (null *CPDG-OFF*) (setq *CPDG-OFF* val))
        (setq val *CPDG-OFF*))
      (setq out (append out (list (list "cpg-off" (if (numberp val) val nil)))))
      (setq val (vl-catch-all-apply 'gui-tk-dx nil))
      (if (numberp val)
        (if (null *CPDG-TK-OFF*) (setq *CPDG-TK-OFF* val))
        (setq val *CPDG-TK-OFF*))
      (setq out (append out (list (list "cpg-tk-off" (if (numberp val) val nil)))))
      (setq out (append out (list (list "lt-kl"
        (if (gui-snap-lt-ok *LT-KL* nil) *LT-KL* nil)))))
      (setq out (append out (list (list "page" *GUI-PAGE*))))
      (setq res (vl-catch-all-apply 'setenv
                  (list "H566_GUI_SETTINGS_V1" (vl-prin1-to-string out))))
      (if (or (vl-catch-all-error-p res) (null res))
        (progn
          (princ "\nKhông lưu được cài đặt GUI vào H566_GUI_SETTINGS_V1.")
          nil)
        T)
    )
  )
)

;; gui-snap-ok accepts only the named keys with their allowed shapes. nil is the
;; canonical cleared value; a present invalid value rejects the whole snapshot.
(defun gui-snap-ok (res / e key val ok seen)
  (setq ok (and (listp res) res) seen nil)
  (foreach e (if ok res nil)
    (if ok
      (if (or (not (listp e)) (null e) (not (listp (cdr e)))
              (/= (length e) 2)
              (not (= (type (car e)) 'STR)) (member (car e) seen))
        (setq ok nil)
        (progn
          (setq key (car e) val (cadr e))
          (setq seen (cons key seen))
          (cond
            ( (= key "h566-ver")
              (if (not (equal val 1)) (setq ok nil)) )
            ( (member key (gui-text-keys))
              (if (and (not (null val))
                       (not (and (= (type val) 'STR)
                                 (= (length (tb-lay-list val)) 1))))
                (setq ok nil)) )
            ( (member key (gui-common-keys))
              (if (and (not (null val)) (not (gui-snap-lay val)))
                (setq ok nil)) )
            ;; Retired role surfaces: reject a malformed legacy value, but a
            ;; well-formed one is accepted and then discarded on load.
            ( (member key (list "Lề GC" "Mặt đường"))
              (if (and (not (null val)) (not (gui-snap-lay val)))
                (setq ok nil)) )
            ( (member key (list "giuak98" "bienk98" "danhcap" "cpdg"))
              (if (not (member val (list "0" "1"))) (setq ok nil)) )
            ( (member key (list "cpg-rad" "lt-rad"))
              (if (and (not (null val))
                       (not (h566-radius-p val)))
                (setq ok nil)) )
            ( (member key (list "cpg-off" "cpg-tk-off"))
              (if (and (not (null val)) (not (numberp val))) (setq ok nil)) )
            ( (member key (list "lt-text" "lt-dong"))
              (if (not (gui-snap-lt-ok val T)) (setq ok nil)) )
            ( (= key "lt-kl")
              (if (not (gui-snap-lt-ok val nil)) (setq ok nil)) )
            ( (= key "page")
              (if (not (or (null val)
                           (member val (list "station" "pld" "kl" "lt"))))
                (setq ok nil)) )
            ( T (setq ok nil) )
          )
        )
      )
    )
  )
  ok
)

;; gui-snap-load reads the stored text as data and replaces only safe globals.
;; A canonical snapshot assigns every owned field, including nil. A legacy one
;; is classified without prompting; a conflict waits for an explicit choice.
(defun gui-snap-load (/ raw res ok e key val lay ver)
  (setq raw (vl-catch-all-apply 'getenv (list "H566_GUI_SETTINGS_V1")))
  (if (and (not (vl-catch-all-error-p raw)) (= (type raw) 'STR) (/= raw ""))
    (progn
      (setq res (vl-catch-all-apply 'read (list raw)))
      (setq ok (if (vl-catch-all-error-p res)
                 nil
                 (vl-catch-all-apply 'gui-snap-ok (list res))))
      (if (and (not (vl-catch-all-error-p ok)) ok)
        (progn
          (setq lay nil ver nil)
          (foreach e res
            (setq key (car e) val (cadr e))
            (cond
              ( (= key "h566-ver") (setq ver val) )
              ( (member key (gui-common-keys))
                (setq lay (append lay (list (cons key (gui-snap-lay val))))) )
              ( (= key "cpg-rad") (setq *CPDG-RAD* val) )
              ( (= key "cpg-off") (setq *CPDG-OFF* val) )
              ( (= key "cpg-tk-off") (setq *CPDG-TK-OFF* val) )
              ( (= key "lt-rad") (setq *LT-RAD* val) )
              ( (= key "lt-text") (setq *LT-TEXT* val) )
              ( (= key "lt-dong") (setq *LT-DONG* val) )
              ( (= key "lt-kl") (setq *LT-KL* val) )
              ( (= key "page") (setq *GUI-PAGE* val) )
            )
          )
          (setq *GUI-LAY* lay)
          (setq *GUI-ROWS* nil)
          (setq *GUI-PICK* nil *GUI-TICK* nil *LT-PICK* nil)
          (if (= ver 1)
            (progn
              ;; A valid older snapshot owns the new fields too: absent Text TK
              ;; and cpg-tk-off are cleared, never inherited from this session.
              (if (not (assoc "cpg-tk-off" res)) (setq *CPDG-TK-OFF* nil))
              (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
              (if (/= (length *LT-TEXT*) 1) (setq *LT-TEXT* nil))
              (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
              (if (/= (length *LT-DONG*) 1) (setq *LT-DONG* nil))
              (setq *LT-RAD* *CPDG-RAD*)
              (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
                (setq *GUI-PAGE* "station"))
              (setq *H566-MIG* nil)
              (setq *H566-GUI-VER* 1))
            (progn
              (if (= *GUI-PAGE* "lt") (setq *GUI-PAGE* "kl"))
              (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
                (setq *GUI-PAGE* "station"))
              (gui-mig-classify))
          )
        )
      )
    )
  )
)

;; gui-snap-once loads one snapshot per session. A later APPLOAD sees the
;; marker and keeps the values the user changed in this session.
(defun gui-snap-once ()
  (if (null *H566-GUI-LOADED*)
    (progn
      (gui-snap-load)
      (setq *H566-GUI-LOADED* T)
    )
  )
)

;; cp-role-pts keeps the box centers of one source layer, in record order.
(defun cp-role-pts (records lay / out it pt)
  (setq out nil)
  (foreach it records
    (if (and lay (= (strcase (car it)) (strcase lay))
             (setq pt (cp-u-pt it)))
      (setq out (cons pt out))
    )
  )
  (reverse out)
)

;; cp-gui-lay-of accepts or refuses one existing selection and returns its layer.
(defun cp-gui-lay-of (sel / ed lay)
  (if sel
    (progn
      (setq ed (h566-read (car sel) '(0 8)))
      (setq lay (if ed (cdr (assoc 8 ed)) nil))
      (cond
        ( (and ed (= (cdr (assoc 0 ed)) "INSERT"))
          (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. CPDG dừng.") nil )
        ( (or (null lay) (= lay ""))
          (princ "\nĐối tượng không có layer. Không đăng ký.") nil )
        ;; A marker on the H566 output layer is refused by role, and says so.
        ;; Reporting it as a hidden source sent the operator to LAYON/THAW for nothing.
        ( (cp-output-layer-p lay)
          (princ "\nDa chon layer H566_vongtron (vong tron dang ky), khong phai mau nguon. Chon lai TEXT/MTEXT ly trinh hoac dong TK.") "*CPDG-RETRY*" )
        ( (not (cp-source-visible-p (car sel)))
          (princ (strcat "\nNguon dang an (layer: " lay "). Hay LAYON/THAW truoc khi chon mau.")) nil )
        ( (cp-lay-bad lay)
          (alert (strcat "Layer " lay " đang đóng băng hoặc đang khóa. CPDG dừng.")) nil )
        ( T lay )
      )
    )
  )
)

;; cp-gui-pick-layer reads one sample and returns its layer, or nil after refusing it.
;; A marker tap re-asks in place instead of cancelling the whole pick.
(defun cp-gui-pick-layer (msg / sel lay)
  (setq sel (entsel msg) lay (cp-gui-lay-of sel))
  (while (cp-retry-p lay)
    (setq sel (entsel msg) lay (cp-gui-lay-of sel)))
  lay
)

;; Use the same finite, open, straight-chain reference X as PLD.
(defun cpg-dong-x (ent / segs pts ends)
  (if (and (= (type ent) 'ENAME) (cp-source-visible-p ent) (not (tb-closed-p ent))
           (setq segs (tb-segs ent)) (setq pts (kg-chain segs)) (cdr pts))
    (progn
      (setq ends (kg-low-end pts))
      (if (> (distance (car ends) (cadr ends)) 1e-8) (kg-chain-x pts))
    )
  )
)

(defun cpg-offset (tent dent / tx dx)
  (if (and (cp-source-visible-p tent) (cp-source-visible-p dent))
    (setq tx (vl-catch-all-apply 'kg-text-x (list tent))
          dx (vl-catch-all-apply 'cpg-dong-x (list dent))))
  (if (and (not (vl-catch-all-error-p tx)) (numberp tx)
           (not (vl-catch-all-error-p dx)) (numberp dx))
    (- dx tx)
  )
)

;; cpg-tk-offset is the same signed measurement on the Text TK pair. The TK
;; label may hold any text; only its alignment X is used.
(defun cpg-tk-offset (tent dent)
  (cpg-offset tent dent)
)

;; cpg-tk-off is the independent TK calibration. A live sample pair is exact;
;; otherwise the remembered scalar is reused. The scalar is only trusted when
;; the per-section resolver finds local geometry that confirms it.
(defun cpg-tk-off (/ den ken off)
  (setq den (gui-src "Dóng TK") ken (gui-src "Text TK"))
  (if (and den ken) (setq off (cpg-tk-offset ken den)))
  (if (numberp off) off *CPDG-TK-OFF*)
)

;; cpg-off is the one signed X calibration for the scan commands. A live sample
;; pair is exact. Otherwise the remembered value is reused only when a current
;; text on the Lý trình layer and a current dóng on the Dóng TK layer still sit
;; exactly that far apart. Without a current match there is no calibration.
(defun cpg-off (/ tent dent off tlays dlays tl txs dxs tx dx it ok)
  (setq tent (gui-src "Lý trình") dent (gui-src "Dóng TK"))
  (if (and tent dent) (setq off (cpg-offset tent dent)))
  (if (numberp off)
    off
    (progn
      (setq tlays (cp-st-visible-lays (tb-lay-list (gui-lay-get "Lý trình"))))
      (setq dlays (cp-st-visible-lays (tb-lay-list (gui-lay-get "Dóng TK"))))
      (if (and (numberp *CPDG-OFF*) tlays dlays)
        (progn
          (foreach tl tlays
            (setq txs (append txs (kg-text-xs tl nil nil)))
          )
          (foreach it (bc-records dlays)
            (setq dx (vl-catch-all-apply 'cpg-dong-x (list (car it))))
            (if (and (not (vl-catch-all-error-p dx)) (numberp dx))
              (setq dxs (cons dx dxs))
            )
          )
          ;; Sorted walks avoid checking every text against every dong.
          (setq txs (vl-sort txs '<) dxs (vl-sort dxs '<))
          (while (and txs dxs (not ok))
            (setq tx (- (car dxs) (car txs) *CPDG-OFF*))
            (cond
              ( (<= (abs tx) 1e-6) (setq ok T) )
              ( (< tx 0.0) (setq dxs (cdr dxs)) )
              ( T (setq txs (cdr txs)) )
            )
          )
          (if ok *CPDG-OFF*)
        )
      )
    )
  )
)

;; Keep the sample entity, not just its layer, so the offset can be measured.
;; textp T is a lý trình label, "tk" is a Text TK label (no station parse), and
;; nil is a finite guide. The two arguments are unchanged for every CPDGX caller.
(defun cpg-pick (msg textp / sel lay en x)
  (setq sel (tb-pick msg) lay (cp-gui-lay-of sel))
  ;; A marker tap re-asks in place; only Enter or a real refusal ends the pick.
  (while (cp-retry-p lay)
    (setq sel (tb-pick msg) lay (cp-gui-lay-of sel)))
  (if lay
    (progn
      (setq en (car sel))
      (setq x (vl-catch-all-apply (if textp 'kg-text-x 'cpg-dong-x) (list en)))
      (cond
        ( (or (vl-catch-all-error-p x) (not (numberp x)))
          (princ (if textp "\nChọn chữ TEXT/MTEXT có điểm căn."
                          "\nChọn dóng TK mở gồm các đoạn thẳng, như PLD.")) nil )
        ( (and (= textp T) (null (cpg-station-m (cdr (assoc 1 (h566-read en '(1)))))))
          (princ "\nKhông đọc được lý trình từ chữ mẫu. Giữ nguyên đăng ký.") nil )
        ( T (list lay en) )
      )
    )
  )
)

;; PLD's signed offset and tolerance qualify candidates before nearest is used.
(defun cpg-dong (tx dxs off / keep)
  (if (and (numberp tx) (numberp off) dxs)
    (progn
      (setq keep (kg-keep dxs (list tx) off))
      (if keep (cpg-near (+ tx off) (vl-sort keep '<)))
    )
  )
)

;; The Tinh KL page stores only its own KL list. Lý trình, Dóng TK and Bán
;; kính come from the one canonical common selection. *LT-* values are derived
;; compatibility aliases for legacy callers, never a second editable source.
(defun lt-gui-seed ()
  (setq *LT-KL* (cp-gui-names *LT-KL*))
  (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
  (if (/= (length *LT-TEXT*) 1) (setq *LT-TEXT* nil))
  (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
  (if (/= (length *LT-DONG*) 1) (setq *LT-DONG* nil))
  (setq *LT-RAD* *CPDG-RAD*)
  (setq *LT-PICK* nil)
)

(defun lt-gui-rows ()
  (list "Lý trình" "Dóng TK" "Khoảng cách X" "KL" "Bán kính")
)

(defun lt-gui-stat (lab)
  (cond
    ( (= lab "Lý trình") (gui-lay-get "Lý trình") )
    ( (= lab "Dóng TK") (gui-lay-get "Dóng TK") )
    ( (= lab "Khoảng cách X") (gui-dx-text) )
    ( (= lab "KL") (gui-lay-count "KL") )
    ( (= lab "Bán kính") (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) "") )
    ( T "" )
  )
)

(defun lt-gui-fill ()
  (gui-lay-count-fill "f_kl" "KL")
)

;; Tính reads the same common station layers and radius as the geometry scans
;; and binds each row to its persisted registration: no Dóng TK layer, sample
;; pair or remembered calibration is consulted.
(defun lt-gui-run (/ p1 p2 box tlay klays perf total)
  (setq total (getvar "MILLISECS") perf total)
  (setq tlay (tb-lay-list (gui-lay-get "Lý trình")))
  (setq klays (cp-gui-names *LT-KL*))
  (setq perf (h566-perf "KL/gui-chuan-bi" perf))
  (cond
    ( (null tlay)
      (princ "\nChưa chọn layer chữ lý trình. Tính dừng, không ghi file.") )
    ( (null klays)
      (princ "\nChưa chọn layer KL. Tính dừng, không ghi file.") )
    ( T
      (setq p1 (vl-catch-all-apply 'getpoint
                  (list "\nGóc thứ nhất của vùng quét: ")))
      (cond
        ( (or (vl-catch-all-error-p p1) (null p1))
          (princ "\nChưa chọn vùng. Tính dừng, không ghi file.") )
        ( T
          (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
          (if (or (vl-catch-all-error-p p2) (null p2))
            (princ "\nChưa chọn góc thứ hai. Tính dừng, không ghi file.")
            (progn
              (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
              (setq box
                (list (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                      (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
              (h566-perf "KL/chon-vung" perf)
              (cpg-export tlay klays box *CPDG-RAD*)
            )
          ) )
      ) )
  )
  (h566-perf "KL/tong-GUI-gom-chon-vung-va-hop-file" total)
  (princ)
)

;; ---------------------------------------------------------------------------
;; Tính KL > Quét X/cao độ. Read-only: every validated closed straight
;; four-corner outline reports the two endpoints of its actual upper edge.
;; x = X - registered axis X; H = Text TK + Y - registered upper Y; both drawing
;; axes are exactly one metre per unit. It never edits the drawing, writes no
;; marker, opens no workbook and invents no missing height.
;; ---------------------------------------------------------------------------

;; ltq-txt keeps one textual CSV field formula-safe. A leading whitespace run
;; and then =, +, -, or @ is a spreadsheet formula; a genuinely signed numeric
;; text is left numeric. CR/LF survive (ltq-csv quotes them).
(defun ltq-txt (s / cs n c t1)
  (if (/= (type s) 'STR)
    ""
    (progn
      (setq cs (vl-string->list s) n 0)
      (while (and cs (member (car cs) (list 32 9 10 13)))
        (setq cs (cdr cs) n (1+ n))
      )
      (setq c (if cs (car cs)))
      (setq t1 (if cs (vl-list->string cs)))
      (if (and c (member c (list 61 43 45 64)))
        (if (and (member c (list 43 45)) (ltq-tknum t1))
          s
          (strcat "'" s)
        )
        s
      )
    )
  )
)

;; ltq-csv quotes a field that contains the separator, a quote or a line break.
(defun ltq-csv (fields sep / out first f q nl cr)
  (setq q (vl-list->string (list 34))
        nl (vl-list->string (list 10))
        cr (vl-list->string (list 13))
        out "" first T)
  (foreach f fields
    (if (/= (type f) 'STR) (setq f ""))
    (if (or (cpg-at f sep) (cpg-at f q) (cpg-at f nl) (cpg-at f cr))
      (setq f (strcat q (cpg-dq-l (vl-string->list f)) q))
    )
    (setq out (if first f (strcat out sep f)) first nil)
  )
  out
)

;; ltq-tknum accepts the whole trimmed label as one signed decimal. cpg-flat
;; would strip a minus or concatenate unrelated values, so it is never used.
(defun ltq-tknum (s / t1 sign)
  (if (= (type s) 'STR)
    (progn
      (setq t1 (vl-string-trim " \t\r\n" s) sign 1.0)
      (cond
        ( (= (substr t1 1 1) "-") (setq sign -1.0 t1 (substr t1 2)) )
        ( (= (substr t1 1 1) "+") (setq t1 (substr t1 2)) )
      )
      (if (and (> (strlen t1) 0) (cpg-allnum t1))
        (* sign (cpg-num t1))
      )
    )
  )
)

;; ltq-upper-pair returns the boundary endpoints: the highest native-Y vertex
;; on the minimum-X boundary and the highest on the maximum-X boundary. Height
;; is never ranked globally, so an interior peak cannot replace either
;; endpoint, and an X tie inside 1e-9 picks the highest Y. No separated
;; left/right boundary is an unidentified upper edge, never a guess.
(defun ltq-upper-pair (vs / xmin xmax li ri p)
  (setq xmin (car (car vs)) xmax xmin)
  (foreach p (cdr vs)
    (if (< (car p) xmin) (setq xmin (car p)))
    (if (> (car p) xmax) (setq xmax (car p))))
  (if (> (- xmax xmin) 1e-9)
    (progn
      (foreach p vs
        (if (and (<= (abs (- (car p) xmin)) 1e-9)
                 (or (null li) (> (cadr p) (cadr li))))
          (setq li p)))
      (foreach p vs
        (if (and (<= (abs (- (car p) xmax)) 1e-9)
                 (or (null ri) (> (cadr p) (cadr ri))))
          (setq ri p)))
      (list li ri)
    )
  )
)

;; ltq-turn is the signed turn at b; a straight corner is zero.
(defun ltq-turn (a b c)
  (- (* (- (car b) (car a)) (- (cadr c) (cadr b)))
     (* (- (cadr b) (cadr a)) (- (car c) (car b))))
)

;; ltq-same-p: two read vertices name the same point.
(defun ltq-same-p (a b)
  (< (distance a b) 1e-9)
)

;; ltq-mid-p: ignore intermediate corners from 179 to 180 degrees for shape
;; recognition. Forward vectors may turn at most 1 degree; no backtracking.
(defun ltq-mid-p (a b c / u v)
  (setq u (tb-v- b a) v (tb-v- c b))
  (and (> (distance a b) 1e-9)
       (> (distance b c) 1e-9)
       (> (tb-dot u v) 0.0)
       (<= (atan (abs (tb-cross u v)) (tb-dot u v)) (/ pi 180.0)))
)

;; ltq-dup-p: any two remaining raw vertices name the same point. The one
;; allowed repeat, the closing endpoint, is dropped before this runs.
(defun ltq-dup-p (pts / i j n out)
  (setq i 0 n (length pts))
  (while (and (< i n) (not out))
    (setq j (1+ i))
    (while (and (< j n) (not out))
      (if (ltq-same-p (nth i pts) (nth j pts)) (setq out T))
      (setq j (1+ j)))
    (setq i (1+ i)))
  out
)

;; ltq-ring-error validates one ring of at least three meaningful vertices. It
;; drops the one allowed repeated closing endpoint, then refuses a zero edge or
;; repeated vertex, an adjacent collinear reversal/overlap (a genuine sharp
;; corner has a nonzero cross and stays valid), any intersection or touch
;; between nonadjacent edges including the closing seam, and zero area. The area
;; is a first-vertex triangle fan, so it cannot cancel at native drawing
;; magnitudes. flat adds the degenerate-straight gate, which is only correct on
;; the reduced ring: a removable forward-collinear raw vertex must survive it.
;; Returns a reason string or nil. Read-only.
(defun ltq-ring-error (pts flat / work n i j a b c u v ar bad)
  (setq work pts)
  (if (and (> (length work) 1)
           (ltq-same-p (car work) (nth (1- (length work)) work)))
    (setq work (reverse (cdr (reverse work)))))
  (setq n (length work))
  (cond
    ( (< n 3)
      (strcat "cần ít nhất 3 đỉnh, có " (itoa n)) )
    ( (ltq-dup-p work)
      "đỉnh trùng nhau hoặc cạnh dài 0" )
    ( T
      (setq i 0)
      (while (and (< i n) (not bad))
        (setq a (nth (if (= i 0) (1- n) (1- i)) work)
              b (nth i work)
              c (nth (if (= i (1- n)) 0 (1+ i)) work)
              u (tb-v- b a) v (tb-v- c b))
        (cond
          ( (and (< (tb-dot u v) 0.0)
                 (<= (abs (ltq-turn a b c)) 1e-9))
            (setq bad "cạnh trùng ngược hoặc chồng lên nhau (quay đầu)") )
          ( (and flat (<= (abs (ltq-turn a b c)) 1e-9))
            (setq bad "đỉnh thẳng hàng") )
        )
        (setq i (1+ i)))
      (cond
        ( bad bad )
        ( T
          ;; Every cyclic edge pair except the two adjacent ones is examined, so
          ;; a late index or the closing seam can never hide a crossing.
          (setq i 0)
          (while (and (< i n) (not bad))
            (setq j (1+ i))
            (while (and (< j n) (not bad))
              (if (and (/= j (1+ i))
                       (not (and (= i 0) (= j (1- n))))
                       (cp-reg-seg-cross (nth i work)
                                         (nth (if (= i (1- n)) 0 (1+ i)) work)
                                         (nth j work)
                                         (nth (if (= j (1- n)) 0 (1+ j)) work)))
                (setq bad "cạnh chéo nhau (bow-tie)"))
              (setq j (1+ j)))
            (setq i (1+ i)))
          (cond
            ( bad bad )
            ( T
              (setq ar 0.0 i 1)
              (while (< i (1- n))
                (setq ar (+ ar (tb-cross (tb-v- (nth i work) (nth 0 work))
                                         (tb-v- (nth (1+ i) work) (nth 0 work))))
                      i (1+ i)))
              (if (<= (abs (/ ar 2.0)) 1e-12) "diện tích 0") )
          ) ) ) )
  )
)

;; ltq-norm reduces the calculation ring to a fixed point, dropping the repeated
;; closing endpoint and every zero-bulge vertex whose forward turn is within one
;; degree of straight (ltq-mid-p). The source is unchanged; only this
;; calculation outline uses the angular tolerance. Fewer than three meaningful
;; vertices is degeneracy, never a retained corner to meet a count. Returns
;; ("ok" ring) or ("err" reason); nothing is drawn, erased or edited.
(defun ltq-norm (pts / work changed n i prev nxt keep)
  (setq work pts)
  (if (and (> (length work) 1)
           (ltq-same-p (car work) (nth (1- (length work)) work)))
    (setq work (reverse (cdr (reverse work)))))
  (if (ltq-dup-p work)
    (list "err" "đỉnh trùng nhau hoặc cạnh dài 0")
    (progn
      (setq changed T)
      (while (and changed (>= (length work) 3))
        (setq changed nil i 0 n (length work) keep nil)
        (while (< i n)
          (setq prev (nth (if (= i 0) (1- n) (1- i)) work)
                nxt (nth (if (= i (1- n)) 0 (1+ i)) work))
          (if (ltq-mid-p prev (nth i work) nxt)
            (setq changed T)
            (setq keep (cons (nth i work) keep)))
          (setq i (1+ i)))
        (if changed (setq work (reverse keep))))
      (cond
        ( (< (length work) 3)
          (list "err" (strcat "suy biến: còn " (itoa (length work))
                              " đỉnh sau khi bỏ đỉnh thẳng ("
                              (itoa (length pts)) " đỉnh gốc)")) )
        ( T (list "ok" work)) )
    )
  )
)

;; Log every raw vertex before normalization. Straight = 180 degrees; a zero
;; edge has no defined angle. An explicit closing repeat uses vertex 1's angle.
(defun ltq-log-angles (pts / work n i j a b c u v deg)
  (setq work pts i 0)
  (if (and (> (length work) 1)
           (ltq-same-p (car work) (nth (1- (length work)) work)))
    (setq work (reverse (cdr (reverse work)))))
  (setq n (length work))
  (foreach b pts
    (setq j (if (< i n) i 0)
          a (nth (if (= j 0) (1- n) (1- j)) work)
          c (nth (if (= j (1- n)) 0 (1+ j)) work)
          u (tb-v- a b) v (tb-v- c b)
          deg (if (and (not (ltq-same-p a b)) (not (ltq-same-p b c)))
                (* (/ 180.0 pi) (atan (abs (tb-cross u v)) (tb-dot u v)))))
    (princ (strcat "\n[GOC] dinh=" (itoa (1+ i)) "/" (itoa (length pts))
                   " X=" (rtos (car b) 2 12) " Y=" (rtos (cadr b) 2 12)
                   " goc-hai-canh=" (if (numberp deg) (rtos deg 2 12) "N/A (canh dai 0)")
                   " deg"))
    (setq i (1+ i)))
  (princ)
)

;; ltq-shape returns ("ok" (left right)) or ("err" reason). Only a native
;; closed, unfitted, unbulged, simple outline of at least three meaningful
;; vertices in the WCS plane is accepted; nothing is repaired, closed, exploded
;; or flattened. The raw ring is validated before the calculation-only
;; reduction and the reduced ring is validated again, so reduction can never
;; conceal a crossing or a flattening.
(defun ltq-shape (en / obj oname cl res raw vs norm ok item nrm pair why)
  (setq obj (vl-catch-all-apply 'vlax-ename->vla-object (list en)))
  (cond
    ( (or (vl-catch-all-error-p obj) (null obj))
      (list "err" "không đọc được đối tượng") )
    ( T
      (setq oname (vl-catch-all-apply 'vla-get-ObjectName (list obj)))
      (cond
        ( (vl-catch-all-error-p oname)
          (list "err" "không đọc được tên đối tượng (ObjectName)") )
        ( (not (member oname (list "AcDbPolyline" "AcDb2dPolyline")))
          (list "err" (strcat "không phải LWPOLYLINE/POLYLINE 2D ("
                              (if (= (type oname) 'STR) oname "?") ")")) )
        ( T
          ;; Compare with the documented VLAX True symbol, like tb-closed-p; a
          ;; raw -1 is a different value from what vla-get-Closed returns. A
          ;; failed read is not evidence that the outline is open.
          (setq cl (vl-catch-all-apply 'vla-get-Closed (list obj)))
          (cond
            ( (vl-catch-all-error-p cl)
              (list "err" "không đọc được trạng thái đóng polyline (Closed)") )
            ( (/= cl :vlax-true)
              (list "err" "polyline không đóng") )
            ( T
              (setq res (vl-catch-all-apply 'h566-polyverts (list en)))
              (cond
                ( (or (vl-catch-all-error-p res) (null res))
                  (list "err" "không đọc được đỉnh (polyline đã fit hoặc lỗi ActiveX)") )
                ( T
                  (setq ok T)
                  (foreach item res
                    (if (or (not (listp item)) (not (listp (car item)))
                            (not (numberp (car (car item))))
                            (not (numberp (cadr (car item))))
                            (not (numberp (cadr item))))
                      (setq ok nil)))
                  (cond
                    ( (not ok) (list "err" "không đọc được đỉnh polyline") )
                    ( T
                      (setq raw (mapcar 'car res))
                      (ltq-log-angles raw)
                      ;; Every raw bulge is checked before any vertex is
                      ;; dropped, so an arc can never be flattened away.
                      (setq ok T)
                      (foreach item res
                        (if (> (abs (cadr item)) 1e-9) (setq ok nil)))
                      (cond
                        ( (not ok)
                          (list "err" "polyline có cung (bulge)") )
                        ( (setq why (ltq-ring-error raw nil))
                          (list "err" why) )
                        ( T
                          (setq norm (ltq-norm raw))
                          (cond
                            ( (/= (car norm) "ok")
                              (list "err" (cadr norm)) )
                            ( (setq vs (cadr norm) why (ltq-ring-error vs T))
                              (list "err" why) )
                            ( T
                              ;; The WCS XY frame is required; Elevation is never a datum.
                              (setq nrm (vl-catch-all-apply 'h566-read (list en '(210))))
                              (cond
                                ( (or (vl-catch-all-error-p nrm) (not (listp nrm)))
                                  (list "err" "không đọc được pháp tuyến polyline") )
                                ( T
                                  (setq nrm (cdr (assoc 210 nrm)))
                                  (if (and nrm
                                           (not (and (<= (abs (car nrm)) 1e-9)
                                                     (<= (abs (cadr nrm)) 1e-9)
                                                     (> (caddr nrm) 0.0))))
                                    (list "err" "mặt phẳng OCS không hỗ trợ")
                                    (progn
                                      (setq pair (ltq-upper-pair vs))
                                      (if (null pair)
                                        (list "err" "cạnh trên không xác định (biên trái/phải không tách được)")
                                        (list "ok" pair)) ) ) ) ) ) ) )
                        )
                      )
                    )
                  )
                )
              )
            )
          )
        )
      )
    )
  )

;; ltq-col-ys is every registration centre Y in one calibrated X column; the
;; whole registration set bounds a row, not only the scan window.
(defun ltq-col-ys (rows ax / out r)
  (foreach r rows
    (if (and (numberp ax) (numberp (nth 3 r)) (equal (nth 3 r) ax 1e-9))
      (setq out (cons (cadr (car r)) out))
    )
  )
  (reverse out)
)

(defun ltq-band-y-p (band y)
  (and (or (null (car band)) (>= y (car band)))
       (or (null (cadr band)) (<= y (cadr band))))
)

;; ltq-space-of returns one entity's space (OwnerID) or nil when it cannot be
;; established. It never guesses, so an unknown space cannot license a mix.
(defun ltq-space-of (en / obj id cached)
  (if (setq cached (assoc en *LTQ-SPACES*))
    (cdr cached)
    (if en
      (progn
        (setq obj (vl-catch-all-apply 'vlax-ename->vla-object (list en)))
        (if (not (vl-catch-all-error-p obj))
          (setq id (vl-catch-all-apply 'vla-get-OwnerID (list obj))))
        (if (and (not (vl-catch-all-error-p id)) id) id)))))

(defun ltq-local-rows (rows osp / out r sp)
  (foreach r rows
    (setq sp (ltq-space-of (cp-reg-tdot (cadr r))))
    (if (null sp)
      (h566-stop "không đọc được không gian mặt cắt đã đăng ký; không bỏ qua mốc."))
    (if (and osp sp (equal sp osp)) (setq out (cons r out)))
  )
  (reverse out)
)

;; ltq-tks reads every visible Text TK label in the current space once. An
;; unreadable label cannot be excluded without silently licensing another
;; height, so any failure stops the whole report. The geometry window and
;; radius never filter the labels: one may sit outside them.
(defun ltq-tks (tklays ctab / out lay sel i n en tx it ed bad tick vis
                            select-ms visible-ms align-ms box-ms text-ms)
  (setq select-ms 0.0 visible-ms 0.0 align-ms 0.0 box-ms 0.0 text-ms 0.0)
  (foreach lay tklays
    (setq tick (getvar "MILLISECS"))
    (setq sel (vl-catch-all-apply 'ssget
                (list "X" (list (cons 0 "TEXT,MTEXT")
                                (cons 8 (bc-lay-str (list lay)))
                                (cons 410 ctab)))))
    (setq select-ms (+ select-ms (h566-perf nil tick)))
    (if (vl-catch-all-error-p sel) (setq bad T sel nil))
    (setq i 0 n (if sel (sslength sel) 0))
    (while (< i n)
      (setq en (ssname sel i) tick (getvar "MILLISECS"))
      (setq vis (cp-source-visible-p en))
      (setq visible-ms (+ visible-ms (h566-perf nil tick)))
      (if vis
        (progn
          (setq tick (getvar "MILLISECS")
                tx (vl-catch-all-apply 'kg-text-x-read (list en)))
          (setq align-ms (+ align-ms (h566-perf nil tick)))
          (setq tick (getvar "MILLISECS")
                it (vl-catch-all-apply 'bc-ent-box (list en)))
          (setq box-ms (+ box-ms (h566-perf nil tick)))
          (setq tick (getvar "MILLISECS")
                ed (vl-catch-all-apply 'h566-read (list en '(1 5))))
          (setq text-ms (+ text-ms (h566-perf nil tick)))
          (if (and (not (vl-catch-all-error-p tx)) (numberp tx)
                   (not (vl-catch-all-error-p it)) (listp it)
                   (not (vl-catch-all-error-p ed)) ed)
            (setq out (cons (list tx it en ed) out))
            (setq bad T))))
      (setq i (1+ i))))
  ;; Nested totals partition measured native work, not extra command durations.
  (h566-perf "XH/TextTK/selection" (list select-ms))
  (h566-perf "XH/TextTK/visibility-layer" (list visible-ms))
  (h566-perf "XH/TextTK/alignment" (list align-ms))
  (h566-perf "XH/TextTK/bbox" (list box-ms))
  (h566-perf "XH/TextTK/text-handle" (list text-ms))
  (if bad
    (list "err" "không đọc được một Text TK; hủy báo cáo, không ghi file")
    (list "ok" (reverse out)))
)

;; ltq-sts reads every visible station-like label on the selected Lý trình
;; layers in the current layout once, with its alignment X, box and space.
;; Unregistered headings are exactly what bound a registered row, so they are
;; read even though no registration names them. Any unreadable station label
;; stops the report instead of silently narrowing a row.
(defun ltq-sts (tlays ctab / out lay sel i en ed tx it owner bad)
  (foreach lay tlays
    (setq sel (vl-catch-all-apply 'ssget
                (list "X" (list (cons 0 "TEXT,MTEXT")
                                (cons 8 (bc-lay-str (list lay)))
                                (cons 410 ctab)))))
    (if (vl-catch-all-error-p sel) (setq bad T sel nil))
    (setq i 0)
    (if sel
      (while (< i (sslength sel))
        (setq en (ssname sel i))
        (if (cp-source-visible-p en)
          (progn
            (setq ed (vl-catch-all-apply 'h566-read (list en '(1))))
            (if (or (vl-catch-all-error-p ed) (not (listp ed))
                    (/= (type (cdr (assoc 1 ed))) 'STR))
              (setq bad T)
              (if (cpg-station-m (cdr (assoc 1 ed)))
                (progn
                  (setq tx (vl-catch-all-apply 'kg-text-x-read (list en)))
                  (setq it (vl-catch-all-apply 'bc-ent-box (list en)))
                  (setq owner (ltq-space-of en))
                  (if (and (not (vl-catch-all-error-p tx)) (numberp tx)
                           (not (vl-catch-all-error-p it)) (listp it) owner)
                    (setq out (cons (list tx it ed en owner) out))
                    (setq bad T))
                )
              )
            )
          )
        )
        (setq i (1+ i))
      )
    )
  )
  (if bad
    (list "err" "không đọc được một chữ lý trình; hủy báo cáo, không ghi file")
    (list "ok" (reverse out)))
)

;; ltq-st-col is the local row band of one registration. While the durable
;; source station handle is live it gives both the column X and this row's own
;; Y; after an edit or erase the saved axis and signed station calibration give
;; the column, and the registered centre gives the row. Unregistered headings in
;; that column still bound the row, so a neighbouring section's Text TK cannot
;; leak in. nil means the column cannot be proven from current evidence.
(defun ltq-st-col (row sts off osp / en ax tx0 y ys st)
  (setq en (nth 2 row) ax (nth 3 row))
  ;; This report already read the live station's alignment, including OCS.
  (setq st (vl-some (function (lambda (s) (if (equal (nth 3 s) en) s))) sts))
  (if st
    (setq tx0 (car st))
    (if (and en (h566-live-p en))
      (setq tx0 (vl-catch-all-apply 'kg-text-x (list en)))))
  (if (not (numberp tx0))
    (if (numberp off) (setq tx0 (- ax off))))
  (if (not (numberp tx0))
    nil
    (progn
      (setq y nil ys nil)
      (foreach st sts
        (if (and (equal (nth 4 st) osp)
                 (<= (abs (- (car st) tx0)) 1e-6))
          (progn
            (setq ys (cons (bc-mid (cadr st) 1) ys))
            (if (and en (equal (cadddr st) en))
              (setq y (bc-mid (cadr st) 1))))))
      (list (if y y (cadr (car row))) ys))
  )
)

;; ltq-tk-for collects the local labels for one registration: the saved signed
;; Text TK X distance to the registered axis, then the station row band in that
;; same column. The band comes from the station labels, registered or not, so
;; one registration no longer opens the band over every same-X label.
(defun ltq-tk-xs (ax tks tkoff / x pad)
  (if (and *LTQ-TK-INDEX* (numberp ax) (numberp tkoff))
    (progn
      (setq x (- ax tkoff)
            ;; Conservative broad phase only; the signed residual below is final.
            pad (+ 1e-6 (* 1e-12 (max 1.0 (abs ax) (abs tkoff)))))
      (mapcar 'car (cp-reg-box-band (cadr *LTQ-TK-INDEX*) 0
                                   (- x pad) (+ x pad))))
    tks))

(defun ltq-tk-for (row rows tks tkoff sts off osp / ax y band col out tk cached owner)
  (if (setq cached (assoc (cp-reg-tdot (cadr row)) *LTQ-HITS*))
    (cdr cached)
    (progn
      (setq ax (nth 3 row) col (ltq-st-col row sts off osp))
      (setq y (if col (car col) (cadr (car row))))
      (setq band (if (and col (cadr col))
                   (kg-st-band y (cadr col))
                   (kg-st-band y (ltq-col-ys rows ax))))
      (setq owner (ltq-space-of (cp-reg-tdot (cadr row))))
      (foreach tk (ltq-tk-xs ax tks tkoff)
        (if (and (numberp tkoff)
                 (<= (abs (- (- ax (car tk)) tkoff)) 1e-6)
                 (ltq-band-y-p band (bc-mid (cadr tk) 1))
                 (if (>= (length tk) 5)
                   (and owner (equal owner (nth 4 tk)))
                   (cp-reg-same-space (cp-reg-tdot (cadr row)) (caddr tk))))
          (setq out (cons tk out))))
      out)))

;; ltq-tk-own lists every label ownership across ALL same-space registrations,
;; including ones outside the scan window. An exact band-boundary label is then
;; owned twice instead of being accepted by whichever row happens to be shown.
(defun ltq-tk-own (arows tks tkoff sts off osp / own row e)
  (foreach row arows
    (foreach e (ltq-tk-for row arows tks tkoff sts off osp)
      (setq own (cons (caddr e) own))
    )
  )
  own
)

(defun ltq-shared (own en / n a)
  (setq n 0)
  (foreach a own
    (if (and en (equal a en)) (setq n (1+ n)))
  )
  (> n 1)
)

;; ltq-tk-top ranks only numeric local labels by bbox-midpoint Y, never by
;; their parsed elevation. Find the true maximum first, then its 1e-6 ties:
;; a lower tie or a chain of near-ties cannot change the result by input order.
(defun ltq-tk-top (hits / nums top ymax tk y)
  (foreach tk hits
    (if (numberp (ltq-tknum (cdr (assoc 1 (cadddr tk)))))
      (progn
        (setq nums (cons tk nums) y (bc-mid (cadr tk) 1))
        (if (or (null ymax) (> y ymax)) (setq ymax y)))))
  (setq nums (reverse nums))
  (foreach tk nums
    (if (<= (abs (- (bc-mid (cadr tk) 1) ymax)) 1e-6)
      (setq top (cons tk top))))
  (list nums (reverse top))
)

;; ltq-diags prints the same geometric choice as ltq-entries, independently
;; of the final shared-ownership veto in the CSV status. Multiple numeric
;; labels retain their candidate evidence, even when the highest Y is unique.
;; tkoff stays signed: dX = Xtim - XText, so expected Text X is axis - tkoff.
;; Raw labels are printed as text only; nothing is evaluated or written.
(defun ltq-diags (row arows tks tkoff sts off osp / ax hits ranked numhits top tk raw h same dxx owner)
  (setq ax (nth 3 row)
        hits (ltq-tk-for row arows tks tkoff sts off osp)
        ranked (ltq-tk-top hits) numhits (length (car ranked))
        top (cadr ranked) same 0
        owner (ltq-space-of (cp-reg-tdot (cadr row))))
  (foreach tk (ltq-tk-xs ax tks tkoff)
    (if (and (numberp tkoff) (numberp ax)
             (<= (abs (- (- ax (car tk)) tkoff)) 1e-6)
             (if (>= (length tk) 5)
               (and owner (equal owner (nth 4 tk)))
               (cp-reg-same-space (cp-reg-tdot (cadr row)) (caddr tk))))
      (setq same (1+ same))))
  (princ (strcat "\n[TK] Lý trình " (ltq-station (cadr row))
                 " | Xtim đã ĐK=" (if (numberp ax) (rtos ax 2 7) "?")
                 " | tkoff đã lưu=" (if (numberp tkoff) (rtos tkoff 2 7) "?")
                 " | dX = Xtim - XText | XText cần="
                 (if (and (numberp ax) (numberp tkoff)) (rtos (- ax tkoff) 2 7) "?")
                 " | cùng X toàn không gian=" (itoa same)
                 " | cùng hàng=" (itoa (length hits))
                 " | số cùng hàng=" (itoa numhits)
                 " | số tại Y cao nhất=" (itoa (length top))))
  (cond
    ( (= (length top) 1)
      (setq tk (car top) raw (cdr (assoc 1 (cadddr tk)))
            h (cdr (assoc 5 (cadddr tk))))
      (princ (strcat "\n  highest-position-Y | chọn hình học handle="
                     (if (= (type h) 'STR) h "?")
                     " raw=" (vl-prin1-to-string raw)
                     " midY=" (rtos (bc-mid (cadr tk) 1) 2 7)
                     " | kiểm tra dùng chung: xem trạng thái CSV")) )
    ( (> (length top) 1)
      (princ "\n  highest-position-Y | từ chối: nhiều Text TK cùng Y cao nhất") )
  )
  (if (and hits (/= numhits 1))
    (foreach tk hits
      (setq raw (cdr (assoc 1 (cadddr tk)))
            h (cdr (assoc 5 (cadddr tk)))
            dxx (if (numberp ax) (- ax (car tk))))
      (princ (strcat "\n  ứng viên " (if (= (type h) 'STR) h "?")
                     " " (vl-prin1-to-string (if (= (type raw) 'STR) raw ""))
                     " dX=" (if (numberp dxx) (rtos dxx 2 7) "?")
                     " X=" (rtos (car tk) 2 7)
                     " Y=" (rtos (bc-mid (cadr tk) 1) 2 7)
                     " " (if (numberp (ltq-tknum raw)) "số" "không số"))))
  )
  (princ)
)

;; ltq-entries owns each local row's Text TK inside one drawing space. After
;; the saved signed X and local station row filters, the unique highest numeric
;; bbox-midpoint Y wins. Highest-Y ties and shared ownership stay refusals,
;; never prompts or fallback picks. Other spaces never affect bands/ownership.
(defun ltq-entries (lrows arows tks tkoff sts off osp / entries row hits ranked numhits top entry raw h val why rows own)
  (foreach row lrows
    (setq hits (ltq-tk-for row arows tks tkoff sts off osp)
          ranked (ltq-tk-top hits) numhits (car ranked) top (cadr ranked))
    (cond
      ( (null hits)
        (setq entries (cons (list row nil nil nil "không có Text TK cục bộ") entries)) )
      ( (null numhits)
        (setq entry (if (= (length hits) 1) (car hits))
              raw (if entry (cdr (assoc 1 (cadddr entry))))
              h (if entry (cdr (assoc 5 (cadddr entry)))))
        (setq entries (cons (list row nil h raw
                                  (if entry "Text TK không phải số"
                                    (strcat "Text TK không phải số ("
                                            (itoa (length hits)) ")"))
                                  (if entry (caddr entry)))
                            entries)) )
      ( (= (length top) 1)
        (setq entry (car top)
              raw (cdr (assoc 1 (cadddr entry)))
              h (cdr (assoc 5 (cadddr entry)))
              val (ltq-tknum raw))
        (setq entries (cons (list row val h raw nil (caddr entry)) entries)) )
      ( T
        (setq entries (cons (list row nil nil nil
                                  (strcat "nhiều Text TK cùng Y cao nhất ("
                                          (itoa (length top)) "); không xác định được cao độ tim"))
                            entries)) ))
  )
  (setq entries (reverse entries))
  ;; One label may not stand for two sections anywhere in this space.
  (setq own (ltq-tk-own arows tks tkoff sts off osp))
  (setq rows entries entries nil)
  (foreach entry rows
    (setq why (nth 4 entry))
    (if (and (null why) (ltq-shared own (nth 5 entry)))
      (setq why "Text TK dùng chung nhiều mặt cắt"))
    (setq entries (cons (list (car entry) (cadr entry) (nth 2 entry)
                              (nth 3 entry) why (nth 5 entry)) entries))
  )
  (reverse entries)
)

;; ltq-bind uses the common radius admission and nearest-XY policy. An equal
;; distance or a conflicting identity refuses instead of choosing by order.
(defun ltq-bind (rows it rad / cand best bd d amb row)
  (foreach row rows
    (if (or (null rad) (not (numberp rad)) (<= rad 0.0)
            (cpg-disk it (car row) rad))
      (setq cand (cons row cand))
    )
  )
  (foreach row cand
    (setq d (distance (list (bc-mid it 0) (bc-mid it 1)) (car row)))
    (cond
      ( (null bd) (setq bd d best row) )
      ;; A strictly nearer row starts a fresh contest; an earlier far tie is
      ;; no longer evidence. Only a tie at the winning distance stays ambiguous.
      ( (< d (- bd 1e-9)) (setq bd d best row amb nil) )
      ( (<= (abs (- d bd)) 1e-9) (setq amb T) )
    )
  )
  (if amb nil best)
)

(defun ltq-entry-of (entries row / hit e)
  (foreach e entries
    (if (equal (car e) row) (setq hit e))
  )
  hit
)

;; ltq-station is the durable station identity stored in the registration
;; payload, never a live read: editing or erasing the station text must not
;; change or erase the CSV identity.
(defun ltq-station (rec)
  (nth 12 rec)
)

;; ltq-token keeps a usable identity when even the handle read fails.
(defun ltq-token (en code / ed v)
  (setq ed (vl-catch-all-apply 'h566-read (list en (list code))))
  (if (and (not (vl-catch-all-error-p ed)) ed)
    (setq v (cdr (assoc code ed)))
  )
  (if (= (type v) 'STR)
    v
    (vl-catch-all-apply 'vl-prin1-to-string (list en))
  )
)

;; ltq-line is one CSV row plus its sort key. A refused object keeps its source
;; identity, the station/datum it reached and every number already known.
(defun ltq-line (bind h lay entry why xl hl xr hr dec /
                 rec ax top tkh hnum stxt xt yt)
  (setq rec (if bind (cadr bind)))
  (setq ax (if bind (nth 3 bind)))
  (setq top (if rec (cadr (cp-reg-top rec))))
  (setq tkh (if entry (nth 2 entry)))
  (setq hnum (if entry (nth 1 entry)))
  (setq stxt (if rec (ltq-station rec)))
  (setq xt ax yt top)
  (list (if (numberp ax) ax -1e300)
        (ltq-txt h)
        (list (ltq-txt stxt)
              (ltq-txt lay)
              (ltq-txt h)
              (cpg-cell xl 3 dec) (cpg-cell hl 3 dec)
              (cpg-cell xr 3 dec) (cpg-cell hr 3 dec)
              (ltq-txt (if (= (type why) 'STR) why "OK"))
              (ltq-txt tkh)
              (cpg-cell hnum 3 dec)
              (cpg-cell xt 3 dec) (cpg-cell yt 3 dec)))
)

;; ltq-one validates one selected-layer candidate. A hidden object is not a
;; native window candidate; a visible locked one is read like any other. Every
;; candidate passed the native layer filter, and exact selected membership is
;; rechecked so a wildcard can never add an unselected layer.
(defun ltq-one (en wr entries box rad dec kl /
                h lay ed it in bind shape entry pair rec ax top val row
                left right xl hl xr hr tick)
  (setq ed (vl-catch-all-apply 'h566-read (list en '(5 8))))
  (setq h (if (and (not (vl-catch-all-error-p ed)) ed) (cdr (assoc 5 ed))))
  (setq lay (if (and (not (vl-catch-all-error-p ed)) ed) (cdr (assoc 8 ed))))
  (cond
    ( (not (and (= (type lay) 'STR)
                (member (strcase lay) (mapcar 'strcase kl))))
      (ltq-line nil h lay nil "layer không nằm trong danh sách KL đã chọn"
                nil nil nil nil dec) )
    ( (not (cp-source-visible-p en)) nil )
    ( T
      (setq it (vl-catch-all-apply 'bc-ent-box (list en)))
      (cond
        ( (vl-catch-all-error-p it)
          (ltq-line nil h lay nil "không đọc được khung" nil nil nil nil dec) )
        ( T
          (setq in (or (null box) (bc-meet it box)))
          (if (and (not in) (numberp rad) (> rad 0.0))
            (foreach row wr
              (if (cpg-disk it (car row) rad) (setq in T))))
          (if (not in)
            nil
            (progn
              (setq bind (ltq-bind wr it rad) tick (getvar "MILLISECS"))
              (princ (strcat "\n[GOC] handle=" (ltq-txt h) " layer=" (ltq-txt lay)))
              (setq shape (ltq-shape en))
              (h566-perf "XH/KL/shape-validation" tick)
              (setq entry (if bind (ltq-entry-of entries bind)))
              (cond
                ( (= (car shape) "err")
                  (ltq-line bind h lay entry (cadr shape) nil nil nil nil dec) )
                ( (null bind)
                  (ltq-line nil h lay nil "không xác định được mặt cắt"
                            nil nil nil nil dec) )
                ( (null entry)
                  (ltq-line bind h lay nil "không có Text TK cục bộ"
                            nil nil nil nil dec) )
                ( (nth 4 entry)
                  (ltq-line bind h lay entry (nth 4 entry) nil nil nil nil dec) )
                ( T
                  (setq pair (cadr shape)
                        rec (cadr bind) ax (nth 3 bind)
                        top (cadr (cp-reg-top rec))
                        val (nth 1 entry)
                        left (car pair) right (cadr pair))
                  (setq xl (- (car left) ax)
                        hl (+ val (- (cadr left) top))
                        xr (- (car right) ax)
                        hr (+ val (- (cadr right) top)))
                  (ltq-line bind h lay entry nil xl hl xr hr dec) )
              )
            )
          )
        )
      )
    )
  )
)

;; ltq-report writes one row per object on the selected KL layers. It reads the
;; whole registration set once, then only the window's rows. No Excel or CAD
;; write, no annotation and no repair.
(defun ltq-report (tlay klays tklays box tkoff rad /
                   kl lay clays tks tkres sts stres off all wr row arows lrows
                   entries why sel i en line osp nok nbad stop decs seps dec sep
                   safe path fp head body ln werr ctab cvport rows spaces cached
                   *LTQ-SPACES* *LTQ-HITS* *LTQ-TK-INDEX* perf total detail tick geom-ms owner-ms)
  (setq total (getvar "MILLISECS") perf total)
  (vl-load-com)
  ;; Read-only evidence is scoped to this report and unwinds even on error.
  (setq *LTQ-SPACES* nil *LTQ-HITS* nil *LTQ-TK-INDEX* nil)
  (setq nok 0 nbad 0 stop nil)
  (setq kl nil)
  (foreach lay klays
    (if (and (= (type lay) 'STR) (/= lay "") (not (member lay kl)))
      (setq kl (append kl (list lay)))
    )
  )
  (setq decs (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sDecimal"))
  (setq seps (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sList"))
  (setq dec (if (and (= (type decs) 'STR) (/= decs "")) decs "."))
  (setq sep (if (and (= (type seps) 'STR) (/= seps "") (/= seps dec)) seps ","))
  (setq clays (if kl (cp-st-visible-lays kl)))
  (cond
    ( (null tlay)
      (setq stop "\nChưa chọn layer chữ lý trình. Quét X/cao độ dừng, không ghi file.") )
    ( (null kl)
      (setq stop "\nChưa chọn layer KL. Quét X/cao độ dừng, không ghi file.") )
    ( (null clays)
      (setq stop "\nKhông có layer KL nào đang hiện. Quét X/cao độ dừng, không ghi file.") )
    ( (null tklays)
      (setq stop "\nChưa chọn layer Text TK. Quét X/cao độ dừng, không ghi file.") )
    ( (not (numberp tkoff))
      (setq stop "\nChưa có hiệu chuẩn Text TK/Dóng TK. Quét X/cao độ dừng, không ghi file.") )
  )
  (if (null stop)
    (progn
      (setq safe T)
      (foreach lay kl
        (if (null (cpg-safe-lay lay sep))
          (progn
            (setq safe nil)
            (princ (strcat "\nLayer " lay " có dấu phân cách, dấu nháy, hoặc"
                           " ký tự công thức ở đầu.")))))
      (if (not safe)
        (setq stop "\nLayer KL không an toàn cho CSV. Quét X/cao độ dừng, không ghi file."))
    )
  )
  ;; The new report is confined to the space the user is working in. A nil
  ;; CTAB cannot prove that, so it stops rather than mixing layouts.
  (if (null stop)
    (progn
      (setq ctab (vl-catch-all-apply 'getvar (list "CTAB"))
            cvport (vl-catch-all-apply 'getvar (list "CVPORT")))
      ;; A floating model viewport retains the paper layout's CTAB.
      (if (and (numberp cvport) (> cvport 1)) (setq ctab "Model"))
      (if (not (and (numberp cvport) (>= cvport 1)
                    (= (type ctab) 'STR) (/= ctab "")))
        (setq stop "\nKhông xác định được không gian bản vẽ hiện tại. Quét X/cao độ dừng, không ghi file."))
    )
  )
  (setq perf (h566-perf "XH/kiem-tra-dau-vao" perf))
  (if (null stop)
    (progn
      (setq tkres (vl-catch-all-apply 'ltq-tks (list tklays ctab)))
      (if (vl-catch-all-error-p tkres)
        (setq stop "\nLỗi đọc Text TK; quét dừng, không ghi file."))))
  (if (and (null stop) (= (car tkres) "err"))
    (setq stop (strcat "\n" (cadr tkres) ".")))
  (if (null stop) (setq tks (cadr tkres)))
  (setq perf (h566-perf "XH/doc-TextTK" perf))
  ;; Station headings, registered or not, bound each registered row. This is
  ;; read once per layout and reused for every space and object.
  (if (null stop)
    (progn
      (setq stres (vl-catch-all-apply 'ltq-sts (list tlay ctab)))
      (if (vl-catch-all-error-p stres)
        (setq stop "\nLỗi đọc chữ lý trình; quét dừng, không ghi file."))))
  (if (and (null stop) (= (car stres) "err"))
    (setq stop (strcat "\n" (cadr stres) ".")))
  (if (null stop) (setq sts (cadr stres)))
  (setq perf (h566-perf "XH/doc-ly-trinh" perf))
  (if (null stop) (setq all (cp-reg-dongs nil tlay)))
  ;; Calibration is only a fallback for a station absent from the current
  ;; snapshot. Do not rescan every source guide/label when all columns are read.
  (if (and (null stop)
           (vl-some (function (lambda (r)
             (null (vl-some (function (lambda (s)
               (equal (nth 3 s) (nth 2 r)))) sts)))) all))
    (setq off (cpg-off)))
  (if (null stop)
    (if (null all)
      (setq stop "\nKhông thấy mặt cắt nào đã Đăng ký. Quét X/cao độ dừng, không ghi file.")
      (progn
        (setq wr nil)
        (foreach row all
          (if (cp-reg-pt-in (car row) (car (car box)) (cadr (car box))
                            (car (cadr box)) (cadr (cadr box)))
            (setq wr (cons row wr))))
        (setq wr (reverse wr))
        (if (null wr)
          (setq stop "\nKhông có mặt cắt đã Đăng ký trong vùng quét. Quét X/cao độ dừng, không ghi file."))
      )
    )
  )
  (setq perf (h566-perf "XH/marker-va-hieu-chuan-du-phong" perf))
  (if (null stop)
    (progn
      (setq detail (getvar "MILLISECS") geom-ms 0.0 owner-ms 0.0)
      ;; A nil OwnerID is cached refusal evidence, not a cache miss.
      (setq tks (mapcar (function (lambda (tk)
        (append tk (list (ltq-space-of (caddr tk)))))) tks))
      (setq detail (h566-perf "XH/nguon/doc-owner-TK" detail))
      ;; Only registration owners need this small alist. TK owners travel with
      ;; their evidence, avoiding repeated searches through every drawing label.
      (foreach row all
        (setq en (cp-reg-tdot (cadr row)))
        (if (null (assoc en *LTQ-SPACES*))
          (setq *LTQ-SPACES* (cons (cons en (ltq-space-of en)) *LTQ-SPACES*))))
      (setq detail (h566-perf "XH/nguon/doc-owner-marker" detail))
      ;; Index every label, including outside-window/nonnumeric/unknown owners.
      ;; Use alignment X, never bbox X; retain input ordinals and duplicate labels.
      (setq *LTQ-TK-INDEX* (list T (cp-reg-box-index
        (mapcar (function (lambda (tk)
          (list tk (car tk) 0.0 (car tk) 0.0))) tks))))
      (setq detail (h566-perf "XH/nguon/lap-chi-muc-TK" detail))
      ;; 410 pins the scan to the current layout; an ssget failure is a stop,
      ;; never an empty scan that looks like "nothing to report".
      (setq sel (vl-catch-all-apply 'ssget
                  (list "X" (list (cons 8 (bc-lay-str clays))
                                  (cons 410 ctab)))))
      (setq detail (h566-perf "XH/nguon/chon-KL" detail))
      (if (vl-catch-all-error-p sel)
        (setq stop "\nLỗi chọn đối tượng theo layer KL. Quét X/cao độ dừng, không ghi file.")
        (setq rows nil i 0))
      (if (and (null stop) sel)
        (while (< i (sslength sel))
          (setq en (ssname sel i) tick (getvar "MILLISECS"))
          (setq osp (ltq-space-of en) line nil)
          (setq owner-ms (+ owner-ms (h566-perf nil tick)))
          (if (null osp)
            (setq line (ltq-line nil (ltq-token en 5) (ltq-token en 8)
                                 nil "không xác định được không gian bản vẽ"
                                 nil nil nil nil dec))
            (progn
              ;; ponytail: cache per OwnerID for this report only, not per object.
              (setq cached (assoc osp spaces))
              (if (null cached)
                (progn
                  (setq tick (getvar "MILLISECS"))
                  (setq lrows (ltq-local-rows wr osp)
                        arows (ltq-local-rows all osp)
                        *LTQ-HITS* nil)
                  (setq tick (h566-perf "XH/nguon/hang-theo-owner" tick))
                  ;; All registrations still own labels, including outside the window.
                  (foreach row arows
                    (setq *LTQ-HITS* (cons
                      (cons (cp-reg-tdot (cadr row))
                            (ltq-tk-for row arows tks tkoff sts off osp))
                      *LTQ-HITS*)))
                  (setq tick (h566-perf "XH/nguon/TK-tat-ca-hang" tick))
                  (setq entries (ltq-entries lrows arows tks tkoff sts off osp)
                        cached (list osp lrows entries)
                        spaces (cons cached spaces))
                  (setq tick (h566-perf "XH/nguon/phan-giai-quyen-TK" tick))
                  ;; One read-only diagnostic per registered row, cached with
                  ;; the entries so every geometry object of this space reuses it.
                  (foreach row lrows
                    (ltq-diags row arows tks tkoff sts off osp))
                  (h566-perf "XH/nguon/chan-doan-TK" tick)))
              (setq lrows (cadr cached) entries (caddr cached))
              ;; A metadata/visibility failure is one identified row, never a
              ;; reason to abandon later valid siblings.
              (setq tick (getvar "MILLISECS"))
              (setq line (vl-catch-all-apply 'ltq-one
                           (list en lrows entries box rad dec kl)))
              (setq geom-ms (+ geom-ms (h566-perf nil tick)))
              (if (vl-catch-all-error-p line)
                (setq line (ltq-line nil (ltq-token en 5) (ltq-token en 8)
                                     nil "lỗi đọc thuộc tính đối tượng"
                                     nil nil nil nil dec)))))
          (if line
            (progn
              (setq rows (cons line rows))
              (if (= (nth 7 (caddr line)) "OK")
                (setq nok (1+ nok))
                (progn
                  (setq nbad (1+ nbad))
                  (princ (strcat "\nBỏ qua đối tượng " (cadr line)
                                 " tại " (car (caddr line))
                                 " (layer " (nth 1 (caddr line)) "): "
                                 (nth 7 (caddr line))))))))
          (setq i (1+ i))
        )
      )
      (h566-perf "XH/nguon/KL-owner" (list owner-ms))
      (h566-perf "XH/nguon/KL-metadata-bbox-hinh" (list geom-ms))
      (setq rows (reverse rows))
      (if (and (null stop) (null rows))
        (setq stop "\nKhông có đối tượng nào trên layer KL trong vùng quét. Quét X/cao độ dừng, không ghi file."))
    )
  )
  (setq perf (h566-perf "XH/chon-nguon-TK-va-hinh-hoc" perf))
  (if (null stop)
    (progn
      (setq head (list "Ly trinh" "Layer" "Doi tuong"
                       "X trai (m)" "Cao do trai (m)"
                       "X phai (m)" "Cao do phai (m)"
                       "Trang thai" "Text TK" "Htim (m)"
                       "Xtim (m)" "Ytim (m)"))
      (setq body nil)
      (foreach line rows
        (setq body (cons (ltq-csv (caddr line) sep) body)))
      (setq body (reverse body))
      (setq perf (h566-perf "XH/tao-CSV" perf))
      (h566-perf "XH/tong-truoc-hop-file" total)
      (setq path (vl-catch-all-apply 'getfiled
                   (list "Xuất CSV X/cao độ đỉnh trên" "" "csv" 1)))
      (setq perf (h566-perf "XH/hop-chon-file" perf))
      (cond
        ( (vl-catch-all-error-p path)
          (princ "\nLỗi hộp chọn file. Quét X/cao độ dừng, không ghi file.") )
        ( (or (null path) (/= (type path) 'STR))
          (princ "\nChưa chọn đường dẫn. Quét X/cao độ dừng, không ghi file.") )
        ( (vl-catch-all-error-p (vl-catch-all-apply 'findfile (list path)))
          (princ "\nLỗi kiểm tra file đích. Quét X/cao độ dừng, không ghi file.") )
        ( (findfile path)
          (princ "\nFile đã tồn tại; chọn tên mới. Quét X/cao độ dừng, không ghi file.") )
        ( T
          (setq fp (vl-catch-all-apply 'open (list path "w")))
          (cond
            ( (or (vl-catch-all-error-p fp) (null fp))
              (princ "\nKhông mở được file. Quét X/cao độ dừng, không ghi file.") )
            ( T
              (setq werr nil)
              (foreach ln (cons (strcat "sep=" sep) (cons (ltq-csv head sep) body))
                (if (and (null werr)
                         (vl-catch-all-error-p
                           (vl-catch-all-apply 'write-line (list ln fp))))
                  (setq werr T)))
              (if (vl-catch-all-error-p (vl-catch-all-apply 'close (list fp)))
                (setq werr T))
              (if werr
                (princ (strcat "\nGhi file lỗi tại " path
                               "; đã đóng file và không coi là thành công."))
                (princ (strcat "\nQuét X/cao độ đã ghi " (itoa nok)
                               " đối tượng vào " path ", bỏ " (itoa nbad)
                               " đối tượng."))))))
      )
    )
  )
  (if stop (princ stop))
  (h566-perf "XH/ghi-CSV-hoac-dung" perf)
  (h566-perf "XH/tong-gom-hop-file" total)
  (princ)
)

;; Quét X/cao độ validates the same common inputs as Tính, then reads only.
;; A missing TK calibration is recovered with the station page's own sample
;; picker; a cancelled or unreadable sample still stops and writes nothing.
(defun lt-gui-quad-run (/ tlay klays tklays tkoff p1 p2 box perf total need lays rows off tko)
  (setq total (getvar "MILLISECS") perf total)
  (setq tlay (tb-lay-list (gui-lay-get "Lý trình")))
  (setq klays (cp-gui-names *LT-KL*))
  (setq tklays (tb-lay-list (gui-lay-get "Text TK")))
  (setq tkoff (cpg-tk-off))
  (setq perf (h566-perf "XH/gui-va-hieu-chuan-TextTK" perf))
  (cond
    ( (null tlay)
      (princ "\nChưa chọn layer chữ lý trình. Quét X/cao độ dừng, không ghi file.") )
    ( (null klays)
      (princ "\nChưa chọn layer KL. Quét X/cao độ dừng, không ghi file.") )
    ( (null tklays)
      (princ "\nChưa chọn layer Text TK. Quét X/cao độ dừng, không ghi file.") )
    ( T
      ;; One signed measurement needs both samples. Ask only for a missing
      ;; row; re-ask both when existing rows no longer measure. A cancelled
      ;; attempt restores both fields and offsets, not a partial sample pair.
      (if (not (numberp tkoff))
        (progn
          (setq lays *GUI-LAY* rows *GUI-ROWS* off *CPDG-OFF* tko *CPDG-TK-OFF*)
          (if (null (gui-src "Dóng TK"))
            (setq need (append need (list "Dóng TK"))))
          (if (null (gui-src "Text TK"))
            (setq need (append need (list "Text TK"))))
          (if (null need) (setq need (list "Dóng TK" "Text TK")))
          (while (and need (gui-field-pick (car need)))
            (setq need (cdr need))
          )
          (if (null need)
            (progn
              (setq tkoff (cpg-tk-off))
              ;; The pick may have selected another Text TK layer.
              (setq tklays (tb-lay-list (gui-lay-get "Text TK")))
              (if (numberp tkoff) (gui-snap-save))
            )
          )
          (if (not (numberp tkoff))
            (setq *GUI-LAY* lays *GUI-ROWS* rows
                  *CPDG-OFF* off *CPDG-TK-OFF* tko))
        )
      )
      (cond
        ( (not (numberp tkoff))
          (princ "\nChưa có hiệu chuẩn Text TK/Dóng TK. Quét X/cao độ dừng, không ghi file.") )
        ( T
          (setq p1 (vl-catch-all-apply 'getpoint
                      (list "\nGóc thứ nhất của vùng quét X/cao độ: ")))
          (cond
            ( (or (vl-catch-all-error-p p1) (null p1))
              (princ "\nChưa chọn vùng. Quét X/cao độ dừng, không ghi file.") )
            ( T
              (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
              (if (or (vl-catch-all-error-p p2) (null p2))
                (princ "\nChưa chọn góc thứ hai. Quét X/cao độ dừng, không ghi file.")
                (progn
                  (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
                  (setq box
                    (list (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
                  (h566-perf "XH/chon-vung" perf)
                  (ltq-report tlay klays tklays box tkoff *CPDG-RAD*)
                )
              )
            )
          )
        )
      )
    )
  )
  (h566-perf "XH/tong-GUI-gom-chon-vung-va-hop-file" total)
  (princ)
)

(defun c:H566 (/ rc req)
  (gui-seed)
  (lt-gui-seed)
  (gui-mig-classify)
  ;; An unresolved legacy conflict is resolved here or this attempt closes.
  ;; Cancelling loses neither candidate set and writes nothing.
  (if *H566-MIG*
    (progn
      (setq rc (gui-conflict-show))
      (cond
        ( (= rc 1) (gui-mig-apply "pld") (gui-snap-save) )
        ( (= rc 2) (gui-mig-apply "lt") (gui-snap-save) )
      )
    )
  )
  ;; Cancel (or an unavailable conflict dialog) leaves the pending tuple and
  ;; ends this attempt before any main dialog, operation or store write.
  (if *H566-MIG*
    nil
    (progn
      (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
        (setq *GUI-PAGE* "station")
      )
      (princ "\nBa trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.")
      (setq rc 1)
      (while (and rc (/= rc 0))
        (setq rc (gui-show))
        (cond
          ;; Close and an accepted page change persist; opening or a refused
          ;; registration does not.
          ( (= rc 0) (gui-snap-save) )
          ( (= rc 4) (gui-snap-save) )
          ( (= rc 5)
            (setq req *GUI-REQ* *GUI-REQ* nil)
            (if (and req (listp req) (= (length req) 3))
              (cond
                ( (= (caddr req) "pick")
                  (if (gui-field-bind (cadr req)) (gui-snap-save)) )
                ;; The helper owns persistence; do not save twice.
                ( (= (caddr req) "field-clear")
                  (if (member (cadr req) (gui-text-keys))
                    (gui-clear-field (cadr req))
                    (princ "\nYêu cầu không hợp lệ. Bỏ qua.")) )
                ( (= (caddr req) "layers") (gui-lay-loop req) )
                ( (= (caddr req) "clear") (gui-clear-all) )
                ;; Save accepted inputs before an operation can throw.
                ( (= (caddr req) "op") (gui-snap-save) (gui-op (cadr req)) )
                ( (= (caddr req) "run") (gui-snap-save) (lt-gui-run) )
                ( (= (caddr req) "quad") (gui-snap-save) (lt-gui-quad-run) )
                ( T (princ "\nYêu cầu không hợp lệ. Bỏ qua.") )
              )
            )
          )
        )
      )
    )
  )
  (princ)
)

;; ---------------------------------------------------------------------------
;; c:CPDG takes each open U (three or more segments) on the one K98 layer list
;; when it touches a lý trình station circle of the CPDG radius, then classes
;; it by its horizontal gap to that station's dóng TK X: the two farthest
;; objects are LDXKC and the rest TC. Two objects are both LDXKC when both
;; gaps are positive and both TC when both are zero; anything else refuses.
;; Each center seeds BOUNDARY on that class's result layer.
;; APPLOAD this file in a drawing you opened yourself, then run CPDG.
;; The command never opens a drawing and never writes a drawing to disk.
;; One U reverts the new outlines. Curves already on a target layer stay.
;; ---------------------------------------------------------------------------

(defun cp-inside (pt segs / px py hit n sa a b x1 y1 x2 y2 dx dy ln2 u qx qy d cross)
  (if (null segs)
    nil
    (progn
      (setq px (car pt) py (cadr pt) hit nil n 0)
      (foreach sa segs
        (setq a (car sa) b (cadr sa))
        (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
        (setq dx (- x2 x1) dy (- y2 y1) ln2 (+ (* dx dx) (* dy dy)))
        (if (< ln2 1e-18)
          (setq d (distance (list px py) (list x1 y1)))
          (progn
            (setq u (/ (+ (* (- px x1) dx) (* (- py y1) dy)) ln2))
            (if (< u 0.0) (setq u 0.0))
            (if (> u 1.0) (setq u 1.0))
            (setq qx (+ x1 (* u dx)) qy (+ y1 (* u dy)))
            (setq d (distance (list px py) (list qx qy)))
          )
        )
        (if (<= d 1e-6) (setq hit T))
      )
      (if hit
        nil
        (progn
          (foreach sa segs
            (setq a (car sa) b (cadr sa))
            (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
            (if (or (and (<= y1 py) (< py y2))
                    (and (<= y2 py) (< py y1)))
              (progn
                (setq cross (+ x1 (* (/ (- py y1) (- y2 y1)) (- x2 x1))))
                (if (< px cross) (setq n (1+ n)))
              )
            )
          )
          (= 1 (logand n 1))
        )
      )
    )
  )
)

(defun cp-inside-demo (/ sq cen out mid)
  (setq sq (list
             (list (list 0 0) (list 1 0))
             (list (list 1 0) (list 1 1))
             (list (list 1 1) (list 0 1))
             (list (list 0 1) (list 0 0))))
  (setq cen (cp-inside (list 0.5 0.5) sq))
  (setq out (cp-inside (list 2 2) sq))
  (setq mid (cp-inside (list 0.5 0) sq))
  (if (and cen (not out) (not mid))
    T
    (progn
      (princ "\ncp-inside-demo failed")
      nil
    )
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cp-inside-demo nil))
  (princ "\ncp-inside-demo failed")
)

(defun cp-curve-segs (ent / segs a b i p0 p1 pts miss)
  (if (or (and ent (listp ent) (listp (car ent)) (listp (caar ent)))
          (cp-source-visible-p ent))
    (progn
  (if (and ent (listp ent) (listp (car ent)) (listp (caar ent)))
    (setq segs ent)
    (setq segs (kg-segs ent))
  )
  (if segs
    segs
    (progn
      ;; ponytail: even-odd on the drawn segments. A gap is a miss. Eight chords when the segment helper returns nothing.
      (setq a (vl-catch-all-apply 'vlax-curve-getStartParam (list ent)))
      (setq b (vl-catch-all-apply 'vlax-curve-getEndParam (list ent)))
      (if (or (vl-catch-all-error-p a) (vl-catch-all-error-p b)
              (not (numberp a)) (not (numberp b)))
        nil
        (progn
          (setq pts nil i 0 miss nil)
          (while (and (not miss) (<= i 8))
            (setq p0 (vl-catch-all-apply 'vlax-curve-getPointAtParam
                      (list ent (+ a (* (/ (float i) 8.0) (- b a))))))
            (if (or (vl-catch-all-error-p p0) (not (listp p0)))
              (setq miss T)
              (setq pts (cons p0 pts))
            )
            (setq i (1+ i))
          )
          (if (or miss (/= (length pts) 9))
            nil
            (progn
              (setq pts (reverse pts) segs nil i 0)
              (while (< i 8)
                (setq p0 (nth i pts) p1 (nth (1+ i) pts))
                (setq segs (cons (list p0 p1) segs))
                (setq i (1+ i))
              )
              (reverse segs)
            )
          )
        )
      )
    )
  )
)
  )
)

(defun cp-hit (pt segs gap / px py sa a b x1 y1 x2 y2 dx dy ln2 u qx qy d hit)
  (if (or (null pt) (null segs))
    nil
    (progn
      (setq px (car pt) py (cadr pt) hit nil)
      (foreach sa segs
        (if (not hit)
          (progn
            (setq a (car sa) b (cadr sa))
            (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
            (setq dx (- x2 x1) dy (- y2 y1) ln2 (+ (* dx dx) (* dy dy)))
            (if (< ln2 1e-18)
              (setq d (distance (list px py) (list x1 y1)))
              (progn
                (setq u (/ (+ (* (- px x1) dx) (* (- py y1) dy)) ln2))
                (if (< u 0.0) (setq u 0.0))
                (if (> u 1.0) (setq u 1.0))
                (setq qx (+ x1 (* u dx)) qy (+ y1 (* u dy)))
                (setq d (distance (list px py) (list qx qy)))
              )
            )
            (if (<= d gap) (setq hit T))
          )
        )
      )
      hit
    )
  )
)

(defun cp-ok (p segs avoid gap)
  (and (cp-inside p segs)
       (not (cp-hit p segs gap))
       (not (cp-hit p avoid gap)))
)

(defun cp-seed (segs avoid / x0 y0 x1 y1 sa p a b cx cy diag off dx dy ln mx my hit q ix iy gap)
  (if (null segs)
    nil
    (progn
      (setq p (car (car segs)))
      (setq x0 (car p) y0 (cadr p) x1 x0 y1 y0)
      (foreach sa segs
        (foreach p sa
          (if (< (car p) x0) (setq x0 (car p)))
          (if (> (car p) x1) (setq x1 (car p)))
          (if (< (cadr p) y0) (setq y0 (cadr p)))
          (if (> (cadr p) y1) (setq y1 (cadr p)))
        )
      )
      (setq cx (/ (+ x0 x1) 2.0) cy (/ (+ y0 y1) 2.0))
      (setq diag (distance (list x0 y0) (list x1 y1)))
      (setq gap (max 0.01 (* 0.001 diag)))
      (setq off (max 0.01 (* 0.01 diag)))
      (setq hit (list cx cy 0.0))
      (if (cp-ok hit segs avoid gap)
        hit
        (progn
          (setq hit nil)
          (foreach sa segs
            (if (null hit)
              (progn
                (setq a (car sa) b (cadr sa))
                (setq mx (/ (+ (car a) (car b)) 2.0))
                (setq my (/ (+ (cadr a) (cadr b)) 2.0))
                (setq dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
                (setq ln (sqrt (+ (* dx dx) (* dy dy))))
                (if (> ln 1e-12)
                  (progn
                    (setq q (list (+ mx (* off (/ (- dy) ln)))
                                  (+ my (* off (/ dx ln)))
                                  0.0))
                    (if (cp-ok q segs avoid gap)
                      (setq hit q)
                      (progn
                        (setq q (list (- mx (* off (/ (- dy) ln)))
                                      (- my (* off (/ dx ln)))
                                      0.0))
                        (if (cp-ok q segs avoid gap) (setq hit q))
                      )
                    )
                  )
                )
              )
            )
          )
          (if (null hit)
            (progn
              (setq ix 1)
              (while (and (null hit) (<= ix 6))
                (setq iy 1)
                (while (and (null hit) (<= iy 6))
                  (setq q (list (+ x0 (* (/ (float ix) 7.0) (- x1 x0)))
                                (+ y0 (* (/ (float iy) 7.0) (- y1 y0)))
                                0.0))
                  (if (cp-ok q segs avoid gap) (setq hit q))
                  (setq iy (1+ iy))
                )
                (setq ix (1+ ix))
              )
            )
          )
          hit
        )
      )
    )
  )
)

;; cp-lay-bad is T when lay is missing or its layer is frozen or locked.
(defun cp-lay-bad (lay / ltab f70)
  (setq ltab (if lay (tblsearch "LAYER" lay) nil))
  (setq f70 (if ltab (cdr (assoc 70 ltab)) nil))
  (or (null ltab) (not (numberp f70))
      (/= 0 (logand 1 f70)) (/= 0 (logand 4 f70)))
)

;; cp-lay creates the named layer if needed and returns it, or nil when it is still missing.
;; An existing layer is reused as it is; a new material layer gets its own ACI.
(defun cp-lay (name aci)
  (if (null (tblsearch "LAYER" name))
    (entmake (list (cons 0 "LAYER")
                   (cons 100 "AcDbSymbolTableRecord")
                   (cons 100 "AcDbLayerTableRecord")
                   (cons 2 name)
                   (cons 70 0)
                   (cons 62 aci)
                   (cons 6 "Continuous")))
  )
  (if (tblsearch "LAYER" name) name nil)
)

(defun cp-ss-ents (ss / i out)
  (setq out nil i 0)
  (while (and ss (< i (sslength ss)))
    (setq out (cons (ssname ss i) out))
    (setq i (1+ i))
  )
  out
)

(defun cp-has-en (en lst / a hit)
  (setq hit nil)
  (foreach a lst
    (if (eq en a) (setq hit T))
  )
  hit
)

(defun cp-cen (it)
  (list (/ (+ (nth 1 it) (nth 3 it)) 2.0)
        (/ (+ (nth 2 it) (nth 4 it)) 2.0)
        0.0)
)

(defun cp-near (pt marks / best d a)
  (setq best nil)
  (foreach a marks
    (setq d (distance (list (car pt) (cadr pt))
                      (list (car (cdr a)) (cadr (cdr a)))))
    (if (or (null best) (< d (car best)))
      (setq best (list d (car a)))
    )
  )
  (if best (cadr best) nil)
)

(defun cp-both (marks / a z o)
  (setq z nil o nil)
  (foreach a marks
    (if (= (car a) 0) (setq z T))
    (if (= (car a) 1) (setq o T))
  )
  (and z o)
)

(defun cp-local-marks (cell tcpick ldxp / it en m)
  (setq m nil)
  (foreach it cell
    (setq en (car it))
    (cond
      ((cp-has-en en tcpick) (setq m (cons (cons 0 (cp-cen it)) m)))
      ((cp-has-en en ldxp) (setq m (cons (cons 1 (cp-cen it)) m)))
    )
  )
  m
)

(defun cp-map-marks (marks src dst / a out)
  (setq out nil)
  (foreach a marks
    (setq out (cons (cons (car a) (bc-map (cdr a) src dst)) out))
  )
  out
)

(defun cp-role (it tcpick ldxp marks / en)
  (setq en (car it))
  (cond
    ((cp-has-en en tcpick) 0)
    ((cp-has-en en ldxp) 1)
    (T (cp-near (cp-cen it) marks))
  )
)

(defun cp-ent-lays (edges / it ed lay out)
  (setq out nil)
  (foreach it edges
    (setq ed (h566-read (car it) '(8)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (if (and lay (/= lay "") (not (bc-lay-has lay out)))
      (setq out (cons lay out))
    )
  )
  out
)

(defun cp-xy (p)
  (if (and (listp p) (numberp (car p)) (numberp (cadr p)))
    (list (car p) (cadr p))
    nil
  )
)

(defun cp-ends (segs / ends sa)
  (setq ends nil)
  (foreach sa segs
    (setq ends (cons (car sa) (cons (cadr sa) ends)))
  )
  ends
)

(defun cp-near-n (p ends tol / o n)
  (setq n 0)
  (foreach o ends
    (if (<= (distance (cp-xy p) (cp-xy o)) tol) (setq n (1+ n)))
  )
  n
)

(defun cp-free (ends tol / e free)
  (setq free nil)
  (foreach e ends
    (if (= (cp-near-n e ends tol) 1) (setq free (cons e free)))
  )
  free
)

(defun cp-drop (p lst / a out)
  (setq out nil)
  (foreach a lst
    (if (not (equal a p 1e-9)) (setq out (cons a out)))
  )
  (reverse out)
)

;; A gap up to the given length is closed so the inside test does not leak.
(defun cp-ring (segs gap / free a b best bd d segs2 guard n0)
  (setq segs2 segs)
  (setq free (cp-free (cp-ends segs) 1e-4))
  (setq guard 0)
  (while (and (>= (length free) 2) (< guard 40))
    (setq guard (1+ guard) n0 (length free))
    (setq a (car free) best nil bd nil)
    (foreach b (cdr free)
      (setq d (distance (cp-xy a) (cp-xy b)))
      (if (and (<= d gap) (or (null bd) (< d bd)))
        (setq bd d best b)
      )
    )
    (if (null best)
      (setq free (cdr free))
      (progn
        (if (>= bd 1e-6) (setq segs2 (cons (list a best) segs2)))
        (setq free (cp-drop a (cp-drop best free)))
        (if (>= (length free) n0) (setq free (cdr free)))
      )
    )
  )
  segs2
)

(defun cp-end-near (a b pad / pa pb qa qb hit)
  (setq hit nil)
  (foreach pa a
    (foreach pb b
      (setq qa (cp-xy pa) qb (cp-xy pb))
      (if (and qa qb (<= (distance qa qb) pad)) (setq hit T))
    )
  )
  hit
)

(defun cp-endpts (it)
  (list (cadr it) (caddr it))
)

(defun cp-part-touch (g it pad / e hit)
  (setq hit nil)
  (foreach e g
    (if (cp-end-near (cp-endpts e) (cp-endpts it) pad) (setq hit T))
  )
  hit
)

;; Curves in one piece meet end to end. A gap above half a unit starts another piece.
(defun cp-join (parts pad / groups g it hit rest)
  (setq groups nil)
  (foreach it parts
    (setq hit nil rest nil)
    (foreach g groups
      (if (cp-part-touch g it pad)
        (setq hit (append hit g))
        (setq rest (cons g rest))
      )
    )
    (setq groups (cons (cons it hit) rest))
  )
  groups
)

(defun cp-ent-ends (it / segs tail)
  (setq segs (cp-curve-segs (car it)))
  (if segs
    (progn
      (setq tail (nth (1- (length segs)) segs))
      (list (car (car segs)) (cadr tail))
    )
    (list nil nil)
  )
)

(defun cp-group-items (groups / g p one out)
  (setq out nil)
  (foreach g groups
    (setq one nil)
    (foreach p g
      (setq one (cons (car p) one))
    )
    (setq out (cons one out))
  )
  out
)

(defun cp-groups (items pad / parts it)
  (setq parts nil)
  (foreach it items
    (setq parts (cons (cons it (cp-ent-ends it)) parts))
  )
  (cp-group-items (cp-join parts pad))
)

(defun cp-box-of (segs / x0 y0 x1 y1 sa p)
  (setq p (car (car segs)))
  (setq x0 (car p) y0 (cadr p) x1 x0 y1 y0)
  (foreach sa segs
    (foreach p sa
      (if (< (car p) x0) (setq x0 (car p)))
      (if (> (car p) x1) (setq x1 (car p)))
      (if (< (cadr p) y0) (setq y0 (cadr p)))
      (if (> (cadr p) y1) (setq y1 (cadr p)))
    )
  )
  (list x0 y0 x1 y1)
)

(defun cp-diag (segs / b)
  (if (null segs)
    0.0
    (progn
      (setq b (cp-box-of segs))
      (max 0.01 (distance (list (car b) (cadr b)) (list (caddr b) (cadddr b))))
    )
  )
)

(defun cp-center (segs / b)
  (setq b (cp-box-of segs))
  (list (/ (+ (car b) (caddr b)) 2.0) (/ (+ (cadr b) (cadddr b)) 2.0) 0.0)
)

(defun cp-curve-len (g / b L)
  (setq b (vl-catch-all-apply 'vlax-curve-getEndParam (list g)))
  (if (or (vl-catch-all-error-p b) (not (numberp b)))
    nil
    (progn
      (setq L (vl-catch-all-apply 'vlax-curve-getDistAtParam (list g b)))
      (if (or (vl-catch-all-error-p L) (not (numberp L))) nil L)
    )
  )
)

(defun cp-at-dist (g d / p)
  (setq p (vl-catch-all-apply 'vlax-curve-getPointAtDist (list g d)))
  (if (or (vl-catch-all-error-p p) (not (listp p))) nil p)
)

(defun cp-side (g lo hi ring mode / mid p i)
  (setq i 0)
  (while (and (< i 8) (> (- hi lo) 0.02))
    (setq mid (/ (+ lo hi) 2.0))
    (setq p (cp-at-dist g mid))
    (cond
      ((= mode 0)
        (if (and p (cp-inside p ring)) (setq hi mid) (setq lo mid)))
      (T
        (if (and p (cp-inside p ring)) (setq lo mid) (setq hi mid)))
    )
    (setq i (1+ i))
  )
  (if (= mode 0) lo hi)
)

(defun cp-bracket (dists dp / d lo hi on)
  (setq lo nil hi nil on nil)
  (foreach d dists
    (if (<= (abs (- d dp)) 1e-6) (setq on T))
    (if (and (< d (- dp 1e-6)) (or (null lo) (> d lo))) (setq lo d))
    (if (and (> d (+ dp 1e-6)) (or (null hi) (< d hi))) (setq hi d))
  )
  (if (and (not on) lo hi (> (- hi lo) 0.02)) (list lo hi) nil)
)

(defun cp-push-dist (g pt tol out / snap d qa qb)
  (setq snap (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list g pt)))
  (setq qa (cp-xy pt))
  (setq qb (if (and (not (vl-catch-all-error-p snap)) (listp snap)) (cp-xy snap) nil))
  (if (and qa qb (<= (distance qa qb) tol))
    (progn
      (setq d (vl-catch-all-apply 'vlax-curve-getDistAtPoint (list g snap)))
      (if (and (not (vl-catch-all-error-p d)) (numberp d)) (cons d out) out)
    )
    out
  )
)

(defun cp-pad-box (box pad)
  (list (list (- (car (car box)) pad) (- (cadr (car box)) pad))
        (list (+ (car (cadr box)) pad) (+ (cadr (cadr box)) pad)))
)

(defun cp-on-curve (g p / s)
  (setq s (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list g p)))
  (if (and (not (vl-catch-all-error-p s)) (listp s) (cp-xy s))
    s
    p
  )
)

;; ponytail: expand a true distance circle over cached closest points, not a screen selection.
(defun cp-circle-nearest (records pt radius / r rec d best bestd)
  (setq best nil bestd nil)
  (if (and (cp-xy pt) (numberp radius) (> radius 0.0))
    (progn
      (setq r (min 0.25 radius))
      (while (and (null best) (<= r radius))
        (foreach rec records
          (if (and (car rec) (cp-xy (cadr rec)))
            (progn
              (setq d (distance (cp-xy pt) (cp-xy (cadr rec))))
              (if (and (<= d r) (or (null bestd) (< d bestd)))
                (setq best rec bestd d)
              )
            )
          )
        )
        (if (null best)
          (setq r (if (>= r radius) (+ radius 1.0) (min radius (* 2.0 r))))
        )
      )
    )
  )
  (if best (list (car best) (cadr best) bestd r) nil)
)

(defun cp-in-grp (en grp / it hit)
  (setq hit nil)
  (foreach it grp
    (if (eq en (car it)) (setq hit T))
  )
  hit
)

(defun cp-seeds (segs avoid / x0 y0 x1 y1 sa p cx cy diag gap q ix iy out)
  (if (null segs)
    nil
    (progn
      (setq p (car (car segs)))
      (setq x0 (car p) y0 (cadr p) x1 x0 y1 y0)
      (foreach sa segs
        (foreach p sa
          (if (< (car p) x0) (setq x0 (car p)))
          (if (> (car p) x1) (setq x1 (car p)))
          (if (< (cadr p) y0) (setq y0 (cadr p)))
          (if (> (cadr p) y1) (setq y1 (cadr p)))
        )
      )
      (setq cx (/ (+ x0 x1) 2.0) cy (/ (+ y0 y1) 2.0))
      (setq diag (distance (list x0 y0) (list x1 y1)))
      (setq gap (max 0.01 (* 0.001 diag)))
      (setq out nil)
      (setq q (list cx cy 0.0))
      (if (cp-ok q segs avoid gap) (setq out (cons q out)))
      (setq ix 1)
      (while (<= ix 6)
        (setq iy 1)
        (while (<= iy 6)
          (if (< (length out) 16)
            (progn
              (setq q (list (+ x0 (* (/ (float ix) 7.0) (- x1 x0)))
                            (+ y0 (* (/ (float iy) 7.0) (- y1 y0)))
                            0.0))
              (if (cp-ok q segs avoid gap) (setq out (cons q out)))
            )
          )
          (setq iy (1+ iy))
        )
        (setq ix (1+ ix))
      )
      out
    )
  )
)

;; ponytail: test the exact pick against the boundary objects, not a tiny screen window.
(defun cp-free-pt (pt tol bset / i en snap free)
  (setq tol (max 1e-6 tol) i 0 free (if (and (cp-xy pt) bset (> (sslength bset) 0)) T nil))
  (while (and free (< i (sslength bset)))
    (setq en (ssname bset i))
    (setq snap (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list en pt)))
    (if (or (vl-catch-all-error-p snap) (not (cp-xy snap))
            (<= (distance (cp-xy pt) (cp-xy snap)) tol))
      (setq free nil)
    )
    (setq i (1+ i))
  )
  free
)

;; A filled diagnostic dot, not a curve or an H566REG registration marker.
(defun cp-bo-dot (pt half / x y)
  (if (and (cp-xy pt) (numberp half) (> half 0.0)
           (cp-lay "H566_DIEMBO" 2)
           (not (cp-lay-bad "H566_DIEMBO")) (cp-lay-visible-p "H566_DIEMBO"))
    (progn
      (setq x (car pt) y (cadr pt))
      (entmake (list (cons 0 "SOLID") (cons 8 "H566_DIEMBO") (cons 62 2)
                    (cons 10 (list (- x half) (- y half) 0.0))
                    (cons 11 (list (+ x half) (- y half) 0.0))
                    (cons 12 (list (- x half) (+ y half) 0.0))
                    (cons 13 (list (+ x half) (+ y half) 0.0))))
    )
  )
)

(defun cp-bo-set (walls / bset it)
  (setq bset (ssadd))
  (foreach it walls
    (if (h566-live-p (car it)) (ssadd (car it) bset))
  )
  bset
)

;; Only the U box center is a seed. A guessed ring cannot replace it.
(defun cp-bo-seeds (pt cbox zone)
  (if (and (cp-xy pt) (bc-in pt cbox) (bc-in pt zone)) (list pt) nil)
)

;; cp-esc cancels at most one owned leftover command, synchronously.
;; It never queues SendCommand: a still-busy host is a reported failure.
(defun cp-esc ()
  (if (= (getvar "CMDACTIVE") 0)
    T
    (progn
      (vl-catch-all-apply 'command nil)
      (= (getvar "CMDACTIVE") 0)
    )
  )
)

;; cp-bo-try runs one complete noninteractive -BOUNDARY request against the
;; already computed local wall set. An empty set, a busy host or a missing
;; command-s never starts a command, and a failure is not retried with the
;; whole drawing. Native acceptance of this token stream is unverified offline.
(defun cp-bo-try (pt bset outlay / last n nxt ed2 ok)
  (setvar "OSMODE" 0)
  (setq last (entlast) ok nil)
  (if (or (null bset) (<= (sslength bset) 0)
          (/= (getvar "CMDACTIVE") 0)
          (not (member "COMMAND-S" (atoms-family 1))))
    nil
    (progn
      ;; Trace only: these markers cannot interrupt the native command.
      (cp-stage "gọi -BOUNDARY")
      ;; Advanced / Boundary set / New, the exact selection set, then back to
      ;; the internal point. International option tokens only; one call.
      (setq ok (cp-cmd (list "_.-BOUNDARY" "_A" "_B" "_N" bset "" "" (trans pt 0 1) "")))
      (cp-stage "-BOUNDARY trả điều khiển")
      (cp-stage (strcat "sau bo CMDACTIVE=" (itoa (getvar "CMDACTIVE"))))
      (cond
        ( (= (getvar "CMDACTIVE") 0)
          (if ok
            (progn
              (cp-stage "đếm nét sau bo")
              (setq n (bc-count last))
              (cp-stage (strcat "đếm nét mới " (itoa n)))
              (if (equal outlay "566_LOPDAP")
                (if (vl-catch-all-error-p
                      (vl-catch-all-apply 'cp-dap-audit-result (list pt last)))
                  (princ "\n[DAP-AUDIT v1] output unavailable; count/retag unchanged, NOT a verified contour.")))
              (if (> n 0)
                (progn
                  (foreach nxt (h566-tail last)
                    (h566-retag nxt outlay))
                  (cp-stage "gán layer xong")
                )
              )
              n )
            ;; A failed request may still have appended objects: inspect only
            ;; once idle, and report a negative count rather than a made outline.
            (progn
              (cp-stage "đếm phần bo đã hủy")
              (setq n (bc-count last))
              (if (> n 0) (- 0 n))
            )
          ) )
        ( T
          (cp-stage "lệnh bo còn hoạt động; dừng đọc entity")
          nil
        )
      )
    )
  )
)

(defun cp-bo-one (pt bset outlay / n)
  (setq n 0)
  (if (and (cp-xy pt) bset (> (sslength bset) 0) (= (getvar "CMDACTIVE") 0))
    (progn
      (cp-stage "kiểm tra điểm bo")
      (if (cp-free-pt pt 1e-6 bset)
        (setq n (cp-bo-try pt bset outlay))
        (princ "\nĐiểm bo nằm trên nét hoặc không kiểm tra được. Giữ nguyên điểm, không dò vùng khác.")
      )
    )
  )
  n
)

(setq *cp-in-err* nil)

(defun cp-cmd (args / verb doc mark)
  (setvar "OSMODE" 0)
  ;; The UNDO command prints its settings line and waits. Marks do not.
  (setq verb (if (and args (= (type (car args)) 'STR)) (strcase (car args)) ""))
  (cond
    ((or (= verb "_.UNDO") (= verb "UNDO"))
      (vl-load-com)
      (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)))
      (setq mark (strcase (if (cadr args) (cadr args) "")))
      (not (vl-catch-all-error-p
        (vl-catch-all-apply
          (if (or (= mark "_BEGIN") (= mark "BEGIN") (= mark "_BE") (= mark "BE"))
            'vla-StartUndoMark
            'vla-EndUndoMark)
          (list doc)))))
    ((and (not *cp-in-err*) (or (= verb "_.U") (= verb "U")))
      (command "_.U")
      (= (getvar "CMDACTIVE") 0))
    ((member "COMMAND-S" (atoms-family 1))
      (not (vl-catch-all-error-p (vl-catch-all-apply 'command-s args))))
    (T nil)
  )
)

(defun cp-zoom-box (box / x0 y0 x1 y1 m)
  (if (and box (numberp (car box)) (= (getvar "CMDACTIVE") 0))
    (progn
      (setq x0 (car box) y0 (cadr box) x1 (caddr box) y1 (cadddr box))
      (setq m (max 0.5 (* 0.05 (max (abs (- x1 x0)) (abs (- y1 y0))))))
      (setvar "OSMODE" 0)
      ;; Bounding boxes are WCS; command points use the current UCS.
      (command "_.ZOOM" "_W"
               (trans (list (- x0 m) (- y0 m) 0.0) 0 1)
               (trans (list (+ x1 m) (+ y1 m) 0.0) 0 1))
      (if (/= (getvar "CMDACTIVE") 0) (cp-esc))
      (= (getvar "CMDACTIVE") 0)
    )
  )
)

(defun cp-flat (win)
  (if (and win (listp (car win)))
    (list (car (car win)) (cadr (car win)) (car (cadr win)) (cadr (cadr win)))
    win
  )
)

(defun cp-in-win (pts win / out p)
  (setq out nil)
  (foreach p pts
    (if (and p (bc-in p win)) (setq out (cons p out)))
  )
  (reverse out)
)

(defun cp-clip (flat win / x0 y0 x1 y1 wx0 wy0 wx1 wy1)
  (if (or (null flat) (null win) (not (numberp (car flat))) (not (numberp (car win))))
    flat
    (progn
      (setq wx0 (min (car win) (caddr win)) wy0 (min (cadr win) (cadddr win)))
      (setq wx1 (max (car win) (caddr win)) wy1 (max (cadr win) (cadddr win)))
      (setq x0 (max (min (car flat) (caddr flat)) wx0))
      (setq y0 (max (min (cadr flat) (cadddr flat)) wy0))
      (setq x1 (min (max (car flat) (caddr flat)) wx1))
      (setq y1 (min (max (cadr flat) (cadddr flat)) wy1))
      (if (or (>= x0 x1) (>= y0 y1)) nil (list x0 y0 x1 y1))
    )
  )
)

(defun cp-item-box (items / it x0 y0 x1 y1)
  (setq x0 nil)
  (foreach it items
    (if (and it (numberp (nth 1 it)) (numberp (nth 2 it)) (numberp (nth 3 it)) (numberp (nth 4 it)))
      (if (null x0)
        (setq x0 (nth 1 it) y0 (nth 2 it) x1 (nth 3 it) y1 (nth 4 it))
        (progn
          (if (< (nth 1 it) x0) (setq x0 (nth 1 it)))
          (if (< (nth 2 it) y0) (setq y0 (nth 2 it)))
          (if (> (nth 3 it) x1) (setq x1 (nth 3 it)))
          (if (> (nth 4 it) y1) (setq y1 (nth 4 it)))
        )
      )
    )
  )
  (if x0 (list x0 y0 x1 y1) nil)
)

(defun cp-union-flat (a b)
  (if (null a)
    b
    (if (null b)
      a
      (list (min (car a) (car b))
            (min (cadr a) (cadr b))
            (max (caddr a) (caddr b))
            (max (cadddr a) (cadddr b)))
    )
  )
)

;; cp-zoom-pt fits every picked wall's extent, plus the seed, so each traced
;; corner stays visible. It never tightens the view beyond that fit.
(defun cp-zoom-pt (pt far cell grp / b px py r ok)
  (setq b (cp-item-box grp))
  (if (and pt (cp-xy pt))
    (progn
      (setq px (car (cp-xy pt)) py (cadr (cp-xy pt)))
      (setq r (max 0.5 (if (numberp far) far 0.5)))
      (setq b (cp-union-flat b (list (- px r) (- py r) (+ px r) (+ py r))))
    )
  )
  (if b
    (progn
      (setq ok (cp-zoom-box (cp-clip b (cp-flat (bc-grow cell 1.0)))))
      ok
    )
  )
)

(defun cp-at-pick (seeds pt far / out s lim)
  (setq lim (* 1.05 (if (numberp far) far 1.0)) out nil)
  (foreach s seeds
    (if (and s (cp-xy s) (cp-xy pt) (<= (distance (cp-xy s) (cp-xy pt)) lim))
      (setq out (cons s out))
    )
  )
  (reverse out)
)

(defun cp-zoom-back ()
  (if (= (getvar "CMDACTIVE") 0)
    (cp-cmd (list "_.ZOOM" "_P"))
  )
)

;; cp-view-get snapshots the run's opening view once. VIEWCTR is a UCS point
;; (AutoCAD system-variable reference), so convert UCS to WCS now: a DCS frame
;; moves as the view pans and must never enter the snapshot. Keep the absolute
;; height for ZOOM Center later. Nil leaves the legacy previous-view path in charge.
(defun cp-view-get (/ act size mode ctr tm cv cen)
  (if (and (numberp (setq act (vl-catch-all-apply 'getvar (list "CMDACTIVE"))))
           (= 0 act)
           (numberp (setq size (vl-catch-all-apply 'getvar (list "VIEWSIZE"))))
           (> size 0.0)
           (numberp (setq mode (vl-catch-all-apply 'getvar (list "VIEWMODE"))))
           (= 0 (logand 1 mode))
           (numberp (setq tm (vl-catch-all-apply 'getvar (list "TILEMODE"))))
           (numberp (setq cv (vl-catch-all-apply 'getvar (list "CVPORT"))))
           (listp (setq ctr (vl-catch-all-apply 'getvar (list "VIEWCTR"))))
           (numberp (car ctr))
           (numberp (cadr ctr))
           (or (= (length ctr) 2)
               (and (= (length ctr) 3) (numberp (caddr ctr)))))
    (progn
      (setq cen (vl-catch-all-apply 'trans
                  (list (list (car ctr) (cadr ctr)
                              (if (numberp (caddr ctr)) (caddr ctr) 0.0))
                        1 0)))
      (if (and (listp cen) (numberp (car cen)) (numberp (cadr cen))
               (numberp (caddr cen)))
        (list cen size tm cv))
    )
  )
)

;; cp-view-put restores that snapshot once with ZOOM Center in the current UCS.
;; It refuses a busy command or another viewport and returns nil when unconfirmed.
(defun cp-view-put (snap / ctr size tm cv cen got cur)
  (if (and (listp snap) (= (length snap) 4)
           (listp (setq ctr (car snap))) (= (length ctr) 3)
           (numberp (car ctr)) (numberp (cadr ctr)) (numberp (caddr ctr))
           (numberp (setq size (nth 1 snap))) (> size 0.0)
           (numberp (setq tm (nth 2 snap)))
           (numberp (setq cv (nth 3 snap)))
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "CMDACTIVE"))))
           (= 0 cur)
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "TILEMODE"))))
           (= tm cur)
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "CVPORT"))))
           (= cv cur))
    (progn
      (setq cen (vl-catch-all-apply 'trans (list ctr 0 1)))
      (setq got (if (and (listp cen) (numberp (car cen)) (numberp (cadr cen))
                         (numberp (caddr cen)))
                  (vl-catch-all-apply 'cp-cmd
                    (list (list "_.ZOOM" "_C" cen size)))
                  nil))
      (and got
           (not (vl-catch-all-error-p got))
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "CMDACTIVE"))))
           (= 0 cur))
    )
  )
)

;; cp-stage prints the phase so a stalled manual run names the last reached stage.
;; It never interrupts a native call; it only writes one line to the command log.
(defun cp-stage (lab)
  (princ (strcat "\nCPDG: " lab))
  (princ)
)

;; ponytail: box center from cp-cen. A flat or thin box is not a U. Not the mean of the vertices.
(defun cp-u-pt (it / mnx mny mxx mxy)
  (if (and (listp it)
           (setq mnx (nth 1 it) mny (nth 2 it) mxx (nth 3 it) mxy (nth 4 it))
           (numberp mnx) (numberp mny) (numberp mxx) (numberp mxy)
           (> (abs (- mxx mnx)) 1e-6)
           (> (abs (- mxy mny)) 1e-6))
    (cp-cen it)
    nil
  )
)

;; cp-u-span is T only for four or more native vertex records, that is three or more
;; segments on an open polyline. A LINE and a shorter open polyline are not a U.
(defun cp-u-span (vs)
  (>= (length vs) 4)
)

(defun cp-gui-demo (/ recs)
  (setq recs (list (list "LDX" 0.0 0.0 4.0 3.0)
                   (list "LDX" 100.0 0.0 104.0 3.0)
                   (list "TC" 0.0 10.0 4.0 13.0)
                   (list "TIM" 0.0 20.0 4.0 23.0)
                   (list "LDX" 0.0 30.0 4.0 30.0)))
  (if (or (/= (cp-gui-join nil) "")
          (/= (cp-gui-join (list "A")) "A")
          (/= (cp-gui-join (list "A" "B")) "A,B")
          (not (equal (cp-role-pts recs "LDX")
                      (list (list 2.0 1.5 0.0) (list 102.0 1.5 0.0))))
          (not (equal (cp-role-pts recs "ldx")
                      (list (list 2.0 1.5 0.0) (list 102.0 1.5 0.0))))
          (not (equal (cp-role-pts recs "TC") (list (list 2.0 11.5 0.0))))
          (not (equal (cp-role-pts recs "other") nil))
          (not (null (cp-u-span (list 1 2))))
          (not (null (cp-u-span (list 1 2 3))))
          (not (cp-u-span (list 1 2 3 4)))
          (not (cp-u-span (list 1 2 3 4 5)))
          (not (null (cp-gui-names (list "LDX" 1.0))))
          (not (equal (cp-gui-names (list "LDX" "TC")) (list "LDX" "TC"))))
    (princ "\ncp-gui-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cp-gui-demo nil))
  (princ "\ncp-gui-demo failed")
)

;; cp-role-items keeps open U polylines on exactly one role's layers, centered inside box.
;; recs is bc-records for one role; a nil layer list must never reach a gather.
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
(defun c:H566DONGTK (/ olderr osmd cmdch uopen p1 p2 zone recs n done made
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
(defun cp-dap-items (lays recs closep / out it ed lay)
  (setq out nil)
  (foreach it recs
    (setq ed (if it (h566-read (car it) '(0 8)) nil))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (if (and ed lay (bc-lay-has lay lays)
             (member (cdr (assoc 0 ed)) (list "LINE" "LWPOLYLINE" "POLYLINE"))
             (or closep (not (tb-closed-p (car it))))
             (cp-source-visible-p (car it))
             (if closep (kg-segs (car it)) (tb-segs (car it))))
      (setq out (cons it out))
    )
  )
  (reverse out)
)

;; cp-dap-bottom-recs prepares the read-only Đáy đắp pool. A visible locked layer
;; is readable (cp-lay-visible-p), so the BOUNDARY wall rule cp-wall-drop, which
;; refuses locked layers, must not decide what a bottom is. Result layers and
;; H566_BO can never be a bottom; layer list, type, open/closed, straight-edge,
;; region and space gates stay in cp-dap-items and cp-dap-bottom-hit.
(defun cp-dap-bottom-recs (recs / out it ed lay)
  (setq out nil)
  (foreach it recs
    (setq ed (if it (h566-read (car it) '(8)) nil))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (if (and lay
             (not (bc-lay-has lay (list "H566_BO" "566_CPDG" "566_CPDG_LDXKC"
                                        "566_CPDG_TC" "566_CPDG_OFF"
                                        "566_K98_LDXKC" "566_K98_TC"
                                        "566_LOPDAP"))))
      (setq out (cons it out))
    )
  )
  (reverse out)
)

;; Project the box centre vertically onto this Taluy only. Reuse the nearest
;; ray hit in each direction; equally near distinct hits are ambiguous.
(defun cp-dap-hit (it / pt pairs up down sa bad)
  (setq pt (list (bc-mid it 0) (bc-mid it 1) 0.0)
        pairs (cp-seg-pairs (list it)))
  ;; An overlapping vertical segment has no unique intersection.
  (foreach sa pairs
    (if (and (equal (car (cadr sa)) (car pt) 1e-6)
             (equal (car (caddr sa)) (car pt) 1e-6))
      (setq bad T)))
  (if (not bad)
    (progn
      ;; A centre already on a nonvertical segment is itself an intersection.
      (setq up (cp-ray-at pt (/ pi 2.0) pairs -1e-9)
            down (cp-ray-at pt (* -0.5 pi) pairs -1e-9))
      (cond
        ((and up down (equal (cadr up) (cadr down) 1e-6) (> (cadr up) 1e-6)) nil)
        ((and up (or (null down) (< (cadr up) (cadr down))))
          (list (car pt) (+ (cadr pt) (cadr up)) 0.0))
        (down (list (car pt) (- (cadr pt) (cadr down)) 0.0))
      )
    )
  )
)

;; cp-dap-bottom-hit is the nearest real bottom edge straight below the
;; unshifted Taluy intersection, in the Taluy's own station bucket and drawing
;; space. A bbox or an approximated arc is never evidence. An edge lying on the
;; ray is a hit at distance 0, which the seed gate then refuses as no room.
;; The fourth element is the record that edge belongs to: the job keeps it so
;; its own bottom can never be dropped from the native wall set.
(defun cp-dap-bottom-hit (it pt recs / pairs ray bot s x1 y1 x2 y2 d dv brec)
  (setq pairs nil)
  (foreach bot recs
    (if (cp-reg-same-space (car it) (car bot))
      (foreach s (kg-segs (car bot))
        (setq pairs (cons (cons bot s) pairs))
      )
    )
  )
  (if pairs
    (progn
      (setq ray (cp-ray-at pt (* -0.5 pi) pairs -1e-9))
      (if ray (setq d (cadr ray) brec (car ray)))
      ;; A bottom edge on the ray is a hit at distance 0, not a parallel miss.
      (foreach bot pairs
        (setq s (cdr bot)
              x1 (car (car s)) y1 (cadr (car s))
              x2 (car (cadr s)) y2 (cadr (cadr s)))
        (if (and (equal x1 (car pt) 1e-6) (equal x2 (car pt) 1e-6))
          (progn
            (setq dv (cond
                       ( (and (<= (min y1 y2) (+ (cadr pt) 1e-6))
                              (>= (max y1 y2) (- (cadr pt) 1e-6))) 0.0 )
                       ( (< (max y1 y2) (cadr pt)) (- (cadr pt) (max y1 y2)) )))
            (if (and dv (or (null d) (< dv d))) (setq d dv brec (car bot)))
          )
        )
      )
      (if d (list (car pt) (- (cadr pt) d) 0.0 brec))
    )
  )
)

;; Ownership includes the registered marker's drawing space, not only XY.
(defun cp-dap-owner-p (it cen rows / hit row)
  (foreach row rows
    (if (and (equal (car row) cen 1e-6)
             (cp-reg-same-space (car it) (cp-reg-tdot (cadr row))))
      (setq hit T)))
  hit)

;; Entity boxes may touch a station even when the actual hit is outside it.
(defun cp-dap-point-p (pt cen rad / w1 w2)
  (and (<= (distance (cp-reg-xy pt) cen) rad)
       (or (not *GUI-FROM*)
           (and *GUI-WIN*
                (progn
                  (setq w1 (trans (car *GUI-WIN*) 1 0)
                        w2 (trans (cadr *GUI-WIN*) 1 0))
                  (cp-reg-pt-in pt
                    (min (car w1) (car w2)) (min (cadr w1) (cadr w2))
                    (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))))))

;; cp-dap-tag names one Taluy on a rejection line: handle, layer and the exact
;; box centre the projection used. It is one entity read and never scans,
;; computes geometry or changes the drawing.
(defun cp-dap-tag (it / ed)
  (setq ed (if it (h566-read (car it) '(5 8)) nil))
  (strcat (if ed (cdr (assoc 5 ed)) "?")
          " [" (if ed (cdr (assoc 8 ed)) "?") "]"
          " tâm=(" (rtos (bc-mid it 0) 2 3) "," (rtos (bc-mid it 1) 2 3) ")")
)

;; A job needs a real bottom in its own station bucket: the ray straight down
;; from the unshifted Taluy intersection must meet the nearest bottom edge.
;; The seed is halfway between those two hits. Bottom and Taluy must share the
;; live drawing space. A miss skips that Taluy only; bucket ownership refusal
;; stays global. Every rejection names the Taluy and the numbers that decided
;; it, so a native log can identify the source without a second scan.
(defun cp-dap-jobs (items bottoms cens rad rows / jobs b bot it seed hit tag)
  (setq jobs nil *CP-K98-WHY* nil)
  (foreach b (cp-k98-buckets (append items bottoms) cens rad rows)
    (if (null *CP-K98-WHY*)
      (progn
        (setq bot nil)
        (foreach it (cddr b)
          (if (cp-k98-has it bottoms) (setq bot (cons it bot)))
        )
        (foreach it (cddr b)
          (if (cp-k98-has it items)
            (progn
              (setq seed (cp-dap-hit it)
                    tag (strcat (cp-dap-tag it)
                                " tim=(" (rtos (car (car b)) 2 6) ","
                                (rtos (cadr (car b)) 2 6) ")"
                                " (" (itoa (length bot)) " đáy cùng vùng)"))
              (if seed
                (setq tag (strcat tag " giao=(" (rtos (car seed) 2 6) ","
                                  (rtos (cadr seed) 2 6) ")")))
              (cond
                ((null seed)
                  (princ (strcat "\nBỏ qua Taluy " tag
                                 " không có giao điểm đứng duy nhất (thieu-day-dap), tiếp tục mặt cắt khác.")))
                ((and rows (not (cp-dap-owner-p it (car b) rows)))
                  (princ (strcat "\nBỏ qua Taluy " tag
                                 " khác không gian với tim đã đăng ký ("
                                 (rtos (car (car b)) 2 3) "," (rtos (cadr (car b)) 2 3) ").")))
                ((not (cp-dap-point-p seed (car b) rad))
                  (princ (strcat "\nBỏ qua giao Taluy " tag " tại ("
                                 (rtos (car seed) 2 3) "," (rtos (cadr seed) 2 3)
                                 ") ngoài vùng mặt cắt đã chọn.")))
                ((>= (cadr seed) (cadr (car b)))
                  (princ (strcat "\nBỏ qua Taluy " tag " có giao điểm "
                                 (rtos (cadr seed) 2 3)
                                 " không thấp hơn tim tuyến đã đăng ký "
                                 (rtos (cadr (car b)) 2 3) ".")))
                ((null (setq hit (cp-dap-bottom-hit it seed bot)))
                  (princ (strcat "\nBỏ qua Taluy " tag
                                 " không có Đáy đắp thẳng dưới giao điểm "
                                 "(thieu-day-dap), tiếp tục mặt cắt khác.")))
                ((not (cp-dap-point-p hit (car b) rad))
                  (princ (strcat "\nBỏ qua giao Đáy đắp ("
                                 (rtos (car hit) 2 3) "," (rtos (cadr hit) 2 3)
                                 ") của Taluy " tag " ngoài vùng mặt cắt đã chọn.")))
                ;; The midpoint needs more than 1e-6 clearance on each side.
                ((>= (cadr hit) (- (cadr seed) 2e-6))
                  (princ (strcat "\nBỏ qua Taluy " tag " có Đáy đắp "
                                 (rtos (cadr hit) 2 6)
                                 " trùng hoặc quá sát giao Taluy, không có khoảng hở an toàn, tiếp tục.")))
                (T
                  (setq seed (list (car seed) (/ (+ (cadr seed) (cadr hit)) 2.0) 0.0))
                  (princ (strcat "\nTaluy " tag " đáyY=" (rtos (cadr hit) 2 6)
                                 " đáy=" (cp-dap-tag (nth 3 hit))
                                 " seedY=" (rtos (cadr seed) 2 6) " (nửa khoảng hở)."))
                  (setq jobs (cons (list "566_LOPDAP" seed it (car b) (nth 3 hit)) jobs)))
              )
            )
          )
        )
      )
    )
  )
  (if *CP-K98-WHY* nil (reverse jobs))
)

(defun cp-seg-pairs (items / it sa s out)
  (setq out nil)
  (foreach it items
    (setq sa (cp-curve-segs (car it)))
    (if sa
      (foreach s sa (setq out (cons (cons it s) out)))
    )
  )
  out
)

(defun cp-ray-at (pt ang pairs min-d / dx dy best bd px py rec s a b x1 y1 x2 y2 sx sy den tt uu)
  (if (not (numberp min-d)) (setq min-d 1e-4))
  (setq dx (cos ang) dy (sin ang))
  (setq px (car pt) py (cadr pt) best nil bd nil)
  (foreach rec pairs
    (setq s (cdr rec) a (car s) b (cadr s))
    (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
    (setq sx (- x2 x1) sy (- y2 y1))
    (setq den (- (* dx sy) (* dy sx)))
    (if (> (abs den) 1e-12)
      (progn
        (setq tt (/ (- (* (- x1 px) sy) (* (- y1 py) sx)) den))
        (setq uu (/ (- (* (- x1 px) dy) (* (- y1 py) dx)) den))
        (if (and (> tt min-d) (>= uu -1e-6) (<= uu 1.000001)
                 (or (null bd) (< tt bd)))
          (setq bd tt best (car rec))
        )
      )
    )
  )
  (if best (list best bd) nil)
)

(defun cp-item-dist (it pt / s)
  (setq s (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list (car it) pt)))
  (if (and (not (vl-catch-all-error-p s)) (listp s) (cp-xy s) (cp-xy pt))
    (distance (cp-xy pt) (cp-xy s))
    nil
  )
)

;; ponytail: nearest hit only. A farther curve stays out unless the first boundary fails.
(defun cp-pocket (items pt / pairs k ang hit walls far)
  (if (or (null items) (null pt))
    nil
    (progn
      (setq pairs (cp-seg-pairs items))
      (setq walls nil far 0.0 k 0)
      (while (< k 24)
        (setq ang (* k (/ pi 12.0)))
        (setq hit (cp-ray-at pt ang pairs nil))
        (if hit
          (progn
            (if (> (cadr hit) far) (setq far (cadr hit)))
            (if (not (cp-in-grp (car (car hit)) walls))
              (setq walls (cons (car hit) walls))
            )
          )
        )
        (setq k (1+ k))
      )
      (if walls (list walls far) nil)
    )
  )
)

;; DAP keeps the ray pocket AND the job's actual Taluy/bottom. Peer bounds
;; must include those defining sources: a coincident short stair can win a ray
;; over the full bottom and cut off a real next shoulder/road link. Use one
;; fixed source box, never recursively grow it through peers or print frames.
;; Missing real closure still refuses; no cap, snapping or gap tolerance is added.
(defun cp-dap-pt (cell pt recs srcs / pkt ub out it r)
  (if (and cell pt (cp-xy pt) (setq pkt (cp-pocket cell pt)))
    (progn
      (setq out (car pkt))
      (foreach it srcs
        (if (and it (not (cp-in-grp (car it) out)))
          (setq out (cons it out))
        )
      )
      (setq ub (bc-union out))
      (foreach it recs
        (if (and it (bc-meet it ub) (not (cp-in-grp (car it) out)))
          (setq out (cons it out))
        )
      )
      (setq ub (bc-union out))
      (setq r (max 0.5 (distance (cp-xy pt) (car ub))
                       (distance (cp-xy pt) (cadr ub))))
      (list out r)
    )
  )
)

;; Read-only DAP diagnostics. Never use core OCS/XY vertices as native WCS proof.
(defun cp-dap-audit-xyz (p)
  (if (and (cp-xy p) (numberp (caddr p)))
    (strcat "(" (rtos (car p) 2 9) "," (rtos (cadr p) 2 9) "," (rtos (caddr p) 2 9) ")")
    "unavailable"))

;; Exact native WCS vertices for LINE/straight polyline diagnostics. An unreadable
;; sample makes the whole read unknown; never substitute core OCS/XY coordinates.
(defun cp-dap-audit-points (en / ed flags a b p pts bad)
  (setq ed (entget en) flags (cdr (assoc 70 ed)))
  (if (or (member (cdr (assoc 0 ed)) '("LINE" "LWPOLYLINE"))
          (and (= (cdr (assoc 0 ed)) "POLYLINE")
               (numberp flags) (= 0 (logand flags 118))))
    (progn
      (setq a (vl-catch-all-apply 'vlax-curve-getStartParam (list en))
            b (vl-catch-all-apply 'vlax-curve-getEndParam (list en)))
      (if (and (numberp a) (numberp b) (<= a b)
               (= a (fix a)) (= b (fix b)))
        (progn
          (while (and (not bad) (<= a b))
            (setq p (vl-catch-all-apply 'vlax-curve-getPointAtParam (list en a)))
            (if (and (not (vl-catch-all-error-p p)) (cp-xy p) (numberp (caddr p)))
              (setq pts (cons p pts))
              (setq bad T))
            (setq a (+ a 1.0)))
          (if (not bad) (reverse pts)))))))

;; Inspect only the request's new MAIN entities. A native island is an output
;; too; the unchanged count/retag does NOT establish a correct DAP contour.
;; ponytail: exact straight closed 2D-polyline XY projection only. Curves, fitted
;; polylines or incomplete native reads stay unknown, never eight-chord guesses.
(defun cp-dap-audit-result (pt from / news en ed flags verts pts segs p prev status text straight)
  (setq news (h566-tail from))
  (princ (strcat "\n[DAP-AUDIT v1] native-new=" (itoa (length news))
                 " count/retag=ALL; diagnostic only, NOT verified Taluy-following."))
  (foreach en news
    (setq ed (entget en) flags (cdr (assoc 70 ed)) verts nil pts nil
          segs nil prev nil status "unknown" text "" straight T)
    (if (and (member (cdr (assoc 0 ed)) '("LWPOLYLINE" "POLYLINE"))
             (numberp flags) (= 0 (logand flags 126)))
      (progn
        (setq verts (vl-catch-all-apply 'h566-polyverts (list en)))
        (if (and (not (vl-catch-all-error-p verts)) verts)
          (progn
            (setq pts (cp-dap-audit-points en))
            (foreach p pts
              (setq text (strcat text " " (cp-dap-audit-xyz p)))
              (if prev (setq segs (cons (list prev p) segs)))
              (setq prev p))
            (foreach p verts (if (/= (cadr p) 0.0) (setq straight nil)))
            ;; Native samples include the closing edge only when actually closed.
            (if (and straight (= 1 (logand flags 1)) (> (length verts) 2)
                     (= (length pts) (1+ (length verts)))
                     (equal (car pts) (car (reverse pts))))
              (setq status (cond ((cp-hit pt segs 1e-6) "on/near-edge")
                                 ((cp-inside pt segs) "inside") (T "outside"))))))))
    (princ (strcat "\n[DAP-AUDIT v1] output=" (cdr (assoc 5 ed))
                   " type=" (cdr (assoc 0 ed)) " layer-before=" (cdr (assoc 8 ed))
                   " meta=" (vl-prin1-to-string
                     (vl-remove nil (list (assoc 38 ed) (assoc 70 ed) (assoc 210 ed))))
                   " seed-XY=" status " vertices-WCS="
                   (if pts (strcat "(" text " )") "unavailable"))))
  (princ))

;; Native nearest-curve distances at the two real source ends, in the request
;; set AND the gathered source pool. No snapping, closing or gap tolerance.
;; ponytail: bbox lower bounds prune reads; this is not a closed-face validator.
(defun cp-dap-audit-end (label en pt bset recs / it other in dx dy lb q d best pool bad row r)
  (setq bad 0)
  (foreach it recs
    (setq other (car it) in (and bset (ssmemb other bset))
          dx (max 0.0 (- (nth 1 it) (car pt)) (- (car pt) (nth 3 it)))
          dy (max 0.0 (- (nth 2 it) (cadr pt)) (- (cadr pt) (nth 4 it)))
          lb (sqrt (+ (* dx dx) (* dy dy))))
    (if (and (not (equal en other))
             (or (null pool) (< lb (nth 2 pool))
                 (and in (or (null best) (< lb (nth 2 best)))))
             (cp-reg-same-space en other))
      (progn
        (setq q (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list other pt)))
        (if (and (not (vl-catch-all-error-p q)) (cp-xy q) (numberp (caddr q)))
          (progn
            (setq d (distance pt q) row (list it q d))
            (if (or (null pool) (< d (nth 2 pool))) (setq pool row))
            (if (and in (or (null best) (< d (nth 2 best)))) (setq best row)))
          (setq bad (1+ bad))))))
  (foreach row (list (list "-set" best) (list "-pool" pool))
    (setq r (cadr row))
    (princ (strcat "\n[DAP-AUDIT v1] " label (car row) " "
      (if r
        (strcat (cp-dap-tag (car r))
                " in-bset=" (if (and bset (ssmemb (car (car r)) bset)) "yes" "no")
                " q=" (cp-dap-audit-xyz (cadr r))
                " d3=" (rtos (nth 2 r) 2 9)
                " dXY=" (rtos (distance (cp-xy pt) (cp-xy (cadr r))) 2 9))
        "unavailable")
      " unreadable=" (itoa bad))))
  (princ))

(defun cp-dap-audit (job bset recs lays / src role it en ed core p0 p1 pts p lo hi n complete v bul pool i)
  (princ "\n[DAP-AUDIT v1] READ-ONLY; endpoint contacts are NOT proof of a closed face or correct contour.")
  (princ (strcat " seed-WCS=" (cp-dap-audit-xyz (cadr job))
                 " seed-UCS=" (cp-dap-audit-xyz (trans (cadr job) 0 1))
                 " bset-count=" (itoa (if bset (sslength bset) 0))))
  (foreach v '("UCSORG" "UCSXDIR" "UCSYDIR" "VIEWDIR" "VIEWTWIST"
               "VIEWCTR" "VIEWSIZE" "SCREENSIZE"
               "ELEVATION" "HPGAPTOL" "HPISLANDDETECTION" "HPISLANDDETECTIONMODE"
               "HPBOUND" "PLINETYPE")
    (setq p (vl-catch-all-apply 'getvar (list v)))
    (princ (strcat " " v "=" (if (vl-catch-all-error-p p) "unavailable"
                                 (vl-prin1-to-string p)))))
  ;; Dump the ACTUAL native selection, not just records with overlapping boxes.
  ;; Unknown/curved samples keep raw DXF too; vertices alone do not prove duplicates.
  (setq i 0)
  (repeat (if bset (sslength bset) 0)
    (setq en (ssname bset i) ed (entget en) pts (cp-dap-audit-points en)
          v (if (member (cdr (assoc 0 ed)) '("LWPOLYLINE" "POLYLINE"))
              (vl-catch-all-apply 'h566-polyverts (list en))))
    (princ (strcat "\n[DAP-AUDIT v1] bset[" (itoa i) "]="
                   (if (assoc 5 ed) (cdr (assoc 5 ed)) "unavailable")
                   " raw-DXF=" (vl-prin1-to-string ed)
                   " poly-OCS/bulges=" (if (vl-catch-all-error-p v) "unavailable"
                                        (vl-prin1-to-string v))
                   " vertices-WCS=" (if pts
                     (vl-prin1-to-string (mapcar 'cp-dap-audit-xyz pts)) "unavailable")))
    (setq i (1+ i)))
  ;; A Taluy can be several LINEs (slope + berms), not just the job's one it.
  ;; Report selected-layer peers in this circle/space, WITHOUT asserting a chain.
  (foreach it recs
    (setq en (car it) ed (entget en))
    (if (and (not (equal en (car (caddr job))))
             (bc-lay-has (cdr (assoc 8 ed)) lays)
             (cp-k98-in-circles it (list (nth 3 job)) *CPDG-RAD*)
             (cp-reg-same-space en (car (caddr job))))
      (princ (strcat "\n[DAP-AUDIT v1] Taluy-peer=" (cdr (assoc 5 ed))
                     " in-bset=" (if (and bset (ssmemb en bset)) "yes" "no")
                     " meta=" (vl-prin1-to-string (vl-remove nil
                       (list (assoc 0 ed) (assoc 8 ed) (assoc 38 ed) (assoc 70 ed) (assoc 210 ed))))
                     " vertices-WCS=" (if (setq pts (cp-dap-audit-points en))
                       (vl-prin1-to-string (mapcar 'cp-dap-audit-xyz pts)) "unavailable")))))
  ;; Keep every actual set member, even if its layer is not a bottom source.
  (foreach it recs
    (if (or (and bset (ssmemb (car it) bset)) (cp-dap-bottom-recs (list it)))
      (setq pool (cons it pool))))
  (setq recs (reverse pool))
  (foreach src (list (list "Taluy" (caddr job)) (list "Day" (nth 4 job)))
    (setq role (car src) it (cadr src) en (car it)
          ed (entget en) core (cp-curve-segs en)
          p0 (vl-catch-all-apply 'vlax-curve-getStartPoint (list en))
          p1 (vl-catch-all-apply 'vlax-curve-getEndPoint (list en))
          pts (cp-dap-audit-points en)
          lo nil hi nil n 0 bul 0.0 complete (if pts T nil))
    (if (and (not (vl-catch-all-error-p p0)) (cp-xy p0) (numberp (caddr p0))
             (not (vl-catch-all-error-p p1)) (cp-xy p1) (numberp (caddr p1)))
      (setq lo (min (caddr p0) (caddr p1)) hi (max (caddr p0) (caddr p1))))
    ;; DAP sources are straight LINE/polyline curves, including interior Z.
    (foreach p pts
      (setq lo (if lo (min lo (caddr p)) (caddr p))
            hi (if hi (max hi (caddr p)) (caddr p)) n (1+ n)))
    (if (member (cdr (assoc 0 ed)) '("LWPOLYLINE" "POLYLINE"))
      (foreach v (h566-polyverts en) (setq bul (max bul (abs (cadr v))))))
    (princ (strcat "\n[DAP-AUDIT v1] " role
      " in-bset=" (if (and bset en (ssmemb en bset)) "yes" "no")
      " live=" (if ed "yes" "no")
      " meta=" (vl-prin1-to-string (vl-remove nil
                 (list (assoc 0 ed) (assoc 5 ed) (assoc 8 ed) (assoc 10 ed)
                       (assoc 38 ed) (assoc 70 ed) (assoc 210 ed) (assoc 6 ed) (assoc 48 ed))))
      " layer=" (vl-prin1-to-string (tblsearch "LAYER" (cdr (assoc 8 ed))))
      " bulge-max=" (rtos bul 2 9)
      " start=" (cp-dap-audit-xyz p0) " end=" (cp-dap-audit-xyz p1)
      " core-start=" (cp-dap-audit-xyz (car (car core)))
      " core-end=" (cp-dap-audit-xyz (cadr (car (reverse core))))
      " zWCS=" (if (and complete lo hi)
                   (strcat "(" (rtos lo 2 9) "," (rtos hi 2 9) ")") "unavailable")
      " samples=" (itoa n) " z-complete=" (if complete "yes" "no")
      " vertices-WCS=" (if complete
        (vl-prin1-to-string (mapcar 'cp-dap-audit-xyz pts)) "unavailable")))
    (if (and (not (vl-catch-all-error-p p0)) (cp-xy p0) (numberp (caddr p0)))
      (cp-dap-audit-end (strcat role " start") en p0 bset recs))
    (if (and (not (vl-catch-all-error-p p1)) (cp-xy p1) (numberp (caddr p1)))
      (cp-dap-audit-end (strcat role " end") en p1 bset recs)))
  (princ))

(defun cp-grp-at (items pt / pkt)
  (setq pkt (cp-pocket items pt))
  (if pkt (car pkt) nil)
)

;; ponytail: use every candidate in the scanned zone before choosing the nearest walls.
(defun cp-hit-lays (pt glay tlay live / it ed lay ltab flags color items grp)
  (setq items nil)
  (foreach it live
    (setq ed (h566-read (car it) '(0 8 60)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (setq ltab (if lay (tblsearch "LAYER" lay) nil))
    (setq flags (if ltab (cdr (assoc 70 ltab)) nil))
    (setq color (if ltab (cdr (assoc 62 ltab)) nil))
    (if (and lay (/= lay "") (numberp flags) (= 0 (logand 5 flags))
             (or (null color) (> color 0))
             (or (null (assoc 60 ed)) (= 0 (cdr (assoc 60 ed))))
             (member (cdr (assoc 0 ed)) (list "LINE" "ARC" "SPLINE" "LWPOLYLINE" "POLYLINE"))
             (not (bc-lay-has lay (list glay tlay "566_CPDG" "566_CPDG_OFF"))))
      (setq items (cons it items))
    )
  )
  (setq grp (cp-grp-at items pt))
  (if grp (cp-ent-lays grp) nil)
)

;; ponytail: a local search sees only top and bottom. The scanned zone must keep the right wall.
(defun cp-source-demo (/ top bot left right outer all near it pt small local full)
  (setq top (list (list (list 10.0 1.0) (list 14.0 1.0))))
  (setq bot (list (list (list 10.0 0.0) (list 14.0 0.0))))
  (setq left (list (list (list 10.0 0.0) (list 10.0 1.0))))
  (setq right (list (list (list 14.0 0.0) (list 14.0 1.0))))
  (setq outer (list (list (list 14.2 0.0) (list 14.2 1.0))))
  (setq all (list (list top 10.0 1.0 14.0 1.0)
                  (list bot 10.0 0.0 14.0 0.0)
                  (list left 10.0 0.0 10.0 1.0)
                  (list right 14.0 0.0 14.0 1.0)
                  (list outer 14.2 0.0 14.2 1.0)))
  (setq pt (list 12.0 0.5) small (list (list 11.0 -0.5) (list 13.0 1.5)) near nil)
  (foreach it all
    (if (bc-meet it small) (setq near (cons it near)))
  )
  (setq local (cp-pocket near pt) full (cp-pocket all pt))
  (and local full
       (= (length (car local)) 2)
       (not (cp-in-grp right (car local)))
       (= (length (car full)) 4)
       (cp-in-grp right (car full))
       (cp-in-grp left (car full))
       (not (cp-in-grp outer (car full))))
)

;; cp-wall-drop keeps only visible curve records that may act as BOUNDARY walls.
;; It reads already gathered records and never gathers, edits or deletes geometry.
(defun cp-wall-drop (recs tlay / out it ed lay ltab flags color)
  (setq out nil)
  (foreach it recs
    (setq ed (if it (h566-read (car it) '(0 8 60)) nil))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (setq ltab (if lay (tblsearch "LAYER" lay) nil))
    (setq flags (if ltab (cdr (assoc 70 ltab)) nil))
    (setq color (if ltab (cdr (assoc 62 ltab)) nil))
    (if (and ed lay (/= lay "")
             (numberp flags) (= 0 (logand 5 flags))
             (or (null color) (> color 0))
             (or (null (assoc 60 ed)) (= 0 (cdr (assoc 60 ed))))
             (member (cdr (assoc 0 ed)) (list "LINE" "ARC" "SPLINE" "LWPOLYLINE" "POLYLINE"))
             (not (bc-lay-has lay (list tlay "566_CPDG" "566_CPDG_LDXKC"
                                        "566_CPDG_TC" "566_CPDG_OFF"
                                        "566_K98_LDXKC" "566_K98_TC"
                                        "566_LOPDAP"))))
      (setq out (cons it out))
    )
  )
  (reverse out)
)

;; cp-out-recs is the pre-run snapshot of the requested result layers.
(defun cp-out-recs (recs lays / out it ed)
  (setq out nil)
  (foreach it recs
    (setq ed (if it (h566-read (car it) '(8)) nil))
    (if (and ed (bc-lay-has (cdr (assoc 8 ed)) lays))
      (setq out (cons it out))
    )
  )
  (reverse out)
)

;; cp-out-buckets assigns pre-run results to their registered station with the
;; one nearest-circle rule and keeps each record's own layer. Unreadable layer
;; or ambiguous ownership refuses instead of licensing a free region.
(defun cp-out-buckets (recs cens rad rows / b out r ed lay)
  (setq out nil)
  (foreach b (cp-k98-buckets recs cens rad rows)
    (foreach r (cddr b)
      (setq ed (h566-read (car r) '(8))
            lay (if ed (cdr (assoc 8 ed)) nil))
      (if lay
        (setq out (cons (list (car b) lay r) out))
        (setq *CP-K98-WHY* "khong-doc-duoc-layer-ket-qua"))
    )
  )
  (if *CP-K98-WHY* nil (reverse out))
)

;; cp-out-at is T when pt is inside or on a pre-run result of the same role,
;; station owner and drawing space. Actual closed-outline segments decide it,
;; so a concave box alone never suppresses. An unreadable outline or an unknown
;; space is not evidence of a free region.
(defun cp-out-at (rows pt role owner it gap / hit row sp1 sp2 segs)
  (setq hit nil)
  (foreach row rows
    (if (and (null hit) (equal (cadr row) role) (equal (car row) owner 1e-6))
      (progn
        (setq sp1 (ltq-space-of (car it))
              sp2 (ltq-space-of (car (caddr row))))
        (if (or (null sp1) (null sp2) (equal sp1 sp2))
          (progn
            (setq segs (cp-curve-segs (car (caddr row))))
            (if (or (null segs) (cp-inside pt segs) (cp-hit pt segs gap))
              (setq hit T)
            )
          )
        )
      )
    )
  )
  hit
)

;; cp-k98-taken is T when this K98 seed already lies in the same role's CPDG
;; outline or an earlier result of this station/space.
(defun cp-k98-taken (rows seed job it)
  (or (cp-out-at rows seed (nth 4 job) (nth 3 job) it 1e-6)
      (cp-out-at rows seed (car job) (nth 3 job) it 1e-6))
)

;; Exact straight native WCS path on the seed plane. Unknown reads/curves/fits
;; refuse; never flatten OCS vertices or invent a closing edge.
(defun cp-dap-path (en z / ed typ flags verts pts ok p)
  (setq ed (entget en) typ (cdr (assoc 0 ed)) flags (cdr (assoc 70 ed))
        pts (cp-dap-audit-points en) ok (and (numberp z) pts))
  (cond
    ((equal typ "LINE") (if (/= (length pts) 2) (setq ok nil)))
    ((and (member typ '("LWPOLYLINE" "POLYLINE"))
          (numberp flags) (= 0 (logand flags 126)))
      (setq verts (h566-polyverts en))
      (if (or (null verts) (/= (length pts) (+ (length verts) (logand flags 1))))
        (setq ok nil))
      (foreach p verts (if (/= (cadr p) 0.0) (setq ok nil)))
      (if (and (= 1 (logand flags 1))
               (not (equal (car pts) (car (reverse pts)) 1e-8))) (setq ok nil)))
    (T (setq ok nil)))
  (foreach p pts (if (not (equal (caddr p) z 1e-6)) (setq ok nil)))
  (if ok (mapcar 'cp-xy pts)))

;; Reuse continuous-chain clipping with swapped axes for the ACTUAL shared X
;; interval. Vertical source legs exactly at its ends are not prescribed side walls.
(defun cp-dap-span (pts lo hi / cut out sa a b)
  (setq cut (kg-clip-y (mapcar '(lambda (p) (list (cadr p) (car p))) pts) lo hi))
  (foreach sa (tb-pts-segs (mapcar '(lambda (p) (list (cadr p) (car p))) cut))
    (setq a (car sa) b (cadr sa))
    (if (and (> (distance a b) 1e-8)
             (not (and (equal (car a) (car b) 1e-8)
                       (or (equal (car a) lo 1e-8) (equal (car a) hi 1e-8)))))
      (setq out (cons sa out))))
  (reverse out))

;; Cover EVERY required edge continuously, not vertices or midpoint samples.
;; tb-ovl has a loose bench tolerance: certify BOTH overlap ends against the
;; same straight candidate edge at the existing 1e-6 clearance before merging.
(defun cp-dap-covers (src ring / ok sa sb len iv cuts)
  (setq ok (if src T nil))
  (foreach sa src
    (setq len (distance (car sa) (cadr sa)) cuts nil)
    (foreach sb ring
      (setq iv (tb-ovl (car sa) (cadr sa) (car sb) (cadr sb) 1e-6))
      (if (and iv
               (cp-hit (tb-at (car sa) (cadr sa) (car iv) len) (list sb) 1e-6)
               (cp-hit (tb-at (car sa) (cadr sa) (cdr iv) len) (list sb) 1e-6))
        (setq cuts (cons iv cuts))))
    (setq cuts (tb-merge cuts))
    (if (not (and (= (length cuts) 1) (<= (car (car cuts)) 1e-6)
                  (>= (cdr (car cuts)) (- len 1e-6)))) (setq ok nil)))
  ok)

;; One fail-closed predicate for new results AND pre-run duplicate suppression.
;; ponytail: straight simple loops only; unsupported/disconnected source paths
;; need explicit geometry support, never a guessed tolerance or closing segment.
(defun cp-dap-valid (en job / seed z ed flags top bot pts ring lo hi bad tail sa sb i j n)
  (setq seed (cadr job) z (caddr seed) ed (entget en) flags (cdr (assoc 70 ed)))
  (if (and (= (getvar "CMDACTIVE") 0) (cp-xy seed) (numberp z)
           (member (cdr (assoc 0 ed)) '("LWPOLYLINE" "POLYLINE"))
           (numberp flags) (= 1 (logand flags 1))
           (cp-reg-same-space en (car (caddr job)))
           (cp-reg-same-space en (car (nth 4 job)))
           (setq pts (cp-dap-path en z)) (> (length pts) 3)
           (setq top (cp-dap-path (car (caddr job)) z))
           (setq bot (cp-dap-path (car (nth 4 job)) z)))
    (progn
      (setq ring (tb-pts-segs pts)
            lo (max (apply 'min (mapcar 'car top)) (apply 'min (mapcar 'car bot)))
            hi (min (apply 'max (mapcar 'car top)) (apply 'max (mapcar 'car bot)))
            tail ring i 0 n (length ring))
      ;; Same simple-contour checks as the pre-run CPDG floor reader.
      (foreach sa ring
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
            ((cp-reg-seg-cross (car sa) (cadr sa) (car sb) (cadr sb)) (setq bad T)))
          (setq j (1+ j)))
        (setq i (1+ i)))
      (and (not bad) (< lo (car seed)) (< (car seed) hi)
           (not (cp-hit seed ring 1e-6)) (cp-inside seed ring)
           (cp-dap-covers (cp-dap-span top lo hi) ring)
           (cp-dap-covers (cp-dap-span bot lo hi) ring)))))

;; Called only after this native request is idle, using its live pre-request
;; marker AFTER the yellow dot. Only this exact new MAIN-entity tail is owned.
;; A cancellation cannot accept even a geometrically valid partial result.
(defun cp-dap-accept (from job n / news en got keep drop failed left)
  (if (and (= (getvar "CMDACTIVE") 0) (h566-live-p from))
    (progn
      (setq news (vl-catch-all-apply 'h566-tail (list from)))
      (if (not (vl-catch-all-error-p news))
        (progn
          (foreach en news
            (setq got (if (and (numberp n) (> n 0))
                        (vl-catch-all-apply 'cp-dap-valid (list en job))))
            (if (and got (not (vl-catch-all-error-p got)))
              (setq keep (cons en keep)) (setq drop (cons en drop))))
          (foreach en drop
            ;; entdel toggles erased entities: never call it twice/on a dead one.
            (if (and (= (getvar "CMDACTIVE") 0) (h566-live-p en))
              (vl-catch-all-apply 'entdel (list en)))
            (if (h566-live-p en) (setq failed T)))
          (princ (strcat "\nDAP kiểm tra Taluy/đáy: giữ " (itoa (length keep))
                         ", loại nét mới " (itoa (length drop))
                         (if failed "; chưa dọn hết, dừng để kiểm tra/UNDO." ".")))
          (if failed
            (progn
              (setq left 0)
              (foreach en news (if (h566-live-p en) (setq left (1+ left))))
              (- 0 left))
            (length keep)))))))

;; Invalid PRIOR geometry stays untouched and cannot license a completed job.
(defun cp-dap-taken (rows seed job it / hit row got)
  (foreach row rows
    (if (and (not hit) (equal (cadr row) (car job))
             (equal (car row) (nth 3 job) 1e-6))
      (progn
        (setq got (vl-catch-all-apply 'cp-dap-valid (list (car (caddr row)) job)))
        (if (and got (not (vl-catch-all-error-p got))) (setq hit T)))))
  hit)

;; cp-out-here is T when this U center already sits in a CPDG outline.
;; Either result layer counts. A fresh outline is not in the pre-run snapshot.
(defun cp-out-here (recs pt / hit it)
  (setq hit nil)
  (if (and pt (numberp (car pt)) (numberp (cadr pt)))
    (foreach it recs
      (if (and it (numberp (nth 1 it)) (numberp (nth 3 it))
               (bc-in pt (list (list (nth 1 it) (nth 2 it))
                               (list (nth 3 it) (nth 4 it)))))
        (setq hit T)
      )
    )
  )
  hit
)

(defun cp-fix-demo (/ a b c gs wide segs ring seeds pairs hitL hitR up low left right bot pkt
                      inner top2 left2 right2 bot2 pkt2)
  (setq a (list "a" (list 0.0 0.0) (list 1.0 0.0)))
  (setq b (list "b" (list 1.0 0.0) (list 1.0 1.0)))
  (setq c (list "c" (list 10.0 0.0) (list 11.0 0.0)))
  (setq gs (cp-join (list a b c) 0.5))
  (setq wide (cp-join (list
                        (list "L" (list 0.0 0.0) (list 0.0 4.0))
                        (list "B" (list 0.0 0.0) (list 4.0 0.0))
                        (list "R" (list 4.0 0.0) (list 4.0 4.0))
                        (list "U" (list 4.0 4.0) (list 0.0 4.0))
                        (list "F" (list 20.0 0.0) (list 21.0 0.0))) 0.5))
  (setq segs (list
               (list (list 0.0 0.0) (list 1.0 0.0))
               (list (list 1.0 0.0) (list 1.0 1.0))
               (list (list 1.0 1.0) (list 0.0 1.0))))
  (setq ring (cp-ring segs 1.5))
  (if (and (= (length gs) 2) (= (length wide) 2) (= (length ring) 4)
           (cp-source-demo)
           (equal (cp-bo-seeds (list 0.2 0.3 0.0)
                               (list (list 0.0 0.0) (list 1.0 1.0))
                               (list (list 0.0 0.0) (list 2.0 2.0)))
                  (list (list 0.2 0.3 0.0)))
           (null (cp-bo-seeds (list 1.5 0.3 0.0)
                              (list (list 0.0 0.0) (list 2.0 2.0))
                              (list (list 0.0 0.0) (list 1.0 1.0))))
           (cp-inside (list 0.5 0.5) ring)
           (cp-hit (list 0.5 0.0) ring 0.01)
           (not (cp-hit (list 0.5 0.5) ring 0.01))
           (cp-ok (list 0.5 0.5) ring nil 0.01)
           (setq seeds (cp-seeds ring nil))
           (> (length seeds) 0)
           (cp-ok (car seeds) ring nil 0.01)
           (setq pairs (list
                         (cons "L" (list (list 0.0 0.0) (list 0.0 1.0)))
                         (cons "R" (list (list 2.0 0.0) (list 2.0 1.0)))))
           (setq hitL (cp-ray-at (list 1.0 0.5) pi pairs nil))
           (setq hitR (cp-ray-at (list 1.0 0.5) 0.0 pairs nil))
           (equal (car hitL) "L")
           (equal (car hitR) "R")
           (equal (cp-bracket (list 0.0 10.0 5.0) 4.0) (list 0.0 5.0))
           (null (cp-bracket (list 0.0) 4.0))
           (null (cp-bracket (list 0.0 5.0 10.0) 5.0))
           (equal (cp-circle-nearest
                    (list (list "far" (list 0.8 0.0)) (list "near" (list 0.3 0.0)))
                    (list 0.0 0.0) 1.0)
                  (list "near" (list 0.3 0.0) 0.3 0.5) 1e-9)
           (null (cp-circle-nearest (list (list "corner" (list 0.8 0.8))) (list 0.0 0.0) 1.0))
           (null (cp-circle-nearest (list (list "zero" (list 0.0 0.0))) (list 0.0 0.0) 0.0))
           (setq up (list (list (list 0.0 1.2) (list 4.0 1.2))))
           (setq low (list (list (list 0.0 1.0) (list 4.0 1.0))))
           (setq left (list (list (list 0.0 0.0) (list 0.0 1.0))))
           (setq right (list (list (list 4.0 0.0) (list 4.0 1.0))))
           (setq bot (list (list (list 0.0 0.0) (list 4.0 0.0))))
           (setq pkt (cp-pocket (list (list up) (list low) (list left) (list right) (list bot)) (list 2.0 0.5)))
           (and pkt (cp-in-grp low (car pkt)) (not (cp-in-grp up (car pkt))))
           (setq inner (list (list (list 0.2 1.0) (list 3.8 1.0))))
           (setq top2 (list (list (list 0.0 2.0) (list 4.0 2.0))))
           (setq left2 (list (list (list 0.0 0.0) (list 0.0 2.0))))
           (setq right2 (list (list (list 4.0 0.0) (list 4.0 2.0))))
           (setq bot2 (list (list (list 0.0 0.0) (list 4.0 0.0))))
           (setq pkt2 (cp-pocket (list (list inner) (list top2) (list left2) (list right2) (list bot2)) (list 2.0 0.5)))
           (and pkt2 (cp-in-grp inner (car pkt2)) (not (cp-in-grp top2 (car pkt2))))
           (equal (cp-item-box (list (list "e" 0.0 1.0 2.0 3.0) (list "f" -1.0 0.0 1.0 4.0)))
                  (list -1.0 0.0 2.0 4.0))
           (equal (cp-union-flat (list 0.0 0.0 1.0 1.0) (list 2.0 -1.0 3.0 0.5))
                  (list 0.0 -1.0 3.0 1.0))
           (equal (cp-u-pt (list "u" 0.0 0.0 4.0 3.0)) (list 2.0 1.5 0.0))
           (null (cp-u-pt (list "flat" 0.0 1.0 4.0 1.0)))
           (null (cp-u-pt (list "thin" 2.0 0.0 2.0 3.0))))
    T
    (progn (princ "\ncp-fix-demo failed") nil)
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cp-fix-demo nil))
  (princ "\ncp-fix-demo failed")
)

;; cp-wall-items keeps every curve on the role's own source layers, so a short
;; cap that closes the U is not lost to the three-segment U eligibility gate.
;; recs is bc-records for the role: filtering is Lisp-only, never a per-cell gather.
(defun cp-wall-items (recs cbox lays cell / out it ed)
  (setq out nil)
  (if lays
    (progn
      (foreach it recs
        (if (and it (bc-meet it cbox))
          (progn
            (setq ed (h566-read (car it) '(8)))
            (if (and ed (bc-lay-has (cdr (assoc 8 ed)) lays))
              (setq out (cons it out)))
          )
        )
      )
      (if out (reverse out) cell)
    )
  )
)

;; UNDOCTL: bit 1 on, bit 2 single-step off, bit 8 no existing group.
(defun cp-undo-ready (ctl)
  (and (= 1 (logand ctl 3)) (= 0 (logand ctl 8)))
)

;; ponytail: all three exit paths share the same owned-group guard.
;; A true second result means U was sent, not that restoration was verified.
(defun cp-undo-close (owned changed discard / sent)
  (setq sent nil)
  (if (and owned (= (getvar "CMDACTIVE") 0)
           (= 8 (logand (getvar "UNDOCTL") 8))
           (cp-cmd (list "_.UNDO" "_End"))
           (= (getvar "CMDACTIVE") 0)
           (= 0 (logand (getvar "UNDOCTL") 8)))
    (progn
      (setq owned nil)
      (if (and changed discard)
        (setq sent (and (cp-cmd (list "_.U")) (= (getvar "CMDACTIVE") 0))))
    )
  )
  (list owned sent)
)

;; cp-bo-run is the one native-boundary lifecycle for all material buttons.
;; kind is explicit: "CPDG" keeps the centre seeds and CPDG result layers;
;; "K98" uses the actual floor midpoint and the two K98 result layers; "DAP"
;; uses the actual Taluy-to-bottom vertical gap midpoint and one green
;; 566_LOPDAP layer, with DAP-only source-following result validation.
(defun cp-bo-run (kind / olderr osmd cmdch uopen hang cap
                  outlay outlays lays bottomlays txtlay cens rrows notim cwin
                  p1 p2 box i lay
                  gather inrecs recs cells old-out jobs job it obuck
                  nmiss nleft nmade ndot njob njobs
                  seed cov cell cbox pick pkt grp far bset nnew zoomed oldgap caught
                  vget vtry vneed daplast dapfail
                  chg newlays bad ustate rolled clay keep ltab f70)

  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") clay (getvar "CLAYER"))
  (setq outlays (cond
                  ( (equal kind "K98") (list "566_K98_LDXKC" "566_K98_TC") )
                  ( (equal kind "DAP") (list "566_LOPDAP") )
                  ( T (list "566_CPDG_LDXKC" "566_CPDG_TC"))))
  (setq uopen nil hang nil cap nil vget nil vtry nil vneed nil *cp-in-err* nil)
  (defun *error* (msg)
    (setq *cp-in-err* T)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil *CPDG-FROM* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nCPDG dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nCPDG còn bận; chưa tự hủy. Kiểm tra bản sao trước khi tiếp tục.")
      (progn
        (if (numberp oldgap)
          (vl-catch-all-apply 'setvar (list "HPGAPTOL" oldgap))
        )
        (if vneed
          (progn
            (setq vneed nil)
            (if (not (if vget (cp-view-put vget) (cp-zoom-back)))
              (princ "\nChưa xác nhận khôi phục khung nhìn ban đầu; kiểm tra bản vẽ."))
          )
        )
        ;; Only this run's own group is closed, through the guarded owned
        ;; contract; another open group is never touched.
        (if uopen
          (progn
            (setq chg (or chg (and nmade (> nmade 0))
                          (vl-some '(lambda (name) (tblsearch "LAYER" name)) newlays)))
            (setq ustate (cp-undo-close uopen chg T) uopen (car ustate))
            (if (or uopen (not (cadr ustate)))
              (princ "\nChưa xác nhận hoàn tác nhóm CPDG; kiểm tra bản sao trước khi tiếp tục."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (if (and clay (= (type clay) 'STR)) (setvar "CLAYER" clay))
    (setq *cp-in-err* nil)
    (princ)
  )

  ;; An already-open undo group may belong to another command. CPDG never closes
  ;; it; cp-undo-ready below refuses this run instead.


  (cond
    ( (not (member kind '("CPDG" "K98" "DAP")))
      (princ "\nThao tác bo không hợp lệ. Không chạy lệnh.") )
    ( (not (cp-undo-ready (getvar "UNDOCTL")))
      (princ "\nCPDG cần UNDO All và không có nhóm UNDO đang mở. CPDG dừng, chưa sửa hình học.") )
    ( T
      (if *GUI-FROM*
        (setq lays (if (equal kind "DAP")
                     (tb-lay-list (gui-lay-get "Taluy"))
                     (kb-k98-lays)))
        (setq lays (tb-pick-lays
                     (if (equal kind "DAP")
                       "\nChọn layer Taluy (Enter để xong): "
                       "\nChọn layer K98 (Enter để xong): ")))
      )
      ;; DAP owns a second source list. A legacy setting that lacks it stays
      ;; empty and refuses; no other mode reads this field.
      (if (and (equal kind "DAP") lays)
        (setq bottomlays
              (if *GUI-FROM*
                (tb-lay-list (gui-lay-get "Đáy đắp"))
                (tb-pick-lays "\nChọn layer Đáy đắp (Enter để xong): ")))
      )
      (cond
        ( (null lays)
          (princ "\nChưa có layer nào. CPDG dừng.") )
        ( (and (equal kind "DAP") (null bottomlays))
          (princ "\nChưa chọn layer Đáy đắp. CPDG dừng.") )
        ( (progn
            (setq bad nil)
            (foreach lay outlays
              (setq ltab (tblsearch "LAYER" lay))
              (setq f70 (if ltab (cdr (assoc 70 ltab)) nil))
              (if (and ltab (or (not (numberp f70))
                                (/= 0 (logand 1 f70))
                                (/= 0 (logand 4 f70))))
                (setq bad T)))
            bad)
          (alert "Layer kết quả đang đóng băng hoặc đang khóa. CPDG dừng.") )
        ( (or (not (numberp *CPDG-RAD*)) (<= *CPDG-RAD* 0.0))
          (princ "\nChưa nhập bán kính CPDG. CPDG dừng.") )
        ( (progn
            (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
            (null txtlay))
          (princ "\nChưa chọn chữ lý trình. CPDG dừng.") )
        ( T
            (progn
          (if *GUI-FROM*
            (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
            (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: ") p2 nil)
          )
          (setq box nil)
          (if (null p1)
            (progn
              (setq p1 (getvar "EXTMIN") p2 (getvar "EXTMAX"))
              (setq box (list
                          (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
            )
            (progn
              (if (null p2)
                (setq p2 (getcorner p1 "\nGóc còn lại: "))
              )
              (if (null p2)
                (princ "\nChưa chọn góc thứ hai. CPDG dừng.")
                (progn
                  (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
                  (setq box (list
                              (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                              (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
                )
              )
            )
          )
          (if box
            (progn
              (cp-stage "đọc nét mặt cắt")
              (setq rrows (cp-reg-dongs box txtlay))
              (setq cens (if rrows (mapcar 'car rrows)))
              (if (null cens)
                (setq notim T)
                (progn
                  ;; The union of the selected circles only gathers walls for
                  ;; BOUNDARY. The circles, not this rectangle, own the U lists.
                  (setq cwin (cp-cens-box cens *CPDG-RAD*))
                  (setq gather (bc-gather cwin nil))
                  ;; cadr keeps a line as wide as the window. car drops it as a frame,
                  ;; then no cell covers the U and every seed is skipped.
                  ;; Both the window and the station circle must admit a source
                  ;; record before it can become a wall, cell or old result.
                  (setq inrecs (cp-k98-only-in-circles
                                 (cadr gather) cens *CPDG-RAD*))
                  (setq recs (cp-wall-drop inrecs nil))
                  (setq cells (bc-cells recs))
                  ;; K98 needs the pre-run CPDG floors as well as the prior K98
                  ;; exclusions. No generated contour becomes a floor or wall.
                  (setq old-out (cp-out-recs inrecs
                                  (if (equal kind "K98")
                                    (append outlays (list "566_CPDG_LDXKC" "566_CPDG_TC"))
                                    outlays)))
                  (if (equal kind "K98")
                    (setq obuck (cp-out-buckets old-out cens *CPDG-RAD* rrows)))
                  (cp-stage "đọc U")
                  (setq jobs (cond
                               ( (equal kind "K98")
                                 (if (null *CP-K98-WHY*)
                                   (cp-k98-bot-jobs (cp-role-items nil lays inrecs)
                                                    cens *CPDG-RAD* rrows obuck)) )
                               ( (equal kind "DAP")
                                 (cp-dap-jobs (cp-dap-items lays inrecs nil)
                                              (cp-dap-items bottomlays (cp-dap-bottom-recs inrecs) T)
                                              cens *CPDG-RAD* rrows) )
                               ( T
                                 (cp-k98-jobs (cp-role-items nil lays inrecs)
                                              cens *CPDG-RAD* rrows))))
                  ;; One nearest-circle ownership pass for the pre-run results.
                  ;; Ambiguous ownership refuses before any boundary.
                  (if (and (equal kind "DAP") jobs)
                    (progn
                      (setq obuck (cp-out-buckets old-out cens *CPDG-RAD* rrows))
                      (if *CP-K98-WHY* (setq jobs nil))))
                )
              )
              (if (> (length jobs) 2000)
                (progn
                  (setq cap T keep nil i 0)
                  (foreach job jobs
                    (if (< i 2000)
                      (progn
                        (setq keep (cons job keep))
                        (setq i (1+ i))
                      )
                    )
                  )
                  (setq jobs (reverse keep))
                )
              )
              (cond
                ( notim
                  (princ "\nKhông thấy lý trình khớp dóng trong cửa sổ. CPDG dừng.") )
                ( (null cells)
                  (princ "\nKhông thấy nét mặt cắt trong cửa sổ. CPDG dừng.") )
                ( (null jobs)
                  (if *CP-K98-WHY*
                    (princ (strcat "\nKhông "
                                   (if (equal kind "DAP")
                                     "đọc được đáy Taluy: "
                                     "phân loại được object U: ")
                                   *CP-K98-WHY* ". CPDG dừng, chưa sửa hình học."))
                    (princ (cond
                             ((equal kind "DAP") "\nKhông có Taluy đủ điều kiện bo trong cửa sổ. CPDG dừng.")
                             ((equal kind "K98") "\nKhông có K98 đủ điều kiện bo trong cửa sổ. CPDG dừng.")
                             (T "\nKhông thấy object U trong cửa sổ. CPDG dừng.")))) )
                ( T
                  (progn
                    (setq nmiss 0 nleft 0 nmade 0 ndot 0)
                    ;; ponytail: a missing layer is not a change until creation succeeds.
                    (setq chg nil newlays nil
                          keep (if (equal kind "DAP") (cons "H566_DIEMBO" outlays) outlays))
                    (foreach lay keep
                      (if (null (tblsearch "LAYER" lay)) (setq newlays (cons lay newlays))))
                    (setq uopen (and (cp-undo-ready (getvar "UNDOCTL"))
                                     (= (getvar "CMDACTIVE") 0)
                                     (cp-cmd (list "_.UNDO" "_Begin"))
                                     (= (getvar "CMDACTIVE") 0)
                                     (= 8 (logand (getvar "UNDOCTL") 8))))
                    (setq bad (or (not uopen)
                                  (vl-some '(lambda (lay)
                                              (not (cp-lay lay (if (equal lay "H566_DIEMBO")
                                                                2 (cp-mat-aci lay)))))
                                           keep)))
                    (setq chg (vl-some '(lambda (name) (tblsearch "LAYER" name)) newlays))
                    (setvar "OSMODE" 0)
                    (setvar "CMDECHO" 0)
                    (vl-catch-all-apply 'setvar (list "CLAYER" "0"))
                    (if bad
                      (progn
                        (if uopen
                          (princ "\nKhông tạo được layer kết quả. CPDG dừng.")
                          (princ "\nChưa xác nhận mở được nhóm UNDO riêng. CPDG không tiếp tục sửa hình học."))
                        (setq ustate (cp-undo-close uopen chg T) uopen (car ustate))
                        (if (cadr ustate)
                          (princ "\nĐã gửi lệnh U cho nhóm CPDG; kiểm tra lại bản sao.")
                          (if (or uopen chg)
                            (princ "\nChưa xác nhận hoàn tác nhóm CPDG; kiểm tra lại bản sao.")))
                      )
                      (progn
                        (setq njob 0 njobs (length jobs))
                        (foreach job jobs
                          (if (not hang)
                            (progn
                              (setq njob (1+ njob))
                              (cp-stage (strcat "điểm " (itoa njob) "/" (itoa njobs)))
                              (setq outlay (car job) seed (cadr job) it (caddr job))
                              ;; Mark every determined DAP seed, including existing outlines.
                              ;; The boundary captures entlast later, so dots never count as outlines.
                              (if (equal kind "DAP")
                                (if (cp-bo-dot seed (* 0.003 *CPDG-RAD*))
                                  (setq ndot (1+ ndot) chg T)
                                  (princ "\nKhông vẽ được chấm vàng điểm bo; kiểm tra layer H566_DIEMBO.")))
                                  (setq cov (if seed (bc-cover seed cells) nil))
                                  (if (and (null cov) it)
                                    (progn
                                      (setq cell (cp-u-near it recs))
                                      (if cell (setq cov (cons cell (bc-union cell))))
                                    )
                                  )
                                  (cond
                                    ( (null seed)
                                      (setq nmiss (1+ nmiss)) )
                                    ( (null cov)
                                      (setq nmiss (1+ nmiss))
                                      (princ (strcat "\nBỏ qua tâm U X=" (rtos (car seed) 2 3)
                                                     " Y=" (rtos (cadr seed) 2 3)
                                                     ", không có vùng mặt cắt.")) )
                                    ( T
                                      (setq cell (car cov) cbox (bc-union cell))
                                      (cond
                                        ( (not (bc-in seed (bc-grow cbox 1.0)))
                                          (setq nmiss (1+ nmiss))
                                          (princ (strcat "\nBỏ qua tâm U X=" (rtos (car seed) 2 3)
                                                         " Y=" (rtos (cadr seed) 2 3)
                                                         ", ngoài vùng mặt cắt.")) )
                                        ( (cond
                                            ( (equal kind "K98")
                                              (cp-k98-taken obuck seed job it) )
                                            ( (equal kind "DAP")
                                              (cp-dap-taken obuck seed job it) )
                                            ( T (cp-out-here old-out seed)) )
                                          (setq nleft (1+ nleft)) )
                                        ( T
                                          (setq pick seed)
                                          (cp-stage "tìm bao")
                                          (setq pkt (if (equal kind "DAP")
                                                      (cp-dap-pt cell pick recs
                                                                 (list it (nth 4 job)))
                                                      (cp-pocket cell pick)))
                                          (setq grp (if pkt (car pkt) nil))
                                          (setq far (if pkt (cadr pkt) nil))
                                          (if (null grp)
                                            (setq nmiss (1+ nmiss))
                                            (progn
                                              (setq zoomed nil nnew 0 oldgap nil)
                                              ;; Snapshot once, before the first local zoom, so a
                                              ;; later bo view can never become the "original".
                                              (if (not vtry)
                                                (progn
                                                  (setq vtry T)
                                                  (setq vget (cp-view-get))))
                                              (setq bset (cp-bo-set grp))
                                              (cp-stage "zoom")
                                              ;; A snapshot can restore even a partial zoom + Esc.
                                              (setq vneed (if vget T nil))
                                              (setq zoomed
                                                (if (equal kind "DAP")
                                                  ;; DAP frames the registered station at the full input radius.
                                                  (cp-cmd (list "_.ZOOM" "_C"
                                                                (trans (cp-xy (nth 3 job)) 0 1)
                                                                (* 2.0 *CPDG-RAD*)))
                                                  (cp-zoom-pt pick far cbox grp)))
                                              (if (and (null vget) zoomed) (setq vneed T))
                                              (setq oldgap (vl-catch-all-apply 'getvar (list "HPGAPTOL")))
                                              (cp-stage "bo")
                                              (if (equal kind "DAP")
                                                (if (vl-catch-all-error-p
                                                      (vl-catch-all-apply 'cp-dap-audit (list job bset inrecs lays)))
                                                  (princ "\n[DAP-AUDIT v1] unavailable: lỗi đọc chẩn đoán; không đổi yêu cầu bo.")))
                                              ;; DAP ownership starts after the dot/audit, before this request.
                                              (setq daplast (if (equal kind "DAP") (entlast)) dapfail nil)
                                              (cond
                                                ((and (equal kind "DAP") (not (h566-live-p daplast)))
                                                  (setq nnew nil))
                                                ((numberp oldgap)
                                                  (setq caught (vl-catch-all-apply 'setvar (list "HPGAPTOL" 0.0)))
                                                  (if (vl-catch-all-error-p caught)
                                                    (princ "\nKhông đặt được dung sai bo. Không tự nối khe.")
                                                    (setq nnew (cp-bo-one pick bset outlay))))
                                                (T (setq nnew (cp-bo-one pick bset outlay))))
                                              (if (/= (getvar "CMDACTIVE") 0) (cp-esc))
                                              (if (numberp oldgap)
                                                (vl-catch-all-apply 'setvar (list "HPGAPTOL" oldgap)))
                                              (setq oldgap nil)
                                              (if (/= (getvar "CMDACTIVE") 0)
                                                (setq hang T)
                                                (progn
                                                  (if (equal kind "DAP")
                                                    (progn
                                                      (setq nnew (cp-dap-accept daplast job nnew))
                                                      (if (or (not (numberp nnew)) (< nnew 0))
                                                        (setq dapfail T chg T))))
                                                (if (and (numberp nnew) (> nnew 0))
                                                  (setq nmade (+ nmade nnew))
                                                  (progn
                                                    (setq nmiss (1+ nmiss))
                                                    ;; A cancelled bo may have appended objects;
                                                    ;; keep the owned-group rollback available.
                                                    (if (and (numberp nnew) (< nnew 0))
                                                      (progn
                                                        (setq chg T)
                                                        (princ (strcat (if (equal kind "DAP")
                                                                         "\nDAP chưa chấp nhận; còn " "\nBo đã hủy; còn ")
                                                                       (itoa (- 0 nnew))
                                                                       " bản ghi mới. Kiểm tra/hoàn tác nhóm trước khi dùng số liệu."))))
                                                    (princ (strcat "\nCPDG chưa bo vùng X=" (rtos (car pick) 2 3)
                                                                   " Y=" (rtos (cadr pick) 2 3)
                                                                   ", nét=" (itoa (length grp)) "."))
                                                  )
                                                )
                                                (if dapfail
                                                  (progn
                                                    (setq hang T)
                                                    (princ "\nDAP chưa xác nhận được quyền sở hữu/dọn nét mới; dừng, giữ nhóm UNDO để kiểm tra.")))
                                                )
                                              )
                                              ;; Legacy path only: one previous-view return after
                                              ;; bo. A snapshot keeps the loop in the bo windows.
                                              (if (and (null vget) zoomed)
                                                (progn
                                                  (cp-stage "trả khung nhìn")
                                                  (setq vneed nil)
                                                  (if (not (cp-zoom-back))
                                                    (princ "\nChưa xác nhận trả khung nhìn sau bo; kiểm tra bản vẽ."))
                                                )
                                              )
                                            )
                                          )
                                        )
                                      )
                                    )
                                  )
                                )
                              )
                            )
                        (if (and uopen (/= (getvar "CMDACTIVE") 0))
                          (cp-esc)
                        )
                        ;; One restore, still inside the owned group, so one U keeps undoing CPDG.
                        (if vneed
                          (progn
                            (setq vneed nil)
                            (if (not (if vget (cp-view-put vget) (cp-zoom-back)))
                              (princ "\nChưa xác nhận khôi phục khung nhìn ban đầu; kiểm tra bản vẽ."))
                          )
                        )
                        (if (and (numberp nmade) (> nmade 0)) (setq chg T))
                        ;; Keep diagnostic dots when DAP fails, so its seed can be inspected.
                        (setq ustate (cp-undo-close uopen chg (and (= nmade 0) (= ndot 0))))
                        (setq uopen (car ustate) rolled (cadr ustate))
                        (if (= nmade 0)
                          (progn
                            (cond
                              ( (> ndot 0)
                                (princ (strcat "\nDAP chưa tạo được đường bo. Đã giữ " (itoa ndot)
                                               " chấm vàng trên H566_DIEMBO để kiểm tra điểm bo.")) )
                              ( rolled
                                (princ (strcat "\nCPDG không tạo được đường bo nào. Đã gửi lệnh hoàn tác nhóm của lần chạy này;"
                                               " chưa xác nhận khôi phục (bỏ qua " (itoa nmiss) ").")) )
                              ( uopen
                                (princ "\nCPDG không tạo được đường bo nào. Chưa xác nhận đóng nhóm CPDG; chưa tự hoàn tác.") )
                              ( (not chg)
                                (princ "\nCPDG không tạo được đường bo nào. Không ghi nhận thay đổi cần hoàn tác; không tự gửi U.") )
                              ( T
                                (princ "\nCPDG không tạo được đường bo nào. Chưa xác nhận hoàn tác; kiểm tra lịch sử trên bản sao trước khi tiếp tục.") )
                            )
                            (princ "\nKiểm tra lại bản vẽ trước khi dùng số liệu.")
                          )
                          (progn
                            (princ (strcat "\n" kind " đã bo " (itoa nmade)
                                           " đường trên " (cp-gui-join outlays)
                                           ", bỏ qua " (itoa nmiss)
                                           ", để nguyên " (itoa nleft) "."))
                            (if uopen
                              (princ "\nChưa xác nhận đóng nhóm CPDG; kiểm tra bản sao trước khi tiếp tục.")
                              (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
                          )
                        )
                        (if cap (princ "\nĐã dừng ở 2000 mặt cắt."))
                        (if (and hang (not dapfail)) (princ "\nLệnh bo còn treo. CPDG dừng phần còn lại."))
                      )
                    )
                  )
                )
              )
            )
          )
          )
        )
      )
    )
  )
  ;; Restore on every normal exit, including a failed output-layer creation.
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (if (and clay (= (type clay) 'STR)) (setvar "CLAYER" clay))
  (setq *error* olderr)
  (setq *CPDG-FROM* nil)
  (princ)
)

;; One shared lifecycle; each public command names its material explicitly.
(defun c:CPDG () (cp-bo-run "CPDG"))
(defun c:BOK98 () (cp-bo-run "K98"))
(defun c:BOLOPDAP () (cp-bo-run "DAP"))

;; ---- CPDGX: read-only CSV export of 566_CPDG_LDXKC and 566_CPDG_TC with stations. ----

;; cpg-ati is the 1-based index of the first ch in s, or nil.
(defun cpg-ati (s ch i)
  (if (> i (strlen s))
    nil
    (if (= (substr s i 1) ch) i (cpg-ati s ch (1+ i)))
  )
)

(defun cpg-at (s ch)
  (cpg-ati s ch 1)
)

;; cpg-flat-l keeps only K, k, M, m, digits, plus, dot, and comma.
(defun cpg-flat-l (cs out)
  (if cs
    (cpg-flat-l (cdr cs)
      (if (or (and (>= (car cs) 48) (<= (car cs) 57))
              (member (car cs) (list 43 44 46 75 77 107 109)))
        (strcat out (vl-list->string (list (car cs))))
        out
      )
    )
    out
  )
)

;; cpg-cut-k drops a font prefix so the station starts at its K.
(defun cpg-cut-k (s / i)
  (setq i (cpg-at s "K"))
  (if (null i) (setq i (cpg-at s "k")))
  (if i (substr s i) s)
)

(defun cpg-flat (s)
  (if (= (type s) 'STR)
    (cpg-cut-k (cpg-flat-l (vl-string->list s) ""))
    ""
  )
)

;; cpg-oknum walks flattened digits with at most one dot or comma.
(defun cpg-oknum (cs nd)
  (cond
    ( (null cs) T )
    ( (and (>= (car cs) 48) (<= (car cs) 57)) (cpg-oknum (cdr cs) nd) )
    ( (and (or (= (car cs) 46) (= (car cs) 44)) (= nd 0) (cdr cs))
      (cpg-oknum (cdr cs) 1) )
    ( T nil )
  )
)

;; cpg-allnum accepts a non-empty decimal that starts with a digit.
(defun cpg-allnum (s / cs)
  (setq cs (vl-string->list s))
  (and cs
       (>= (car cs) 48)
       (<= (car cs) 57)
       (cpg-oknum cs 0))
)

;; cpg-intlen is the count of leading digits before any dot or comma.
(defun cpg-intlen (s / i)
  (setq i (cpg-at s "."))
  (if (null i) (setq i (cpg-at s ",")))
  (if i (1- i) (strlen s))
)

;; cpg-num reads a flattened decimal without atof.
(defun cpg-num (s / i ip fp fl)
  (setq i (cpg-at s "."))
  (if (null i) (setq i (cpg-at s ",")))
  (if i
    (progn
      (setq ip (substr s 1 (1- i)))
      (setq fp (substr s (1+ i)))
      (setq fl (strlen fp))
      (if (> (strlen ip) 0)
        (+ (atoi ip) (/ (atoi fp) (expt 10.0 fl)))
        nil
      )
    )
    (if (> (strlen s) 0) (atoi s) nil)
  )
)

;; cpg-station-m accepts only Km-plus, Km-compact, and bare-compact.
;; Km30+763,93 is kilometres times 1000 plus the plus-part, same as parse_station.
(defun cpg-station-m (s / f plus km part d)
  (setq f (strcase (cpg-flat s)))
  (cond
    ( (and (>= (strlen f) 3) (= (substr f 1 2) "KM"))
      (if (setq plus (cpg-at f "+"))
        (progn
          (setq km (substr f 3 (- plus 3)))
          (setq part (substr f (1+ plus)))
          (if (and (> (strlen km) 0)
                   (= (strlen km) (cpg-intlen km))
                   (cpg-allnum km)
                   (cpg-allnum part))
            (+ (* (atoi km) 1000.0) (cpg-num part))
            nil
          )
        )
        (progn
          (setq part (substr f 3))
          (setq d (cpg-intlen part))
          (if (and (or (= d 5) (= d 6)) (cpg-allnum part))
            (cpg-num part)
            nil
          )
        )
      )
    )
    ( T
      (setq d (cpg-intlen f))
      (if (and (or (= d 5) (= d 6)) (cpg-allnum f))
        (cpg-num f)
        nil
      )
    )
  )
)

;; cpg-near returns the nearest value in an ascending list; an equal gap keeps the earlier.
(defun cpg-near (x xs / best bp gap)
  (foreach v xs
    (setq gap (abs (- x v)))
    (if (or (null bp) (< gap bp))
      (setq best v bp gap)
    )
  )
  best
)

;; cpg-own is the scanned dóng that owns x. Anchors are the dóng X of every
;; station text. The nearest anchor must be one of the scanned dóngs, so one
;; windowed dóng still keeps the KL beside it.
(defun cpg-own (x anchors scanned / a b)
  (setq a (if (and (numberp x) anchors) (cpg-near x anchors) nil))
  (setq b (if (and (numberp a) scanned) (cpg-near a scanned) nil))
  (if (and (numberp a) (numberp b) (<= (abs (- a b)) 1e-6))
    a
  )
)

;; cpg-cen uses the same offset-adjusted text choice as the CSV row.
(defun cpg-cen (dx txs off / best gap tx m)
  (foreach tx txs
    (if (and (numberp dx) (numberp off) tx (numberp (cadr tx)) (numberp (cadddr tx)))
      (progn
        (setq m (abs (- (+ (cadr tx) off) dx)))
        (if (or (null gap) (< m gap)
                (and (= m gap) (< (cadr tx) (cadr best))))
          (setq best tx gap m)
        )
      )
    )
  )
  (if best (list dx (cadddr best)))
)

;; cpg-bind keeps every outline of one section on that section's dóng.
;; The center of a side LDXKC can sit closer to the next dóng than to its own.
(defun cpg-bind (it drows cells / cell tx)
  (setq cell (if (and cells drows) (cp-u-cell it cells) nil))
  (setq tx (if cell (cp-cell-tim cell drows) nil))
  (if (numberp tx) tx (if drows (cpg-near (bc-mid it 0) drows) nil))
)

(defun cpg-bind-demo (/ it cells)
  (setq it (list "o" 8.0 1.0 14.0 3.0))
  (setq cells (list (list (list "w" -8.0 0.0 12.0 5.0))))
  (if (or (not (equal (cpg-near 11.0 (list 0.0 20.0)) 20.0 1e-6))
          (not (equal (cpg-bind it (list 0.0 20.0) cells) 0.0 1e-6))
          (not (equal (cpg-bind it (list 0.0 20.0) nil) 20.0 1e-6)))
    (princ "\ncpg-bind-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cpg-bind-demo nil))
  (princ "\ncpg-bind-demo failed")
)

;; cpg-disk is T when the box meets the scan circle. No radius means no limit.
(defun cpg-disk (it cen rad / cx cy x0 y0 x1 y1 dx dy)
  (cond
    ( (or (null cen) (not (numberp rad)) (<= rad 0.0)) T )
    ( (or (null it) (not (numberp (nth 1 it)))) nil )
    ( T
      (setq cx (car cen) cy (cadr cen))
      (setq x0 (min (nth 1 it) (nth 3 it)) y0 (min (nth 2 it) (nth 4 it)))
      (setq x1 (max (nth 1 it) (nth 3 it)) y1 (max (nth 2 it) (nth 4 it)))
      (setq dx (if (< cx x0) (- x0 cx) (if (> cx x1) (- cx x1) 0.0)))
      (setq dy (if (< cy y0) (- y0 cy) (if (> cy y1) (- cy y1) 0.0)))
      (<= (+ (* dx dx) (* dy dy)) (* rad rad)) )
  )
)

;; Radius and CSV use one centre per matched dong, with the same text choice.
(defun cpg-cens (txs dxs off / out tx dx lanes texts keep)
  (foreach tx txs
    (if (and tx (numberp (car tx)) (numberp (cadr tx)))
      (progn
        (setq dx (cpg-dong (car tx) dxs off))
        (if (numberp dx)
          (progn
            (if (not (member dx lanes)) (setq lanes (cons dx lanes)))
            (setq texts (cons (list dx (car tx) nil (cadr tx)) texts))
          )
        )
      )
    )
  )
  (foreach dx (vl-sort lanes '<)
    (setq keep nil)
    (foreach tx texts
      (if (= (car tx) dx) (setq keep (cons tx keep)))
    )
    (setq out (cons (cpg-cen dx (reverse keep) off) out))
  )
  (reverse out)
)

;; cpg-tim-near is the center closest to a picked point.
(defun cpg-tim-near (pt pts / best bd d p)
  (foreach p pts
    (setq d (distance pt p))
    ;; An exact tie keeps the smaller dóng X whatever the scan order.
    (if (or (null bd) (< d bd)
            (and (equal d bd 1e-9) (< (car p) (car best))))
      (setq bd d best p)
    )
  )
  best
)

;; cpg-x-hit is T when the outline's X range meets [x-rad, x+rad].
;; This is the horizontal reach around one dóng, ignoring Y.
(defun cpg-x-hit (it x rad / x0 x1)
  (if (and it (numberp x) (numberp rad) (> rad 0.0)
           (numberp (nth 1 it)) (numberp (nth 3 it)))
    (progn
      (setq x0 (min (nth 1 it) (nth 3 it)) x1 (max (nth 1 it) (nth 3 it)))
      (not (or (< x1 (- x rad)) (> x0 (+ x rad))))
    )
  )
)

(defun cpg-disk-demo (/ pts hit)
  (setq pts (cpg-cens (list (list 0.5 9.0) (list 20.5 3.0)) (list 0.0 20.0) -0.5))
  (setq hit (cpg-tim-near (list 1.0 0.0) pts))
  (if (or (not (cpg-disk (list "a" -1.0 -1.0 1.0 1.0) (list 0.0 0.0) 10.0))
          (cpg-disk (list "a" 11.0 0.0 12.0 1.0) (list 0.0 0.0) 10.0)
          (not (cpg-disk (list "a" 11.0 0.0 12.0 1.0) (list 0.0 0.0) nil))
          (not (cpg-disk (list "a" 9.0 0.0 12.0 1.0) (list 0.0 0.0) 10.0))
          (cpg-cens nil (list 0.0) 0.0)
          (null hit)
          (not (equal (car hit) 0.0 1e-6))
          (not (equal (cadr hit) 9.0 1e-6))
          (not (equal (cpg-own 9.0 (list 0.0 200.0) (list 0.0)) 0.0 1e-6))
          (cpg-own 190.0 (list 0.0 200.0) (list 0.0))
          (not (equal (cpg-own 190.0 (list 0.0 200.0) (list 0.0 200.0)) 200.0 1e-6))
          (cpg-own 9.0 nil (list 0.0))
          (not (equal (cadr (cpg-cen 0.0 (list (list "e" 0.4 "Km" 9.0)
                                                (list "e" 20.0 "Km" 3.0)) 0.0)) 9.0 1e-6))
          (not (cpg-disk (list "a" 8.0 0.0 14.0 1.0) (list 0.0 9.0) 12.0))
          (cpg-disk (list "a" 8.0 0.0 14.0 1.0) (list 0.0 9.0) 10.0)
          (not (cpg-x-hit (list "a" 8.0 0.0 14.0 1.0) 0.0 12.0))
          (cpg-x-hit (list "a" 11.0 0.0 12.0 1.0) 0.0 10.0)
          (cpg-x-hit (list "a" 8.0 0.0 14.0 1.0) 0.0 nil))
    (princ "\ncpg-disk-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cpg-disk-demo nil))
  (princ "\ncpg-disk-demo failed")
)

;; cpg-sects is the section cells in the scan window, without result outlines.
;; tlay may be one layer name or a one-item list. A failed gather binds by center.
(defun cpg-sects (box tlay / gbox got one)
  (setq gbox box)
  (if (null gbox)
    (setq gbox (list (list (car (getvar "EXTMIN")) (cadr (getvar "EXTMIN")))
                     (list (car (getvar "EXTMAX")) (cadr (getvar "EXTMAX")))))
  )
  (setq one (if (= (type tlay) 'STR) tlay (if (and tlay (= (type (car tlay)) 'STR)) (car tlay) nil)))
  (setq got (vl-catch-all-apply 'bc-gather (list gbox nil)))
  (if (vl-catch-all-error-p got)
    nil
    (progn
      (setq got (vl-catch-all-apply 'cp-wall-drop (list (cadr got) one)))
      (if (vl-catch-all-error-p got) nil (bc-cells got))
    )
  )
)

;; cpg-dup-x is T when two adjacent dong X values are the same within 1e-6.
(defun cpg-dup-x (xs / prev hit)
  (foreach v xs
    (if (and prev (<= (abs (- v prev)) 1e-6)) (setq hit T))
    (setq prev v)
  )
  hit
)

;; cpg-aea matches src/kcs_core/calc.py: L * (A1 + A2) / 2 at full precision.
(defun cpg-aea (a1 a2 L)
  (* L (/ (+ a1 a2) 2.0))
)

;; cpg-fixed rounds half up without a 32-bit fix of the scaled value.
;; ponytail: the scale-relative epsilon absorbs float error at large magnitudes (1e9 at 3 places).
(defun cpg-fixed (v n dec / sign ip scale frac s)
  (if (not (numberp v))
    ""
    (progn
      (setq sign (if (< v 0.0) "-" ""))
      (setq v (abs v))
      (setq ip (fix v))
      (setq scale (expt 10.0 n))
      (setq frac (fix (+ (* (- v ip) scale) 0.5 (* scale 1e-6))))
      (if (>= frac scale)
        (setq ip (1+ ip) frac 0)
      )
      (setq s (itoa frac))
      (strcat sign (itoa ip) dec
              (substr "000000000000" 1 (- n (strlen s)))
              s)
    )
  )
)

;; cpg-cell writes a blank for a missing number, never a zero.
(defun cpg-cell (v n dec)
  (if (numberp v) (cpg-fixed v n dec) "")
)

;; cpg-intervals returns (metres A-LDXKC A-TC L V-LDXKC V-TC) per row.
;; The first L and both volumes are nil; a nil area never becomes a zero volume.
(defun cpg-intervals (rows / out prev m a1 a2 L v1 v2)
  (setq out nil prev nil)
  (foreach r rows
    (setq m (car r) a1 (cadr r) a2 (caddr r))
    (if prev
      (progn
        (setq L (- m (car prev)))
        (setq v1 (if (and (numberp (cadr prev)) (numberp a1))
                   (cpg-aea (cadr prev) a1 L)
                   nil))
        (setq v2 (if (and (numberp (caddr prev)) (numberp a2))
                   (cpg-aea (caddr prev) a2 L)
                   nil))
      )
      (setq L nil v1 nil v2 nil)
    )
    (setq out (cons (list m a1 a2 L v1 v2) out))
    (setq prev r)
  )
  (reverse out)
)

;; cpg-to-m2 scales a drawing-unit area to m2 and labels the unit honestly.
(defun cpg-to-m2 (a u)
  (cond
    ( (= u 4) (list (/ a 1e6) "m2" nil) )
    ( (= u 5) (list (/ a 1e4) "m2" nil) )
    ( (= u 6) (list a "m2" nil) )
    ( (= u 0) (list a "m2" T) )
    ( T (list a "raw" T) )
  )
)

;; cpg-dq-l doubles every quote in a field.
(defun cpg-dq-l (cs)
  (if cs
    (strcat (if (= (car cs) 34)
              (strcat (vl-list->string (list 34)) (vl-list->string (list 34)))
              (vl-list->string (list (car cs))))
            (cpg-dq-l (cdr cs)))
    ""
  )
)

;; cpg-csv-f quotes one field only when it contains the separator or a quote.
(defun cpg-csv-f (f sep / q)
  (if (/= (type f) 'STR) (setq f ""))
  (setq q (vl-list->string (list 34)))
  (if (or (cpg-at f sep) (cpg-at f q))
    (strcat q (cpg-dq-l (vl-string->list f)) q)
    f
  )
)

;; cpg-csv joins fields with the separator Excel will use.
(defun cpg-csv (fields sep / out first)
  (setq out "" first T)
  (foreach f fields
    (setq out (if first (cpg-csv-f f sep) (strcat out sep (cpg-csv-f f sep))))
    (setq first nil)
  )
  out
)

;; cpg-export writes one CSV for one station layer and a KL layer list.
;; Registered guides, not the source Dóng TK layer, own every row. Read-only: it
;; never edits or saves the drawing, never opens a template, and never writes a
;; workbook.
(defun cpg-export (tlay klays box rad / kl recs en ed lay obj a a1 dx cen m tx best
                   bgap nbad nskip ndrop nreg n1 r rows keep prevr drops ins
                   unit ulab warn seps decs sep dec path fp nrow head notes it
                   sel i j txts txs rrows drows anchors areas cells iv0 ivs safe stop
                   fields sects cens lanes c aax ax perf total)
  (setq total (getvar "MILLISECS") perf total)
  (vl-load-com)
  (setq nbad 0 nskip 0 ndrop 0 nreg 0 nrow 0 stop nil)
  (setq tlay (cp-st-visible-lays tlay))
  ;; One entry per accepted KL layer, in pick order.
  (setq kl nil)
  (foreach lay klays
    (if (and (= (type lay) 'STR) (/= lay "") (not (member lay kl)))
      (setq kl (append kl (list lay)))
    )
  )
  (cond
    ( (null tlay)
      (setq stop "\nChưa chọn layer chữ lý trình. Tính dừng, không ghi file.") )
    ( (null kl)
      (setq stop "\nChưa chọn layer KL. Tính dừng, không ghi file.") )
  )

  (setq perf (h566-perf "KL/kiem-tra-dau-vao" perf))
  ;; Reuse one validated registration scan for both labels and circle ownership.
  ;; Station handle -> persisted axis X, without source Dóng TK or samples.
  (setq rrows (if (null stop) (cp-reg-dongs box tlay)) aax nil)
  (foreach it rrows
    (setq rec (cadr it))
    (if (numberp (cp-reg-axis rec))
      (setq aax (cons (cons (cp-reg-stag rec) (cp-reg-axis rec)) aax))
    )
  )

  (setq perf (h566-perf "KL/marker-va-truc-da-dang-ky" perf))
  ;; Station text: TEXT and MTEXT only. An ATTRIB lives inside a block.
  (if (null stop)
    (progn
      (setq sel (ssget "X" (list (cons 0 "TEXT,MTEXT") (cons 8 (bc-lay-str tlay)))))
      (setq i 0 txts nil anchors nil n1 0)
      (if sel
        (while (< i (sslength sel))
          (setq en (ssname sel i))
          (setq ed (h566-read en '(5 1)))
          (setq ax (cdr (assoc (cdr (assoc 5 ed)) aax)))
          (setq it nil dx nil)
          (if (cp-source-visible-p en)
            (setq it (vl-catch-all-apply 'bc-ent-box (list en))
                  dx (vl-catch-all-apply 'kg-text-x-read (list en))))
          (if (and (not (vl-catch-all-error-p it))
                   (not (vl-catch-all-error-p dx)) (numberp dx))
            (progn
              (setq n1 (1+ n1))
              (if (numberp ax) (setq anchors (cons ax anchors)))
              (if (or (null box) (bc-meet it box))
                (setq txts (cons (list en dx (cdr (assoc 1 ed))
                                       (bc-mid it 1) ax) txts))
              )
            )
          )
          (setq i (1+ i))
        )
      )
      (if (null txts)
        (setq stop (if (> n1 0)
                     (strcat "\nCó " (itoa n1)
                             " chữ trên layer, không chữ nào trong vùng quét."
                             " Tính dừng, không ghi file.")
                     (strcat "\nKhông thấy chữ lý trình trên layer đã chọn."
                             " Nếu lý trình nằm trong ATTRIB của block thì phải phá khối"
                             " hoặc chọn layer chữ thật. Tính dừng, không ghi file.")))
      )
    )
  )

  ;; Registered rows replace the source Dóng TK scan: only a station Đăng ký
  ;; already resolved may own a row. The circle centre is the original upper
  ;; endpoint; drows keeps the separate calibrated axis X.
  (if (null stop)
    (progn
      (setq cens (if rrows (mapcar 'car rrows)))
      (setq drows nil)
      (foreach a rrows
        (setq drows (cons (nth 3 a) drows))
      )
      (setq drows (vl-sort drows '<))
      (cond
        ( (null drows)
          (setq stop "\nKhông thấy mặt cắt nào đã Đăng ký trong vùng quét. Tính dừng, không ghi file.") )
        ( (cpg-dup-x drows)
          (setq keep nil prevr nil j 0)
          (foreach dx drows
            (if (and prevr (<= (abs (- dx prevr)) 1e-6))
              (setq j (1+ j))
              (setq keep (cons dx keep) prevr dx)
            )
          )
          (setq drows (reverse keep))
          (princ (strcat "\nGộp " (itoa j) " dóng trùng X thành một mặt cắt.")) )
      )
    )
  )

  ;; Station centres for assignment are the registered rows themselves. lanes is
  ;; the unique registered X list the closed-outline binding uses.
  (if (null stop)
    (progn
      (setq lanes drows)
      (if (null cens)
        (setq stop "\nKhông có mặt cắt đã Đăng ký. Tính dừng, không ghi file.")
      )
    )
  )

  (setq perf (h566-perf "KL/doc-ly-trinh-va-ghep-truc" perf))
  ;; Sum closed KL outlines on a scanned dóng. The box may miss the window.
  (if (null stop)
    (progn
      (setq recs (bc-records kl))
      (setq perf (h566-perf "KL/doc-hop-nguon-KL" perf))
      (setq areas nil)
      ;; Circle binding never consumes section cells or unrelated source geometry.
      (setq sects (if (not (and (numberp rad) (> rad 0.0)))
                    (cpg-sects box tlay)))
      (setq perf (h566-perf "KL/chia-o-khi-khong-ban-kinh" perf))
      (foreach it recs
        (setq dx (cpg-near (bc-mid it 0) drows))
        ;; The station's own upper endpoint, never a label-Y reconstruction.
        (setq cen (cp-reg-cen-at rrows dx (list (bc-mid it 0) (bc-mid it 1))))
        (if (or (null box) (bc-meet it box) (cpg-own (bc-mid it 0) anchors drows)
                (and (numberp rad) (> rad 0.0)
                     (or (cpg-x-hit it dx rad)
                         (and cen (cpg-disk it cen rad)))))
          (progn
            (setq en (car it))
            (setq lay (cdr (assoc 8 (h566-read en '(8)))))
            (setq obj (vl-catch-all-apply 'vlax-ename->vla-object (list en)))
            (setq a (if (vl-catch-all-error-p obj)
                      nil
                      (vl-catch-all-apply 'vlax-curve-getArea (list obj))))
            (if (vl-catch-all-error-p a) (setq a nil))
            (if (and (tb-closed-p en) (numberp a) (> a 0.0))
              (progn
                ;; A radius makes the station circle authoritative. Without
                ;; one, bind only to a dóng that owns a station text: an
                ;; unlabelled dóng has no row and its area would be dropped.
                (if (and (numberp rad) (> rad 0.0))
                  (progn
                    ;; Overlapping circles use the nearest XY centre, not scan order.
                    (setq keep nil)
                    (foreach c cens
                      (if (cpg-disk it c rad)
                        (setq keep (cons c keep))
                      )
                    )
                    (setq cen (cpg-tim-near (list (bc-mid it 0) (bc-mid it 1)) (reverse keep)))
                    (setq dx (if cen (cp-reg-axis-at rrows cen)))
                  )
                  (setq dx (cpg-bind it lanes sects))
                )
                (if (and dx (bc-lay-has lay kl))
                  (setq areas (cons (list dx lay a) areas))
                )
              )
            )
          )
        )
      )
      ;; REGION entities are not polylines; name them instead of summing them.
      (setq keep (cp-st-visible-lays kl))
      (setq sel (if keep (ssget "X" (list (cons 0 "REGION") (cons 8 (bc-lay-str keep))))))
      (setq nreg 0 i 0)
      (if sel
        (while (< i (sslength sel))
          (if (cp-source-visible-p (ssname sel i)) (setq nreg (1+ nreg)))
          (setq i (1+ i))))
      (if (> nreg 0)
        (princ (strcat "\nBỏ qua " (itoa nreg)
                       " REGION trên các layer KL; không cộng vào diện tích."))
      )
    )
  )

  (setq perf (h566-perf "KL/dien-tich-gan-mat-cat-va-REGION" perf))
  ;; One row per dong: the nearest station text, then each layer's (area count).
  (if (null stop)
    (progn
      (setq txs nil)
      (foreach tx txts
        (setq m (cpg-station-m (caddr tx)))
        (if m
          (progn
            ;; The text's own persisted axis must be one of the scanned rows:
            ;; an unregistered label never borrows the nearest dóng.
            (setq ax (nth 4 tx))
            (setq dx (if (and (numberp ax) (member ax drows)) ax))
            (if (numberp dx)
              (setq txs (cons (list dx (cpg-flat (caddr tx)) (cadr tx) m) txs))
            )
          )
          (setq nbad (1+ nbad))
        )
      )
      (setq rows nil)
      (foreach dx drows
        (setq best nil bgap nil drops nil)
        (foreach tx txs
          (if (= (car tx) dx)
            (progn
              (setq m (abs (- (car tx) dx)))
              (cond
                ( (null bgap) (setq best tx bgap m) )
                ( (< m bgap)
                  (setq drops (cons (cadr best) drops)
                        ndrop (1+ ndrop) best tx bgap m) )
                ( (and (= m bgap) (< (caddr tx) (caddr best)))
                  (setq drops (cons (cadr best) drops)
                        ndrop (1+ ndrop) best tx bgap m) )
                ( T (setq drops (cons (cadr tx) drops) ndrop (1+ ndrop)) )
              )
            )
          )
        )
        (foreach d drops
          (princ (strcat "\nBỏ chữ lý trình thừa trên dóng: " d)))
        (cond
          ( (null best) (setq nskip (1+ nskip)) )
          ( T
            (setq cells nil)
            (foreach lay kl
              (setq a1 nil n1 0)
              (foreach it areas
                (if (and (equal (car it) dx 1e-9) (bc-lay-has (cadr it) (list lay)))
                  (setq a1 (if a1 (+ a1 (caddr it)) (caddr it)) n1 (1+ n1))
                )
              )
              (setq cells (append cells (list (list a1 n1))))
            )
            (setq rows (cons (list (cadddr best) (cadr best) dx cells) rows))
          )
        )
      )
      ;; Row order is fixed before any interval call.
      (setq rows (vl-sort rows
                    '(lambda (a b)
                       (if (= (car a) (car b))
                         (< (nth 2 a) (nth 2 b))
                         (< (car a) (car b))))))
      (setq keep nil prevr nil)
      (foreach r rows
        (if (and prevr (= (car r) (car prevr)))
          (princ (strcat "\nHai dóng cùng lý trình " (cpg-fixed (car r) 3 ".")
                         " (X " (cpg-fixed (nth 2 prevr) 3 ".")
                         " và X " (cpg-fixed (nth 2 r) 3 ".")
                         "); giữ dóng X nhỏ hơn, bỏ dòng kia."))
          (setq keep (cons r keep))
        )
        (setq prevr r)
      )
      (setq rows (reverse keep))
    )
  )

  (setq perf (h566-perf "KL/cong-va-sap-dong" perf))
  ;; INSUNITS labels the areas. The CSV is stations and m2 only.
  (if (null stop)
    (progn
      (setq ins (getvar "INSUNITS"))
      (setq unit (cpg-to-m2 1.0 ins))
      (setq ulab (cadr unit) warn (caddr unit))
    )
  )

  ;; Header is stations and one m2 column per KL layer.
  (if (null stop)
    (progn
      (cond
        ( (= ulab "raw")
          (progn
            (princ (strcat "\nINSUNITS không phải mm, cm, hay mét."
                           " Diện tích ghi theo đơn vị bản vẽ."))
            (setq head (list "Ly trinh" "Ly trinh (m)"))
            (foreach lay kl
              (setq head (append head (list (strcat "DT " lay))))
            )
          )
        )
        ( T
          (setq head (list "Ly trinh" "Ly trinh (m)"))
          (foreach lay kl
            (setq head (append head (list (strcat "DT " lay " (m2)"))))
          )
        )
      )
      (if (and warn (= ins 0)) (princ "\nINSUNITS = 0, giả định mét."))
    )
  )

  ;; A layer name crosses into the file: refuse the separator, a quote, a
  ;; newline, or a leading formula character before the file dialog opens.
  (if (null stop)
    (progn
      (setq decs (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sDecimal"))
      (setq seps (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sList"))
      (setq dec (if (and (= (type decs) 'STR) (/= decs "")) decs "."))
      (setq sep (if (and (= (type seps) 'STR) (/= seps "") (/= seps dec)) seps ","))
      (setq safe T)
      (foreach lay kl
        (if (null (cpg-safe-lay lay sep))
          (progn
            (princ (strcat "\nLayer " lay " có dấu phân cách, dấu nháy, xuống dòng,"
                           " hoặc ký tự công thức ở đầu. Tính dừng, không ghi file."))
            (setq safe nil)
          )
        )
      )
      (if safe
        (progn
          (setq perf (h566-perf "KL/chuan-bi-CSV" perf))
          (h566-perf "KL/tong-truoc-hop-file" total)
          (setq path (getfiled "Xuất CSV Ly Trinh" "" "csv" 1))
          (setq perf (h566-perf "KL/hop-chon-file" perf))
          (setq fp (if path (open path "w") nil))
          (cond
            ( (null fp)
              (princ "\nChưa chọn đường dẫn hoặc không mở được file. Tính dừng, không ghi file.") )
            ( T
              (write-line (strcat "sep=" sep) fp)
              (write-line (cpg-csv head sep) fp)
              (foreach r rows
                (setq cells (nth 3 r))
                (setq fields (list (nth 1 r) (cpg-cell (car r) 3 dec)))
                (setq j 0)
                (foreach lay kl
                  (setq a (car (nth j cells)))
                  (setq fields (append fields
                                 (list (cpg-cell
                                         (if a (car (cpg-to-m2 a ins)) nil)
                                         3 dec))))
                  (setq j (1+ j))
                )
                (write-line (cpg-csv fields sep) fp)
                (setq nrow (1+ nrow))
              )
              (close fp)
              (princ (strcat "\nTính đã ghi " (itoa nrow) " mặt cắt vào " path
                             ", bỏ " (itoa nskip) " dóng không có chữ, "
                             (itoa nbad) " chữ không đọc được lý trình, "
                             (itoa ndrop) " chữ thừa trên một dóng, "
                             (itoa nreg) " REGION."))
            )
          )
        )
      )
    )
  )
  (if stop (princ stop))
  (h566-perf "KL/tao-ghi-CSV-hoac-dung" perf)
  (h566-perf "KL/tong-gom-hop-file" total)
  (princ)
)

;; cpg-safe-lay refuses a layer name that would break the CSV header or the
;; command line: the separator, a quote, a newline, or a leading formula char.
(defun cpg-safe-lay (lay sep / cs)
  (if (= (type lay) 'STR)
    (progn
      (setq cs (vl-string->list lay))
      (cond
        ( (or (null cs)
              (= (car cs) 61) (= (car cs) 43)
              (= (car cs) 45) (= (car cs) 64))
          nil )
        ( (or (cpg-at lay sep) (cpg-at lay (vl-list->string (list 34))))
          nil )
        ( (member 10 cs) nil )
        ( (member 13 cs) nil )
        ( T lay )
      )
    )
  )
)

;; c:CPDGX selects a station layer, then exports its registered default layers.
;; It neither remeasures a source TK sample nor changes the shared GUI settings.
(defun c:CPDGX ( / txt)
  (setq txt (cpg-pick "\nChọn chữ lý trình mẫu: " T))
  (if txt
    (cpg-export (list (car txt))
                (list "566_CPDG_LDXKC" "566_CPDG_TC") nil nil)
    (princ "\nChưa chọn chữ lý trình. CPDGX dừng, không ghi file.")
  )
  (princ)
)

(gui-snap-once)
