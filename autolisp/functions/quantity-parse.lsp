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