

;; cp-st-resolve is one resolved station row per lý trình text: (center guide).
;; center keeps the station-label box mid Y, never the TK text Y, and guide is
;; the actual guide entity. A guide is a candidate for a text only inside that
;; text's own row band; the band is section-local, split at the midpoints of the
;; labels that share this label's column (their boxes always overlap on the
;; alignment X), so a label in another column can never narrow it. The X slack
;; is then half the distance to its nearest different guide X, so a remote tight
;; pair never tightens this row. Every survivor must also be confirmed by the
;; independent signed TK relationship; the TK label itself is an annotation and
;; may sit outside the geometry. A station with no qualified guide is skipped;
;; failed TK evidence or a tied ambiguity refuses the request instead of
;; choosing by enumeration order. No radius is read here: Đăng ký, Vẽ hình and
;; Tính KL share one resolver.
(defun cp-st-resolve (box tlay gs / off tkoff tklay tks ev sts mrec y
                        ys band col g d dx cand pre out hit amb tkbad nst lay a
                        keep keep2 rowxs rowgs tab near tkres gtab tkx en ed it tx
                        allxs tkxs nearxs lastband coltree)
  ;; Evidence is built once per command by cp-reg-dongs, or here for a single
  ;; resolve. A reused cache must describe the same window and layer set.
  (setq ev (if (and *ST-EV* (equal box (car *ST-EV*)) (equal tlay (cadr *ST-EV*)))
             *ST-EV*
             (cp-st-ev box tlay)))
  (setq off (nth 2 ev) tkoff (nth 3 ev) tklay (nth 4 ev)
        tks (nth 5 ev) sts (nth 6 ev))
  (if (and (numberp off) tlay tklay (numberp tkoff))
    (progn
      ;; The station rows are read first: their Y midpoints split each column
      ;; into its own row band. Only a label that carries its own calibrated X
      ;; and TK evidence may split the column: a frontage/canal label with no
      ;; guide of its own must not evict a neighbouring row. Keeping the whole
      ;; label box is what lets the second pass tell a same-column label from
      ;; one in another section.
      (setq allxs (mapcar 'car gs) gtab (kg-near-tab allxs) tkxs nil)
      ;; Both X sequences advance monotonically; keep the original residual.
      (setq tkxs (cp-st-tk-xs allxs tkoff tks))
      (setq ys nil nst (length sts))
      (foreach mrec sts
        (setq it (caddr mrec) tx (cadddr mrec) hit nil)
        (foreach dx (kg-near-xs allxs gtab tx off)
          (if (member dx tkxs) (setq hit T)))
        (if hit (setq ys (cons it ys)))
      )
      ;; When no label has ownership evidence at all, keep the old banding so
      ;; a rejected label still reports its own row instead of a global scan.
      (if (and (null ys) sts) (setq ys (mapcar 'caddr sts)))
      (setq coltree (cp-reg-box-index ys))
      (setq out nil amb nil tkbad 0)
      (foreach mrec sts
        (setq en (car mrec) ed (cadr mrec) it (caddr mrec) tx (cadddr mrec))
        (progn
                  ;; Column membership is horizontal box overlap: labels of one
                  ;; section share the alignment X, so their boxes always meet
                  ;; there, while another section's label never does. Only this
                  ;; column's Y midpoints may bound this station's row.
                  (setq y (bc-mid it 1) col nil)
                  (foreach a (cp-reg-box-band coltree 0 (nth 1 it) (nth 3 it))
                    (setq col (cons (bc-mid a 1) col)))
                  (setq band (kg-st-band y col) cand nil)
                  ;; ponytail: reuse only the last exact band; index more bands
                  ;; only if measured churn warrants it. Evidence is call-local.
                  (if (not (equal band lastband))
                    (progn
                      (setq rowxs nil rowgs nil)
                      (foreach g gs
                        (if (kg-band-meet (cadr g) band)
                          (setq rowxs (cons (car g) rowxs) rowgs (cons g rowgs))))
                      (setq tab (kg-near-tab rowxs) lastband band)))
                  (setq nearxs (kg-near-xs rowxs tab tx off))
                  (foreach g (reverse rowgs)
                    (if (member (car g) nearxs) (setq cand (cons g cand))))
                  ;; The retry diagnostic names the nearest guide and whether
                  ;; the row band, not the X relation, rejected it.
                  (if (and *GUI-FROM* (null cand))
                    (progn
                      (setq near nil)
                      (foreach g gs
                        (setq d (abs (- (car g) (+ tx off))))
                        (if (or (null near) (< d (car near)))
                          (setq near (list d (cadr g)))
                        )
                      )
                      (princ (strcat "\nBỏ qua lý trình " (cdr (assoc 1 ed))
                        (if near
                          (strcat ": dóng gần nhất lệch X " (rtos (car near) 2 7)
                            ", cần X " (rtos (+ tx off) 2 7)
                            (if (kg-band-meet (cadr near) band)
                              ", khớp dải Y nhưng khác X."
                              ", ngoài dải Y của mặt cắt."))
                          ": không có dóng trong vùng chọn.")))
                    )
                  )
                  ;; Every candidate must also satisfy the sampled signed TK
                  ;; distance exactly. A label whose only candidates fail it is
                  ;; not eligible; it never licenses a guide by proximity.
                  (if cand
                    (progn
                      (setq pre cand keep nil)
                      (foreach g pre
                        (if (member (car g) tkxs)
                          (setq keep (cons g keep))
                        )
                      )
                      (setq cand keep)
                      (if (null cand)
                        (progn
                          (setq tkbad (1+ tkbad))
                          ;; Report the smallest signed TK residual, or that no
                          ;; anchor survived the zone: a native retry can then
                          ;; tell a wrong sample from a missing label.
                          (if *GUI-FROM*
                            (progn
                              (setq tkres nil tkx nil)
                              (foreach g pre
                                (foreach a tks
                                  (setq d (abs (- (- (car g) (car a)) tkoff)))
                                  (if (or (null tkres) (< d tkres))
                                    (setq tkres d tkx (car a))
                                  )
                                )
                              )
                              (princ (strcat "\nBỏ qua lý trình "
                                (cdr (assoc 1 ed))
                                ;; Seven decimals: the rejection threshold is
                                ;; 1e-6, so a 3-decimal print would show "0.000"
                                ;; for exactly the near-miss this message is for.
                                (if (numberp tkres)
                                  (strcat ": lệch X Text TK gần nhất "
                                          (rtos tkres 2 7)
                                          " (mẫu tkoff " (rtos tkoff 2 7)
                                          ", Text TK X " (rtos tkx 2 7) ").")
                                  ": không có chữ Text TK trong vùng chọn.")))
                            )
                          )
                        )
                      )
                    )
                  )
                  ;; The same guide X may come from another row whose band is
                  ;; also open. It is one identity, so keep the copy nearest
                  ;; this label's Y instead of calling it an ambiguity.
                  (if (> (length cand) 1)
                    (progn
                      (setq keep nil)
                      (foreach g cand
                        (setq hit nil)
                        (foreach a keep
                          (if (equal (car a) (car g) 1e-6) (setq hit a))
                        )
                        (cond
                          ( (null hit) (setq keep (cons g keep)) )
                          ;; Overlapping Y is the same row: two entities there
                          ;; are a real ambiguity, so both stay.
                          ( (and (<= (nth 2 (cadr g)) (nth 4 (cadr hit)))
                                 (<= (nth 2 (cadr hit)) (nth 4 (cadr g))))
                            (setq keep (cons g keep)) )
                          ( (< (abs (- (bc-mid (cadr g) 1) y))
                               (abs (- (bc-mid (cadr hit) 1) y)))
                            (setq keep2 nil)
                            (foreach a keep
                              (setq keep2 (cons (if (equal a hit) g a) keep2)))
                            (setq keep (reverse keep2)) )
                        )
                      )
                      (setq cand keep)
                    )
                  )
                  (cond
                    ( (> (length cand) 1) (setq amb T) )
                    ( cand
                      (setq g (car cand))
                      (foreach d cand
                        (if (<= (abs (- (car d) (+ tx off)))
                                (abs (- (car g) (+ tx off))))
                          (setq g d)
                        )
                      )
                      (setq dx (car g) hit nil)
                      (foreach a out
                        (if (and (equal (car (car a)) dx 1e-6)
                                 (equal (cadr (car a)) y 1e-6))
                          (setq hit T)
                        )
                      )
                      (if (not hit)
                        ;; Keep the matched station text with the row: Đăng ký
                        ;; persists it as the durable half of the pair key.
                        (setq out (cons (list (list dx y) (car (cadr g)) en) out))
                      )
                    )
                  )
                )
        )
      (cond
        ( amb
          (if *GUI-FROM* (princ "\nNhiều dóng cùng khớp lý trình và Text TK."))
          nil )
        ( (null out)
          (if *GUI-FROM*
            (princ (cond
                     ( (= 0 nst) "\nKhông thấy chữ lý trình trong vùng chọn." )
                     ( (> tkbad 0)
                       "\nDóng tim không khớp khoảng X Text TK hiện tại." )
                     ( T "\nKhông có dóng tim khớp X lý trình trong vùng chọn." ))))
          nil )
        ( T (reverse out) )
      )
    )
    (progn
      (if *GUI-FROM*
        (princ
          (cond
            ( (not (numberp off))
              "\nChưa đo được khoảng X giữa lý trình và dóng TK." )
            ( (null tklay)
              "\nThiếu mẫu Text TK. dóng TK dừng." )
            ( T "\nChưa đo được khoảng X giữa dóng TK và Text TK." )
          )))
      nil
    )
  )
)

;; A refused pick that must be re-asked, not cancelled. A layer name cannot hold
;; a wildcard, so this marker can never collide with a real layer.
(defun cp-retry-p (lay)
  (equal lay "*CPDG-RETRY*")
)

;; Filter layer lists before ssget X. T means all current visible layer names;
;; nil stays empty so a refused source list never widens to the whole drawing.
(defun cp-st-visible-lays (lays / out lay rec)
  (if (eq lays T)
    (progn
      (setq lays nil rec (tblnext "LAYER" T))
      (while rec
        (setq lays (cons (cdr (assoc 2 rec)) lays) rec (tblnext "LAYER")))
      (setq lays (reverse lays)))
  )
  (foreach lay lays
    (if (and (not (cp-output-layer-p lay)) (cp-lay-visible-p lay))
      (setq out (cons lay out))))
  (reverse out)
)

;; cp-st-dongs is Đăng ký's own scan of visible source Dóng TK layers.
(defun cp-st-dongs (box tlay dlay / recs gs rows perf *ST-EV*)
  (setq *ST-EV* nil tlay (cp-st-visible-lays tlay) dlay (cp-st-visible-lays dlay))
  (if dlay
    (progn
      (setq perf (getvar "MILLISECS") recs (bc-records dlay))
      (setq perf (h566-perf "doc-hop-dong-goc" perf))
      (setq gs (cp-st-gs recs))
      (setq perf (h566-perf "doc-truc-dong-goc" perf))
      (setq *ST-EV* (cp-st-ev box tlay))
      (setq perf (h566-perf "doc-ly-trinh-va-TextTK" perf))
      (setq rows (cp-st-resolve box tlay gs))
      (h566-perf "ghep-bang-chung-thuan" perf)
      rows)
  )
)

;; cp-reg-recs decodes one validated registration per station/source key. Both
;; endpoint dots must carry the same V2 payload and correct roles; a duplicate,
;; missing or mismatched role invalidates that key, never another one. Legacy
;; TK-only copies carry no schema version and are ignored. The source Dóng TK
;; layer is never read, so it may be layed off. A registration is admitted when
;; either endpoint lies in the captured zone: the counterpart is recovered from
;; the drawing, which never widens source selection. Decode only the supplied
;; marker index; even an empty index must not trigger another database scan.
(defun cp-reg-recs (marks / sorted pos first key grp m role top bot tag gl n bad
                      stag sguide olay tlay ident axis en
                      x0 y0 x1 y1 out)
  ;; Sort once by key and input index. The unique index keeps duplicate roles
  ;; from being dropped by vl-sort; those must still invalidate their key.
  (setq sorted nil pos 0 out nil)
  (foreach m marks
    (setq sorted (cons (list pos m) sorted) pos (1+ pos)))
  (setq sorted (vl-sort sorted (function (lambda (a b)
    (if (= (car (cadr a)) (car (cadr b)))
      (< (car a) (car b))
      (< (car (cadr a)) (car (cadr b))))))))
  (while sorted
    (setq key (car (cadr (car sorted))) first (car (car sorted)) grp nil)
    (while (and sorted (= (car (cadr (car sorted))) key))
      (setq grp (cons (cadr (car sorted)) grp) sorted (cdr sorted)))
        (setq top nil bot nil tag nil gl nil bad nil)
        ;; cp-reg-marks already refused a role whose entity type is wrong, so
        ;; one entity read per marker here would only repeat that check.
        (foreach n grp
          (setq role (cadr n))
          (cond
            ( (= role "TOP") (if top (setq bad T) (setq top n)) )
            ( (= role "BOTTOM") (if bot (setq bad T) (setq bot n)) )
            ( (= role "TAG") (if tag (setq bad T) (setq tag n)) )
            ( (= role "GUIDE") (if gl (setq bad T) (setq gl n)) )
            ( T (setq bad T) )
          )
        )
        (if (and (not bad) top bot)
          (progn
            (setq stag (nth 3 top) sguide (nth 4 top)
                  olay (nth 5 top) tlay (nth 6 top) ident (nth 7 top)
                  axis (nth 10 top))
            ;; Pair decoded payloads without rereading the drawing. Live
            ;; consumers check every present role with cp-reg-space-p.
            (foreach n grp
            (if (or (not (equal stag (nth 3 n)))
                    (not (equal sguide (nth 4 n)))
                    (not (equal olay (nth 5 n)))
                    (not (equal tlay (nth 6 n)))
                    (not (equal ident (nth 7 n)))
                    (not (equal axis (nth 10 n) 1e-9))
                    (not (cp-reg-pt-eq (nth 8 top) (nth 8 n)))
                    (not (cp-reg-pt-eq (nth 9 top) (nth 9 n))))
              (setq bad T)
            ))
            (if (not bad)
              (progn
                (setq en (caddr top))
                (if (or (gui-zone-has en) (gui-zone-has (caddr bot)))
                  (progn
                    (setq x0 (min axis (car (nth 8 top)) (car (nth 9 top)))
                          x1 (max axis (car (nth 8 top)) (car (nth 9 top)))
                          y0 (min (cadr (nth 8 top)) (cadr (nth 9 top)))
                          y1 (max (cadr (nth 8 top)) (cadr (nth 9 top))))
                    (setq out (cons (cons first (list en x0 y0 x1 y1
                                          (nth 8 top) (nth 9 top) axis
                                          olay tlay stag sguide ident
                                          (if tag (caddr tag))
                                          (caddr top) (caddr bot)
                                          (if gl (caddr gl))))
                                    out))
                  )
                )
              )
            )
          )
        )
  )
  ;; Consumers keep the first-seen registration order, not lexical key order.
  (mapcar 'cdr (vl-sort out (function (lambda (a b) (< (car a) (car b))))))
)

;; cp-reg-dongs projects validated persisted registrations into consumer rows:
;; centre at the original upper endpoint, the durable source station handle
;; while it still exists and the calibrated axis X kept separately. Nothing
;; here reads source Dóng TK, station geometry, a remembered sample or the
;; resolver: registration is the only place that discovers and calibrates TK.
;; Each registration is projected on its own, so two station texts on one guide
;; stay two identities instead of an ambiguous duplicate. box nil means the
;; whole drawing; tlay filters by registered station-layer identity, never by
;; the current layer state, and nil tlay refuses rather than widening.
;; Validate live owning spaces separately from the data-only pair decoder.
(defun cp-reg-space-p (rec / top tag guide)
  (setq top (cp-reg-tdot rec) tag (cp-reg-tag rec) guide (nth 16 rec))
  (and (cp-reg-same-space top (cp-reg-bdot rec))
       (or (null tag) (cp-reg-same-space top tag))
       (or (null guide) (cp-reg-same-space top guide))))