(defun bc-in (pt box / lo hi)
  (setq lo (car box) hi (cadr box))
  (and (>= (car pt) (car lo)) (<= (car pt) (car hi))
       (>= (cadr pt) (cadr lo)) (<= (cadr pt) (cadr hi)))
)

;; bc-meet is true when an entity box touches a window. A long wrap line stays
;; even when its midpoint lies outside the window.
(defun bc-meet (it box / lo hi)
  (setq lo (car box) hi (cadr box))
  (not (or (< (nth 3 it) (car lo)) (> (nth 1 it) (car hi))
           (< (nth 4 it) (cadr lo)) (> (nth 2 it) (cadr hi))))
)

(defun bc-grow (box pad)
  (list (list (- (car (car box)) pad) (- (cadr (car box)) pad))
        (list (+ (car (cadr box)) pad) (+ (cadr (cadr box)) pad)))
)

;; bc-ent-box is ent plus minx miny maxx maxy, or nil when the entity has no box.
(defun bc-ent-box (ent / obj ll ur p1 p2)
  (setq obj (vlax-ename->vla-object ent))
  (vla-getboundingbox obj 'll 'ur)
  (setq p1 (vlax-safearray->list ll) p2 (vlax-safearray->list ur))
  (list ent (car p1) (cadr p1) (car p2) (cadr p2))
)

;; bc-keep-p drops a stroke that spans most of the window, such as a sheet frame.
(defun bc-keep-p (it ww wh / bw bh)
  (setq bw (- (nth 3 it) (nth 1 it)) bh (- (nth 4 it) (nth 2 it)))
  (not (or (and (> ww 1e-8) (> bw (* 0.85 ww)))
           (and (> wh 1e-8) (> bh (* 0.85 wh)))))
)

;; bc-mid is the center of one entity box. Axis 0 is X.
(defun bc-mid (it axis)
  (if (= axis 0)
    (/ (+ (nth 1 it) (nth 3 it)) 2.0)
    (/ (+ (nth 2 it) (nth 4 it)) 2.0))
)

;; bc-lo and bc-hi are one side of an entity box. Axis 0 is X.
(defun bc-lo (it axis)
  (if (= axis 0) (nth 1 it) (nth 2 it))
)
(defun bc-hi (it axis)
  (if (= axis 0) (nth 3 it) (nth 4 it))
)

