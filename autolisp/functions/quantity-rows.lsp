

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