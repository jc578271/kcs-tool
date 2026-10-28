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