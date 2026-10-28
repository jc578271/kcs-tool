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

(defun cp-source-visible-p (en / ed)
  (and en (setq ed (h566-read en '(8 60)))
       (= 0 (cdr (assoc 60 ed)))
       (not (cp-output-layer-p (cdr (assoc 8 ed))))
       (cp-lay-visible-p (cdr (assoc 8 ed)))))

;; h566-retag is the one output setter. A material result keeps its own ACI
;; even when the new entity inherited a TrueColor; H566_BO stays white.
;; Setting the ACI clears any inherited TrueColor, so the visible color cannot
;; keep a stale RGB value even on an already-existing layer.
(defun h566-retag (en layer / obj)
  (setq obj (vlax-ename->vla-object en))
  (vla-put-Layer obj layer)
  (vla-put-Color obj (cp-mat-aci layer)))

