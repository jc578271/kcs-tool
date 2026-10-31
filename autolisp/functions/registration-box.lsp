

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
                              ;; Generated GUIDEs name one fixed output layer;
                              ;; their payload still records the source layer.
                              (and (= role "GUIDE")
                                   (= (strcase (cdr (assoc 8 ed))) "H566_DONGTK"))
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