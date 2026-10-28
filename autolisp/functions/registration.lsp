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

(defun h566-op-giuak98 ( / olderr osmd cmdch uopen ent ed etyp lay badch wc ltab f70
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

