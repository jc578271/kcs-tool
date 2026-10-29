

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

(setq *cp-in-err* nil *cp-quiet* nil)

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

;; cp-stage keeps sibling progress; the DAP worker dynamically quiets routine stages.
;; It never interrupts a native call; safety warnings do not use this helper.
(defun cp-stage (lab)
  (if (not *cp-quiet*) (princ (strcat "\nCPDG: " lab)))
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
