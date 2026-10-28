

;; The layer subdialog reads one whitelisted field. Add, remove and field-clear
;; close it first; the caller then acts and reopens it on the same page. Remove
;; captures the selected raw index before the dialog closes.
(defun gui-lay-show (field / path id rc dlg x sel)
  (setq path (gui-path))
  (if (null path)
    (progn
      (princ "\nKhông thấy hoang_566.dcl. H566 dừng.")
      (list 0 nil)
    )
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        (progn
          (princ "\nKhông mở được hộp thoại. H566 dừng.")
          (list 0 nil)
        )
        (progn
          (if (not (new_dialog "layers_gui" id))
            (progn
              (unload_dialog id)
              (princ "\nKhông mở được hộp thoại. H566 dừng.")
              (list 0 nil)
            )
            (progn
              (set_tile "lay_title" (strcat "Layer: " field))
              (start_list "layers" 3)
              (foreach x (gui-field-layers field)
                (add_list x)
              )
              (end_list)
              (set_tile "layers" "")
              (action_tile "remove"
                "(progn (setq sel (get_tile \"layers\")) (done_dialog 3))")
              (action_tile "add" "(done_dialog 1)")
              (action_tile "clear" "(done_dialog 2)")
              (action_tile "close" "(done_dialog 0)")
              (setq rc (start_dialog))
              (unload_dialog id)
              (list rc sel)
            )
          )
        )
      )
    )
  )
)

(defun gui-lay-loop (req / field rc res sel names n keep i x old)
  (setq field (cadr req))
  (if (not (or (= field "KL") (member field (gui-multi-keys))))
    (princ "\nDòng layer không hợp lệ.")
    (progn
      (setq rc 1)
      (while (and rc (/= rc 0))
        (setq res (gui-lay-show field) rc (car res) sel (cadr res))
        (cond
          ( (= rc 1) (if (gui-lay-add-live field) (gui-snap-save)) )
          ( (= rc 2) (gui-clear-field field) )
          ( (= rc 3)
            (setq names (gui-field-layers field))
            (setq n (if (= (type sel) 'STR) (atoi sel) -1))
            (if (and (= (type sel) 'STR) (/= sel "") (= (itoa n) sel)
                     (>= n 0) (< n (length names)))
              (progn
                (setq keep nil i 0)
                (foreach x names
                  (if (/= i n) (setq keep (append keep (list x))))
                  (setq i (1+ i))
                )
                (if keep
                  (progn
                    (setq old (if (= field "KL") *LT-KL* (gui-lay-get field)))
                    (if (= field "KL")
                      (setq *LT-KL* keep)
                      (gui-lay-put field (cp-gui-join keep))
                    )
                    (if (not (gui-snap-save))
                      (progn
                        (if (= field "KL")
                          (setq *LT-KL* old)
                          (gui-lay-put field old)
                        )
                        (princ "\nXóa layer thất bại: chưa ghi được cài đặt. Giữ nguyên.")
                      )
                    )
                  )
                  (gui-clear-field field)
                )
              )
            )
          )
        )
      )
    )
  )
  (if (member (car req) (list "station" "pld" "kl"))
    (setq *GUI-PAGE* (car req))
  )
)

;; Main Clear all is an input operation: no command, entity or file edge.
(defun gui-clear-all (/ old page)
  (setq old (list *GUI-LAY* *GUI-ROWS* *CPDG-RAD* *CPDG-OFF* *LT-KL*
                  *LT-TEXT* *LT-DONG* *LT-RAD* *LT-TEXT-SAMPLE* *LT-DONG-SAMPLE*
                  *GUI-PICK* *GUI-REQ* *GUI-FROM* *GUI-WIN* *GUI-TICK* *LT-PICK*
                  *H566-MIG* *H566-GUI-VER* *CPDG-TK-OFF*))
  (setq page *GUI-PAGE*)
  (setq *GUI-LAY* nil *GUI-ROWS* nil *CPDG-RAD* nil *CPDG-OFF* nil *CPDG-TK-OFF* nil
        *LT-KL* nil *LT-TEXT* nil *LT-DONG* nil *LT-RAD* nil
        *LT-TEXT-SAMPLE* nil *LT-DONG-SAMPLE* nil
        *GUI-PICK* nil *GUI-REQ* nil *GUI-FROM* nil *GUI-WIN* nil
        *GUI-TICK* nil *LT-PICK* nil *H566-MIG* nil *H566-GUI-VER* 1)
  (if (not (member page (list "station" "pld" "kl")))
    (setq page "station")
  )
  (setq *GUI-PAGE* page)
  (if (gui-snap-save)
    T
    (progn
      (setq *GUI-LAY* (nth 0 old) *GUI-ROWS* (nth 1 old)
            *CPDG-RAD* (nth 2 old) *CPDG-OFF* (nth 3 old)
            *LT-KL* (nth 4 old) *LT-TEXT* (nth 5 old)
            *LT-DONG* (nth 6 old) *LT-RAD* (nth 7 old)
            *LT-TEXT-SAMPLE* (nth 8 old) *LT-DONG-SAMPLE* (nth 9 old)
            *GUI-PICK* (nth 10 old) *GUI-REQ* (nth 11 old)
            *GUI-FROM* (nth 12 old) *GUI-WIN* (nth 13 old)
            *GUI-TICK* (nth 14 old) *LT-PICK* (nth 15 old)
            *H566-MIG* (nth 16 old) *H566-GUI-VER* (nth 17 old)
            *CPDG-TK-OFF* (nth 18 old))
      (princ "\nXóa tất cả thất bại: chưa ghi được cài đặt. Đã giữ nguyên giá trị.")
      nil
    )
  )
)