(defun cpg-ati (s ch i)
  (if (> i (strlen s))
    nil
    (if (= (substr s i 1) ch) i (cpg-ati s ch (1+ i)))
  )
)

(defun cpg-at (s ch)
  (cpg-ati s ch 1)
)

;; cpg-flat-l keeps only K, k, M, m, digits, plus, dot, and comma.
(defun cpg-flat-l (cs out)
  (if cs
    (cpg-flat-l (cdr cs)
      (if (or (and (>= (car cs) 48) (<= (car cs) 57))
              (member (car cs) (list 43 44 46 75 77 107 109)))
        (strcat out (vl-list->string (list (car cs))))
        out
      )
    )
    out
  )
)

;; cpg-cut-k drops a font prefix so the station starts at its K.
(defun cpg-cut-k (s / i)
  (setq i (cpg-at s "K"))
  (if (null i) (setq i (cpg-at s "k")))
  (if i (substr s i) s)
)

(defun cpg-flat (s)
  (if (= (type s) 'STR)
    (cpg-cut-k (cpg-flat-l (vl-string->list s) ""))
    ""
  )
)

;; cpg-oknum walks flattened digits with at most one dot or comma.
(defun cpg-oknum (cs nd)
  (cond
    ( (null cs) T )
    ( (and (>= (car cs) 48) (<= (car cs) 57)) (cpg-oknum (cdr cs) nd) )
    ( (and (or (= (car cs) 46) (= (car cs) 44)) (= nd 0) (cdr cs))
      (cpg-oknum (cdr cs) 1) )
    ( T nil )
  )
)

;; cpg-allnum accepts a non-empty decimal that starts with a digit.
(defun cpg-allnum (s / cs)
  (setq cs (vl-string->list s))
  (and cs
       (>= (car cs) 48)
       (<= (car cs) 57)
       (cpg-oknum cs 0))
)

;; cpg-intlen is the count of leading digits before any dot or comma.
(defun cpg-intlen (s / i)
  (setq i (cpg-at s "."))
  (if (null i) (setq i (cpg-at s ",")))
  (if i (1- i) (strlen s))
)

;; cpg-num reads a flattened decimal without atof.
(defun cpg-num (s / i ip fp fl)
  (setq i (cpg-at s "."))
  (if (null i) (setq i (cpg-at s ",")))
  (if i
    (progn
      (setq ip (substr s 1 (1- i)))
      (setq fp (substr s (1+ i)))
      (setq fl (strlen fp))
      (if (> (strlen ip) 0)
        (+ (atoi ip) (/ (atoi fp) (expt 10.0 fl)))
        nil
      )
    )
    (if (> (strlen s) 0) (atoi s) nil)
  )
)

;; cpg-station-m accepts only Km-plus, Km-compact, and bare-compact.
;; Km30+763,93 is kilometres times 1000 plus the plus-part, same as parse_station.
(defun cpg-station-m (s / f plus km part d)
  (setq f (strcase (cpg-flat s)))
  (cond
    ( (and (>= (strlen f) 3) (= (substr f 1 2) "KM"))
      (if (setq plus (cpg-at f "+"))
        (progn
          (setq km (substr f 3 (- plus 3)))
          (setq part (substr f (1+ plus)))
          (if (and (> (strlen km) 0)
                   (= (strlen km) (cpg-intlen km))
                   (cpg-allnum km)
                   (cpg-allnum part))
            (+ (* (atoi km) 1000.0) (cpg-num part))
            nil
          )
        )
        (progn
          (setq part (substr f 3))
          (setq d (cpg-intlen part))
          (if (and (or (= d 5) (= d 6)) (cpg-allnum part))
            (cpg-num part)
            nil
          )
        )
      )
    )
    ( T
      (setq d (cpg-intlen f))
      (if (and (or (= d 5) (= d 6)) (cpg-allnum f))
        (cpg-num f)
        nil
      )
    )
  )
)

;; cpg-near returns the nearest value in an ascending list; an equal gap keeps the earlier.
(defun cpg-near (x xs / best bp gap)
  (foreach v xs
    (setq gap (abs (- x v)))
    (if (or (null bp) (< gap bp))
      (setq best v bp gap)
    )
  )
  best
)

;; cpg-own is the scanned dóng that owns x. Anchors are the dóng X of every
;; station text. The nearest anchor must be one of the scanned dóngs, so one
;; windowed dóng still keeps the KL beside it.
(defun cpg-own (x anchors scanned / a b)
  (setq a (if (and (numberp x) anchors) (cpg-near x anchors) nil))
  (setq b (if (and (numberp a) scanned) (cpg-near a scanned) nil))
  (if (and (numberp a) (numberp b) (<= (abs (- a b)) 1e-6))
    a
  )
)

;; cpg-cen uses the same offset-adjusted text choice as the CSV row.
(defun cpg-cen (dx txs off / best gap tx m)
  (foreach tx txs
    (if (and (numberp dx) (numberp off) tx (numberp (cadr tx)) (numberp (cadddr tx)))
      (progn
        (setq m (abs (- (+ (cadr tx) off) dx)))
        (if (or (null gap) (< m gap)
                (and (= m gap) (< (cadr tx) (cadr best))))
          (setq best tx gap m)
        )
      )
    )
  )
  (if best (list dx (cadddr best)))
)

;; cpg-bind keeps every outline of one section on that section's dóng.
;; The center of a side LDXKC can sit closer to the next dóng than to its own.
(defun cpg-bind (it drows cells / cell tx)
  (setq cell (if (and cells drows) (cp-u-cell it cells) nil))
  (setq tx (if cell (cp-cell-tim cell drows) nil))
  (if (numberp tx) tx (if drows (cpg-near (bc-mid it 0) drows) nil))
)

(defun cpg-bind-demo (/ it cells)
  (setq it (list "o" 8.0 1.0 14.0 3.0))
  (setq cells (list (list (list "w" -8.0 0.0 12.0 5.0))))
  (if (or (not (equal (cpg-near 11.0 (list 0.0 20.0)) 20.0 1e-6))
          (not (equal (cpg-bind it (list 0.0 20.0) cells) 0.0 1e-6))
          (not (equal (cpg-bind it (list 0.0 20.0) nil) 20.0 1e-6)))
    (princ "\ncpg-bind-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cpg-bind-demo nil))
  (princ "\ncpg-bind-demo failed")
)

;; cpg-disk is T when the box meets the scan circle. No radius means no limit.
(defun cpg-disk (it cen rad / cx cy x0 y0 x1 y1 dx dy)
  (cond
    ( (or (null cen) (not (numberp rad)) (<= rad 0.0)) T )
    ( (or (null it) (not (numberp (nth 1 it)))) nil )
    ( T
      (setq cx (car cen) cy (cadr cen))
      (setq x0 (min (nth 1 it) (nth 3 it)) y0 (min (nth 2 it) (nth 4 it)))
      (setq x1 (max (nth 1 it) (nth 3 it)) y1 (max (nth 2 it) (nth 4 it)))
      (setq dx (if (< cx x0) (- x0 cx) (if (> cx x1) (- cx x1) 0.0)))
      (setq dy (if (< cy y0) (- y0 cy) (if (> cy y1) (- cy y1) 0.0)))
      (<= (+ (* dx dx) (* dy dy)) (* rad rad)) )
  )
)

;; Radius and CSV use one centre per matched dong, with the same text choice.
(defun cpg-cens (txs dxs off / out tx dx lanes texts keep)
  (foreach tx txs
    (if (and tx (numberp (car tx)) (numberp (cadr tx)))
      (progn
        (setq dx (cpg-dong (car tx) dxs off))
        (if (numberp dx)
          (progn
            (if (not (member dx lanes)) (setq lanes (cons dx lanes)))
            (setq texts (cons (list dx (car tx) nil (cadr tx)) texts))
          )
        )
      )
    )
  )
  (foreach dx (vl-sort lanes '<)
    (setq keep nil)
    (foreach tx texts
      (if (= (car tx) dx) (setq keep (cons tx keep)))
    )
    (setq out (cons (cpg-cen dx (reverse keep) off) out))
  )
  (reverse out)
)

;; cpg-tim-near is the center closest to a picked point.
(defun cpg-tim-near (pt pts / best bd d p)
  (foreach p pts
    (setq d (distance pt p))
    ;; An exact tie keeps the smaller dóng X whatever the scan order.
    (if (or (null bd) (< d bd)
            (and (equal d bd 1e-9) (< (car p) (car best))))
      (setq bd d best p)
    )
  )
  best
)

;; cpg-x-hit is T when the outline's X range meets [x-rad, x+rad].
;; This is the horizontal reach around one dóng, ignoring Y.
(defun cpg-x-hit (it x rad / x0 x1)
  (if (and it (numberp x) (numberp rad) (> rad 0.0)
           (numberp (nth 1 it)) (numberp (nth 3 it)))
    (progn
      (setq x0 (min (nth 1 it) (nth 3 it)) x1 (max (nth 1 it) (nth 3 it)))
      (not (or (< x1 (- x rad)) (> x0 (+ x rad))))
    )
  )
)

(defun cpg-disk-demo (/ pts hit)
  (setq pts (cpg-cens (list (list 0.5 9.0) (list 20.5 3.0)) (list 0.0 20.0) -0.5))
  (setq hit (cpg-tim-near (list 1.0 0.0) pts))
  (if (or (not (cpg-disk (list "a" -1.0 -1.0 1.0 1.0) (list 0.0 0.0) 10.0))
          (cpg-disk (list "a" 11.0 0.0 12.0 1.0) (list 0.0 0.0) 10.0)
          (not (cpg-disk (list "a" 11.0 0.0 12.0 1.0) (list 0.0 0.0) nil))
          (not (cpg-disk (list "a" 9.0 0.0 12.0 1.0) (list 0.0 0.0) 10.0))
          (cpg-cens nil (list 0.0) 0.0)
          (null hit)
          (not (equal (car hit) 0.0 1e-6))
          (not (equal (cadr hit) 9.0 1e-6))
          (not (equal (cpg-own 9.0 (list 0.0 200.0) (list 0.0)) 0.0 1e-6))
          (cpg-own 190.0 (list 0.0 200.0) (list 0.0))
          (not (equal (cpg-own 190.0 (list 0.0 200.0) (list 0.0 200.0)) 200.0 1e-6))
          (cpg-own 9.0 nil (list 0.0))
          (not (equal (cadr (cpg-cen 0.0 (list (list "e" 0.4 "Km" 9.0)
                                                (list "e" 20.0 "Km" 3.0)) 0.0)) 9.0 1e-6))
          (not (cpg-disk (list "a" 8.0 0.0 14.0 1.0) (list 0.0 9.0) 12.0))
          (cpg-disk (list "a" 8.0 0.0 14.0 1.0) (list 0.0 9.0) 10.0)
          (not (cpg-x-hit (list "a" 8.0 0.0 14.0 1.0) 0.0 12.0))
          (cpg-x-hit (list "a" 11.0 0.0 12.0 1.0) 0.0 10.0)
          (cpg-x-hit (list "a" 8.0 0.0 14.0 1.0) 0.0 nil))
    (princ "\ncpg-disk-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cpg-disk-demo nil))
  (princ "\ncpg-disk-demo failed")
)

;; cpg-sects is the section cells in the scan window, without result outlines.
;; tlay may be one layer name or a one-item list. A failed gather binds by center.
(defun cpg-sects (box tlay / gbox got one)
  (setq gbox box)
  (if (null gbox)
    (setq gbox (list (list (car (getvar "EXTMIN")) (cadr (getvar "EXTMIN")))
                     (list (car (getvar "EXTMAX")) (cadr (getvar "EXTMAX")))))
  )
  (setq one (if (= (type tlay) 'STR) tlay (if (and tlay (= (type (car tlay)) 'STR)) (car tlay) nil)))
  (setq got (vl-catch-all-apply 'bc-gather (list gbox nil)))
  (if (vl-catch-all-error-p got)
    nil
    (progn
      (setq got (vl-catch-all-apply 'cp-wall-drop (list (cadr got) one)))
      (if (vl-catch-all-error-p got) nil (bc-cells got))
    )
  )
)

;; cpg-dup-x is T when two adjacent dong X values are the same within 1e-6.
(defun cpg-dup-x (xs / prev hit)
  (foreach v xs
    (if (and prev (<= (abs (- v prev)) 1e-6)) (setq hit T))
    (setq prev v)
  )
  hit
)

;; cpg-aea matches src/kcs_core/calc.py: L * (A1 + A2) / 2 at full precision.
(defun cpg-aea (a1 a2 L)
  (* L (/ (+ a1 a2) 2.0))
)

;; cpg-fixed rounds half up without a 32-bit fix of the scaled value.
;; ponytail: the scale-relative epsilon absorbs float error at large magnitudes (1e9 at 3 places).
(defun cpg-fixed (v n dec / sign ip scale frac s)
  (if (not (numberp v))
    ""
    (progn
      (setq sign (if (< v 0.0) "-" ""))
      (setq v (abs v))
      (setq ip (fix v))
      (setq scale (expt 10.0 n))
      (setq frac (fix (+ (* (- v ip) scale) 0.5 (* scale 1e-6))))
      (if (>= frac scale)
        (setq ip (1+ ip) frac 0)
      )
      (setq s (itoa frac))
      (strcat sign (itoa ip) dec
              (substr "000000000000" 1 (- n (strlen s)))
              s)
    )
  )
)

;; cpg-cell writes a blank for a missing number, never a zero.
(defun cpg-cell (v n dec)
  (if (numberp v) (cpg-fixed v n dec) "")
)

;; cpg-intervals returns (metres A-LDXKC A-TC L V-LDXKC V-TC) per row.
;; The first L and both volumes are nil; a nil area never becomes a zero volume.
(defun cpg-intervals (rows / out prev m a1 a2 L v1 v2)
  (setq out nil prev nil)
  (foreach r rows
    (setq m (car r) a1 (cadr r) a2 (caddr r))
    (if prev
      (progn
        (setq L (- m (car prev)))
        (setq v1 (if (and (numberp (cadr prev)) (numberp a1))
                   (cpg-aea (cadr prev) a1 L)
                   nil))
        (setq v2 (if (and (numberp (caddr prev)) (numberp a2))
                   (cpg-aea (caddr prev) a2 L)
                   nil))
      )
      (setq L nil v1 nil v2 nil)
    )
    (setq out (cons (list m a1 a2 L v1 v2) out))
    (setq prev r)
  )
  (reverse out)
)

;; cpg-to-m2 scales a drawing-unit area to m2 and labels the unit honestly.
(defun cpg-to-m2 (a u)
  (cond
    ( (= u 4) (list (/ a 1e6) "m2" nil) )
    ( (= u 5) (list (/ a 1e4) "m2" nil) )
    ( (= u 6) (list a "m2" nil) )
    ( (= u 0) (list a "m2" T) )
    ( T (list a "raw" T) )
  )
)

;; cpg-dq-l doubles every quote in a field.
(defun cpg-dq-l (cs)
  (if cs
    (strcat (if (= (car cs) 34)
              (strcat (vl-list->string (list 34)) (vl-list->string (list 34)))
              (vl-list->string (list (car cs))))
            (cpg-dq-l (cdr cs)))
    ""
  )
)

;; cpg-csv-f quotes one field only when it contains the separator or a quote.
(defun cpg-csv-f (f sep / q)
  (if (/= (type f) 'STR) (setq f ""))
  (setq q (vl-list->string (list 34)))
  (if (or (cpg-at f sep) (cpg-at f q))
    (strcat q (cpg-dq-l (vl-string->list f)) q)
    f
  )
)