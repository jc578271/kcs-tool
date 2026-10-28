

;; cpg-csv joins fields with the separator Excel will use.
(defun cpg-csv (fields sep / out first)
  (setq out "" first T)
  (foreach f fields
    (setq out (if first (cpg-csv-f f sep) (strcat out sep (cpg-csv-f f sep))))
    (setq first nil)
  )
  out
)

;; cpg-export writes one CSV for one station layer and a KL layer list.
;; Registered guides, not the source Dóng TK layer, own every row. Read-only: it
;; never edits or saves the drawing, never opens a template, and never writes a
;; workbook.
(defun cpg-export (tlay klays box rad / kl recs en ed lay obj a a1 dx cen m tx best
                   bgap nbad nskip ndrop nreg n1 r rows keep prevr drops ins
                   unit ulab warn seps decs sep dec path fp nrow head notes it
                   sel i j txts txs rrows drows anchors areas cells iv0 ivs safe stop
                   fields sects cens lanes c aax ax perf total)
  (setq total (getvar "MILLISECS") perf total)
  (vl-load-com)
  (setq nbad 0 nskip 0 ndrop 0 nreg 0 nrow 0 stop nil)
  (setq tlay (cp-st-visible-lays tlay))
  ;; One entry per accepted KL layer, in pick order.
  (setq kl nil)
  (foreach lay klays
    (if (and (= (type lay) 'STR) (/= lay "") (not (member lay kl)))
      (setq kl (append kl (list lay)))
    )
  )
  (cond
    ( (null tlay)
      (setq stop "\nChưa chọn layer chữ lý trình. Tính dừng, không ghi file.") )
    ( (null kl)
      (setq stop "\nChưa chọn layer KL. Tính dừng, không ghi file.") )
  )

  (setq perf (h566-perf "KL/kiem-tra-dau-vao" perf))
  ;; Reuse one validated registration scan for both labels and circle ownership.
  ;; Station handle -> persisted axis X, without source Dóng TK or samples.
  (setq rrows (if (null stop) (cp-reg-dongs box tlay)) aax nil)
  (foreach it rrows
    (setq rec (cadr it))
    (if (numberp (cp-reg-axis rec))
      (setq aax (cons (cons (cp-reg-stag rec) (cp-reg-axis rec)) aax))
    )
  )

  (setq perf (h566-perf "KL/marker-va-truc-da-dang-ky" perf))
  ;; Station text: TEXT and MTEXT only. An ATTRIB lives inside a block.
  (if (null stop)
    (progn
      (setq sel (ssget "X" (list (cons 0 "TEXT,MTEXT") (cons 8 (bc-lay-str tlay)))))
      (setq i 0 txts nil anchors nil n1 0)
      (if sel
        (while (< i (sslength sel))
          (setq en (ssname sel i))
          (setq ed (h566-read en '(5 1)))
          (setq ax (cdr (assoc (cdr (assoc 5 ed)) aax)))
          (setq it nil dx nil)
          (if (cp-source-visible-p en)
            (setq it (vl-catch-all-apply 'bc-ent-box (list en))
                  dx (vl-catch-all-apply 'kg-text-x-read (list en))))
          (if (and (not (vl-catch-all-error-p it))
                   (not (vl-catch-all-error-p dx)) (numberp dx))
            (progn
              (setq n1 (1+ n1))
              (if (numberp ax) (setq anchors (cons ax anchors)))
              (if (or (null box) (bc-meet it box))
                (setq txts (cons (list en dx (cdr (assoc 1 ed))
                                       (bc-mid it 1) ax) txts))
              )
            )
          )
          (setq i (1+ i))
        )
      )
      (if (null txts)
        (setq stop (if (> n1 0)
                     (strcat "\nCó " (itoa n1)
                             " chữ trên layer, không chữ nào trong vùng quét."
                             " Tính dừng, không ghi file.")
                     (strcat "\nKhông thấy chữ lý trình trên layer đã chọn."
                             " Nếu lý trình nằm trong ATTRIB của block thì phải phá khối"
                             " hoặc chọn layer chữ thật. Tính dừng, không ghi file.")))
      )
    )
  )

  ;; Registered rows replace the source Dóng TK scan: only a station Đăng ký
  ;; already resolved may own a row. The circle centre is the original upper
  ;; endpoint; drows keeps the separate calibrated axis X.
  (if (null stop)
    (progn
      (setq cens (if rrows (mapcar 'car rrows)))
      (setq drows nil)
      (foreach a rrows
        (setq drows (cons (nth 3 a) drows))
      )
      (setq drows (vl-sort drows '<))
      (cond
        ( (null drows)
          (setq stop "\nKhông thấy mặt cắt nào đã Đăng ký trong vùng quét. Tính dừng, không ghi file.") )
        ( (cpg-dup-x drows)
          (setq keep nil prevr nil j 0)
          (foreach dx drows
            (if (and prevr (<= (abs (- dx prevr)) 1e-6))
              (setq j (1+ j))
              (setq keep (cons dx keep) prevr dx)
            )
          )
          (setq drows (reverse keep))
          (princ (strcat "\nGộp " (itoa j) " dóng trùng X thành một mặt cắt.")) )
      )
    )
  )

  ;; Station centres for assignment are the registered rows themselves. lanes is
  ;; the unique registered X list the closed-outline binding uses.
  (if (null stop)
    (progn
      (setq lanes drows)
      (if (null cens)
        (setq stop "\nKhông có mặt cắt đã Đăng ký. Tính dừng, không ghi file.")
      )
    )
  )

  (setq perf (h566-perf "KL/doc-ly-trinh-va-ghep-truc" perf))
  ;; Sum closed KL outlines on a scanned dóng. The box may miss the window.
  (if (null stop)
    (progn
      (setq recs (bc-records kl))
      (setq perf (h566-perf "KL/doc-hop-nguon-KL" perf))
      (setq areas nil)
      ;; Circle binding never consumes section cells or unrelated source geometry.
      (setq sects (if (not (and (numberp rad) (> rad 0.0)))
                    (cpg-sects box tlay)))
      (setq perf (h566-perf "KL/chia-o-khi-khong-ban-kinh" perf))
      (foreach it recs
        (setq dx (cpg-near (bc-mid it 0) drows))
        ;; The station's own upper endpoint, never a label-Y reconstruction.
        (setq cen (cp-reg-cen-at rrows dx (list (bc-mid it 0) (bc-mid it 1))))
        (if (or (null box) (bc-meet it box) (cpg-own (bc-mid it 0) anchors drows)
                (and (numberp rad) (> rad 0.0)
                     (or (cpg-x-hit it dx rad)
                         (and cen (cpg-disk it cen rad)))))
          (progn
            (setq en (car it))
            (setq lay (cdr (assoc 8 (h566-read en '(8)))))
            (setq obj (vl-catch-all-apply 'vlax-ename->vla-object (list en)))
            (setq a (if (vl-catch-all-error-p obj)
                      nil
                      (vl-catch-all-apply 'vlax-curve-getArea (list obj))))
            (if (vl-catch-all-error-p a) (setq a nil))
            (if (and (tb-closed-p en) (numberp a) (> a 0.0))
              (progn
                ;; A radius makes the station circle authoritative. Without
                ;; one, bind only to a dóng that owns a station text: an
                ;; unlabelled dóng has no row and its area would be dropped.
                (if (and (numberp rad) (> rad 0.0))
                  (progn
                    ;; Overlapping circles use the nearest XY centre, not scan order.
                    (setq keep nil)
                    (foreach c cens
                      (if (cpg-disk it c rad)
                        (setq keep (cons c keep))
                      )
                    )
                    (setq cen (cpg-tim-near (list (bc-mid it 0) (bc-mid it 1)) (reverse keep)))
                    (setq dx (if cen (cp-reg-axis-at rrows cen)))
                  )
                  (setq dx (cpg-bind it lanes sects))
                )
                (if (and dx (bc-lay-has lay kl))
                  (setq areas (cons (list dx lay a) areas))
                )
              )
            )
          )
        )
      )
      ;; REGION entities are not polylines; name them instead of summing them.
      (setq keep (cp-st-visible-lays kl))
      (setq sel (if keep (ssget "X" (list (cons 0 "REGION") (cons 8 (bc-lay-str keep))))))
      (setq nreg 0 i 0)
      (if sel
        (while (< i (sslength sel))
          (if (cp-source-visible-p (ssname sel i)) (setq nreg (1+ nreg)))
          (setq i (1+ i))))
      (if (> nreg 0)
        (princ (strcat "\nBỏ qua " (itoa nreg)
                       " REGION trên các layer KL; không cộng vào diện tích."))
      )
    )
  )

  (setq perf (h566-perf "KL/dien-tich-gan-mat-cat-va-REGION" perf))
  ;; One row per dong: the nearest station text, then each layer's (area count).
  (if (null stop)
    (progn
      (setq txs nil)
      (foreach tx txts
        (setq m (cpg-station-m (caddr tx)))
        (if m
          (progn
            ;; The text's own persisted axis must be one of the scanned rows:
            ;; an unregistered label never borrows the nearest dóng.
            (setq ax (nth 4 tx))
            (setq dx (if (and (numberp ax) (member ax drows)) ax))
            (if (numberp dx)
              (setq txs (cons (list dx (cpg-flat (caddr tx)) (cadr tx) m) txs))
            )
          )
          (setq nbad (1+ nbad))
        )
      )
      (setq rows nil)
      (foreach dx drows
        (setq best nil bgap nil drops nil)
        (foreach tx txs
          (if (= (car tx) dx)
            (progn
              (setq m (abs (- (car tx) dx)))
              (cond
                ( (null bgap) (setq best tx bgap m) )
                ( (< m bgap)
                  (setq drops (cons (cadr best) drops)
                        ndrop (1+ ndrop) best tx bgap m) )
                ( (and (= m bgap) (< (caddr tx) (caddr best)))
                  (setq drops (cons (cadr best) drops)
                        ndrop (1+ ndrop) best tx bgap m) )
                ( T (setq drops (cons (cadr tx) drops) ndrop (1+ ndrop)) )
              )
            )
          )
        )
        (foreach d drops
          (princ (strcat "\nBỏ chữ lý trình thừa trên dóng: " d)))
        (cond
          ( (null best) (setq nskip (1+ nskip)) )
          ( T
            (setq cells nil)
            (foreach lay kl
              (setq a1 nil n1 0)
              (foreach it areas
                (if (and (equal (car it) dx 1e-9) (bc-lay-has (cadr it) (list lay)))
                  (setq a1 (if a1 (+ a1 (caddr it)) (caddr it)) n1 (1+ n1))
                )
              )
              (setq cells (append cells (list (list a1 n1))))
            )
            (setq rows (cons (list (cadddr best) (cadr best) dx cells) rows))
          )
        )
      )
      ;; Row order is fixed before any interval call.
      (setq rows (vl-sort rows
                    '(lambda (a b)
                       (if (= (car a) (car b))
                         (< (nth 2 a) (nth 2 b))
                         (< (car a) (car b))))))
      (setq keep nil prevr nil)
      (foreach r rows
        (if (and prevr (= (car r) (car prevr)))
          (princ (strcat "\nHai dóng cùng lý trình " (cpg-fixed (car r) 3 ".")
                         " (X " (cpg-fixed (nth 2 prevr) 3 ".")
                         " và X " (cpg-fixed (nth 2 r) 3 ".")
                         "); giữ dóng X nhỏ hơn, bỏ dòng kia."))
          (setq keep (cons r keep))
        )
        (setq prevr r)
      )
      (setq rows (reverse keep))
    )
  )

  (setq perf (h566-perf "KL/cong-va-sap-dong" perf))
  ;; INSUNITS labels the areas. The CSV is stations and m2 only.
  (if (null stop)
    (progn
      (setq ins (getvar "INSUNITS"))
      (setq unit (cpg-to-m2 1.0 ins))
      (setq ulab (cadr unit) warn (caddr unit))
    )
  )

  ;; Header is stations and one m2 column per KL layer.
  (if (null stop)
    (progn
      (cond
        ( (= ulab "raw")
          (progn
            (princ (strcat "\nINSUNITS không phải mm, cm, hay mét."
                           " Diện tích ghi theo đơn vị bản vẽ."))
            (setq head (list "Ly trinh" "Ly trinh (m)"))
            (foreach lay kl
              (setq head (append head (list (strcat "DT " lay))))
            )
          )
        )
        ( T
          (setq head (list "Ly trinh" "Ly trinh (m)"))
          (foreach lay kl
            (setq head (append head (list (strcat "DT " lay " (m2)"))))
          )
        )
      )
      (if (and warn (= ins 0)) (princ "\nINSUNITS = 0, giả định mét."))
    )
  )

  ;; A layer name crosses into the file: refuse the separator, a quote, a
  ;; newline, or a leading formula character before the file dialog opens.
  (if (null stop)
    (progn
      (setq decs (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sDecimal"))
      (setq seps (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sList"))
      (setq dec (if (and (= (type decs) 'STR) (/= decs "")) decs "."))
      (setq sep (if (and (= (type seps) 'STR) (/= seps "") (/= seps dec)) seps ","))
      (setq safe T)
      (foreach lay kl
        (if (null (cpg-safe-lay lay sep))
          (progn
            (princ (strcat "\nLayer " lay " có dấu phân cách, dấu nháy, xuống dòng,"
                           " hoặc ký tự công thức ở đầu. Tính dừng, không ghi file."))
            (setq safe nil)
          )
        )
      )
      (if safe
        (progn
          (setq perf (h566-perf "KL/chuan-bi-CSV" perf))
          (h566-perf "KL/tong-truoc-hop-file" total)
          (setq path (getfiled "Xuất CSV Ly Trinh" "" "csv" 1))
          (setq perf (h566-perf "KL/hop-chon-file" perf))
          (setq fp (if path (open path "w") nil))
          (cond
            ( (null fp)
              (princ "\nChưa chọn đường dẫn hoặc không mở được file. Tính dừng, không ghi file.") )
            ( T
              (write-line (strcat "sep=" sep) fp)
              (write-line (cpg-csv head sep) fp)
              (foreach r rows
                (setq cells (nth 3 r))
                (setq fields (list (nth 1 r) (cpg-cell (car r) 3 dec)))
                (setq j 0)
                (foreach lay kl
                  (setq a (car (nth j cells)))
                  (setq fields (append fields
                                 (list (cpg-cell
                                         (if a (car (cpg-to-m2 a ins)) nil)
                                         3 dec))))
                  (setq j (1+ j))
                )
                (write-line (cpg-csv fields sep) fp)
                (setq nrow (1+ nrow))
              )
              (close fp)
              (princ (strcat "\nTính đã ghi " (itoa nrow) " mặt cắt vào " path
                             ", bỏ " (itoa nskip) " dóng không có chữ, "
                             (itoa nbad) " chữ không đọc được lý trình, "
                             (itoa ndrop) " chữ thừa trên một dóng, "
                             (itoa nreg) " REGION."))
            )
          )
        )
      )
    )
  )
  (if stop (princ stop))
  (h566-perf "KL/tao-ghi-CSV-hoac-dung" perf)
  (h566-perf "KL/tong-gom-hop-file" total)
  (princ)
)

;; cpg-safe-lay refuses a layer name that would break the CSV header or the
;; command line: the separator, a quote, a newline, or a leading formula char.
(defun cpg-safe-lay (lay sep / cs)
  (if (= (type lay) 'STR)
    (progn
      (setq cs (vl-string->list lay))
      (cond
        ( (or (null cs)
              (= (car cs) 61) (= (car cs) 43)
              (= (car cs) 45) (= (car cs) 64))
          nil )
        ( (or (cpg-at lay sep) (cpg-at lay (vl-list->string (list 34))))
          nil )
        ( (member 10 cs) nil )
        ( (member 13 cs) nil )
        ( T lay )
      )
    )
  )
)

;; c:CPDGX selects a station layer, then exports its registered default layers.
;; It neither remeasures a source TK sample nor changes the shared GUI settings.
(defun h566-op-cpdgx ( / txt)
  (setq txt (cpg-pick "\nChọn chữ lý trình mẫu: " T))
  (if txt
    (cpg-export (list (car txt))
                (list "566_CPDG_LDXKC" "566_CPDG_TC") nil nil)
    (princ "\nChưa chọn chữ lý trình. CPDGX dừng, không ghi file.")
  )
  (princ)
)

(gui-snap-once)