;; bc-proj merges boxes that overlap on one axis, so a ground line keeps its section together.
;; ponytail: a gap of half a drawing unit still counts as the same section.
(defun bc-proj (items axis / sorted groups acc gmax it)
  (if (null items)
    '()
    (progn
      (setq sorted (vl-sort (mapcar (function (lambda (a) a)) items)
                            (function (lambda (a b)
                              (< (bc-lo a axis) (bc-lo b axis))))))
      (setq groups '() acc (list (car sorted)) gmax (bc-hi (car sorted) axis))
      (foreach it (cdr sorted)
        (if (<= (bc-lo it axis) (+ gmax 0.5))
          (progn
            (setq acc (cons it acc))
            (if (> (bc-hi it axis) gmax) (setq gmax (bc-hi it axis)))
          )
          (progn
            (setq groups (cons (reverse acc) groups))
            (setq acc (list it) gmax (bc-hi it axis))
          )
        )
      )
      (reverse (cons (reverse acc) groups))
    )
  )
)

(defun bc-widths (items axis / it acc)
  (setq acc nil)
  (foreach it items
    (setq acc (cons (- (bc-hi it axis) (bc-lo it axis)) acc))
  )
  acc
)

(defun bc-median (nums / s)
  (setq s (vl-sort (mapcar (function (lambda (a) a)) nums)
                   (function (lambda (a b) (< a b)))))
  (nth (/ (length s) 2) s)
)

;; bc-seed-span is the usual width of a long stroke, not a line that crosses every section.
(defun bc-seed-span (items axis / ws med big w)
  (setq ws (bc-widths items axis))
  (if (null ws)
    0.0
    (progn
      (setq med (bc-median ws) big nil)
      (foreach w ws
        (if (>= w (* 3.0 med)) (setq big (cons w big)))
      )
      (if big (bc-median big) med)
    )
  )
)

(defun bc-axis-span (items axis / lo hi it)
  (setq it (car items))
  (setq lo (bc-lo it axis) hi (bc-hi it axis))
  (foreach it (cdr items)
    (if (< (bc-lo it axis) lo) (setq lo (bc-lo it axis)))
    (if (> (bc-hi it axis) hi) (setq hi (bc-hi it axis)))
  )
  (- hi lo)
)

;; bc-pack splits one glued row. A stroke wider than one section is left out.
;; ponytail: section width is the median long stroke. One wider stroke is the glue.
(defun bc-pack (items axis seed / kept sorted groups acc glo gmax it lo hi w gspan ov center)
  (setq kept nil)
  (foreach it items
    (if (<= (- (bc-hi it axis) (bc-lo it axis)) (* 1.35 seed))
      (setq kept (cons it kept))
    )
  )
  (if (null kept)
    nil
    (progn
      (setq sorted (vl-sort (mapcar (function (lambda (a) a)) kept)
                            (function (lambda (a b)
                              (< (bc-lo a axis) (bc-lo b axis))))))
      (setq groups nil acc (list (car sorted)))
      (setq glo (bc-lo (car sorted) axis) gmax (bc-hi (car sorted) axis))
      (foreach it (cdr sorted)
        (setq lo (bc-lo it axis) hi (bc-hi it axis))
        (setq w (max (- hi lo) 1e-8))
        (setq gspan (max (- gmax glo) 1e-8))
        (setq ov (- gmax lo))
        (setq center (/ (+ lo hi) 2.0))
        (if (or (<= center (+ gmax (* 0.05 seed)))
                (>= ov (* 0.35 (min w gspan))))
          (progn
            (setq acc (cons it acc))
            (if (< lo glo) (setq glo lo))
            (if (> hi gmax) (setq gmax hi))
          )
          (progn
            (setq groups (cons (reverse acc) groups))
            (setq acc (list it) glo lo gmax hi)
          )
        )
      )
      (reverse (cons (reverse acc) groups))
    )
  )
)

(defun bc-has-wide (items axis seed / it hit)
  (setq hit nil)
  (foreach it items
    (if (>= (- (bc-hi it axis) (bc-lo it axis)) (* 0.75 seed))
      (setq hit T)
    )
  )
  hit
)

;; bc-bands keeps a split only when each part still has its own long stroke.
(defun bc-bands (items axis / orig span seed packed big g)
  (setq orig (bc-proj items axis))
  (if (or (null items) (/= (length orig) 1))
    orig
    (progn
      (setq span (bc-axis-span items axis))
      (setq seed (bc-seed-span items axis))
      (setq packed (if (> seed 1e-8) (bc-pack items axis seed) nil))
      (setq big nil)
      (foreach g packed
        (if (and (> (bc-axis-span g axis) (* 0.2 span))
                 (bc-has-wide g axis seed))
          (setq big (cons g big))
        )
      )
      (if (> (length big) 1) (reverse big) orig)
    )
  )
)

;; bc-cells splits columns on X, then rows on Y.
(defun bc-cells (items / cells col row)
  (setq cells '())
  (foreach col (bc-bands items 0)
    (foreach row (bc-proj col 1)
      (setq cells (cons row cells))
    )
  )
  (reverse cells)
)

(defun bc-union (cell / it x0 y0 x1 y1)
  (setq it (car cell))
  (setq x0 (nth 1 it) y0 (nth 2 it) x1 (nth 3 it) y1 (nth 4 it))
  (foreach it (cdr cell)
    (setq x0 (min x0 (nth 1 it)) y0 (min y0 (nth 2 it)))
    (setq x1 (max x1 (nth 3 it)) y1 (max y1 (nth 4 it)))
  )
  (list (list x0 y0) (list x1 y1))
)

(defun bc-area (box)
  (* (abs (- (car (cadr box)) (car (car box))))
     (abs (- (cadr (cadr box)) (cadr (car box)))))
)

;; bc-cover returns the smallest cell that contains pt, as cell dot box.
(defun bc-cover (pt cells / hit src ha ub it)
  (setq hit nil ha nil)
  (foreach it cells
    (setq ub (bc-union it))
    (if (and (bc-in pt ub) (or (null ha) (< (bc-area ub) ha)))
      (setq hit it src ub ha (bc-area ub))
    )
  )
  (if hit (cons hit src) nil)
)

;; cp-u-near is the U's own box plus every wall that touches it.
;; bc-cells drops a U wider than the median stroke, then the center sits in
;; the gap and bc-cover misses. The U box is that section.
(defun cp-u-near (it recs / ub cell w)
  (if (and (listp it) (numberp (nth 1 it)) (numberp (nth 2 it))
           (numberp (nth 3 it)) (numberp (nth 4 it)))
    (progn
      (setq ub (bc-grow (list (list (nth 1 it) (nth 2 it))
                              (list (nth 3 it) (nth 4 it))) 1.0))
      (setq cell (list it))
      (foreach w recs
        (if (and w (bc-meet w ub)) (setq cell (cons w cell)))
      )
      cell
    )
  )
)

;; bc-map puts pt at the same fraction inside dst as it has inside src.
(defun bc-map (pt src dst / sx sy dx dy rx ry)
  (setq sx (- (car (cadr src)) (car (car src))))
  (setq sy (- (cadr (cadr src)) (cadr (car src))))
  (setq dx (- (car (cadr dst)) (car (car dst))))
  (setq dy (- (cadr (cadr dst)) (cadr (car dst))))
  (setq rx (if (> (abs sx) 1e-8) (/ (- (car pt) (car (car src))) sx) 0.5))
  (setq ry (if (> (abs sy) 1e-8) (/ (- (cadr pt) (cadr (car src))) sy) 0.5))
  (setq rx (max 0.0 (min 1.0 rx)) ry (max 0.0 (min 1.0 ry)))
  (list (+ (car (car dst)) (* rx dx))
        (+ (cadr (car dst)) (* ry dy))
        (if (caddr pt) (caddr pt) 0.0))
)

(defun bc-lay-esc (s / i ch out)
  (setq i 1 out "")
  (while (<= i (strlen s))
    (setq ch (substr s i 1))
    (if (member ch (list "`" "," "*" "?" "~"))
      (setq out (strcat out "`" ch))
      (setq out (strcat out ch))
    )
    (setq i (1+ i))
  )
  out
)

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
(defun bc-gather (box lays / flt ss i e it items all ww wh)
  (setq ww (- (car (cadr box)) (car (car box))))
  (setq wh (- (cadr (cadr box)) (cadr (car box))))
  (setq lays (cp-st-visible-lays (if lays lays T)))
  (setq flt (list (cons 0 "LINE,LWPOLYLINE,POLYLINE,ARC,CIRCLE,ELLIPSE,SPLINE")
                  (cons 8 (bc-lay-str lays))))
  (setq ss (if lays (ssget "X" flt)))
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

(defun h566-op-bocat ( / olderr osmd cmdch uopen bc-c1 bc-c2 bc-p1
                  bc-box bc-list bc-pt bc-n bc-last bc-cnt
                  bc-made bc-miss bc-cap bc-hang bc-got
                  bc-it bc-items bc-all bc-groups bc-hit bc-src bc-ub
                  bc-lays bc-lay bc-pair bc-pad bc-zbox bc-iso)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nBOCAT dừng vì lỗi: " msg))
    )
    (if uopen
      (progn
        (setq uopen nil)
        (if (/= (getvar "CMDACTIVE") 0) (command nil))
        (command "_.UNDO" "_End")
        (command "_.U")
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  ;; osnap off so the interior pick does not land on a line
  (setvar "OSMODE" 0)
  (setvar "CMDECHO" 0)
  (cond
    ( (not (setq bc-p1 (if *GUI-FROM* (gui-mid (car *GUI-WIN*) (cadr *GUI-WIN*)) (getpoint "\nĐiểm trong vùng kín của mặt cắt: "))))
      (princ "\nChưa chọn điểm bo. BOCAT dừng.") )
    ( T
      (command "_.UNDO" "_Begin")
      (setq uopen T bc-hang nil bc-made 0 bc-miss 0 bc-cap nil bc-iso nil)
      (setq bc-last (entlast))
      (setq bc-cnt (bc-bo bc-p1))
      (setq bc-made bc-cnt)
      (if (or bc-hang (< bc-cnt 1))
        (progn
          (command "_.UNDO" "_End")
          (command "_.U")
          (setq uopen nil)
          (princ "\nKhông thấy vùng kín. Bấm vào khoảng trống bên trong, zoom sát rồi chạy lại.")
        )
        (progn
          (setq bc-lays (bc-hit-lays bc-last))
          (if bc-lays
            (progn
              (princ "\nĐã thấy nét bọc trên layer ")
              (princ (car bc-lays))
              (foreach bc-lay (cdr bc-lays)
                (princ ", ")
                (princ bc-lay)
              )
            )
            (princ "\nKhông tách được nét bọc. Bo theo mọi nét đang thấy.")
          )
          (cond
            ( (and (not *GUI-FROM*)
                   (setq bc-c1 (getpoint "\nZoom ra. Góc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
                   (not (setq bc-c2 (getcorner bc-c1 "\nGóc còn lại: "))))
              (command "_.UNDO" "_End")
              (command "_.U")
              (setq uopen nil)
              (princ "\nChưa chọn góc thứ hai. BOCAT dừng.") )
            ( T
              (if *GUI-FROM*
                (setq bc-c1 (car *GUI-WIN*) bc-c2 (cadr *GUI-WIN*))
              )
              (setq bc-box
                (if bc-c1
                  (list (list (min (car bc-c1) (car bc-c2)) (min (cadr bc-c1) (cadr bc-c2)))
                        (list (max (car bc-c1) (car bc-c2)) (max (cadr bc-c1) (cadr bc-c2))))
                  (list (list (min (car (getvar "EXTMIN")) (car bc-p1))
                              (min (cadr (getvar "EXTMIN")) (cadr bc-p1)))
                        (list (max (car (getvar "EXTMAX")) (car bc-p1))
                              (max (cadr (getvar "EXTMAX")) (cadr bc-p1))))
                )
              )
              (setq bc-got (bc-gather bc-box bc-lays))
              (if (and bc-lays (null (car bc-got)) (null (cadr bc-got)))
                (progn
                  (princ "\nNét vừa thấy không nằm trong vùng chọn. Bo theo mọi nét đang thấy.")
                  (setq bc-lays nil)
                  (setq bc-got (bc-gather bc-box nil))
                )
              )
              (setq bc-items (car bc-got) bc-all (cadr bc-got))
              (setq bc-groups (bc-cells bc-items))
              (setq bc-ub (bc-cover bc-p1 bc-groups))
              (if (and (null bc-ub) bc-all (not (eq bc-items bc-all)))
                (progn
                  (setq bc-groups (bc-cells bc-all))
                  (setq bc-ub (bc-cover bc-p1 bc-groups))
                )
              )
              (setq bc-hit (if bc-ub (car bc-ub) nil))
              (setq bc-src (if bc-ub (cdr bc-ub) nil))
              (if (null bc-src)
                (progn
                  (setq bc-zbox (bc-loop-box bc-last bc-p1))
                  (if bc-zbox
                    (progn
                      (setq bc-pad (* 0.1 (max (abs (- (car (cadr bc-zbox)) (car (car bc-zbox))))
                                               (abs (- (cadr (cadr bc-zbox)) (cadr (car bc-zbox)))))))
                      (if (< bc-pad 1e-6) (setq bc-pad 1.0))
                      (setq bc-got (bc-gather (bc-grow bc-zbox bc-pad) bc-lays))
                      (setq bc-ub (bc-cover bc-p1 (bc-cells (car bc-got))))
                      (setq bc-src (if bc-ub (cdr bc-ub) bc-zbox))
                    )
                  )
                )
              )
              (setq bc-list nil bc-n 1)
              (if bc-src
                (foreach bc-it bc-groups
                  (if (and (not (eq bc-it bc-hit))
                           (>= (bc-area (bc-union bc-it)) (* 0.2 (bc-area bc-src))))
                    (if (< bc-n 2000)
                      (progn
                        (setq bc-list (cons (cons (bc-map bc-p1 bc-src (bc-union bc-it))
                                                  (bc-union bc-it))
                                            bc-list))
                        (setq bc-n (1+ bc-n))
                      )
                      (setq bc-cap T)
                    )
                  )
                )
              )
              (setq bc-list (reverse bc-list))
              (if (and bc-lays bc-list)
                (setq bc-iso (bc-lay-only bc-lays))
              )
              (while (and bc-list (not bc-hang))
                (setq bc-pair (car bc-list) bc-list (cdr bc-list))
                (setq bc-pt (car bc-pair))
                (setq bc-ub (cdr bc-pair))
                (setq bc-pad (* 0.1 (max (abs (- (car (cadr bc-ub)) (car (car bc-ub))))
                                         (abs (- (cadr (cadr bc-ub)) (cadr (car bc-ub)))))))
                (if (< bc-pad 1e-6) (setq bc-pad 1.0))
                (setq bc-zbox (bc-grow bc-ub bc-pad))
                (command "_.ZOOM" "_W" (car bc-zbox) (cadr bc-zbox))
                (setq bc-cnt (bc-bo bc-pt))
                (command "_.ZOOM" "_P")
                (if (> bc-cnt 0)
                  (setq bc-made (+ bc-made bc-cnt))
                  (setq bc-miss (1+ bc-miss))
                )
              )
              (if bc-iso (command "_.LAYERP"))
              (if (/= (getvar "CMDACTIVE") 0) (command nil))
              (command "_.UNDO" "_End")
              (setq uopen nil)
              (princ (strcat "\nBOCAT thấy " (itoa bc-n) " mặt cắt, tạo "
                             (itoa bc-made) " đường bao, bỏ qua "
                             (itoa bc-miss) " mặt cắt không kín."))
              (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")
              (if bc-cap (princ "\nĐã dừng ở 2000 mặt cắt."))
              (if bc-hang (princ "\nLệnh bo còn treo. BOCAT dừng phần còn lại."))
            )
          )
        )
      )
    )
  )
  (setq *error* olderr)
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (princ)
)

