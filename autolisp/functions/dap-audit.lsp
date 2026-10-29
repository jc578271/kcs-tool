
;; cp-dap-fail / cp-dap-gap are failure-only DAP diagnostics. They change no
;; drawing and no decision: the shared predicate still returns T/nil. One
;; rejected OWNED new result prints exactly one line, so a quiet successful fill
;; gains nothing. cp-dap-face is the one decision helper here: it keeps the
;; seed's source component. No source contact keeps the full shared interval.
(defun cp-dap-fail (why)
  (if (null *CP-DAP-WHY*) (setq *CP-DAP-WHY* why))
  nil)

;; The FIRST uncovered source edge and its merged candidate coverage, measured
;; along that edge. Reuses the coverage loop's own numbers; no extra read.
(defun cp-dap-gap (sa len cuts)
  (if (null *CP-DAP-GAP*)
    (setq *CP-DAP-GAP*
      (strcat "canh=(" (rtos (car (car sa)) 2 3) "," (rtos (cadr (car sa)) 2 3)
              ")-(" (rtos (car (cadr sa)) 2 3) "," (rtos (cadr (cadr sa)) 2 3)
              ") dai=" (rtos len 2 3)
              " phu=" (if cuts
                        (strcat (itoa (length cuts)) "x[" (rtos (car (car cuts)) 2 3) ","
                                (rtos (cdr (car cuts)) 2 3) "]")
                        "0")))))

