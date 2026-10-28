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

