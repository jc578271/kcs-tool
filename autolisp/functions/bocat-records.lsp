

(defun bc-lay-has (lay lays / a hit)
  (setq hit nil)
  (foreach a lays
    (if (and lay a (= (strcase a) (strcase lay))) (setq hit T))
  )
  hit
)

(defun bc-lay-str (lays / s a)
  (setq s "")
  (foreach a lays
    (setq s (if (= s "") (bc-lay-esc a) (strcat s "," (bc-lay-esc a))))
  )
  s
)

;; bc-tail-first is the first entity created after from. entlast returns the
;; last main entity, so a heavy POLYLINE's VERTEX/SEQEND records (and an
;; INSERT's ATTRIB) still follow it in the chain and predate the command.
;; Skip only leading subentities, not a new main entity or its own subentities.
;; A missing or already-erased marker means there is no tail at all: a bare
;; (entnext) starts at the drawing's first entity, so an unanchored walk would
;; count and retag every pre-existing entity. Never walk from a nil or dead one.
(defun bc-tail-first (from)
  (car (h566-tail from)))

;; bc-count counts every entity created after ent. It never edits or deletes geometry.
(defun bc-count (ent)
  (length (h566-tail ent)))

;; bc-pts repeats the first vertex so a fence follows a closed polyline.
(defun bc-pts (e / pts)
  (if (= (cdr (assoc 0 (h566-read e '(0)))) "LWPOLYLINE")
    (setq pts (mapcar '(lambda (v) (list (car (car v)) (cadr (car v))))
                     (tb-lwverts e))))
  (if (cdr pts) (append pts (list (car pts)))))

;; bc-hit-lays is the layers of objects touching the new boundary.
;; ponytail: a small box at each vertex. A line that misses every vertex is ignored.
;; These micro Crossings are the one remaining viewport-limited selection: they
;; only refine the gather, the caller falls back to every visible stroke, and a
;; view fit per vertex would cost more than the refinement is worth.
(defun bc-hit-lays (from / e lays news ss i en lay pts p tol it)
  (setq lays nil news nil)
  (setq news (reverse (h566-tail from)))
  (foreach e news
    (setq pts (bc-pts e))
    (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
    (if (vl-catch-all-error-p it) (setq it nil))
    (setq tol (if it
                (* 0.002 (max (- (nth 3 it) (nth 1 it)) (- (nth 4 it) (nth 2 it))))
                1e-4))
    (if (< tol 1e-6) (setq tol 1e-4))
    (if (and pts (> (length pts) 2))
      (foreach p pts
        (setq ss (vl-catch-all-apply 'ssget
                  (list "C"
                        (list (- (car p) tol) (- (cadr p) tol))
                        (list (+ (car p) tol) (+ (cadr p) tol)))))
        (if (vl-catch-all-error-p ss) (setq ss nil))
        (if ss
          (progn
            (setq i 0)
            (while (< i (sslength ss))
              (setq en (ssname ss i))
              (setq lay (cdr (assoc 8 (h566-read en '(8)))))
              (if (and lay (cp-source-visible-p en)
                       (not (member en news)) (not (bc-lay-has lay lays)))
                (setq lays (cons lay lays))
              )
              (setq i (1+ i))
            )
          )
        )
      )
    )
  )
  lays
)

;; bc-gather keeps curves inside the window. lays nil means every layer.
;; Inside a captured GUI operation *GUI-ZONE* is already the authoritative
;; source scope: re-apply this same exact type/visible-layer filter to it,
;; instead of walking the whole drawing and rejecting every off-zone entity
;; one ssmemb at a time. Outside a GUI operation the database scan is kept.
(defun bc-gather (box lays / flt typs ss i e it items all ww wh)
  (setq ww (- (car (cadr box)) (car (car box))))
  (setq wh (- (cadr (cadr box)) (cadr (car box))))
  (setq lays (cp-st-visible-lays (if lays lays T)))
  ;; bc-lay-str is the existing comma-join/escaper; these type names need none.
  (setq typs (list "LINE" "LWPOLYLINE" "POLYLINE" "ARC" "CIRCLE" "ELLIPSE" "SPLINE"))
  (setq ss
    (if lays
      (if *GUI-FROM*
        ;; The captured zone is the authority; filter it, do not re-select.
        (cp-window-ssget nil nil typs lays)
        (progn
          (setq flt (list (cons 0 (bc-lay-str typs))
                          (cons 8 (bc-lay-str lays))))
          (ssget "X" flt)))))
  (setq items nil all nil i 0)
  (if ss
    (while (< i (sslength ss))
      (setq e (ssname ss i))
      ;; The captured GUI zone is authoritative before any metadata/box work.
      (if (and (gui-zone-has e) (cp-source-visible-p e))
        (progn
          (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
          (if (vl-catch-all-error-p it) (setq it nil))
          (if (and it (bc-meet it box))
            (progn
              (setq all (cons it all))
              (if (bc-keep-p it ww wh) (setq items (cons it items)))
            )
          )
        )
      )
      (setq i (1+ i))
    )
  )
  (if (null items) (setq items all))
  (list items all)
)

;; bc-records is one drawing-wide pass for the given layers, without a window test.
;; CPDG filters these records per cell instead of repeating ssget "X" and a
;; bounding box for every seed. A nil layer list returns nil, never every layer.
(defun bc-records (lays / flt ss i e it out)
  (setq lays (cp-st-visible-lays lays))
  (if lays
    (progn
      (setq flt (append (list (cons 0 "LINE,LWPOLYLINE,POLYLINE,ARC,CIRCLE,ELLIPSE,SPLINE"))
                        (list (cons 8 (bc-lay-str lays)))))
      (setq ss (ssget "X" flt))
      (setq out nil i 0)
      (if ss
        (while (< i (sslength ss))
          (setq e (ssname ss i))
          (if (and (gui-zone-has e) (cp-source-visible-p e))
            (progn
              (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
              (if (not (vl-catch-all-error-p it))
                (setq out (cons it out))
              )
            )
          )
          (setq i (1+ i))
        )
      )
      out
    )
  )
)

;; bc-loop-box is the tight box of a new boundary that contains the picked point.
(defun bc-loop-box (from pt / e it box best area a)
  (setq best nil area nil)
  (foreach e (h566-tail from)
    (setq it (vl-catch-all-apply 'bc-ent-box (list e)))
    (if (vl-catch-all-error-p it) (setq it nil))
    (if it
      (progn
        (setq box (list (list (nth 1 it) (nth 2 it)) (list (nth 3 it) (nth 4 it))))
        (if (bc-in pt box)
          (progn
            (setq a (bc-area box))
            (if (or (null area) (< a area))
              (setq area a best box)
            )
          )
        )
      )
    )
  )
  best
)

;; bc-retag moves each new boundary onto layer H566_BO, color white (7).
(defun bc-retag (from / e rec)
  (foreach e (h566-tail from)
    (h566-retag e (tb-h566-lay "BO")))
  (setq rec (tblsearch "LAYER" "H566_BO"))
  (if rec (entmod (append (tb-drop (tb-drop rec 62) 420) (list (cons 62 7))))))

;; bc-bo runs one plain boundary at an interior point. bc-hang is set when it stays open.
(defun bc-bo (pt / last)
  (setq last (entlast))
  (command "_.-BOUNDARY" pt "")
  (if (/= (getvar "CMDACTIVE") 0) (command ""))
  (if (/= (getvar "CMDACTIVE") 0)
    (progn (command nil) (setq bc-hang T))
  )
  (if (not bc-hang) (bc-retag last))
  (if bc-hang 0 (bc-count last))
)

;; bc-lay-only leaves the detected layers, plus the current layer, visible.
(defun bc-lay-only (lays / on)
  (setq on lays)
  (if (not (bc-lay-has (getvar "CLAYER") on))
    (setq on (cons (getvar "CLAYER") on))
  )
  (if (= (getvar "LAYERPMODE") 0) (setvar "LAYERPMODE" 1))
  (command "_.-LAYER" "_OFF" "*" "_Y" "_ON" (bc-lay-str on) "")
  (if (/= (getvar "CMDACTIVE") 0)
    (progn (command nil) nil)
    T
  )
)