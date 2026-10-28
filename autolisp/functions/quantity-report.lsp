

;; ltq-report writes one row per object on the selected KL layers. It reads the
;; whole registration set once, then only the window's rows. No Excel or CAD
;; write, no annotation and no repair.
(defun ltq-report (tlay klays tklays box tkoff rad /
                   kl lay clays tks tkres sts stres off all wr row arows lrows
                   entries why sel i en line osp nok nbad stop decs seps dec sep
                   safe path fp head body ln werr ctab cvport rows spaces cached
                   *LTQ-SPACES* *LTQ-HITS* *LTQ-TK-INDEX* perf total detail tick geom-ms owner-ms)
  (setq total (getvar "MILLISECS") perf total)
  (vl-load-com)
  ;; Read-only evidence is scoped to this report and unwinds even on error.
  (setq *LTQ-SPACES* nil *LTQ-HITS* nil *LTQ-TK-INDEX* nil)
  (setq nok 0 nbad 0 stop nil)
  (setq kl nil)
  (foreach lay klays
    (if (and (= (type lay) 'STR) (/= lay "") (not (member lay kl)))
      (setq kl (append kl (list lay)))
    )
  )
  (setq decs (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sDecimal"))
  (setq seps (vl-registry-read "HKEY_CURRENT_USER\\Control Panel\\International" "sList"))
  (setq dec (if (and (= (type decs) 'STR) (/= decs "")) decs "."))
  (setq sep (if (and (= (type seps) 'STR) (/= seps "") (/= seps dec)) seps ","))
  (setq clays (if kl (cp-st-visible-lays kl)))
  (cond
    ( (null tlay)
      (setq stop "\nChưa chọn layer chữ lý trình. Quét X/cao độ dừng, không ghi file.") )
    ( (null kl)
      (setq stop "\nChưa chọn layer KL. Quét X/cao độ dừng, không ghi file.") )
    ( (null clays)
      (setq stop "\nKhông có layer KL nào đang hiện. Quét X/cao độ dừng, không ghi file.") )
    ( (null tklays)
      (setq stop "\nChưa chọn layer Text TK. Quét X/cao độ dừng, không ghi file.") )
    ( (not (numberp tkoff))
      (setq stop "\nChưa có hiệu chuẩn Text TK/Dóng TK. Quét X/cao độ dừng, không ghi file.") )
  )
  (if (null stop)
    (progn
      (setq safe T)
      (foreach lay kl
        (if (null (cpg-safe-lay lay sep))
          (progn
            (setq safe nil)
            (princ (strcat "\nLayer " lay " có dấu phân cách, dấu nháy, hoặc"
                           " ký tự công thức ở đầu.")))))
      (if (not safe)
        (setq stop "\nLayer KL không an toàn cho CSV. Quét X/cao độ dừng, không ghi file."))
    )
  )
  ;; The new report is confined to the space the user is working in. A nil
  ;; CTAB cannot prove that, so it stops rather than mixing layouts.
  (if (null stop)
    (progn
      (setq ctab (vl-catch-all-apply 'getvar (list "CTAB"))
            cvport (vl-catch-all-apply 'getvar (list "CVPORT")))
      ;; A floating model viewport retains the paper layout's CTAB.
      (if (and (numberp cvport) (> cvport 1)) (setq ctab "Model"))
      (if (not (and (numberp cvport) (>= cvport 1)
                    (= (type ctab) 'STR) (/= ctab "")))
        (setq stop "\nKhông xác định được không gian bản vẽ hiện tại. Quét X/cao độ dừng, không ghi file."))
    )
  )
  (setq perf (h566-perf "XH/kiem-tra-dau-vao" perf))
  (if (null stop)
    (progn
      (setq tkres (vl-catch-all-apply 'ltq-tks (list tklays ctab)))
      (if (vl-catch-all-error-p tkres)
        (setq stop "\nLỗi đọc Text TK; quét dừng, không ghi file."))))
  (if (and (null stop) (= (car tkres) "err"))
    (setq stop (strcat "\n" (cadr tkres) ".")))
  (if (null stop) (setq tks (cadr tkres)))
  (setq perf (h566-perf "XH/doc-TextTK" perf))
  ;; Station headings, registered or not, bound each registered row. This is
  ;; read once per layout and reused for every space and object.
  (if (null stop)
    (progn
      (setq stres (vl-catch-all-apply 'ltq-sts (list tlay ctab)))
      (if (vl-catch-all-error-p stres)
        (setq stop "\nLỗi đọc chữ lý trình; quét dừng, không ghi file."))))
  (if (and (null stop) (= (car stres) "err"))
    (setq stop (strcat "\n" (cadr stres) ".")))
  (if (null stop) (setq sts (cadr stres)))
  (setq perf (h566-perf "XH/doc-ly-trinh" perf))
  (if (null stop) (setq all (cp-reg-dongs nil tlay)))
  ;; Calibration is only a fallback for a station absent from the current
  ;; snapshot. Do not rescan every source guide/label when all columns are read.
  (if (and (null stop)
           (vl-some (function (lambda (r)
             (null (vl-some (function (lambda (s)
               (equal (nth 3 s) (nth 2 r)))) sts)))) all))
    (setq off (cpg-off)))
  (if (null stop)
    (if (null all)
      (setq stop "\nKhông thấy mặt cắt nào đã Đăng ký. Quét X/cao độ dừng, không ghi file.")
      (progn
        (setq wr nil)
        (foreach row all
          (if (cp-reg-pt-in (car row) (car (car box)) (cadr (car box))
                            (car (cadr box)) (cadr (cadr box)))
            (setq wr (cons row wr))))
        (setq wr (reverse wr))
        (if (null wr)
          (setq stop "\nKhông có mặt cắt đã Đăng ký trong vùng quét. Quét X/cao độ dừng, không ghi file."))
      )
    )
  )
  (setq perf (h566-perf "XH/marker-va-hieu-chuan-du-phong" perf))
  (if (null stop)
    (progn
      (setq detail (getvar "MILLISECS") geom-ms 0.0 owner-ms 0.0)
      ;; A nil OwnerID is cached refusal evidence, not a cache miss.
      (setq tks (mapcar (function (lambda (tk)
        (append tk (list (ltq-space-of (caddr tk)))))) tks))
      (setq detail (h566-perf "XH/nguon/doc-owner-TK" detail))
      ;; Only registration owners need this small alist. TK owners travel with
      ;; their evidence, avoiding repeated searches through every drawing label.
      (foreach row all
        (setq en (cp-reg-tdot (cadr row)))
        (if (null (assoc en *LTQ-SPACES*))
          (setq *LTQ-SPACES* (cons (cons en (ltq-space-of en)) *LTQ-SPACES*))))
      (setq detail (h566-perf "XH/nguon/doc-owner-marker" detail))
      ;; Index every label, including outside-window/nonnumeric/unknown owners.
      ;; Use alignment X, never bbox X; retain input ordinals and duplicate labels.
      (setq *LTQ-TK-INDEX* (list T (cp-reg-box-index
        (mapcar (function (lambda (tk)
          (list tk (car tk) 0.0 (car tk) 0.0))) tks))))
      (setq detail (h566-perf "XH/nguon/lap-chi-muc-TK" detail))
      ;; 410 pins the scan to the current layout; an ssget failure is a stop,
      ;; never an empty scan that looks like "nothing to report".
      (setq sel (vl-catch-all-apply 'ssget
                  (list "X" (list (cons 8 (bc-lay-str clays))
                                  (cons 410 ctab)))))
      (setq detail (h566-perf "XH/nguon/chon-KL" detail))
      (if (vl-catch-all-error-p sel)
        (setq stop "\nLỗi chọn đối tượng theo layer KL. Quét X/cao độ dừng, không ghi file.")
        (setq rows nil i 0))
      (if (and (null stop) sel)
        (while (< i (sslength sel))
          (setq en (ssname sel i) tick (getvar "MILLISECS"))
          (setq osp (ltq-space-of en) line nil)
          (setq owner-ms (+ owner-ms (h566-perf nil tick)))
          (if (null osp)
            (setq line (ltq-line nil (ltq-token en 5) (ltq-token en 8)
                                 nil "không xác định được không gian bản vẽ"
                                 nil nil nil nil dec))
            (progn
              ;; ponytail: cache per OwnerID for this report only, not per object.
              (setq cached (assoc osp spaces))
              (if (null cached)
                (progn
                  (setq tick (getvar "MILLISECS"))
                  (setq lrows (ltq-local-rows wr osp)
                        arows (ltq-local-rows all osp)
                        *LTQ-HITS* nil)
                  (setq tick (h566-perf "XH/nguon/hang-theo-owner" tick))
                  ;; All registrations still own labels, including outside the window.
                  (foreach row arows
                    (setq *LTQ-HITS* (cons
                      (cons (cp-reg-tdot (cadr row))
                            (ltq-tk-for row arows tks tkoff sts off osp))
                      *LTQ-HITS*)))
                  (setq tick (h566-perf "XH/nguon/TK-tat-ca-hang" tick))
                  (setq entries (ltq-entries lrows arows tks tkoff sts off osp)
                        cached (list osp lrows entries)
                        spaces (cons cached spaces))
                  (setq tick (h566-perf "XH/nguon/phan-giai-quyen-TK" tick))
                  ;; One read-only diagnostic per registered row, cached with
                  ;; the entries so every geometry object of this space reuses it.
                  (foreach row lrows
                    (ltq-diags row arows tks tkoff sts off osp))
                  (h566-perf "XH/nguon/chan-doan-TK" tick)))
              (setq lrows (cadr cached) entries (caddr cached))
              ;; A metadata/visibility failure is one identified row, never a
              ;; reason to abandon later valid siblings.
              (setq tick (getvar "MILLISECS"))
              (setq line (vl-catch-all-apply 'ltq-one
                           (list en lrows entries box rad dec kl)))
              (setq geom-ms (+ geom-ms (h566-perf nil tick)))
              (if (vl-catch-all-error-p line)
                (setq line (ltq-line nil (ltq-token en 5) (ltq-token en 8)
                                     nil "lỗi đọc thuộc tính đối tượng"
                                     nil nil nil nil dec)))))
          (if line
            (progn
              (setq rows (cons line rows))
              (if (= (nth 7 (caddr line)) "OK")
                (setq nok (1+ nok))
                (progn
                  (setq nbad (1+ nbad))
                  (princ (strcat "\nBỏ qua đối tượng " (cadr line)
                                 " tại " (car (caddr line))
                                 " (layer " (nth 1 (caddr line)) "): "
                                 (nth 7 (caddr line))))))))
          (setq i (1+ i))
        )
      )
      (h566-perf "XH/nguon/KL-owner" (list owner-ms))
      (h566-perf "XH/nguon/KL-metadata-bbox-hinh" (list geom-ms))
      (setq rows (reverse rows))
      (if (and (null stop) (null rows))
        (setq stop "\nKhông có đối tượng nào trên layer KL trong vùng quét. Quét X/cao độ dừng, không ghi file."))
    )
  )
  (setq perf (h566-perf "XH/chon-nguon-TK-va-hinh-hoc" perf))
  (if (null stop)
    (progn
      (setq head (list "Ly trinh" "Layer" "Doi tuong"
                       "X trai (m)" "Cao do trai (m)"
                       "X phai (m)" "Cao do phai (m)"
                       "Trang thai" "Text TK" "Htim (m)"
                       "Xtim (m)" "Ytim (m)"))
      (setq body nil)
      (foreach line rows
        (setq body (cons (ltq-csv (caddr line) sep) body)))
      (setq body (reverse body))
      (setq perf (h566-perf "XH/tao-CSV" perf))
      (h566-perf "XH/tong-truoc-hop-file" total)
      (setq path (vl-catch-all-apply 'getfiled
                   (list "Xuất CSV X/cao độ đỉnh trên" "" "csv" 1)))
      (setq perf (h566-perf "XH/hop-chon-file" perf))
      (cond
        ( (vl-catch-all-error-p path)
          (princ "\nLỗi hộp chọn file. Quét X/cao độ dừng, không ghi file.") )
        ( (or (null path) (/= (type path) 'STR))
          (princ "\nChưa chọn đường dẫn. Quét X/cao độ dừng, không ghi file.") )
        ( (vl-catch-all-error-p (vl-catch-all-apply 'findfile (list path)))
          (princ "\nLỗi kiểm tra file đích. Quét X/cao độ dừng, không ghi file.") )
        ( (findfile path)
          (princ "\nFile đã tồn tại; chọn tên mới. Quét X/cao độ dừng, không ghi file.") )
        ( T
          (setq fp (vl-catch-all-apply 'open (list path "w")))
          (cond
            ( (or (vl-catch-all-error-p fp) (null fp))
              (princ "\nKhông mở được file. Quét X/cao độ dừng, không ghi file.") )
            ( T
              (setq werr nil)
              (foreach ln (cons (strcat "sep=" sep) (cons (ltq-csv head sep) body))
                (if (and (null werr)
                         (vl-catch-all-error-p
                           (vl-catch-all-apply 'write-line (list ln fp))))
                  (setq werr T)))
              (if (vl-catch-all-error-p (vl-catch-all-apply 'close (list fp)))
                (setq werr T))
              (if werr
                (princ (strcat "\nGhi file lỗi tại " path
                               "; đã đóng file và không coi là thành công."))
                (princ (strcat "\nQuét X/cao độ đã ghi " (itoa nok)
                               " đối tượng vào " path ", bỏ " (itoa nbad)
                               " đối tượng."))))))
      )
    )
  )
  (if stop (princ stop))
  (h566-perf "XH/ghi-CSV-hoac-dung" perf)
  (h566-perf "XH/tong-gom-hop-file" total)
  (princ)
)