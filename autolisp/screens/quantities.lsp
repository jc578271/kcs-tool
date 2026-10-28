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

