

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

