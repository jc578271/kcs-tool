

(defun h566-op-giuak98 ( / olderr osmd cmdch uopen ent ed etyp lay badch wc ltab f70
                     p1 p2 flt ss i e sg pts ends cnt-ns cnt-skip
                     cnt-off cnt-draw done en ustate tent ted ttyp tlay txs dx
                     off rows keep row srows w1 w2 ob perf started
                     *REG-BATCH* *REG-MARKS*)

  (setq perf (h566-perf "bat-dau-dang-ky [doc-it-lap] [tra-bang-1-luot] [loc-hop-do-thuc] [chi-muc-zone] [khoa-hop-quet-TK]" nil) started perf)
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *REG-BATCH* nil *REG-MARKS* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\ndóng TK dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nlệnh còn bận; chưa tự hủy. Kiểm tra marker trước khi tiếp tục.")
      (progn
        ;; Only a group this run opened, and only once the host is idle.
        (if uopen
          (progn
            (setq ustate (cp-undo-close uopen T nil) uopen (car ustate))
            (if uopen
              (princ "\nChưa xác nhận đóng nhóm hoàn tác của lệnh; kiểm tra marker."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  ;; A live sample still wins. After a restart the remembered sample layers
  ;; plus the validated cpg-off are enough for the GUI scan; the command line
  ;; keeps its explicit picks.
  (setq ent (car (if *GUI-FROM*
                     (gui-picked "Dóng TK")
                     (tb-pick "\nChọn một dóng TK (dóng với tim tuyến): "))))
  (setq ed (if ent (h566-read ent '(0 8)) nil))
  (setq etyp (if ed (cdr (assoc 0 ed)) ""))
  (setq lay (if ed (cdr (assoc 8 ed))
              (if *GUI-FROM* (car (tb-lay-list (gui-lay-get "Dóng TK"))))))

  (cond
    ( (not (h566-radius-p *CPDG-RAD*))
      (princ "
Chưa nhập bán kính dương hữu hạn. Đăng ký dừng, chưa tạo marker.") )
    ( (or (null lay) (and (null *GUI-FROM*) (null ent)))
      (princ "\nChưa chọn dóng TK. dóng TK dừng.") )
    ( (null (cp-st-visible-lays (list lay)))
      (princ "\nLayer dóng TK đang tắt/đóng băng hoặc không có. Hãy LAYON/THAW trước khi Đăng ký.") )
    ( (and ed (= etyp "INSERT"))
      (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. dóng TK dừng.") )
    ( (progn
        (setq badch nil)
        (foreach wc (list "|" "," "*" "?" "`")
          (if (vl-string-search wc lay) (setq badch wc))
        )
        badch)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\ndóng TK dừng.")) )
    ( (progn
        (setq ltab (tblsearch "LAYER" lay))
        (if (not ltab)
          T
          (progn
            (setq f70 (cdr (assoc 70 ltab)))
            (or (/= 0 (logand 1 f70))
                (/= 0 (logand 4 f70)))
          )
        ))
      (alert (strcat "Layer đang đóng băng, đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\ndóng TK dừng.")) )
    ( T
      (setq tent (car (if *GUI-FROM*
                          (gui-picked "Lý trình")
                          (tb-pick "\nChọn một chữ lý trình: "))))
      (setq ted (if tent (h566-read tent '(0 8)) nil))
      (setq ttyp (if ted (cdr (assoc 0 ted)) ""))
      (setq tlay (if ted (cdr (assoc 8 ted))
                  (if *GUI-FROM* (car (tb-lay-list (gui-lay-get "Lý trình"))))))
      (setq badch nil)
      (foreach wc (list "|" "," "*" "?" "`")
        (if (and tlay (vl-string-search wc tlay)) (setq badch wc))
      )
      (cond
        ( (or (null tlay) (and (null *GUI-FROM*) (null tent)))
          (princ "\nChưa chọn chữ lý trình. dóng TK dừng.") )
        ( (and ted (not (member ttyp (list "TEXT" "MTEXT"))))
          (princ "\nĐối tượng chọn không phải chữ lý trình. dóng TK dừng.") )
        ( badch
          (alert (strcat "Tên layer chữ chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                         "\ndóng TK dừng.")) )
        ( (not (numberp (setq off (if *GUI-FROM* (cpg-off)
                                              (cpg-offset tent ent)))))
          (princ "\nKhông đo được lệch X giữa chữ lý trình và dóng TK. dóng TK dừng.") )
        ( T
      ;; Seven decimals: the calibration test is exact to 1e-6, so a 3-decimal
      ;; print hides the near-miss a retry needs to see.
      (princ (strcat "\nKhoảng cách X giữa chữ và dóng đã chọn: " (rtos off 2 7)))
      (if *GUI-FROM*
        (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
        (progn
          (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
          (if p1 (setq p2 (getcorner p1 "\nGóc còn lại: ")))
        )
      )
      (if (and p1 (not p2))
        (princ "\nChưa chọn góc thứ hai. dóng TK dừng.")
        (progn
          (setq perf (h566-perf "doc-mau-va-hieu-chuan" perf))
          (setq srows '() cnt-skip 0 cnt-ns 0 cnt-off 0)
          (if *GUI-FROM*
            ;; GUI: resolve only the guides this zone owns, independently
            ;; of radius; only marker drawing needs the accepted value.
            (progn
              (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
              (setq srows
                (cp-st-dongs
                  (list (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2)))
                        (list (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
                  (if tlay (list tlay)) (list lay)))
              (if (null srows)
                (princ "\nKhông xác định được dóng tim trong vùng chọn. dóng TK dừng."))
            )
            ;; Command line keeps its explicit picks and drawing-wide scan.
            (progn
              (setq txs (kg-text-xs tlay p1 p2))
              (if (null txs)
                (princ "\nVùng chọn không có chữ lý trình. dóng TK dừng.")
                (progn
                  (setq flt (list (cons 0 "LINE,LWPOLYLINE,POLYLINE") (cons 8 lay)))
                  (if p1
                    (setq ss (cp-window-ssget p1 p2
                               '("LINE" "LWPOLYLINE" "POLYLINE") (list lay)))
                    (setq ss (ssget "X" flt))
                  )
                  (if (null ss)
                    (princ "\nVùng chọn không có dóng TK. dóng TK dừng.")
                    (progn
                      (setq rows '() i 0)
                      (while (< i (sslength ss))
                        (setq e (ssname ss i))
                        (cond
                          ((not (cp-source-visible-p e)) (setq cnt-skip (1+ cnt-skip)))
                          ((tb-closed-p e)
                            (setq cnt-skip (1+ cnt-skip)))
                          ((null (setq sg (tb-segs e)))
                            (setq cnt-ns (1+ cnt-ns)))
                          ((or (null (setq pts (kg-chain sg))) (null (cdr pts)))
                            (setq cnt-ns (1+ cnt-ns)))
                          (T
                            (setq dx (kg-chain-x pts))
                            (setq ends (kg-low-end pts))
                            (if (> (distance (car ends) (cadr ends)) 1e-8)
                              (setq rows (cons (list dx e) rows))
                              (setq cnt-skip (1+ cnt-skip))
                            ))
                        )
                        (setq i (1+ i))
                      )
                      (setq keep (kg-keep (mapcar 'car rows) txs off))
                      (foreach row rows
                        (if (kg-hit (car row) keep)
                          (setq srows (cons (list (list (car row) 0.0)
                                                  (cadr row) tent)
                                            srows))
                          (setq cnt-off (1+ cnt-off))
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
          (setq perf (h566-perf (strcat "ghep-ly-trinh-dong-TextTK ("
                                       (itoa (length srows)) ")") perf))
          (if (null srows)
                (progn
                  (princ (strcat "\ndóng TK đọc " (itoa (if ss (sslength ss) 0))
                                 " nét, bỏ qua " (itoa cnt-off)
                                 " dóng lệch lý trình, bỏ qua " (itoa cnt-skip)
                                 " dóng không có đầu dưới, bỏ qua "
                                 (itoa cnt-ns) " nét không thẳng."))
                  (princ "\nKhông có gì để đăng ký. Không ghi bản vẽ ra đĩa.")
                )
                (progn
                  (setq cnt-draw 0 done T)
                  ;; One owned group around marker creation only.
                  (setq uopen (and (member "COMMAND-S" (atoms-family 1))
                                   (cp-undo-ready (getvar "UNDOCTL"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (cp-cmd (list "_.UNDO" "_Begin"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (= 8 (logand (getvar "UNDOCTL") 8))))
                  (if (null uopen)
                    (princ "\nChưa mở được nhóm hoàn tác riêng. dóng TK dừng, chưa tạo marker.")
                    (progn
                      (cp-reg-app)
                      ;; One decoded owned-marker index for the batch.
                      (setq *REG-MARKS* (cp-reg-marks) *REG-BATCH* T)
                      (setq perf (h566-perf "doc-marker-cu" perf))
                      (foreach row srows
                        (if (cp-reg-one (cadr row) (caddr row))
                          (setq cnt-draw (1+ cnt-draw))
                          (setq done nil)
                        )
                      )
                      (setq perf (h566-perf "tao-cham-va-vong-tron" perf))
                      (setq *REG-BATCH* nil *REG-MARKS* nil)
                      (setq ustate (cp-undo-close uopen (> cnt-draw 0) nil))
                      (setq uopen (car ustate))
                      (if (not done)
                        (princ "\nMột số dóng chưa đăng ký được; kiểm tra marker còn lại."))
                      (if uopen
                        (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra marker."))
                    )
                  )
                  (setvar "OSMODE" osmd)
                  (setvar "CMDECHO" cmdch)
                  (setq *error* olderr)
                  (h566-perf "dong-Undo-va-tra-cai-dat" perf)
                  (h566-perf "tong-dang-ky" started)
                  (princ (strcat "\ndóng TK đã đăng ký " (itoa cnt-draw)
                                 " mặt cắt: hai chấm vàng ở hai đầu gốc và một vòng tròn H566_vongtron."
                                 ;; The skip counters are only updated by the
                                 ;; command-line scan. GUI mode prints them as
                                 ;; not measured instead of a misleading zero.
                                 (if *GUI-FROM*
                                   " Xem từng dòng \"Bỏ qua ...\" ở trên cho lý trình bị từ chối;"
                                   (strcat " Bỏ qua " (itoa cnt-skip)
                                           " dóng không có đầu dưới, bỏ qua "
                                           (itoa cnt-ns) " nét không thẳng, bỏ qua "
                                           (itoa cnt-off) " dóng lệch lý trình;"))
                                 " Không sửa hình nguồn, không Extend. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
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

