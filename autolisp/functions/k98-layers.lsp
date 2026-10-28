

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
