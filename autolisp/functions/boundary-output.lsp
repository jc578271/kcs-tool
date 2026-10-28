(defun cp-grp-at (items pt / pkt)
  (setq pkt (cp-pocket items pt))
  (if pkt (car pkt) nil)
)

;; ponytail: use every candidate in the scanned zone before choosing the nearest walls.
(defun cp-hit-lays (pt glay tlay live / it ed lay ltab flags color items grp)
  (setq items nil)
  (foreach it live
    (setq ed (h566-read (car it) '(0 8 60)))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (setq ltab (if lay (tblsearch "LAYER" lay) nil))
    (setq flags (if ltab (cdr (assoc 70 ltab)) nil))
    (setq color (if ltab (cdr (assoc 62 ltab)) nil))
    (if (and lay (/= lay "") (numberp flags) (= 0 (logand 5 flags))
             (or (null color) (> color 0))
             (or (null (assoc 60 ed)) (= 0 (cdr (assoc 60 ed))))
             (member (cdr (assoc 0 ed)) (list "LINE" "ARC" "SPLINE" "LWPOLYLINE" "POLYLINE"))
             (not (bc-lay-has lay (list glay tlay "566_CPDG" "566_CPDG_OFF"))))
      (setq items (cons it items))
    )
  )
  (setq grp (cp-grp-at items pt))
  (if grp (cp-ent-lays grp) nil)
)

;; ponytail: a local search sees only top and bottom. The scanned zone must keep the right wall.
(defun cp-source-demo (/ top bot left right outer all near it pt small local full)
  (setq top (list (list (list 10.0 1.0) (list 14.0 1.0))))
  (setq bot (list (list (list 10.0 0.0) (list 14.0 0.0))))
  (setq left (list (list (list 10.0 0.0) (list 10.0 1.0))))
  (setq right (list (list (list 14.0 0.0) (list 14.0 1.0))))
  (setq outer (list (list (list 14.2 0.0) (list 14.2 1.0))))
  (setq all (list (list top 10.0 1.0 14.0 1.0)
                  (list bot 10.0 0.0 14.0 0.0)
                  (list left 10.0 0.0 10.0 1.0)
                  (list right 14.0 0.0 14.0 1.0)
                  (list outer 14.2 0.0 14.2 1.0)))
  (setq pt (list 12.0 0.5) small (list (list 11.0 -0.5) (list 13.0 1.5)) near nil)
  (foreach it all
    (if (bc-meet it small) (setq near (cons it near)))
  )
  (setq local (cp-pocket near pt) full (cp-pocket all pt))
  (and local full
       (= (length (car local)) 2)
       (not (cp-in-grp right (car local)))
       (= (length (car full)) 4)
       (cp-in-grp right (car full))
       (cp-in-grp left (car full))
       (not (cp-in-grp outer (car full))))
)

;; cp-wall-drop keeps only visible curve records that may act as BOUNDARY walls.
;; It reads already gathered records and never gathers, edits or deletes geometry.
(defun cp-wall-drop (recs tlay / out it ed lay ltab flags color)
  (setq out nil)
  (foreach it recs
    (setq ed (if it (h566-read (car it) '(0 8 60)) nil))
    (setq lay (if ed (cdr (assoc 8 ed)) nil))
    (setq ltab (if lay (tblsearch "LAYER" lay) nil))
    (setq flags (if ltab (cdr (assoc 70 ltab)) nil))
    (setq color (if ltab (cdr (assoc 62 ltab)) nil))
    (if (and ed lay (/= lay "")
             (numberp flags) (= 0 (logand 5 flags))
             (or (null color) (> color 0))
             (or (null (assoc 60 ed)) (= 0 (cdr (assoc 60 ed))))
             (member (cdr (assoc 0 ed)) (list "LINE" "ARC" "SPLINE" "LWPOLYLINE" "POLYLINE"))
             (not (bc-lay-has lay (list tlay "566_CPDG" "566_CPDG_LDXKC"
                                        "566_CPDG_TC" "566_CPDG_OFF"
                                        "566_K98_LDXKC" "566_K98_TC"
                                        "566_LOPDAP"))))
      (setq out (cons it out))
    )
  )
  (reverse out)
)

;; cp-out-recs is the pre-run snapshot of the requested result layers.
(defun cp-out-recs (recs lays / out it ed)
  (setq out nil)
  (foreach it recs
    (setq ed (if it (h566-read (car it) '(8)) nil))
    (if (and ed (bc-lay-has (cdr (assoc 8 ed)) lays))
      (setq out (cons it out))
    )
  )
  (reverse out)
)

;; cp-out-buckets assigns pre-run results to their registered station with the
;; one nearest-circle rule and keeps each record's own layer. Unreadable layer
;; or ambiguous ownership refuses instead of licensing a free region.
(defun cp-out-buckets (recs cens rad rows / b out r ed lay)
  (setq out nil)
  (foreach b (cp-k98-buckets recs cens rad rows)
    (foreach r (cddr b)
      (setq ed (h566-read (car r) '(8))
            lay (if ed (cdr (assoc 8 ed)) nil))
      (if lay
        (setq out (cons (list (car b) lay r) out))
        (setq *CP-K98-WHY* "khong-doc-duoc-layer-ket-qua"))
    )
  )
  (if *CP-K98-WHY* nil (reverse out))
)

;; cp-out-at is T when pt is inside or on a pre-run result of the same role,
;; station owner and drawing space. Actual closed-outline segments decide it,
;; so a concave box alone never suppresses. An unreadable outline or an unknown
;; space is not evidence of a free region.
(defun cp-out-at (rows pt role owner it gap / hit row sp1 sp2 segs)
  (setq hit nil)
  (foreach row rows
    (if (and (null hit) (equal (cadr row) role) (equal (car row) owner 1e-6))
      (progn
        (setq sp1 (ltq-space-of (car it))
              sp2 (ltq-space-of (car (caddr row))))
        (if (or (null sp1) (null sp2) (equal sp1 sp2))
          (progn
            (setq segs (cp-curve-segs (car (caddr row))))
            (if (or (null segs) (cp-inside pt segs) (cp-hit pt segs gap))
              (setq hit T)
            )
          )
        )
      )
    )
  )
  hit
)

;; cp-k98-taken is T when this K98 seed already lies in the same role's CPDG
;; outline or an earlier result of this station/space.
(defun cp-k98-taken (rows seed job it)
  (or (cp-out-at rows seed (nth 4 job) (nth 3 job) it 1e-6)
      (cp-out-at rows seed (car job) (nth 3 job) it 1e-6))
)

;; Exact straight native WCS path on the seed plane. Unknown reads/curves/fits
;; refuse; never flatten OCS vertices or invent a closing edge.
(defun cp-dap-path (en z / ed typ flags verts pts ok p)
  (setq ed (entget en) typ (cdr (assoc 0 ed)) flags (cdr (assoc 70 ed))
        pts (cp-dap-audit-points en) ok (and (numberp z) pts))
  (cond
    ((equal typ "LINE") (if (/= (length pts) 2) (setq ok nil)))
    ((and (member typ '("LWPOLYLINE" "POLYLINE"))
          (numberp flags) (= 0 (logand flags 126)))
      (setq verts (h566-polyverts en))
      (if (or (null verts) (/= (length pts) (+ (length verts) (logand flags 1))))
        (setq ok nil))
      (foreach p verts (if (/= (cadr p) 0.0) (setq ok nil)))
      (if (and (= 1 (logand flags 1))
               (not (equal (car pts) (car (reverse pts)) 1e-8))) (setq ok nil)))
    (T (setq ok nil)))
  (foreach p pts (if (not (equal (caddr p) z 1e-6)) (setq ok nil)))
  (if ok (mapcar 'cp-xy pts)))

;; Reuse continuous-chain clipping with swapped axes for the ACTUAL shared X
;; interval. Vertical source legs exactly at its ends are not prescribed side walls.
(defun cp-dap-span (pts lo hi / cut out sa a b)
  (setq cut (kg-clip-y (mapcar '(lambda (p) (list (cadr p) (car p))) pts) lo hi))
  (foreach sa (tb-pts-segs (mapcar '(lambda (p) (list (cadr p) (car p))) cut))
    (setq a (car sa) b (cadr sa))
    (if (and (> (distance a b) 1e-8)
             (not (and (equal (car a) (car b) 1e-8)
                       (or (equal (car a) lo 1e-8) (equal (car a) hi 1e-8)))))
      (setq out (cons sa out))))
  (reverse out))

;; Cover EVERY required edge continuously, not vertices or midpoint samples.
;; tb-ovl has a loose bench tolerance: certify BOTH overlap ends against the
;; same straight candidate edge at the existing 1e-6 clearance before merging.
(defun cp-dap-covers (src ring / ok sa sb len iv cuts)
  (setq ok (if src T nil))
  (foreach sa src
    (setq len (distance (car sa) (cadr sa)) cuts nil)
    (foreach sb ring
      (setq iv (tb-ovl (car sa) (cadr sa) (car sb) (cadr sb) 1e-6))
      (if (and iv
               (cp-hit (tb-at (car sa) (cadr sa) (car iv) len) (list sb) 1e-6)
               (cp-hit (tb-at (car sa) (cadr sa) (cdr iv) len) (list sb) 1e-6))
        (setq cuts (cons iv cuts))))
    (setq cuts (tb-merge cuts))
    (if (not (and (= (length cuts) 1) (<= (car (car cuts)) 1e-6)
                  (>= (cdr (car cuts)) (- len 1e-6)))) (setq ok nil)))
  ok)

;; One fail-closed predicate for new results AND pre-run duplicate suppression.
;; ponytail: straight simple loops only; unsupported/disconnected source paths
;; need explicit geometry support, never a guessed tolerance or closing segment.
(defun cp-dap-valid (en job / seed z ed flags top bot pts ring lo hi bad tail sa sb i j n)
  (setq seed (cadr job) z (caddr seed) ed (entget en) flags (cdr (assoc 70 ed)))
  (if (and (= (getvar "CMDACTIVE") 0) (cp-xy seed) (numberp z)
           (member (cdr (assoc 0 ed)) '("LWPOLYLINE" "POLYLINE"))
           (numberp flags) (= 1 (logand flags 1))
           (cp-reg-same-space en (car (caddr job)))
           (cp-reg-same-space en (car (nth 4 job)))
           (setq pts (cp-dap-path en z)) (> (length pts) 3)
           (setq top (cp-dap-path (car (caddr job)) z))
           (setq bot (cp-dap-path (car (nth 4 job)) z)))
    (progn
      (setq ring (tb-pts-segs pts)
            lo (max (apply 'min (mapcar 'car top)) (apply 'min (mapcar 'car bot)))
            hi (min (apply 'max (mapcar 'car top)) (apply 'max (mapcar 'car bot)))
            tail ring i 0 n (length ring))
      ;; Same simple-contour checks as the pre-run CPDG floor reader.
      (foreach sa ring
        (if (<= (distance (car sa) (cadr sa)) 1e-8) (setq bad T))
        (setq tail (cdr tail) j (1+ i))
        (foreach sb tail
          (cond
            ((= j (1+ i))
              (if (or (cp-hit (cadr sb) (list sa) 1e-8)
                      (cp-hit (car sa) (list sb) 1e-8)) (setq bad T)))
            ((and (= i 0) (= j (1- n)))
              (if (or (cp-hit (car sb) (list sa) 1e-8)
                      (cp-hit (cadr sa) (list sb) 1e-8)) (setq bad T)))
            ((cp-reg-seg-cross (car sa) (cadr sa) (car sb) (cadr sb)) (setq bad T)))
          (setq j (1+ j)))
        (setq i (1+ i)))
      (and (not bad) (< lo (car seed)) (< (car seed) hi)
           (not (cp-hit seed ring 1e-6)) (cp-inside seed ring)
           (cp-dap-covers (cp-dap-span top lo hi) ring)
           (cp-dap-covers (cp-dap-span bot lo hi) ring)))))

;; Called only after this native request is idle, using its live pre-request
;; marker AFTER the yellow dot. Only this exact new MAIN-entity tail is owned.
;; A cancellation cannot accept even a geometrically valid partial result.
(defun cp-dap-accept (from job n / news en got keep drop failed left)
  (if (and (= (getvar "CMDACTIVE") 0) (h566-live-p from))
    (progn
      (setq news (vl-catch-all-apply 'h566-tail (list from)))
      (if (not (vl-catch-all-error-p news))
        (progn
          (foreach en news
            (setq got (if (and (numberp n) (> n 0))
                        (vl-catch-all-apply 'cp-dap-valid (list en job))))
            (if (and got (not (vl-catch-all-error-p got)))
              (setq keep (cons en keep)) (setq drop (cons en drop))))
          (foreach en drop
            ;; entdel toggles erased entities: never call it twice/on a dead one.
            (if (and (= (getvar "CMDACTIVE") 0) (h566-live-p en))
              (vl-catch-all-apply 'entdel (list en)))
            (if (h566-live-p en) (setq failed T)))
          (princ (strcat "\nDAP kiểm tra Taluy/đáy: giữ " (itoa (length keep))
                         ", loại nét mới " (itoa (length drop))
                         (if failed "; chưa dọn hết, dừng để kiểm tra/UNDO." ".")))
          (if failed
            (progn
              (setq left 0)
              (foreach en news (if (h566-live-p en) (setq left (1+ left))))
              (- 0 left))
            (length keep)))))))

;; Invalid PRIOR geometry stays untouched and cannot license a completed job.
(defun cp-dap-taken (rows seed job it / hit row got)
  (foreach row rows
    (if (and (not hit) (equal (cadr row) (car job))
             (equal (car row) (nth 3 job) 1e-6))
      (progn
        (setq got (vl-catch-all-apply 'cp-dap-valid (list (car (caddr row)) job)))
        (if (and got (not (vl-catch-all-error-p got))) (setq hit T)))))
  hit)

;; cp-out-here is T when this U center already sits in a CPDG outline.
;; Either result layer counts. A fresh outline is not in the pre-run snapshot.
(defun cp-out-here (recs pt / hit it)
  (setq hit nil)
  (if (and pt (numberp (car pt)) (numberp (cadr pt)))
    (foreach it recs
      (if (and it (numberp (nth 1 it)) (numberp (nth 3 it))
               (bc-in pt (list (list (nth 1 it) (nth 2 it))
                               (list (nth 3 it) (nth 4 it)))))
        (setq hit T)
      )
    )
  )
  hit
)

(defun cp-fix-demo (/ a b c gs wide segs ring seeds pairs hitL hitR up low left right bot pkt
                      inner top2 left2 right2 bot2 pkt2)
  (setq a (list "a" (list 0.0 0.0) (list 1.0 0.0)))
  (setq b (list "b" (list 1.0 0.0) (list 1.0 1.0)))
  (setq c (list "c" (list 10.0 0.0) (list 11.0 0.0)))
  (setq gs (cp-join (list a b c) 0.5))
  (setq wide (cp-join (list
                        (list "L" (list 0.0 0.0) (list 0.0 4.0))
                        (list "B" (list 0.0 0.0) (list 4.0 0.0))
                        (list "R" (list 4.0 0.0) (list 4.0 4.0))
                        (list "U" (list 4.0 4.0) (list 0.0 4.0))
                        (list "F" (list 20.0 0.0) (list 21.0 0.0))) 0.5))
  (setq segs (list
               (list (list 0.0 0.0) (list 1.0 0.0))
               (list (list 1.0 0.0) (list 1.0 1.0))
               (list (list 1.0 1.0) (list 0.0 1.0))))
  (setq ring (cp-ring segs 1.5))
  (if (and (= (length gs) 2) (= (length wide) 2) (= (length ring) 4)
           (cp-source-demo)
           (equal (cp-bo-seeds (list 0.2 0.3 0.0)
                               (list (list 0.0 0.0) (list 1.0 1.0))
                               (list (list 0.0 0.0) (list 2.0 2.0)))
                  (list (list 0.2 0.3 0.0)))
           (null (cp-bo-seeds (list 1.5 0.3 0.0)
                              (list (list 0.0 0.0) (list 2.0 2.0))
                              (list (list 0.0 0.0) (list 1.0 1.0))))
           (cp-inside (list 0.5 0.5) ring)
           (cp-hit (list 0.5 0.0) ring 0.01)
           (not (cp-hit (list 0.5 0.5) ring 0.01))
           (cp-ok (list 0.5 0.5) ring nil 0.01)
           (setq seeds (cp-seeds ring nil))
           (> (length seeds) 0)
           (cp-ok (car seeds) ring nil 0.01)
           (setq pairs (list
                         (cons "L" (list (list 0.0 0.0) (list 0.0 1.0)))
                         (cons "R" (list (list 2.0 0.0) (list 2.0 1.0)))))
           (setq hitL (cp-ray-at (list 1.0 0.5) pi pairs nil))
           (setq hitR (cp-ray-at (list 1.0 0.5) 0.0 pairs nil))
           (equal (car hitL) "L")
           (equal (car hitR) "R")
           (equal (cp-bracket (list 0.0 10.0 5.0) 4.0) (list 0.0 5.0))
           (null (cp-bracket (list 0.0) 4.0))
           (null (cp-bracket (list 0.0 5.0 10.0) 5.0))
           (equal (cp-circle-nearest
                    (list (list "far" (list 0.8 0.0)) (list "near" (list 0.3 0.0)))
                    (list 0.0 0.0) 1.0)
                  (list "near" (list 0.3 0.0) 0.3 0.5) 1e-9)
           (null (cp-circle-nearest (list (list "corner" (list 0.8 0.8))) (list 0.0 0.0) 1.0))
           (null (cp-circle-nearest (list (list "zero" (list 0.0 0.0))) (list 0.0 0.0) 0.0))
           (setq up (list (list (list 0.0 1.2) (list 4.0 1.2))))
           (setq low (list (list (list 0.0 1.0) (list 4.0 1.0))))
           (setq left (list (list (list 0.0 0.0) (list 0.0 1.0))))
           (setq right (list (list (list 4.0 0.0) (list 4.0 1.0))))
           (setq bot (list (list (list 0.0 0.0) (list 4.0 0.0))))
           (setq pkt (cp-pocket (list (list up) (list low) (list left) (list right) (list bot)) (list 2.0 0.5)))
           (and pkt (cp-in-grp low (car pkt)) (not (cp-in-grp up (car pkt))))
           (setq inner (list (list (list 0.2 1.0) (list 3.8 1.0))))
           (setq top2 (list (list (list 0.0 2.0) (list 4.0 2.0))))
           (setq left2 (list (list (list 0.0 0.0) (list 0.0 2.0))))
           (setq right2 (list (list (list 4.0 0.0) (list 4.0 2.0))))
           (setq bot2 (list (list (list 0.0 0.0) (list 4.0 0.0))))
           (setq pkt2 (cp-pocket (list (list inner) (list top2) (list left2) (list right2) (list bot2)) (list 2.0 0.5)))
           (and pkt2 (cp-in-grp inner (car pkt2)) (not (cp-in-grp top2 (car pkt2))))
           (equal (cp-item-box (list (list "e" 0.0 1.0 2.0 3.0) (list "f" -1.0 0.0 1.0 4.0)))
                  (list -1.0 0.0 2.0 4.0))
           (equal (cp-union-flat (list 0.0 0.0 1.0 1.0) (list 2.0 -1.0 3.0 0.5))
                  (list 0.0 -1.0 3.0 1.0))
           (equal (cp-u-pt (list "u" 0.0 0.0 4.0 3.0)) (list 2.0 1.5 0.0))
           (null (cp-u-pt (list "flat" 0.0 1.0 4.0 1.0)))
           (null (cp-u-pt (list "thin" 2.0 0.0 2.0 3.0))))
    T
    (progn (princ "\ncp-fix-demo failed") nil)
  )
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'cp-fix-demo nil))
  (princ "\ncp-fix-demo failed")
)

;; cp-wall-items keeps every curve on the role's own source layers, so a short
;; cap that closes the U is not lost to the three-segment U eligibility gate.
;; recs is bc-records for the role: filtering is Lisp-only, never a per-cell gather.
(defun cp-wall-items (recs cbox lays cell / out it ed)
  (setq out nil)
  (if lays
    (progn
      (foreach it recs
        (if (and it (bc-meet it cbox))
          (progn
            (setq ed (h566-read (car it) '(8)))
            (if (and ed (bc-lay-has (cdr (assoc 8 ed)) lays))
              (setq out (cons it out)))
          )
        )
      )
      (if out (reverse out) cell)
    )
  )
)

;; UNDOCTL: bit 1 on, bit 2 single-step off, bit 8 no existing group.
(defun cp-undo-ready (ctl)
  (and (= 1 (logand ctl 3)) (= 0 (logand ctl 8)))
)

;; ponytail: all three exit paths share the same owned-group guard.
;; A true second result means U was sent, not that restoration was verified.
(defun cp-undo-close (owned changed discard / sent)
  (setq sent nil)
  (if (and owned (= (getvar "CMDACTIVE") 0)
           (= 8 (logand (getvar "UNDOCTL") 8))
           (cp-cmd (list "_.UNDO" "_End"))
           (= (getvar "CMDACTIVE") 0)
           (= 0 (logand (getvar "UNDOCTL") 8)))
    (progn
      (setq owned nil)
      (if (and changed discard)
        (setq sent (and (cp-cmd (list "_.U")) (= (getvar "CMDACTIVE") 0))))
    )
  )
  (list owned sent)
)

;; cp-bo-run is the one native-boundary lifecycle for all material buttons.
;; kind is explicit: "CPDG" keeps the centre seeds and CPDG result layers;
;; "K98" uses the actual floor midpoint and the two K98 result layers; "DAP"
;; uses the actual Taluy-to-bottom vertical gap midpoint and one green
;; 566_LOPDAP layer, with DAP-only source-following result validation.
(defun cp-bo-run (kind / olderr osmd cmdch uopen hang cap
                  outlay outlays lays bottomlays txtlay cens rrows notim cwin
                  p1 p2 box i lay
                  gather inrecs recs cells old-out jobs job it obuck
                  nmiss nleft nmade ndot njob njobs
                  seed cov cell cbox pick pkt grp far bset nnew zoomed oldgap caught
                  vget vtry vneed daplast dapfail
                  chg newlays bad ustate rolled clay keep ltab f70)

  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") clay (getvar "CLAYER"))
  (setq outlays (cond
                  ( (equal kind "K98") (list "566_K98_LDXKC" "566_K98_TC") )
                  ( (equal kind "DAP") (list "566_LOPDAP") )
                  ( T (list "566_CPDG_LDXKC" "566_CPDG_TC"))))
  (setq uopen nil hang nil cap nil vget nil vtry nil vneed nil *cp-in-err* nil)
  (defun *error* (msg)
    (setq *cp-in-err* T)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil *CPDG-FROM* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nCPDG dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nCPDG còn bận; chưa tự hủy. Kiểm tra bản sao trước khi tiếp tục.")
      (progn
        (if (numberp oldgap)
          (vl-catch-all-apply 'setvar (list "HPGAPTOL" oldgap))
        )
        (if vneed
          (progn
            (setq vneed nil)
            (if (not (if vget (cp-view-put vget) (cp-zoom-back)))
              (princ "\nChưa xác nhận khôi phục khung nhìn ban đầu; kiểm tra bản vẽ."))
          )
        )
        ;; Only this run's own group is closed, through the guarded owned
        ;; contract; another open group is never touched.
        (if uopen
          (progn
            (setq chg (or chg (and nmade (> nmade 0))
                          (vl-some '(lambda (name) (tblsearch "LAYER" name)) newlays)))
            (setq ustate (cp-undo-close uopen chg T) uopen (car ustate))
            (if (or uopen (not (cadr ustate)))
              (princ "\nChưa xác nhận hoàn tác nhóm CPDG; kiểm tra bản sao trước khi tiếp tục."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (if (and clay (= (type clay) 'STR)) (setvar "CLAYER" clay))
    (setq *cp-in-err* nil)
    (princ)
  )

  ;; An already-open undo group may belong to another command. CPDG never closes
  ;; it; cp-undo-ready below refuses this run instead.


  (cond
    ( (not (member kind '("CPDG" "K98" "DAP")))
      (princ "\nThao tác bo không hợp lệ. Không chạy lệnh.") )
    ( (not (cp-undo-ready (getvar "UNDOCTL")))
      (princ "\nCPDG cần UNDO All và không có nhóm UNDO đang mở. CPDG dừng, chưa sửa hình học.") )
    ( T
      (if *GUI-FROM*
        (setq lays (if (equal kind "DAP")
                     (tb-lay-list (gui-lay-get "Taluy"))
                     (kb-k98-lays)))
        (setq lays (tb-pick-lays
                     (if (equal kind "DAP")
                       "\nChọn layer Taluy (Enter để xong): "
                       "\nChọn layer K98 (Enter để xong): ")))
      )
      ;; DAP owns a second source list. A legacy setting that lacks it stays
      ;; empty and refuses; no other mode reads this field.
      (if (and (equal kind "DAP") lays)
        (setq bottomlays
              (if *GUI-FROM*
                (tb-lay-list (gui-lay-get "Đáy đắp"))
                (tb-pick-lays "\nChọn layer Đáy đắp (Enter để xong): ")))
      )
      (cond
        ( (null lays)
          (princ "\nChưa có layer nào. CPDG dừng.") )
        ( (and (equal kind "DAP") (null bottomlays))
          (princ "\nChưa chọn layer Đáy đắp. CPDG dừng.") )
        ( (progn
            (setq bad nil)
            (foreach lay outlays
              (setq ltab (tblsearch "LAYER" lay))
              (setq f70 (if ltab (cdr (assoc 70 ltab)) nil))
              (if (and ltab (or (not (numberp f70))
                                (/= 0 (logand 1 f70))
                                (/= 0 (logand 4 f70))))
                (setq bad T)))
            bad)
          (alert "Layer kết quả đang đóng băng hoặc đang khóa. CPDG dừng.") )
        ( (or (not (numberp *CPDG-RAD*)) (<= *CPDG-RAD* 0.0))
          (princ "\nChưa nhập bán kính CPDG. CPDG dừng.") )
        ( (progn
            (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
            (null txtlay))
          (princ "\nChưa chọn chữ lý trình. CPDG dừng.") )
        ( T
            (progn
          (if *GUI-FROM*
            (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
            (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: ") p2 nil)
          )
          (setq box nil)
          (if (null p1)
            (progn
              (setq p1 (getvar "EXTMIN") p2 (getvar "EXTMAX"))
              (setq box (list
                          (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
            )
            (progn
              (if (null p2)
                (setq p2 (getcorner p1 "\nGóc còn lại: "))
              )
              (if (null p2)
                (princ "\nChưa chọn góc thứ hai. CPDG dừng.")
                (progn
                  (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
                  (setq box (list
                              (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                              (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
                )
              )
            )
          )
          (if box
            (progn
              (cp-stage "đọc nét mặt cắt")
              (setq rrows (cp-reg-dongs box txtlay))
              (setq cens (if rrows (mapcar 'car rrows)))
              (if (null cens)
                (setq notim T)
                (progn
                  ;; The union of the selected circles only gathers walls for
                  ;; BOUNDARY. The circles, not this rectangle, own the U lists.
                  (setq cwin (cp-cens-box cens *CPDG-RAD*))
                  (setq gather (bc-gather cwin nil))
                  ;; cadr keeps a line as wide as the window. car drops it as a frame,
                  ;; then no cell covers the U and every seed is skipped.
                  ;; Both the window and the station circle must admit a source
                  ;; record before it can become a wall, cell or old result.
                  (setq inrecs (cp-k98-only-in-circles
                                 (cadr gather) cens *CPDG-RAD*))
                  (setq recs (cp-wall-drop inrecs nil))
                  (setq cells (bc-cells recs))
                  ;; K98 needs the pre-run CPDG floors as well as the prior K98
                  ;; exclusions. No generated contour becomes a floor or wall.
                  (setq old-out (cp-out-recs inrecs
                                  (if (equal kind "K98")
                                    (append outlays (list "566_CPDG_LDXKC" "566_CPDG_TC"))
                                    outlays)))
                  (if (equal kind "K98")
                    (setq obuck (cp-out-buckets old-out cens *CPDG-RAD* rrows)))
                  (cp-stage "đọc U")
                  (setq jobs (cond
                               ( (equal kind "K98")
                                 (if (null *CP-K98-WHY*)
                                   (cp-k98-bot-jobs (cp-role-items nil lays inrecs)
                                                    cens *CPDG-RAD* rrows obuck)) )
                               ( (equal kind "DAP")
                                 (cp-dap-jobs (cp-dap-items lays inrecs nil)
                                              (cp-dap-items bottomlays (cp-dap-bottom-recs inrecs) T)
                                              cens *CPDG-RAD* rrows) )
                               ( T
                                 (cp-k98-jobs (cp-role-items nil lays inrecs)
                                              cens *CPDG-RAD* rrows))))
                  ;; One nearest-circle ownership pass for the pre-run results.
                  ;; Ambiguous ownership refuses before any boundary.
                  (if (and (equal kind "DAP") jobs)
                    (progn
                      (setq obuck (cp-out-buckets old-out cens *CPDG-RAD* rrows))
                      (if *CP-K98-WHY* (setq jobs nil))))
                )
              )
              (if (> (length jobs) 2000)
                (progn
                  (setq cap T keep nil i 0)
                  (foreach job jobs
                    (if (< i 2000)
                      (progn
                        (setq keep (cons job keep))
                        (setq i (1+ i))
                      )
                    )
                  )
                  (setq jobs (reverse keep))
                )
              )
              (cond
                ( notim
                  (princ "\nKhông thấy lý trình khớp dóng trong cửa sổ. CPDG dừng.") )
                ( (null cells)
                  (princ "\nKhông thấy nét mặt cắt trong cửa sổ. CPDG dừng.") )
                ( (null jobs)
                  (if *CP-K98-WHY*
                    (princ (strcat "\nKhông "
                                   (if (equal kind "DAP")
                                     "đọc được đáy Taluy: "
                                     "phân loại được object U: ")
                                   *CP-K98-WHY* ". CPDG dừng, chưa sửa hình học."))
                    (princ (cond
                             ((equal kind "DAP") "\nKhông có Taluy đủ điều kiện bo trong cửa sổ. CPDG dừng.")
                             ((equal kind "K98") "\nKhông có K98 đủ điều kiện bo trong cửa sổ. CPDG dừng.")
                             (T "\nKhông thấy object U trong cửa sổ. CPDG dừng.")))) )
                ( T
                  (progn
                    (setq nmiss 0 nleft 0 nmade 0 ndot 0)
                    ;; ponytail: a missing layer is not a change until creation succeeds.
                    (setq chg nil newlays nil
                          keep (if (equal kind "DAP") (cons "H566_DIEMBO" outlays) outlays))
                    (foreach lay keep
                      (if (null (tblsearch "LAYER" lay)) (setq newlays (cons lay newlays))))
                    (setq uopen (and (cp-undo-ready (getvar "UNDOCTL"))
                                     (= (getvar "CMDACTIVE") 0)
                                     (cp-cmd (list "_.UNDO" "_Begin"))
                                     (= (getvar "CMDACTIVE") 0)
                                     (= 8 (logand (getvar "UNDOCTL") 8))))
                    (setq bad (or (not uopen)
                                  (vl-some '(lambda (lay)
                                              (not (cp-lay lay (if (equal lay "H566_DIEMBO")
                                                                2 (cp-mat-aci lay)))))
                                           keep)))
                    (setq chg (vl-some '(lambda (name) (tblsearch "LAYER" name)) newlays))
                    (setvar "OSMODE" 0)
                    (setvar "CMDECHO" 0)
                    (vl-catch-all-apply 'setvar (list "CLAYER" "0"))
                    (if bad
                      (progn
                        (if uopen
                          (princ "\nKhông tạo được layer kết quả. CPDG dừng.")
                          (princ "\nChưa xác nhận mở được nhóm UNDO riêng. CPDG không tiếp tục sửa hình học."))
                        (setq ustate (cp-undo-close uopen chg T) uopen (car ustate))
                        (if (cadr ustate)
                          (princ "\nĐã gửi lệnh U cho nhóm CPDG; kiểm tra lại bản sao.")
                          (if (or uopen chg)
                            (princ "\nChưa xác nhận hoàn tác nhóm CPDG; kiểm tra lại bản sao.")))
                      )
                      (progn
                        (setq njob 0 njobs (length jobs))
                        (foreach job jobs
                          (if (not hang)
                            (progn
                              (setq njob (1+ njob))
                              (cp-stage (strcat "điểm " (itoa njob) "/" (itoa njobs)))
                              (setq outlay (car job) seed (cadr job) it (caddr job))
                              ;; Mark every determined DAP seed, including existing outlines.
                              ;; The boundary captures entlast later, so dots never count as outlines.
                              (if (equal kind "DAP")
                                (if (cp-bo-dot seed (* 0.003 *CPDG-RAD*))
                                  (setq ndot (1+ ndot) chg T)
                                  (princ "\nKhông vẽ được chấm vàng điểm bo; kiểm tra layer H566_DIEMBO.")))
                                  (setq cov (if seed (bc-cover seed cells) nil))
                                  (if (and (null cov) it)
                                    (progn
                                      (setq cell (cp-u-near it recs))
                                      (if cell (setq cov (cons cell (bc-union cell))))
                                    )
                                  )
                                  (cond
                                    ( (null seed)
                                      (setq nmiss (1+ nmiss)) )
                                    ( (null cov)
                                      (setq nmiss (1+ nmiss))
                                      (princ (strcat "\nBỏ qua tâm U X=" (rtos (car seed) 2 3)
                                                     " Y=" (rtos (cadr seed) 2 3)
                                                     ", không có vùng mặt cắt.")) )
                                    ( T
                                      (setq cell (car cov) cbox (bc-union cell))
                                      (cond
                                        ( (not (bc-in seed (bc-grow cbox 1.0)))
                                          (setq nmiss (1+ nmiss))
                                          (princ (strcat "\nBỏ qua tâm U X=" (rtos (car seed) 2 3)
                                                         " Y=" (rtos (cadr seed) 2 3)
                                                         ", ngoài vùng mặt cắt.")) )
                                        ( (cond
                                            ( (equal kind "K98")
                                              (cp-k98-taken obuck seed job it) )
                                            ( (equal kind "DAP")
                                              (cp-dap-taken obuck seed job it) )
                                            ( T (cp-out-here old-out seed)) )
                                          (setq nleft (1+ nleft)) )
                                        ( T
                                          (setq pick seed)
                                          (cp-stage "tìm bao")
                                          (setq pkt (if (equal kind "DAP")
                                                      (cp-dap-pt cell pick recs
                                                                 (list it (nth 4 job)))
                                                      (cp-pocket cell pick)))
                                          (setq grp (if pkt (car pkt) nil))
                                          (setq far (if pkt (cadr pkt) nil))
                                          (if (null grp)
                                            (setq nmiss (1+ nmiss))
                                            (progn
                                              (setq zoomed nil nnew 0 oldgap nil)
                                              ;; Snapshot once, before the first local zoom, so a
                                              ;; later bo view can never become the "original".
                                              (if (not vtry)
                                                (progn
                                                  (setq vtry T)
                                                  (setq vget (cp-view-get))))
                                              (setq bset (cp-bo-set grp))
                                              (cp-stage "zoom")
                                              ;; A snapshot can restore even a partial zoom + Esc.
                                              (setq vneed (if vget T nil))
                                              (setq zoomed
                                                (if (equal kind "DAP")
                                                  ;; DAP frames the registered station at the full input radius.
                                                  (cp-cmd (list "_.ZOOM" "_C"
                                                                (trans (cp-xy (nth 3 job)) 0 1)
                                                                (* 2.0 *CPDG-RAD*)))
                                                  (cp-zoom-pt pick far cbox grp)))
                                              (if (and (null vget) zoomed) (setq vneed T))
                                              (setq oldgap (vl-catch-all-apply 'getvar (list "HPGAPTOL")))
                                              (cp-stage "bo")
                                              (if (equal kind "DAP")
                                                (if (vl-catch-all-error-p
                                                      (vl-catch-all-apply 'cp-dap-audit (list job bset inrecs lays)))
                                                  (princ "\n[DAP-AUDIT v1] unavailable: lỗi đọc chẩn đoán; không đổi yêu cầu bo.")))
                                              ;; DAP ownership starts after the dot/audit, before this request.
                                              (setq daplast (if (equal kind "DAP") (entlast)) dapfail nil)
                                              (cond
                                                ((and (equal kind "DAP") (not (h566-live-p daplast)))
                                                  (setq nnew nil))
                                                ((numberp oldgap)
                                                  (setq caught (vl-catch-all-apply 'setvar (list "HPGAPTOL" 0.0)))
                                                  (if (vl-catch-all-error-p caught)
                                                    (princ "\nKhông đặt được dung sai bo. Không tự nối khe.")
                                                    (setq nnew (cp-bo-one pick bset outlay))))
                                                (T (setq nnew (cp-bo-one pick bset outlay))))
                                              (if (/= (getvar "CMDACTIVE") 0) (cp-esc))
                                              (if (numberp oldgap)
                                                (vl-catch-all-apply 'setvar (list "HPGAPTOL" oldgap)))
                                              (setq oldgap nil)
                                              (if (/= (getvar "CMDACTIVE") 0)
                                                (setq hang T)
                                                (progn
                                                  (if (equal kind "DAP")
                                                    (progn
                                                      (setq nnew (cp-dap-accept daplast job nnew))
                                                      (if (or (not (numberp nnew)) (< nnew 0))
                                                        (setq dapfail T chg T))))
                                                (if (and (numberp nnew) (> nnew 0))
                                                  (setq nmade (+ nmade nnew))
                                                  (progn
                                                    (setq nmiss (1+ nmiss))
                                                    ;; A cancelled bo may have appended objects;
                                                    ;; keep the owned-group rollback available.
                                                    (if (and (numberp nnew) (< nnew 0))
                                                      (progn
                                                        (setq chg T)
                                                        (princ (strcat (if (equal kind "DAP")
                                                                         "\nDAP chưa chấp nhận; còn " "\nBo đã hủy; còn ")
                                                                       (itoa (- 0 nnew))
                                                                       " bản ghi mới. Kiểm tra/hoàn tác nhóm trước khi dùng số liệu."))))
                                                    (princ (strcat "\nCPDG chưa bo vùng X=" (rtos (car pick) 2 3)
                                                                   " Y=" (rtos (cadr pick) 2 3)
                                                                   ", nét=" (itoa (length grp)) "."))
                                                  )
                                                )
                                                (if dapfail
                                                  (progn
                                                    (setq hang T)
                                                    (princ "\nDAP chưa xác nhận được quyền sở hữu/dọn nét mới; dừng, giữ nhóm UNDO để kiểm tra.")))
                                                )
                                              )
                                              ;; Legacy path only: one previous-view return after
                                              ;; bo. A snapshot keeps the loop in the bo windows.
                                              (if (and (null vget) zoomed)
                                                (progn
                                                  (cp-stage "trả khung nhìn")
                                                  (setq vneed nil)
                                                  (if (not (cp-zoom-back))
                                                    (princ "\nChưa xác nhận trả khung nhìn sau bo; kiểm tra bản vẽ."))
                                                )
                                              )
                                            )
                                          )
                                        )
                                      )
                                    )
                                  )
                                )
                              )
                            )
                        (if (and uopen (/= (getvar "CMDACTIVE") 0))
                          (cp-esc)
                        )
                        ;; One restore, still inside the owned group, so one U keeps undoing CPDG.
                        (if vneed
                          (progn
                            (setq vneed nil)
                            (if (not (if vget (cp-view-put vget) (cp-zoom-back)))
                              (princ "\nChưa xác nhận khôi phục khung nhìn ban đầu; kiểm tra bản vẽ."))
                          )
                        )
                        (if (and (numberp nmade) (> nmade 0)) (setq chg T))
                        ;; Keep diagnostic dots when DAP fails, so its seed can be inspected.
                        (setq ustate (cp-undo-close uopen chg (and (= nmade 0) (= ndot 0))))
                        (setq uopen (car ustate) rolled (cadr ustate))
                        (if (= nmade 0)
                          (progn
                            (cond
                              ( (> ndot 0)
                                (princ (strcat "\nDAP chưa tạo được đường bo. Đã giữ " (itoa ndot)
                                               " chấm vàng trên H566_DIEMBO để kiểm tra điểm bo.")) )
                              ( rolled
                                (princ (strcat "\nCPDG không tạo được đường bo nào. Đã gửi lệnh hoàn tác nhóm của lần chạy này;"
                                               " chưa xác nhận khôi phục (bỏ qua " (itoa nmiss) ").")) )
                              ( uopen
                                (princ "\nCPDG không tạo được đường bo nào. Chưa xác nhận đóng nhóm CPDG; chưa tự hoàn tác.") )
                              ( (not chg)
                                (princ "\nCPDG không tạo được đường bo nào. Không ghi nhận thay đổi cần hoàn tác; không tự gửi U.") )
                              ( T
                                (princ "\nCPDG không tạo được đường bo nào. Chưa xác nhận hoàn tác; kiểm tra lịch sử trên bản sao trước khi tiếp tục.") )
                            )
                            (princ "\nKiểm tra lại bản vẽ trước khi dùng số liệu.")
                          )
                          (progn
                            (princ (strcat "\n" kind " đã bo " (itoa nmade)
                                           " đường trên " (cp-gui-join outlays)
                                           ", bỏ qua " (itoa nmiss)
                                           ", để nguyên " (itoa nleft) "."))
                            (if uopen
                              (princ "\nChưa xác nhận đóng nhóm CPDG; kiểm tra bản sao trước khi tiếp tục.")
                              (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
                          )
                        )
                        (if cap (princ "\nĐã dừng ở 2000 mặt cắt."))
                        (if (and hang (not dapfail)) (princ "\nLệnh bo còn treo. CPDG dừng phần còn lại."))
                      )
                    )
                  )
                )
              )
            )
          )
          )
        )
      )
    )
  )
  ;; Restore on every normal exit, including a failed output-layer creation.
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (if (and clay (= (type clay) 'STR)) (setvar "CLAYER" clay))
  (setq *error* olderr)
  (setq *CPDG-FROM* nil)
  (princ)
)

;; One shared lifecycle; each public command names its material explicitly.
(defun h566-op-cpdg () (cp-bo-run "CPDG"))
(defun h566-op-bok98 () (cp-bo-run "K98"))
(defun h566-op-bolopdap () (cp-bo-run "DAP"))

;; ---- CPDGX: read-only CSV export of 566_CPDG_LDXKC and 566_CPDG_TC with stations. ----

;; cpg-ati is the 1-based index of the first ch in s, or nil.
