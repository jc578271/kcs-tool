

;; tb-weld-demo checks a reversed middle segment. Silent on success.
(defun tb-weld-demo (/ c pts)
  (setq c (tb-weld-link
            (list
              (list '(a) '((0.0 0.0 0.0) (1.0 0.0 0.0)) 1.0)
              (list '(b) '((2.0 1.0 0.0) (1.0 0.0 0.0)) 1.4)
              (list '(c) '((2.0 1.0 0.0) (3.0 1.0 0.0)) 1.0))
            0.05))
  (setq pts (if (= (length c) 1) (cadr (car c)) nil))
  (if (and pts (= (length pts) 4)
           (or (and (equal (car pts) '(0.0 0.0 0.0) 1e-6)
                    (equal (last pts) '(3.0 1.0 0.0) 1e-6))
               (and (equal (car pts) '(3.0 1.0 0.0) 1e-6)
                    (equal (last pts) '(0.0 0.0 0.0) 1e-6))))
    T
    (princ "\ntb-weld-demo failed"))
  (setq c (tb-weld-link
            (list
              (list '(m) '((0.0 0.0 0.0) (5.0 0.0 0.0)) 5.0 nil)
              (list '(d) '((1.0 0.0 0.0) (4.0 0.0 0.0)) 3.0 T))
            0.05))
  (setq pts (if (= (length c) 1) (cadr (car c)) nil))
  (if (and pts (= (length (car (car c))) 2)
           (equal (car pts) '(0.0 0.0 0.0) 1e-6)
           (equal (last pts) '(5.0 0.0 0.0) 1e-6))
    T
    (princ "\ntb-weld-demo failed"))
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'tb-weld-demo nil))
  (princ "\ntb-weld-demo failed")
)

;; tb-lay-list splits a comma layer string. A layer name never contains a comma.
(defun tb-lay-list (s / out i n ch)
  (setq out nil i 1 n "")
  (if (= (type s) 'STR)
    (while (<= i (strlen s))
      (setq ch (substr s i 1))
      (if (= ch ",")
        (progn
          (if (/= n "") (setq out (append out (list n))))
          (setq n "")
        )
        (setq n (strcat n ch))
      )
      (setq i (1+ i))
    )
  )
  (if (/= n "") (setq out (append out (list n))))
  out
)

;; tb-lay-wild is T when ssget would treat the name as a pattern.
(defun tb-lay-wild (lay / wc hit)
  (setq hit nil)
  (if (= (type lay) 'STR)
    (foreach wc (list "|" "," "*" "?" "`")
      (if (vl-string-search wc lay) (setq hit T))
    )
  )
  hit
)

;; tb-lay-share is T when the two lists name one layer, ignoring case.
(defun tb-lay-share (a b / x y hit)
  (setq hit nil)
  (foreach x a
    (foreach y b
      (if (and x y (= (strcase x) (strcase y))) (setq hit T))
    )
  )
  hit
)

;; tb-lays-wild is T when any name is an ssget pattern.
(defun tb-lays-wild (lays / lay hit)
  (setq hit nil)
  (foreach lay lays
    (if (tb-lay-wild lay) (setq hit T))
  )
  hit
)

;; tb-lays-blocked is T when a mud layer is missing, frozen, or locked,
;; or a bench layer is missing or frozen. A locked bench layer stays readable.
(defun tb-lays-blocked (mlays blays / lay rec f hit)
  (setq hit nil)
  (foreach lay mlays
    (setq rec (tblsearch "LAYER" lay))
    (setq f (if rec (cdr (assoc 70 rec)) nil))
    (if (or (null rec) (not (numberp f))
            (/= 0 (logand 1 f))
            (/= 0 (logand 4 f)))
      (setq hit T)
    )
  )
  (foreach lay blays
    (setq rec (tblsearch "LAYER" lay))
    (setq f (if rec (cdr (assoc 70 rec)) nil))
    (if (or (null rec) (not (numberp f)) (/= 0 (logand 1 f)))
      (setq hit T)
    )
  )
  hit
)

;; tb-but-last drops the last name. One name yields nil.
(defun tb-but-last (lst / out)
  (setq out nil)
  (while (and lst (cdr lst))
    (setq out (append out (list (car lst))))
    (setq lst (cdr lst))
  )
  out
)

;; tb-lay-rest is the names after lay. The layer itself is not included.
(defun tb-lay-rest (lay lays / seen out a)
  (setq seen nil out nil)
  (foreach a lays
    (if seen
      (setq out (append out (list a)))
      (if (and lay a (= (strcase a) (strcase lay))) (setq seen T))
    )
  )
  out
)

;; tb-pick-lays keeps each new layer until Enter. A repeat is not appended.
(defun tb-pick-lays (msg / sel ed lay got)
  (setq got nil)
  (while (setq sel (tb-pick msg))
    (setq ed (h566-read (car sel) '(0 8)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (cond
      ( (and ed (= (cdr (assoc 0 ed)) "INSERT"))
        (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối.") )
      ( (or (null lay) (= lay ""))
        (princ "\nĐối tượng không có layer.") )
      ( (tb-lay-wild lay)
        (alert "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard.") )
      ( (tb-lay-share (list lay) got) )
      ( T (setq got (append got (list lay))) )
    )
  )
  got
)

(defun tb-lay-list-demo ()
  (if (or (tb-lay-list "")
          (tb-lay-list nil)
          (not (equal (tb-lay-list "A") (list "A")))
          (not (equal (tb-lay-list "A,B") (list "A" "B")))
          (tb-lay-share (list "A") (list "B"))
          (not (tb-lay-share (list "a") (list "A")))
          (not (tb-lay-wild "A*"))
          (tb-lay-wild "AB")
          (not (equal (tb-but-last (list "A" "B" "C")) (list "A" "B")))
          (tb-but-last (list "A"))
          (not (equal (tb-lay-rest "B" (list "A" "B" "C")) (list "C")))
          (tb-lay-rest "C" (list "A" "B" "C")))
    (princ "\ntb-lay-list-demo failed")
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'tb-lay-list-demo nil))
  (princ "\ntb-lay-list-demo failed")
)

;; tb-param is 0..1 of p along a-b when p lies within tol of the segment.
(defun tb-param (a b p tol / ab lab u q)
  (setq ab (tb-v- b a) lab (tb-len ab))
  (if (< lab 1e-8)
    nil
    (progn
      (setq u (/ (tb-dot (tb-v- p a) ab) (* lab lab)))
      (setq q (list (+ (car a) (* u (car ab))) (+ (cadr a) (* u (cadr ab)))))
      (if (and (>= u -1e-8) (<= u (+ 1.0 1e-8))
               (< (distance q (list (car p) (cadr p))) tol))
        (max 0.0 (min 1.0 u))
        nil)
    )
  )
)

;; tb-xing is an interior crossing of ab and cd, or nil when they only meet at an end.
(defun tb-xing (a b c d / ab cd den tv uv)
  (setq ab (tb-v- b a) cd (tb-v- d c) den (tb-cross ab cd))
  (if (< (abs den) 1e-12)
    nil
    (progn
      (setq tv (/ (tb-cross (tb-v- c a) cd) den))
      (setq uv (/ (tb-cross (tb-v- c a) ab) den))
      (if (and (> tv 1e-4) (< tv (- 1.0 1e-4)) (> uv 1e-4) (< uv (- 1.0 1e-4)))
        (list (+ (car a) (* tv (car ab))) (+ (cadr a) (* tv (cadr ab))) 0.0)
        nil)
    )
  )
)

(defun tb-uniq-num (lst / s out a)
  (setq s (vl-sort lst '<) out nil)
  (foreach a s
    (if (or (null out) (> (abs (- a (car out))) 1e-6))
      (setq out (cons a out))
    )
  )
  (reverse out)
)

(defun tb-node-at (reps p tol / i hit found r)
  (setq i 0 hit nil found nil)
  (foreach r reps
    (if (and (null found) (tb-hit-p r p tol))
      (setq hit i found T)
    )
    (setq i (1+ i))
  )
  (if found hit nil)
)

(defun tb-add-node (reps p tol / i)
  (setq i (tb-node-at reps p tol))
  ;; 0 is a real node. (if i) would drop it.
  (if (numberp i)
    (cons reps i)
    (cons (append reps (list p)) (length reps))
  )
)

;; tb-out lists unused edges leaving node i. Each item is k, other, p-here, p-there, ent.
(defun tb-out (edges allow i skip / k e out)
  (setq k 0 out nil)
  (foreach e edges
    (if (and (member k allow) (not (member k skip)))
      (cond
        ((= (car e) i)
          (setq out (cons (list k (cadr e) (caddr e) (cadddr e) (nth 4 e)) out)))
        ((= (cadr e) i)
          (setq out (cons (list k (car e) (cadddr e) (caddr e) (nth 4 e)) out)))
      )
    )
    (setq k (1+ k))
  )
  out
)

;; tb-probe is a point a short step from here toward there.
;; The far end of a long chord sits below the first riser of the steps under it.
(defun tb-probe (here there tol / dx dy len f)
  (setq dx (- (car there) (car here))
        dy (- (cadr there) (cadr here))
        len (sqrt (+ (* dx dx) (* dy dy))))
  (if (< len 1e-8)
    here
    (progn
      (setq f (/ (min tol (* 0.5 len)) len))
      (list (+ (car here) (* f dx)) (+ (cadr here) (* f dy)))
    )
  )
)

;; tb-low-p is T when cand a leaves the fork lower than b.
;; Equal height keeps the righter step. a and b are tb-out items.
(defun tb-low-p (a b tol / pa pb)
  (setq pa (tb-probe (caddr a) (cadddr a) tol)
        pb (tb-probe (caddr b) (cadddr b) tol))
  (cond
    ((< (cadr pa) (cadr pb)) T)
    ((> (cadr pa) (cadr pb)) nil)
    ((> (car pa) (car pb)) T)
    ((< (car pa) (car pb)) nil)
    ((< (car a) (car b)) T)
    (T nil)
  )
)

;; tb-best takes the first branch met counterclockwise from the reverse of the
;; actual incoming direction. tb-low-p only breaks an equal-angle tie.
(defun tb-best (cands dir tol / best bsweep b dx dy sweep back)
  (setq back (angle dir '(0.0 0.0)))
  (setq best nil bsweep nil)
  (foreach b cands
    (setq dx (- (car (cadddr b)) (car (caddr b)))
          dy (- (cadr (cadddr b)) (cadr (caddr b))))
    (setq sweep (- (angle '(0.0 0.0) (list dx dy)) back))
    ;; One wrap at most: sweep sits in (-2*pi, 2*pi).
    (if (< sweep 0.0) (setq sweep (+ sweep (* 2.0 pi))))
    (if (>= sweep (* 2.0 pi)) (setq sweep (- sweep (* 2.0 pi))))
    (if (or (null best)
            (< sweep bsweep)
            (and (= sweep bsweep) (tb-low-p b best tol)))
      (setq best b bsweep sweep)
    )
  )
  best
)

(defun tb-index-live (n used / i out)
  (setq i 0 out nil)
  (while (< i n)
    (if (not (member i used)) (setq out (append out (list i))))
    (setq i (1+ i))
  )
  out
)

(defun tb-comp (edges allow seed / seen stack e n m)
  (setq seen (list seed) stack (list seed))
  (while stack
    (setq seed (car stack) stack (cdr stack))
    (setq e (nth seed edges))
    (foreach n (list (car e) (cadr e))
      (foreach m (tb-out edges allow n nil)
        (if (not (member (car m) seen))
          (progn
            (setq seen (cons (car m) seen))
            (setq stack (cons (car m) stack))
          )
        )
      )
    )
  )
  seen
)

;; Return the node and exact source point with minimum X, then minimum Y.
(defun tb-start (reps edges comp / best k e item n p x y)
  (setq best nil)
  (foreach k comp
    (setq e (nth k edges))
    (foreach item (list (list (car e) (caddr e))
                        (list (cadr e) (cadddr e)))
      (setq n (car item) p (cadr item) x (car p) y (cadr p))
      (if (or (null best)
              (< x (car best))
              (and (= x (car best)) (< y (cadr best))))
        (setq best (list x y n p))
      )
    )
  )
  (list (nth 2 best) (nth 3 best))
)

;; Read-only, opt-in diagnostics; the action binds the flag locally, not in settings.
(defun tb-low-refusal (reason minpt maxx stop next count / text item p)
  (if *tb-low-diag*
    (progn
      (setq text (strcat "\n[H566 low-line refuse] reason=" reason
                        " edges=" (itoa count) " max-x=" (rtos maxx 2 8)))
      (foreach item (list (list "min" minpt) (list "stop" stop) (list "next" next))
        (setq p (cadr item))
        (setq text (strcat text " " (car item) "="
          (if p (strcat "(" (rtos (car p) 2 8) "," (rtos (cadr p) 2 8) ")") "nil"))))
      (princ text)))
  nil
)

(defun tb-walk (reps edges comp start tol / cur cands best path ids forked used ph pt keep b dir
                    maxx nodept k e p incoming steps cap valid done reason)
  (setq cur (car start) path (list (cadr start)) ids nil forked nil
        used nil dir (list 1.0 0.0)
        incoming nil steps 0 cap (* 2 (length comp)) maxx nil valid T done nil)
  (foreach k comp
    (setq e (nth k edges))
    (foreach p (list (caddr e) (cadddr e))
      (if (or (null maxx) (> (car p) maxx)) (setq maxx (car p)))
    )
  )
  (setq nodept nil)
  (foreach k comp
    (setq e (nth k edges))
    (cond
      ((and (= (car e) cur) (= (car (caddr e)) maxx)) (setq nodept (caddr e)))
      ((and (= (cadr e) cur) (= (car (cadddr e)) maxx)) (setq nodept (cadddr e)))
    )
  )
  (if nodept (setq done T))
  (while (and valid (not done) (< steps cap))
    (setq cands (tb-out edges comp cur nil))
    ;; Identify the back ray by graph nodes, including near-duplicate sources.
    ;; It is last in the sweep, not forbidden at a dead end.
    (if incoming
      (progn
        (setq keep nil)
        (foreach b cands
          (if (/= (cadr b) (nth 3 incoming))
            (setq keep (cons b keep))
          )
        )
        (setq cands (if keep (reverse keep)
                      (tb-out edges (list (nth 2 incoming)) cur nil)))
      )
    )
    (cond
      ((null cands) (setq valid nil reason "no-forward-ray"))
      (T
        (if (> (length cands) 1) (setq forked T))
        (setq best (tb-best cands dir tol))
        ;; Revisiting a junction or an earlier edge in reverse is not a cycle.
        (if (member (list (car best) cur) used)
          (setq valid nil reason "repeated-directed-edge")
          (progn
            (setq ph (caddr best) pt (cadddr best)
                  dir (list (- (car pt) (car ph)) (- (cadr pt) (cadr ph)))
                  incoming (list ph pt (car best) cur))
            (if (not (tb-hit-p (last path) ph tol))
              (setq path (append path (list ph)))
            )
            (if (not (tb-hit-p (last path) pt tol))
              (setq path (append path (list pt)))
            )
            (if (not (member (nth 4 best) ids))
              (setq ids (cons (nth 4 best) ids))
            )
            (setq used (cons (list (car best) cur) used)
                  cur (cadr best) steps (1+ steps) nodept nil)
            (foreach k comp
              (setq e (nth k edges))
              (cond
                ((and (= (car e) cur) (= (car (caddr e)) maxx))
                  (setq nodept (caddr e)))
                ((and (= (cadr e) cur) (= (car (cadddr e)) maxx))
                  (setq nodept (cadddr e)))
              )
            )
            (if nodept
              (progn
                (if (not (equal (last path) nodept))
                  (setq path (append path (list nodept)))
                )
                (setq done T)
              )
            )
          )
        )
      )
    )
  )
  (if (or (not (and valid done)) (< (length path) 2))
    (tb-low-refusal
      (if reason reason (if done "max-x-at-start-node" "half-edge-cap"))
      (cadr start) maxx (if incoming (cadr incoming) (cadr start))
      (if (and (not valid) cands) (cadddr best) nil) (length comp)))
  (if (and valid done) (list path ids forked) (list nil nil forked))
)