;; A REAL contact between the selected Taluy and the selected bottom closes the
;; seed's source component; source edges beyond it belong to another face.
;; Collinear, inseparable or seed-aligned contacts refuse: never invent which
;; side owns the seed. New bounds are real contacts; other bounds stay original.
(defun cp-dap-face (top bot lo hi sx / xs bad sa sb a b c d ab cd den lab lcd tv x uniq left right path prev p dx dir)
  (setq xs nil)
  (foreach sa (tb-pts-segs top)
    (foreach sb (tb-pts-segs bot)
      (if (cp-reg-seg-cross (car sa) (cadr sa) (car sb) (cadr sb))
        (progn
          (setq a (car sa) b (cadr sa) c (car sb) d (cadr sb)
                ab (tb-v- b a) cd (tb-v- d c) den (tb-cross ab cd)
                lab (tb-len ab) lcd (tb-len cd))
          (if (or (<= lab 1e-9) (<= lcd 1e-9)
                  (< (abs den) (* 1e-9 lab lcd)))
            (setq bad T)
            (progn
              (setq tv (/ (tb-cross (tb-v- c a) cd) den)
                    x (+ (car a) (* tv (car ab))))
              (if (and (> x (+ lo 1e-9)) (< x (- hi 1e-9)))
                (setq xs (cons x xs)))))))))
  ;; X-only contacts cannot separate a path that doubles back. No contact
  ;; keeps the original full-span checks; vertical stair legs remain valid.
  (if xs
    (foreach path (list top bot)
      (setq prev (car path) dir nil)
      (foreach p (cdr path)
        (setq dx (- (car p) (car prev)))
        (if (> (abs dx) 1e-9)
          (progn (if (and dir (< (* dir dx) 0.0)) (setq bad T)) (setq dir dx)))
        (setq prev p))))
  (if bad
    nil
    (progn
      (setq uniq nil)
      (foreach x (vl-sort xs '<)
        (if (or (null uniq) (> (abs (- x (car uniq))) 1e-6))
          (setq uniq (cons x uniq))))
      (setq left lo right hi)
      (foreach x uniq
        (cond
          ( (< x (- sx 1e-6)) (setq left (max left x)) )
          ( (> x (+ sx 1e-6)) (setq right (min right x)) )
          ( T (setq bad T) )))
      (if (and (not bad) (< left right)) (list left right)))))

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

;; Failure-only native geometry replay block. It formats only values cp-dap-valid
;; already computed (no second path/curve read) plus 3 entget metadata reads. The
;; caller wraps emission, so cleanup/count/outcome never depend on it.
(defun cp-dap-geom-path (pts / out p)
  (foreach p pts
    (setq out (cons (strcat (if out " " "") "(" (rtos (car p) 2 9)
                            "," (rtos (cadr p) 2 9) ")") out)))
  (if out (apply 'strcat (reverse out)) "unavailable"))

(defun cp-dap-geom-id (en / ed)
  (setq ed (vl-catch-all-apply 'entget (list en)))
  (if (or (null ed) (vl-catch-all-error-p ed))
    "unavailable"
    (strcat "handle=" (if (cdr (assoc 5 ed)) (cdr (assoc 5 ed)) "?")
            " type=" (if (cdr (assoc 0 ed)) (cdr (assoc 0 ed)) "?")
            " layer=" (if (cdr (assoc 8 ed)) (cdr (assoc 8 ed)) "?")
            " elev=" (if (numberp (cdr (assoc 38 ed))) (rtos (cdr (assoc 38 ed)) 2 9) "?")
            " space=" (if (cdr (assoc 410 ed)) (cdr (assoc 410 ed)) "?"))))

(defun cp-dap-geom-print (/ g why)
  (setq g *CP-DAP-GEOM* why (if *CP-DAP-WHY* *CP-DAP-WHY* ""))
  (if (and g (equal (substr why 1 10) "khong-bam-"))
    (progn
      (princ (strcat "\n[DAP-GEOM v1] seed=" (cp-dap-audit-xyz (car g))
                     " lo=" (rtos (cadr g) 2 9) " hi=" (rtos (caddr g) 2 9)
                     " face=(" (rtos (car (cadddr g)) 2 9) ","
                     (rtos (cadr (cadddr g)) 2 9) ")"))
      (princ (strcat "\n[DAP-GEOM v1] candidate " (cp-dap-geom-id (nth 7 g))))
      (princ (strcat "\n[DAP-GEOM v1] taluy " (cp-dap-geom-id (nth 8 g))))
      (princ (strcat "\n[DAP-GEOM v1] day " (cp-dap-geom-id (nth 9 g))))
      (princ (strcat "\n[DAP-GEOM v1] path-candidate n=" (itoa (length (nth 4 g)))
                     " [" (cp-dap-geom-path (nth 4 g)) "]"))
      (princ (strcat "\n[DAP-GEOM v1] path-taluy n=" (itoa (length (nth 5 g)))
                     " [" (cp-dap-geom-path (nth 5 g)) "]"))
      (princ (strcat "\n[DAP-GEOM v1] path-day n=" (itoa (length (nth 6 g)))
                     " [" (cp-dap-geom-path (nth 6 g)) "]")))))

;; Failure-only one-shot capture for a rejected OWNED NEW coverage result. It
;; writes the ACTUAL native boundary set plus the request-time view/settings to
;; ONE local text file, so a later run can separate a competing selected-source
;; path from native view-resolution loss. It never decides, accepts, moves or
;; deletes anything; an I/O failure is reported and the run continues. The path
;; is printed on every attempt so the user can send the exact file back.
(defun cp-dap-set-file (/ d)
  (setq d (vl-catch-all-apply 'getenv (list "TEMP")))
  (if (or (vl-catch-all-error-p d) (null d) (= d ""))
    (setq d (vl-catch-all-apply 'getenv (list "TMP"))))
  (if (or (vl-catch-all-error-p d) (null d) (= d ""))
    (setq d (vl-catch-all-apply 'getvar (list "DWGPREFIX"))))
  (if (or (vl-catch-all-error-p d) (null d) (= d "")) (setq d "."))
  (vl-filename-mktemp "h566-dap-bset-" d ".txt"))

;; The view list is the request-time snapshot, taken before HPGAPTOL and the
;; view are restored; a post-restore read would not describe the native request.
(defun cp-dap-set-view (view / i out v vals)
  (setq i 0
        vals '("viewctr-ucs" "viewsize" "screensize" "viewmode" "tilemode"
               "cvport" "viewdir" "viewtwist" "ucsorg" "ucsxdir" "ucsydir"
               "hpgaptol-request" "radius" "station-wcs"))
  (foreach v vals
    (setq out (cons (strcat (if out " " "") v "="
                            (if (nth i view) (vl-prin1-to-string (nth i view))
                              "unavailable"))
                    out)
          i (1+ i)))
  (if out (apply 'strcat (reverse out)) "unavailable"))

;; Ordered WCS vertices for a straight LINE/polyline; unsupported samples keep
;; raw DXF. Role labels name the job's own selected sources, never a guess.
(defun cp-dap-set-lines (job bset view fp / i en ed pts v role)
  (write-line "[DAP-SET v1] failure-only actual native boundary set; read-only; NOT an approval" fp)
  (write-line (strcat "seed=" (cp-dap-audit-xyz (cadr job))
                      " station=" (if (cp-xy (nth 3 job))
                                    (vl-prin1-to-string (cp-xy (nth 3 job))) "unavailable")
                      " bset=" (itoa (if bset (sslength bset) 0))) fp)
  (write-line (strcat "view " (cp-dap-set-view view)) fp)
  (setq i 0)
  (repeat (if bset (sslength bset) 0)
    (setq en (ssname bset i) ed (entget en) pts (cp-dap-audit-points en)
          v (if (member (cdr (assoc 0 ed)) '("LWPOLYLINE" "POLYLINE"))
              (vl-catch-all-apply 'h566-polyverts (list en)))
          role (cond ( (equal en (car (caddr job))) "job-taluy" )
                     ( (equal en (car (nth 4 job))) "job-day" )
                     ( T "other" )))
    (write-line (strcat "member[" (itoa i) "]="
                        (if (assoc 5 ed) (cdr (assoc 5 ed)) "unavailable")
                        " role=" role
                        " raw-DXF=" (vl-prin1-to-string ed)
                        " poly-OCS/bulges=" (if (vl-catch-all-error-p v) "unavailable"
                                              (vl-prin1-to-string v))
                        " vertices-WCS=" (if pts
                          (vl-prin1-to-string (mapcar 'cp-dap-audit-xyz pts))
                          "unavailable")) fp)
    (setq i (1+ i))))

(defun cp-dap-set-print (job bset view / path fp bad closed)
  (setq path (vl-catch-all-apply 'cp-dap-set-file nil))
  (if (vl-catch-all-error-p path) (setq path nil))
  (setq fp (if path (vl-catch-all-apply 'open (list path "w"))))
  (if (or (vl-catch-all-error-p fp) (null fp))
    (princ (strcat "\nDAP không mở được tệp chẩn đoán: " (if path path "không tạo được tên tệp mới")))
    (progn
      (setq bad (vl-catch-all-apply 'cp-dap-set-lines (list job bset view fp)))
      (setq closed (vl-catch-all-apply 'close (list fp)))
      (if (or (vl-catch-all-error-p bad) (vl-catch-all-error-p closed))
        (princ (strcat "\nDAP lỗi ghi/đóng tệp chẩn đoán: " path))
        (princ (strcat "\nDAP đã ghi tập nguồn native: " path))))))

;; Two straight XY paths are the same source, point for point. A duplicate of a
;; required source adds no view evidence and must not inflate a local fit.
(defun cp-dap-same-xy (a b / ok p q)
  (setq ok (and a b (= (length a) (length b))))
  (if ok
    (foreach p a
      (setq q (car b) b (cdr b))
      (if (or (> (abs (- (car p) (car q))) 1e-9)
              (> (abs (- (cadr p) (cadr q))) 1e-9))
        (setq ok nil))))
  ok)

;; DAP first-pass view-only local box. It starts from the ACTUAL
;; selected Taluy and bottom clipped to the validator's shared X interval, then
;; makes ONE fixed peer pass over the same gathered wall set: a peer whose
;; straight path meets that box contributes its own extent. Peers are admitted
;; against the required-source box only, never against an already grown peer
;; box; a duplicate of a required source, the full bottom and a print frame
;; therefore cannot inflate the view. No acceptance decision reads this box.
(defun cp-dap-view-box (job grp / z top bot lo hi sa p x0 y0 x1 y1
                             bx0 by0 bx1 by1 e hit it path)
  (setq z (caddr (cadr job))
        top (cp-dap-path (car (caddr job)) z)
        bot (cp-dap-path (car (nth 4 job)) z))
  (if (and top bot)
    (progn
      (setq lo (max (apply 'min (mapcar 'car top))
                    (apply 'min (mapcar 'car bot)))
            hi (min (apply 'max (mapcar 'car top))
                    (apply 'max (mapcar 'car bot))))
      (if (< lo hi)
        (progn
          ;; The validator's own clip; cp-dap-span returns WCS source edges.
          (foreach sa (append (cp-dap-span top lo hi) (cp-dap-span bot lo hi))
            (foreach p sa
              (if (null x0)
                (setq x0 (car p) y0 (cadr p) x1 (car p) y1 (cadr p))
                (setq x0 (min x0 (car p)) y0 (min y0 (cadr p))
                      x1 (max x1 (car p)) y1 (max y1 (cadr p))))))
          (if x0
            (progn
              (setq bx0 x0 by0 y0 bx1 x1 by1 y1)
              (foreach it grp
                (if (and it
                         (not (equal (car it) (car (caddr job))))
                         (not (equal (car it) (car (nth 4 job)))))
                  (progn
                    (setq path (cp-dap-path (car it) z))
                    (if (and path
                             (not (cp-dap-same-xy path top))
                             (not (cp-dap-same-xy path bot)))
                      (progn
                        (setq hit nil)
                        (foreach p path
                          (if (and (>= (car p) bx0) (<= (car p) bx1)
                                   (>= (cadr p) by0) (<= (cadr p) by1))
                            (setq hit T)))
                        (foreach e (list (list (list bx0 by0) (list bx1 by0))
                                         (list (list bx1 by0) (list bx1 by1))
                                         (list (list bx1 by1) (list bx0 by1))
                                         (list (list bx0 by1) (list bx0 by0)))
                          (foreach sa (tb-pts-segs path)
                            (if (cp-reg-seg-cross (car sa) (cadr sa) (car e) (cadr e))
                              (setq hit T))))
                        (if hit
                          (foreach p path
                            (setq x0 (min x0 (car p)) y0 (min y0 (cadr p))
                                  x1 (max x1 (car p)) y1 (max y1 (cadr p))))))))))
              (list x0 y0 x1 y1))))))))

