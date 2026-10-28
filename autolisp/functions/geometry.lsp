;; ---------------------------------------------------------------------------
;; c:CPDG takes each open U (three or more segments) on the one K98 layer list
;; when it touches a lý trình station circle of the CPDG radius, then classes
;; it by its horizontal gap to that station's dóng TK X: the two farthest
;; objects are LDXKC and the rest TC. Two objects are both LDXKC when both
;; gaps are positive and both TC when both are zero; anything else refuses.
;; Each center seeds BOUNDARY on that class's result layer.
;; APPLOAD this file in a drawing you opened yourself, then run CPDG.
;; The command never opens a drawing and never writes a drawing to disk.
;; One U reverts the new outlines. Curves already on a target layer stay.
;; ---------------------------------------------------------------------------

(defun cp-inside (pt segs / px py hit n sa a b x1 y1 x2 y2 dx dy ln2 u qx qy d cross)
  (if (null segs)
    nil
    (progn
      (setq px (car pt) py (cadr pt) hit nil n 0)
      (foreach sa segs
        (setq a (car sa) b (cadr sa))
        (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
        (setq dx (- x2 x1) dy (- y2 y1) ln2 (+ (* dx dx) (* dy dy)))
        (if (< ln2 1e-18)
          (setq d (distance (list px py) (list x1 y1)))
          (progn
            (setq u (/ (+ (* (- px x1) dx) (* (- py y1) dy)) ln2))
            (if (< u 0.0) (setq u 0.0))
            (if (> u 1.0) (setq u 1.0))
            (setq qx (+ x1 (* u dx)) qy (+ y1 (* u dy)))
            (setq d (distance (list px py) (list qx qy)))
          )
        )
        (if (<= d 1e-6) (setq hit T))
      )
      (if hit
        nil
        (progn
          (foreach sa segs
            (setq a (car sa) b (cadr sa))
            (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
            (if (or (and (<= y1 py) (< py y2))
                    (and (<= y2 py) (< py y1)))
              (progn
                (setq cross (+ x1 (* (/ (- py y1) (- y2 y1)) (- x2 x1))))
                (if (< px cross) (setq n (1+ n)))
              )
            )
          )
          (= 1 (logand n 1))
        )
      )
    )
  )
)

(defun cp-inside-demo (/ sq cen out mid)
  (setq sq (list
             (list (list 0 0) (list 1 0))
             (list (list 1 0) (list 1 1))
             (list (list 1 1) (list 0 1))
             (list (list 0 1) (list 0 0))))
  (setq cen (cp-inside (list 0.5 0.5) sq))
  (setq out (cp-inside (list 2 2) sq))
  (setq mid (cp-inside (list 0.5 0) sq))
  (if (and cen (not out) (not mid))
    T
    (progn
      (princ "\ncp-inside-demo failed")
      nil
    )
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cp-inside-demo nil))
  (princ "\ncp-inside-demo failed")
)

(defun cp-curve-segs (ent / segs a b i p0 p1 pts miss)
  (if (or (and ent (listp ent) (listp (car ent)) (listp (caar ent)))
          (cp-source-visible-p ent))
    (progn
  (if (and ent (listp ent) (listp (car ent)) (listp (caar ent)))
    (setq segs ent)
    (setq segs (kg-segs ent))
  )
  (if segs
    segs
    (progn
      ;; ponytail: even-odd on the drawn segments. A gap is a miss. Eight chords when the segment helper returns nothing.
      (setq a (vl-catch-all-apply 'vlax-curve-getStartParam (list ent)))
      (setq b (vl-catch-all-apply 'vlax-curve-getEndParam (list ent)))
      (if (or (vl-catch-all-error-p a) (vl-catch-all-error-p b)
              (not (numberp a)) (not (numberp b)))
        nil
        (progn
          (setq pts nil i 0 miss nil)
          (while (and (not miss) (<= i 8))
            (setq p0 (vl-catch-all-apply 'vlax-curve-getPointAtParam
                      (list ent (+ a (* (/ (float i) 8.0) (- b a))))))
            (if (or (vl-catch-all-error-p p0) (not (listp p0)))
              (setq miss T)
              (setq pts (cons p0 pts))
            )
            (setq i (1+ i))
          )
          (if (or miss (/= (length pts) 9))
            nil
            (progn
              (setq pts (reverse pts) segs nil i 0)
              (while (< i 8)
                (setq p0 (nth i pts) p1 (nth (1+ i) pts))
                (setq segs (cons (list p0 p1) segs))
                (setq i (1+ i))
              )
              (reverse segs)
            )
          )
        )
      )
    )
  )
)
  )
)

(defun cp-hit (pt segs gap / px py sa a b x1 y1 x2 y2 dx dy ln2 u qx qy d hit)
  (if (or (null pt) (null segs))
    nil
    (progn
      (setq px (car pt) py (cadr pt) hit nil)
      (foreach sa segs
        (if (not hit)
          (progn
            (setq a (car sa) b (cadr sa))
            (setq x1 (car a) y1 (cadr a) x2 (car b) y2 (cadr b))
            (setq dx (- x2 x1) dy (- y2 y1) ln2 (+ (* dx dx) (* dy dy)))
            (if (< ln2 1e-18)
              (setq d (distance (list px py) (list x1 y1)))
              (progn
                (setq u (/ (+ (* (- px x1) dx) (* (- py y1) dy)) ln2))
                (if (< u 0.0) (setq u 0.0))
                (if (> u 1.0) (setq u 1.0))
                (setq qx (+ x1 (* u dx)) qy (+ y1 (* u dy)))
                (setq d (distance (list px py) (list qx qy)))
              )
            )
            (if (<= d gap) (setq hit T))
          )
        )
      )
      hit
    )
  )
)

(defun cp-ok (p segs avoid gap)
  (and (cp-inside p segs)
       (not (cp-hit p segs gap))
       (not (cp-hit p avoid gap)))
)

(defun cp-seed (segs avoid / x0 y0 x1 y1 sa p a b cx cy diag off dx dy ln mx my hit q ix iy gap)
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
      (setq off (max 0.01 (* 0.01 diag)))
      (setq hit (list cx cy 0.0))
      (if (cp-ok hit segs avoid gap)
        hit
        (progn
          (setq hit nil)
          (foreach sa segs
            (if (null hit)
              (progn
                (setq a (car sa) b (cadr sa))
                (setq mx (/ (+ (car a) (car b)) 2.0))
                (setq my (/ (+ (cadr a) (cadr b)) 2.0))
                (setq dx (- (car b) (car a)) dy (- (cadr b) (cadr a)))
                (setq ln (sqrt (+ (* dx dx) (* dy dy))))
                (if (> ln 1e-12)
                  (progn
                    (setq q (list (+ mx (* off (/ (- dy) ln)))
                                  (+ my (* off (/ dx ln)))
                                  0.0))
                    (if (cp-ok q segs avoid gap)
                      (setq hit q)
                      (progn
                        (setq q (list (- mx (* off (/ (- dy) ln)))
                                      (- my (* off (/ dx ln)))
                                      0.0))
                        (if (cp-ok q segs avoid gap) (setq hit q))
                      )
                    )
                  )
                )
              )
            )
          )
          (if (null hit)
            (progn
              (setq ix 1)
              (while (and (null hit) (<= ix 6))
                (setq iy 1)
                (while (and (null hit) (<= iy 6))
                  (setq q (list (+ x0 (* (/ (float ix) 7.0) (- x1 x0)))
                                (+ y0 (* (/ (float iy) 7.0) (- y1 y0)))
                                0.0))
                  (if (cp-ok q segs avoid gap) (setq hit q))
                  (setq iy (1+ iy))
                )
                (setq ix (1+ ix))
              )
            )
          )
          hit
        )
      )
    )
  )
)

;; cp-lay-bad is T when lay is missing or its layer is frozen or locked.
(defun cp-lay-bad (lay / ltab f70)
  (setq ltab (if lay (tblsearch "LAYER" lay) nil))
  (setq f70 (if ltab (cdr (assoc 70 ltab)) nil))
  (or (null ltab) (not (numberp f70))
      (/= 0 (logand 1 f70)) (/= 0 (logand 4 f70)))
)

;; cp-lay creates the named layer if needed and returns it, or nil when it is still missing.
;; An existing layer is reused as it is; a new material layer gets its own ACI.
(defun cp-lay (name aci)
  (if (null (tblsearch "LAYER" name))
    (entmake (list (cons 0 "LAYER")
                   (cons 100 "AcDbSymbolTableRecord")
                   (cons 100 "AcDbLayerTableRecord")
                   (cons 2 name)
                   (cons 70 0)
                   (cons 62 aci)
                   (cons 6 "Continuous")))
  )
  (if (tblsearch "LAYER" name) name nil)
)

(defun cp-ss-ents (ss / i out)
  (setq out nil i 0)
  (while (and ss (< i (sslength ss)))
    (setq out (cons (ssname ss i) out))
    (setq i (1+ i))
  )
  out
)

(defun cp-has-en (en lst / a hit)
  (setq hit nil)
  (foreach a lst
    (if (eq en a) (setq hit T))
  )
  hit
)

(defun cp-cen (it)
  (list (/ (+ (nth 1 it) (nth 3 it)) 2.0)
        (/ (+ (nth 2 it) (nth 4 it)) 2.0)
        0.0)
)

(defun cp-near (pt marks / best d a)
  (setq best nil)
  (foreach a marks
    (setq d (distance (list (car pt) (cadr pt))
                      (list (car (cdr a)) (cadr (cdr a)))))
    (if (or (null best) (< d (car best)))
      (setq best (list d (car a)))
    )
  )
  (if best (cadr best) nil)
)

(defun cp-both (marks / a z o)
  (setq z nil o nil)
  (foreach a marks
    (if (= (car a) 0) (setq z T))
    (if (= (car a) 1) (setq o T))
  )
  (and z o)
)

(defun cp-local-marks (cell tcpick ldxp / it en m)
  (setq m nil)
  (foreach it cell
    (setq en (car it))
    (cond
      ((cp-has-en en tcpick) (setq m (cons (cons 0 (cp-cen it)) m)))
      ((cp-has-en en ldxp) (setq m (cons (cons 1 (cp-cen it)) m)))
    )
  )
  m
)

(defun cp-map-marks (marks src dst / a out)
  (setq out nil)
  (foreach a marks
    (setq out (cons (cons (car a) (bc-map (cdr a) src dst)) out))
  )
  out
)

(defun cp-role (it tcpick ldxp marks / en)
  (setq en (car it))
  (cond
    ((cp-has-en en tcpick) 0)
    ((cp-has-en en ldxp) 1)
    (T (cp-near (cp-cen it) marks))
  )
)

(defun cp-ent-lays (edges / it ed lay out)
  (setq out nil)
  (foreach it edges
    (setq ed (h566-read (car it) '(8)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (if (and lay (/= lay "") (not (bc-lay-has lay out)))
      (setq out (cons lay out))
    )
  )
  out
)

(defun cp-xy (p)
  (if (and (listp p) (numberp (car p)) (numberp (cadr p)))
    (list (car p) (cadr p))
    nil
  )
)

(defun cp-ends (segs / ends sa)
  (setq ends nil)
  (foreach sa segs
    (setq ends (cons (car sa) (cons (cadr sa) ends)))
  )
  ends
)

(defun cp-near-n (p ends tol / o n)
  (setq n 0)
  (foreach o ends
    (if (<= (distance (cp-xy p) (cp-xy o)) tol) (setq n (1+ n)))
  )
  n
)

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
(defun cp-bo-try (pt bset outlay / last n nxt ed2 ok)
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
      (setq ok (cp-cmd (list "_.-BOUNDARY" "_A" "_B" "_N" bset "" "" (trans pt 0 1) "")))
      (cp-stage "-BOUNDARY trả điều khiển")
      (cp-stage (strcat "sau bo CMDACTIVE=" (itoa (getvar "CMDACTIVE"))))
      (cond
        ( (= (getvar "CMDACTIVE") 0)
          (if ok
            (progn
              (cp-stage "đếm nét sau bo")
              (setq n (bc-count last))
              (cp-stage (strcat "đếm nét mới " (itoa n)))
              (if (equal outlay "566_LOPDAP")
                (if (vl-catch-all-error-p
                      (vl-catch-all-apply 'cp-dap-audit-result (list pt last)))
                  (princ "\n[DAP-AUDIT v1] output unavailable; count/retag unchanged, NOT a verified contour.")))
              (if (> n 0)
                (progn
                  (foreach nxt (h566-tail last)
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
          (cp-stage "lệnh bo còn hoạt động; dừng đọc entity")
          nil
        )
      )
    )
  )
)

(defun cp-bo-one (pt bset outlay / n)
  (setq n 0)
  (if (and (cp-xy pt) bset (> (sslength bset) 0) (= (getvar "CMDACTIVE") 0))
    (progn
      (cp-stage "kiểm tra điểm bo")
      (if (cp-free-pt pt 1e-6 bset)
        (setq n (cp-bo-try pt bset outlay))
        (princ "\nĐiểm bo nằm trên nét hoặc không kiểm tra được. Giữ nguyên điểm, không dò vùng khác.")
      )
    )
  )
  n
)

(setq *cp-in-err* nil)

(defun cp-cmd (args / verb doc mark)
  (setvar "OSMODE" 0)
  ;; The UNDO command prints its settings line and waits. Marks do not.
  (setq verb (if (and args (= (type (car args)) 'STR)) (strcase (car args)) ""))
  (cond
    ((or (= verb "_.UNDO") (= verb "UNDO"))
      (vl-load-com)
      (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)))
      (setq mark (strcase (if (cadr args) (cadr args) "")))
      (not (vl-catch-all-error-p
        (vl-catch-all-apply
          (if (or (= mark "_BEGIN") (= mark "BEGIN") (= mark "_BE") (= mark "BE"))
            'vla-StartUndoMark
            'vla-EndUndoMark)
          (list doc)))))
    ((and (not *cp-in-err*) (or (= verb "_.U") (= verb "U")))
      (command "_.U")
      (= (getvar "CMDACTIVE") 0))
    ((member "COMMAND-S" (atoms-family 1))
      (not (vl-catch-all-error-p (vl-catch-all-apply 'command-s args))))
    (T nil)
  )
)

(defun cp-zoom-box (box / x0 y0 x1 y1 m)
  (if (and box (numberp (car box)) (= (getvar "CMDACTIVE") 0))
    (progn
      (setq x0 (car box) y0 (cadr box) x1 (caddr box) y1 (cadddr box))
      (setq m (max 0.5 (* 0.05 (max (abs (- x1 x0)) (abs (- y1 y0))))))
      (setvar "OSMODE" 0)
      ;; Bounding boxes are WCS; command points use the current UCS.
      (command "_.ZOOM" "_W"
               (trans (list (- x0 m) (- y0 m) 0.0) 0 1)
               (trans (list (+ x1 m) (+ y1 m) 0.0) 0 1))
      (if (/= (getvar "CMDACTIVE") 0) (cp-esc))
      (= (getvar "CMDACTIVE") 0)
    )
  )
)

(defun cp-flat (win)
  (if (and win (listp (car win)))
    (list (car (car win)) (cadr (car win)) (car (cadr win)) (cadr (cadr win)))
    win
  )
)

(defun cp-in-win (pts win / out p)
  (setq out nil)
  (foreach p pts
    (if (and p (bc-in p win)) (setq out (cons p out)))
  )
  (reverse out)
)

(defun cp-clip (flat win / x0 y0 x1 y1 wx0 wy0 wx1 wy1)
  (if (or (null flat) (null win) (not (numberp (car flat))) (not (numberp (car win))))
    flat
    (progn
      (setq wx0 (min (car win) (caddr win)) wy0 (min (cadr win) (cadddr win)))
      (setq wx1 (max (car win) (caddr win)) wy1 (max (cadr win) (cadddr win)))
      (setq x0 (max (min (car flat) (caddr flat)) wx0))
      (setq y0 (max (min (cadr flat) (cadddr flat)) wy0))
      (setq x1 (min (max (car flat) (caddr flat)) wx1))
      (setq y1 (min (max (cadr flat) (cadddr flat)) wy1))
      (if (or (>= x0 x1) (>= y0 y1)) nil (list x0 y0 x1 y1))
    )
  )
)

(defun cp-item-box (items / it x0 y0 x1 y1)
  (setq x0 nil)
  (foreach it items
    (if (and it (numberp (nth 1 it)) (numberp (nth 2 it)) (numberp (nth 3 it)) (numberp (nth 4 it)))
      (if (null x0)
        (setq x0 (nth 1 it) y0 (nth 2 it) x1 (nth 3 it) y1 (nth 4 it))
        (progn
          (if (< (nth 1 it) x0) (setq x0 (nth 1 it)))
          (if (< (nth 2 it) y0) (setq y0 (nth 2 it)))
          (if (> (nth 3 it) x1) (setq x1 (nth 3 it)))
          (if (> (nth 4 it) y1) (setq y1 (nth 4 it)))
        )
      )
    )
  )
  (if x0 (list x0 y0 x1 y1) nil)
)

(defun cp-union-flat (a b)
  (if (null a)
    b
    (if (null b)
      a
      (list (min (car a) (car b))
            (min (cadr a) (cadr b))
            (max (caddr a) (caddr b))
            (max (cadddr a) (cadddr b)))
    )
  )
)

;; cp-zoom-pt fits every picked wall's extent, plus the seed, so each traced
;; corner stays visible. It never tightens the view beyond that fit.
(defun cp-zoom-pt (pt far cell grp / b px py r ok)
  (setq b (cp-item-box grp))
  (if (and pt (cp-xy pt))
    (progn
      (setq px (car (cp-xy pt)) py (cadr (cp-xy pt)))
      (setq r (max 0.5 (if (numberp far) far 0.5)))
      (setq b (cp-union-flat b (list (- px r) (- py r) (+ px r) (+ py r))))
    )
  )
  (if b
    (progn
      (setq ok (cp-zoom-box (cp-clip b (cp-flat (bc-grow cell 1.0)))))
      ok
    )
  )
)

(defun cp-at-pick (seeds pt far / out s lim)
  (setq lim (* 1.05 (if (numberp far) far 1.0)) out nil)
  (foreach s seeds
    (if (and s (cp-xy s) (cp-xy pt) (<= (distance (cp-xy s) (cp-xy pt)) lim))
      (setq out (cons s out))
    )
  )
  (reverse out)
)

(defun cp-zoom-back ()
  (if (= (getvar "CMDACTIVE") 0)
    (cp-cmd (list "_.ZOOM" "_P"))
  )
)

;; cp-view-get snapshots the run's opening view once. VIEWCTR is a UCS point
;; (AutoCAD system-variable reference), so convert UCS to WCS now: a DCS frame
;; moves as the view pans and must never enter the snapshot. Keep the absolute
;; height for ZOOM Center later. Nil leaves the legacy previous-view path in charge.
(defun cp-view-get (/ act size mode ctr tm cv cen)
  (if (and (numberp (setq act (vl-catch-all-apply 'getvar (list "CMDACTIVE"))))
           (= 0 act)
           (numberp (setq size (vl-catch-all-apply 'getvar (list "VIEWSIZE"))))
           (> size 0.0)
           (numberp (setq mode (vl-catch-all-apply 'getvar (list "VIEWMODE"))))
           (= 0 (logand 1 mode))
           (numberp (setq tm (vl-catch-all-apply 'getvar (list "TILEMODE"))))
           (numberp (setq cv (vl-catch-all-apply 'getvar (list "CVPORT"))))
           (listp (setq ctr (vl-catch-all-apply 'getvar (list "VIEWCTR"))))
           (numberp (car ctr))
           (numberp (cadr ctr))
           (or (= (length ctr) 2)
               (and (= (length ctr) 3) (numberp (caddr ctr)))))
    (progn
      (setq cen (vl-catch-all-apply 'trans
                  (list (list (car ctr) (cadr ctr)
                              (if (numberp (caddr ctr)) (caddr ctr) 0.0))
                        1 0)))
      (if (and (listp cen) (numberp (car cen)) (numberp (cadr cen))
               (numberp (caddr cen)))
        (list cen size tm cv))
    )
  )
)

;; cp-view-put restores that snapshot once with ZOOM Center in the current UCS.
;; It refuses a busy command or another viewport and returns nil when unconfirmed.
(defun cp-view-put (snap / ctr size tm cv cen got cur)
  (if (and (listp snap) (= (length snap) 4)
           (listp (setq ctr (car snap))) (= (length ctr) 3)
           (numberp (car ctr)) (numberp (cadr ctr)) (numberp (caddr ctr))
           (numberp (setq size (nth 1 snap))) (> size 0.0)
           (numberp (setq tm (nth 2 snap)))
           (numberp (setq cv (nth 3 snap)))
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "CMDACTIVE"))))
           (= 0 cur)
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "TILEMODE"))))
           (= tm cur)
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "CVPORT"))))
           (= cv cur))
    (progn
      (setq cen (vl-catch-all-apply 'trans (list ctr 0 1)))
      (setq got (if (and (listp cen) (numberp (car cen)) (numberp (cadr cen))
                         (numberp (caddr cen)))
                  (vl-catch-all-apply 'cp-cmd
                    (list (list "_.ZOOM" "_C" cen size)))
                  nil))
      (and got
           (not (vl-catch-all-error-p got))
           (numberp (setq cur (vl-catch-all-apply 'getvar (list "CMDACTIVE"))))
           (= 0 cur))
    )
  )
)

;; cp-stage prints the phase so a stalled manual run names the last reached stage.
;; It never interrupts a native call; it only writes one line to the command log.
(defun cp-stage (lab)
  (princ (strcat "\nCPDG: " lab))
  (princ)
)

;; ponytail: box center from cp-cen. A flat or thin box is not a U. Not the mean of the vertices.
(defun cp-u-pt (it / mnx mny mxx mxy)
  (if (and (listp it)
           (setq mnx (nth 1 it) mny (nth 2 it) mxx (nth 3 it) mxy (nth 4 it))
           (numberp mnx) (numberp mny) (numberp mxx) (numberp mxy)
           (> (abs (- mxx mnx)) 1e-6)
           (> (abs (- mxy mny)) 1e-6))
    (cp-cen it)
    nil
  )
)

;; cp-u-span is T only for four or more native vertex records, that is three or more
;; segments on an open polyline. A LINE and a shorter open polyline are not a U.
(defun cp-u-span (vs)
  (>= (length vs) 4)
)

(defun cp-gui-demo (/ recs)
  (setq recs (list (list "LDX" 0.0 0.0 4.0 3.0)
                   (list "LDX" 100.0 0.0 104.0 3.0)
                   (list "TC" 0.0 10.0 4.0 13.0)
                   (list "TIM" 0.0 20.0 4.0 23.0)
                   (list "LDX" 0.0 30.0 4.0 30.0)))
  (if (or (/= (cp-gui-join nil) "")
          (/= (cp-gui-join (list "A")) "A")
          (/= (cp-gui-join (list "A" "B")) "A,B")
          (not (equal (cp-role-pts recs "LDX")
                      (list (list 2.0 1.5 0.0) (list 102.0 1.5 0.0))))
          (not (equal (cp-role-pts recs "ldx")
                      (list (list 2.0 1.5 0.0) (list 102.0 1.5 0.0))))
          (not (equal (cp-role-pts recs "TC") (list (list 2.0 11.5 0.0))))
          (not (equal (cp-role-pts recs "other") nil))
          (not (null (cp-u-span (list 1 2))))
          (not (null (cp-u-span (list 1 2 3))))
          (not (cp-u-span (list 1 2 3 4)))
          (not (cp-u-span (list 1 2 3 4 5)))
          (not (null (cp-gui-names (list "LDX" 1.0))))
          (not (equal (cp-gui-names (list "LDX" "TC")) (list "LDX" "TC"))))
    (princ "\ncp-gui-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cp-gui-demo nil))
  (princ "\ncp-gui-demo failed")
)

;; cp-role-items keeps open U polylines on exactly one role's layers, centered inside box.
;; recs is bc-records for one role; a nil layer list must never reach a gather.
