;; DAP-only source graph. Nodes are exact contacts; no endpoint welding.
(defun cp-dap-trace-edge-eq (a b)
  (or (and (equal (car a) (car b)) (equal (cadr a) (cadr b)))
      (and (equal (car a) (cadr b)) (equal (cadr a) (car b)))))

(defun cp-dap-trace-add-edge (a b en lay rec edges / edge hit out old)
  (setq edge (list a b (list (list en lay rec))))
  (cond
    ((equal a b) edges)
    ((null edges) (list edge))
    (T
      (setq out nil hit nil)
      (foreach old edges
        (if (cp-dap-trace-edge-eq old edge)
          (progn
            (setq hit T)
            (if (not (member en (mapcar 'car (caddr old))))
              (setq old (list (car old) (cadr old)
                              (append (caddr old) (list (list en lay rec)))))))
        (setq out (cons old out)))
      (if hit (reverse out) (cons edge edges))))))

(defun cp-dap-trace-z (en / pts)
  (setq pts (cp-dap-audit-points en))
  (if pts (caddr (car pts))))

(defun cp-dap-trace-path-edges (rec z edges / en lay ed dxf typ normal pts i)
  (setq en (car rec) ed (h566-read en '(0 8)) dxf (entget en)
        lay (if ed (cdr (assoc 8 ed))) typ (if dxf (cdr (assoc 0 dxf)))
        normal (if dxf (cdr (assoc 210 dxf)))
        pts (if (and ed (or (equal typ "LINE")
                            (and (member typ '("LWPOLYLINE" "POLYLINE"))
                                 (or (null normal) (equal normal (list 0.0 0.0 1.0) 1e-12)))))
              (cp-dap-path en z)))
  (if (and ed lay pts)
    (progn
      (setq i 0)
      (while (< i (1- (length pts)))
        (setq edges (cp-dap-trace-add-edge (nth i pts) (nth (1+ i) pts)
                                           en lay rec edges)
              i (1+ i)))
      (list edges T))
    (list edges nil)))

(defun cp-dap-trace-edge-at (a b edges / hit edge)
  (foreach edge edges
    (if (and (null hit) (cp-dap-trace-edge-eq edge (list a b nil)))
      (setq hit edge)))
  hit)

(defun cp-dap-trace-next (u v edges / back best bd edge other ang delta)
  (setq back (angle v u))
  (foreach edge edges
    (setq other (cond ((equal (car edge) v) (cadr edge))
                      ((equal (cadr edge) v) (car edge))))
    (if (and other (not (equal other u)))
      (progn
        (setq ang (angle v other) delta (- ang back))
        (if (<= delta 0.0) (setq delta (+ delta (* 2.0 pi))))
        (if (or (null bd) (< delta bd)) (setq bd delta best other))))
  best))

(defun cp-dap-trace-walk (a b edges / start u v next dirs used i closed dead)
  (setq start (list a b) u a v b dirs nil used nil i 0 closed nil dead nil)
  (while (and (< i (* 2 (length edges))) (not closed) (not dead))
    (if (member (list u v) dirs)
      (setq dead T)
      (progn
        (setq dirs (cons (list u v) dirs)
              used (cons (cp-dap-trace-edge-at u v edges) used)
              next (cp-dap-trace-next u v edges)
              i (1+ i))
        (if next
          (if (and (equal v (car start)) (equal next (cadr start)))
            (setq closed T)
            (setq u v v next))
          (setq dead T))))
  )
  (if closed (list (mapcar 'car (reverse dirs)) (reverse used) dirs)
             (list nil nil dirs)))

(defun cp-dap-trace-area (pts / origin a b ax ay bx by sum i j n)
  (setq origin (car pts) sum 0.0 i 0 n (length pts))
  (while (< i n)
    (setq j (1+ i))
    (if (>= j n) (setq j 0))
    (setq a (nth i pts) b (nth j pts)
          ax (- (car a) (car origin)) ay (- (cadr a) (cadr origin))
          bx (- (car b) (car origin)) by (- (cadr b) (cadr origin))
          sum (+ sum (- (* ax by) (* ay bx)))
          i (1+ i)))
  (/ sum 2.0))

(defun cp-dap-trace-simple-p (pts / n i j k a b c d bad)
  (setq n (length pts) i 0 bad (< n 3))
  (while (and (< i n) (not bad))
    (if (member (nth i pts) (cdr (member (nth i pts) pts))) (setq bad T))
    (setq j (1+ i) k (1+ i))
    (if (>= k n) (setq k 0))
    (setq a (nth i pts) b (nth k pts))
    (while (and (< j n) (not bad))
      (if (not (or (= j (1+ i)) (and (= i 0) (= j (1- n)))))
        (progn
          (setq k (1+ j))
          (if (>= k n) (setq k 0))
          (setq c (nth j pts) d (nth k pts))
          (if (cp-reg-seg-cross a b c d) (setq bad T))))
      (setq j (1+ j)))
    (setq i (1+ i)))
  (not bad))

(defun cp-dap-trace-point-less (a b)
  (or (< (car a) (car b))
      (and (= (car a) (car b)) (< (cadr a) (cadr b)))))

(defun cp-dap-trace-rotate (items start / out i j n)
  (setq out nil i 0 n (length items))
  (while (< i n)
    (setq j (+ start i))
    (if (>= j n) (setq j (- j n)))
    (setq out (append out (list (nth j items))) i (1+ i)))
  out)

(defun cp-dap-trace-anchor (edges first / best bi src i key oldkey anchor-src)
  (setq i 0)
  (foreach edge edges
    (foreach src (caddr edge)
      (if (bc-lay-has (cadr src) (list first))
        (progn
          (setq key (list (car edge) (cadr edge))
                oldkey (if best (list (car best) (cadr best))))
          (if (or (null best)
                  (cp-dap-trace-point-less (car key) (car oldkey))
                  (and (equal (car key) (car oldkey))
                       (cp-dap-trace-point-less (cadr key) (cadr oldkey))))
            (setq best edge bi i anchor-src src))))
    (setq i (1+ i)))
  (if best (list bi (nth 2 anchor-src)))))

(defun cp-dap-trace-faces (edges / out seen edge dir walk dirs ring used)
  (foreach edge edges
    (foreach dir (list (list (car edge) (cadr edge))
                       (list (cadr edge) (car edge)))
      (if (not (member dir seen))
        (progn
          (setq walk (cp-dap-trace-walk (car dir) (cadr dir) edges)
                dirs (nth 2 walk)
                seen (append dirs seen)
                ring (car walk) used (cadr walk))
          (if (and ring (cp-dap-trace-simple-p ring)
                   (< (cp-dap-trace-area ring) 0.0))
            (if (not (vl-some '(lambda (old) (equal (car old) ring)) out))
              (setq out (cons (list ring used) out)))))))
  (reverse out)))

(defun cp-dap-trace-collect (recs lays z / edges rec ed lay got)
  (foreach rec recs
    (setq ed (h566-read (car rec) '(0 8))
          lay (if ed (cdr (assoc 8 ed))))
    (if (and lay (bc-lay-has lay lays))
      (progn
        (setq got (cp-dap-trace-path-edges rec z edges))
        (if (cadr got)
          (setq edges (car got))
          (setq *CP-DAP-WHY* (strcat "nguon-khong-ho-tro " (cp-dap-tag rec)))))))
  (if (null *CP-DAP-WHY*) edges))

(defun cp-dap-trace-bucket-job (bucket lays rows / cen marker recs first reg row z ed edges faces face hit anchor ring jobs)
  (setq cen (car bucket) first (car lays) recs (cddr bucket) reg nil)
  (foreach row rows
    (if (equal (car row) cen 1e-6) (setq reg (cadr row))))
  (setq marker (if reg (cp-reg-tdot reg)))
  (if (null marker) (setq *CP-DAP-WHY* "khong-co-khong-gian-marker"))
  (foreach rec recs
    (if (and marker (not (cp-reg-same-space (car rec) marker)))
      (setq *CP-DAP-WHY* (strcat "khac-khong-gian " (cp-dap-tag rec)))))
  (foreach rec recs
    (setq ed (h566-read (car rec) '(8)))
    (if (and (null z) ed (bc-lay-has (cdr (assoc 8 ed)) (list first)))
      (setq z (cp-dap-trace-z (car rec))))
  )
  (if (null z) (setq *CP-DAP-WHY* "khong-co-anchor-lop-dau"))
  (if (null *CP-DAP-WHY*) (setq edges (cp-dap-trace-collect recs lays z)))
  (if (and (null *CP-DAP-WHY*) edges)
    (progn
      (setq faces (cp-dap-trace-faces edges) jobs nil)
      (foreach face faces
        (setq hit (cp-dap-trace-anchor (cadr face) first))
        (if hit (setq jobs (cons (list (car face) (cadr face) hit) jobs))))
      (cond
        ((null jobs) (setq *CP-DAP-WHY* "khong-co-vong-khep-tu-lop-dau"))
        ((> (length jobs) 1) (setq *CP-DAP-WHY* "mat-cat-co-nhieu-vong-dap")))
      (if (null *CP-DAP-WHY*)
        (progn
          (setq face (car jobs) ring (cp-dap-trace-rotate (car face) (car (caddr face)))
                used (cp-dap-trace-rotate (cadr face) (car (caddr face)))
                anchor (cadr (caddr face)))
          (list "566_LOPDAP" ring anchor cen used z))))))

(defun cp-dap-trace-jobs (recs lays cens rad rows / selected buckets bucket out job ed)
  (setq *CP-DAP-WHY* nil *CP-K98-WHY* nil selected nil out nil)
  (foreach rec recs
    (setq ed (h566-read (car rec) '(8)))
    (if (and ed (bc-lay-has (cdr (assoc 8 ed)) lays))
      (setq selected (cons rec selected))))
  (setq buckets (cp-k98-buckets (reverse selected) cens rad rows))
  (if *CP-K98-WHY* nil
    (progn
      (foreach bucket buckets
        (setq *CP-DAP-WHY* nil job (cp-dap-trace-bucket-job bucket lays rows))
        (if job
          (setq out (cons job out))
          (if *CP-DAP-WHY* (princ (strcat "\nBỏ qua DAP " (rtos (car (car bucket)) 2 3)
                                         "," (rtos (cadr (car bucket)) 2 3) ": " *CP-DAP-WHY*))))
      (reverse out)))))

(defun cp-dap-trace-normalize (pts / out i n best)
  (if (and pts (equal (car pts) (car (reverse pts)))) (setq pts (reverse (cdr (reverse pts)))))
  (setq i 0 n (length pts))
  (while (< i n)
    (if (or (null best) (cp-dap-trace-point-less (nth i pts) (nth best pts))) (setq best i))
    (setq i (1+ i)))
  (if best (cp-dap-trace-rotate pts best)))

(defun cp-dap-trace-same-ring (a b)
  (or (equal (cp-dap-trace-normalize a) (cp-dap-trace-normalize b))
      (equal (cp-dap-trace-normalize a)
             (cp-dap-trace-normalize (reverse b)))))

(defun cp-dap-trace-taken (job rows / hit row en pts src)
  (setq src (car (nth 2 job)))
  (foreach row rows
    (if (and (not hit) (equal (car row) (nth 3 job) 1e-6)
             (equal (cadr row) "566_LOPDAP"))
      (progn
        (setq en (car (caddr row)))
        (if (and (cp-reg-same-space en src)
                 (setq pts (cp-dap-path en (nth 5 job)))
                 (cp-dap-trace-same-ring (cadr job) pts))
          (setq hit T))))
  hit))

(defun cp-dap-trace-make (job / lay pts anchor src z ed data before en got actual ok)
  (setq lay (car job) pts (cadr job) anchor (nth 2 job) src (car anchor) z (nth 5 job)
        ed (entget src) before (entlast))
  (if (and (= (getvar "CMDACTIVE") 0) ed (cp-dap-trace-simple-p pts)
           (< (cp-dap-trace-area pts) 0.0))
    (progn
      (setq data (append (list (cons 0 "LWPOLYLINE") (cons 100 "AcDbEntity")
                               (cons 8 lay) (cons 62 3))
                         (if (assoc 67 ed) (list (assoc 67 ed)))
                         (if (assoc 410 ed) (list (assoc 410 ed)))
                         (list (cons 100 "AcDbPolyline") (cons 90 (length pts))
                               (cons 70 1) (cons 38 z) (cons 210 (list 0.0 0.0 1.0)))
                         (mapcar '(lambda (p) (cons 10 p)) pts)))
      (entmake data)
      (setq en (entlast))
      (if (and en (not (equal en before)) (h566-live-p en))
        (progn
          (setq got (entget en)
                actual (cp-dap-path en z)
                ok (and got
                        (equal (cdr (assoc 0 got)) "LWPOLYLINE")
                        (equal (cdr (assoc 8 got)) lay)
                        (equal (cdr (assoc 62 got)) 3)
                        (= 1 (logand 1 (cdr (assoc 70 got))))
                        (equal (cdr (assoc 38 got)) z)
                        (cp-reg-same-space en src)
                        (cp-dap-trace-same-ring pts actual)))
          (if ok 1
            (progn
              (if (and (= (getvar "CMDACTIVE") 0) (h566-live-p en)) (entdel en))
              (if (h566-live-p en) -1 0))))
        (if (or (null en) (equal en before)) 0 -1)))
    0))

