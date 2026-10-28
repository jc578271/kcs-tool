

(defun h566-op-danhcap ( / olderr osmd cmdch picked work
                     p1 p2 flt ss i e ed lay all-lst
                     txtlay cens keep w1 w2
                     uopen fuzz cnt-closed
                     cnt-skip skip-typ cnt-join
                     items pts path seen paths bad perf)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nđánh cấp dừng vì lỗi: " msg))
    )
    (if (and uopen (= (getvar "CMDACTIVE") 0))
      (progn
        (setq uopen nil)
        (vl-catch-all-apply 'command (list "_.UNDO" "_End"))
        (vl-catch-all-apply 'command (list "_.U"))
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  (cond

    ;; ponytail: one list. Enter ends it. Order does not matter.
    ( (progn
        (setq picked (if *GUI-FROM*
                       (tb-lay-list (gui-lay-get (tb-noi-lab)))
                       (tb-pick-lays "\nNối nét thấp (các nét, không cần thứ tự, Enter để xong): ")))
        (setq work (cp-st-visible-lays picked))
        (null work))
      (princ "\nChưa chọn layer nối. đánh cấp dừng.") )
    ( (tb-lays-wild work)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\nđánh cấp dừng.")) )
    ( (tb-lays-blocked work nil)
      (alert (strcat "Layer đang đóng băng, đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\nđánh cấp dừng.")) )

    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (if *GUI-FROM*
        (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
        (progn
          (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: "))
          (if p1
            (setq p2 (getcorner p1 "\nGóc còn lại: "))
          )
        )
      )
      (if (and p1 (not p2))
        (princ "\nChưa chọn góc thứ hai. đánh cấp dừng.")
        (progn
          (setq perf (h566-perf "bat-dau-danhcap" nil))
          (setq flt (list (cons 0 "LINE,ARC,SPLINE,LWPOLYLINE,POLYLINE")
                          (cons 8 (bc-lay-str work))))
          (if p1
            (setq ss (cp-window-ssget p1 p2
                       '("LINE" "ARC" "SPLINE" "LWPOLYLINE" "POLYLINE") work))
            (setq ss (ssget "X" flt))
          )

          (setq all-lst '() i 0)
          (if ss
            (while (< i (sslength ss))
              (setq e (ssname ss i))
              (if (and (gui-zone-has e) (cp-source-visible-p e))
                (progn
                  (setq lay (cdr (assoc 8 (h566-read e '(0 8)))))
                  (if (bc-lay-has lay work)
                    (setq all-lst (cons e all-lst))
                  )
                )
              )
              (setq i (1+ i))
            )
          )

          (setq perf (h566-perf "quet-net-theo-layer" perf))
          ;; A GUI operation draws only from the captured zone and registered
          ;; station circles with a positive radius; source calibration is not needed.
          (if (and *GUI-FROM* p1 p2)
            (progn
              (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
              (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
              (setq cens
                (if (and txtlay (numberp *CPDG-RAD*) (> *CPDG-RAD* 0.0))
                  (cp-reg-cens
                    (list (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2)))
                          (list (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
                    txtlay)
                  nil))
              (setq perf (h566-perf "doc-tam-da-dang-ky" perf))
              (if (null cens)
                (progn
                  (setq all-lst nil)
                  (princ "\nChưa đủ lý trình và bán kính cho vùng chọn. đánh cấp dừng."))
                (progn
                  (setq keep nil)
                  (foreach e all-lst
                    (setq ed (vl-catch-all-apply 'bc-ent-box (list e)))
                    (if (and (not (vl-catch-all-error-p ed))
                             (cp-k98-in-circles ed cens *CPDG-RAD*))
                      (setq keep (cons e keep))
                    )
                  )
                  (setq all-lst keep)
                )
              )
            )
          )
          (setq perf (h566-perf "loc-vong-tron-va-COM-box" perf))

          (if (null all-lst)
            (princ "\nVùng chọn không có nét nối. đánh cấp dừng.")
            (progn
              (setvar "OSMODE" 0)
              (setvar "CMDECHO" 0)
              (command "_.UNDO" "_Begin")
              (setq uopen T)

              ;; ponytail: 0.05 joins ends. At a fork the first branch CCW from
              ;; the reverse incoming segment wins.
              ;; A wider gap stays open. Source lines are not deleted.
              (setq fuzz 0.05)
              (setq cnt-closed 0 cnt-skip 0 skip-typ nil cnt-join 0)
              (setq items nil seen nil)
              (foreach e all-lst
                (if (and (= (type e) 'ENAME) (h566-live-p e) (not (member e seen)))
                  (progn
                    (setq seen (cons e seen))
                    (cond
                      ((tb-closed-p e)
                        (setq cnt-closed (1+ cnt-closed)))
                      ((tb-blocked-p e)
                        (setq cnt-skip (1+ cnt-skip)))
                      (T
                        (setq pts (tb-open-pts e))
                        (if pts
                          (setq items (cons (list e pts) items))
                          (progn
                            (setq cnt-skip (1+ cnt-skip))
                            (if (null skip-typ)
                              (setq skip-typ (cdr (assoc 0 (h566-read e '(0 8)))))
                            )
                          )
                        ))
                    )
                  )
                )
              )
              (setq perf (h566-perf "doc-dinh-net" perf))
              (setq paths (vl-catch-all-apply 'tb-low-paths (list items fuzz)))
              (setq perf (h566-perf "noi-net" perf))
              (if (vl-catch-all-error-p paths)
                (progn
                  (princ (strcat "\nđánh cấp lỗi nối: " (vl-catch-all-error-message paths)))
                  (setq paths nil)
                )
              )
              (if (null paths)
                (foreach path items
                  (setq paths (cons (list (cadr path) (list (car path))) paths))
                )
              )
              (setq bad nil)
              (foreach path paths
                (setq ed (tb-prefer-ed (cadr path) picked))
                (if (null ed)
                  (setq ed (h566-read (car (cadr path)) '(8 38)))
                )
                (if (tb-red-poly ed (car path) (tb-lay-col (car picked)))
                  (setq cnt-join (1+ cnt-join))
                  (if (null bad)
                    (progn
                      (setq bad T)
                      (princ "\nđánh cấp không tạo được polyline.")
                    )
                  )
                )
              )
              (gui-lay-put (tb-noi-lab) (cp-gui-join picked))
              (gui-snap-save)

              (command "_.UNDO" "_End")
              (setq uopen nil)
              (setvar "OSMODE" osmd)
              (setvar "CMDECHO" cmdch)
              (setq *error* olderr)

              (h566-perf "tao-net-luu-cai-dat-Undo" perf)
              (princ (strcat "\nđánh cấp đã vẽ " (itoa cnt-join)
                             " nét mới từ " (itoa (length items))
                             " nét thẳng, không xóa nét cũ, để lại "
                             (itoa cnt-closed) " đường kín, bỏ qua "
                             (itoa cnt-skip)
                             (if skip-typ (strcat " kiểu " skip-typ) "")
                             "."))
              (princ "\nNét mới nằm trên layer H566_noinetthap. Lệnh không đổi layer hiện hành.")
              (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")
            )
          )
        )
      )
    )
  )
  (setq *error* olderr)
  (princ)
)
