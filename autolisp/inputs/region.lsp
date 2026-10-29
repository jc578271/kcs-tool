

(defun gui-picked (lab / en)
  (setq en (gui-src lab))
  (if en (list en (list 0 0 0)) nil)
)

;; Source geometry must belong to the captured visible selection. There is no
;; database/window fallback for hidden TK guides; LAYON before registration.
(defun gui-zone-has (en)
  (or (not *GUI-FROM*)
      (and *GUI-ZONE* (= (type en) 'ENAME) (ssmemb en *GUI-ZONE*)))
)

(defun gui-mid (a b)
  (list (/ (+ (car a) (car b)) 2.0) (/ (+ (cadr a) (cadr b)) 2.0) 0.0)
)

;; gui-capture is the one authoritative zone selection. A native Crossing
;; selection only sees geometry visible in the drawing area, so a large window
;; can silently miss every section that is off screen. Bring the window into
;; view, capture the same UCS crossing, then restore the opening view. Zooming
;; moves the view only: the zone is still exactly the crossing result for
;; these corners, never a widened drawing-wide scan. A capture without a
;; confirmed zoom is refused. Guard native view/selection calls, restore the
;; saved view even after an unconfirmed zoom, and restore object snap/command echo.
;; Zoom Previous is a fallback only after a confirmed zoom, never a failed one.
;; flt is the caller's ssget filter, or nil for every entity in the window.
(defun gui-capture (p1 p2 flt / w1 w2 box osmd cmdch snap zok back zone perf)
  (setq perf (h566-perf "bat-dau-quet-vung" nil))
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO"))
  (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
  (setq box (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2))
                  (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
  (setvar "CMDECHO" 0)
  (setq snap (vl-catch-all-apply 'cp-view-get nil))
  (setq zok (vl-catch-all-apply 'cp-zoom-box (list box)))
  (setq perf (h566-perf "ZOOM-Window" perf))
  (if (and (not (vl-catch-all-error-p zok)) zok)
    (setq zone (vl-catch-all-apply 'ssget (list "C" p1 p2 flt)))
  )
  (setq perf (h566-perf "quet-vung-Crossing" perf))
  (if (and snap (not (vl-catch-all-error-p snap)))
    (setq back (vl-catch-all-apply 'cp-view-put (list snap)))
  )
  (if (and (not (vl-catch-all-error-p zok)) zok
           (or (vl-catch-all-error-p back) (null back)))
    (setq back (vl-catch-all-apply 'cp-zoom-back nil))
  )
  (if (and (numberp osmd) (/= (getvar "OSMODE") osmd))
    (setvar "OSMODE" osmd)
  )
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (h566-perf "ZOOM-tra-view" perf)
  (if (or (vl-catch-all-error-p zone)
          (vl-catch-all-error-p back) (null back)) nil zone)
)

;; cp-window-ssget is the one point-window selection the commands may use. A
;; native Crossing only returns geometry the drawing area shows, so a window
;; larger than the view silently loses its off-screen part. Inside a GUI
;; operation the captured zone is already view-independent: re-apply the same
;; type/layer filter to it and select nothing again. Outside it, fit the same
;; box into view, select, then restore. typs and lays are exact names; nil for
;; either means every entity.
(defun cp-window-ssget (p1 p2 typs lays / out i en ed wt want tf a)
  (if *GUI-FROM*
    (progn
      (setq out (ssadd) i 0 wt (mapcar 'strcase typs) want (mapcar 'strcase lays))
      (if *GUI-ZONE*
        (while (< i (sslength *GUI-ZONE*))
          (setq en (ssname *GUI-ZONE* i) ed (h566-read en '(0 8)))
          (if (and ed
                   (or (null typs) (member (strcase (cdr (assoc 0 ed))) wt))
                   (or (null lays) (member (strcase (cdr (assoc 8 ed))) want)))
            (ssadd en out))
          (setq i (1+ i))
        )
      )
      ;; An empty set is truthy in AutoLISP; callers must see nil.
      (if (> (sslength out) 0) out)
    )
    (progn
      (foreach a typs (setq tf (if tf (strcat tf "," a) a)))
      (gui-capture p1 p2
        (append (if tf (list (cons 0 tf)) nil)
                (if lays (list (cons 8 (bc-lay-str lays))) nil))
      )
    )
  )
)