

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
(defun cp-bo-try (pt bset outlay / last n nxt ed2 ok tick news)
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
      ;; DAP/BOUNDARY times only this native -BOUNDARY request. The DAP worker
      ;; prints it nested inside its own DAP/bo phase and DAP/tong total, so it
      ;; is never added to those intervals a second time.
      (if (equal outlay "566_LOPDAP") (setq tick (getvar "MILLISECS")))
      (setq ok (cp-cmd (list "_.-BOUNDARY" "_A" "_B" "_N" bset "" "" (trans pt 0 1) "")))
      (if (equal outlay "566_LOPDAP") (h566-perf "DAP/BOUNDARY" tick))
      (cp-stage "-BOUNDARY trả điều khiển")
      (cp-stage (strcat "sau bo CMDACTIVE=" (itoa (getvar "CMDACTIVE"))))
      (cond
        ( (= (getvar "CMDACTIVE") 0)
          (if ok
            (progn
              (cp-stage "đếm nét sau bo")
              (setq news (h566-tail last) n (length news))
              (cp-stage (strcat "đếm nét mới " (itoa n)))
              (if (> n 0)
                (progn
                  (foreach nxt news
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
          (princ "\nLệnh bo còn hoạt động; dừng đọc entity.")
          nil
        )
      )
    )
  )
)