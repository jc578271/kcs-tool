

(defun gui-lay-put (lab lay / old)
  (if (and (= (type lab) 'STR) (= (type lay) 'STR) (/= lay ""))
    (progn
      (setq old (assoc lab *GUI-LAY*))
      (setq *GUI-LAY*
        (if old
          (subst (cons lab lay) old *GUI-LAY*)
          (cons (cons lab lay) *GUI-LAY*)))
    )
  )
  lay
)

;; gui-lay-add appends layer names onto a row. A repeat is skipped.
(defun gui-lay-add (lab more / cur x)
  (setq cur (tb-lay-list (gui-lay-get lab)))
  (foreach x (tb-lay-list more)
    (if (not (tb-lay-share (list x) cur))
      (setq cur (append cur (list x)))
    )
  )
  (if cur (gui-lay-put lab (cp-gui-join cur)))
  cur
)

;; A field pick is one transaction. Cancellation keeps the previous accepted
;; value, and a new station/dóng pair invalidates the old calibration.
(defun gui-field-pick (lab / got lay sel ed)
  (cond
    ( (member lab (gui-text-keys))
      (setq got (vl-catch-all-apply 'cpg-pick
                  (list (strcat "\nChọn mẫu " lab ": ")
                        (cond
                          ( (= lab "Lý trình") T )
                          ( (= lab "Text TK") "tk" )
                          ( T nil )))))
      (if (or (vl-catch-all-error-p got) (null got))
        (progn (princ "\nHủy chọn. Giữ nguyên.") nil)
        (progn
          (setq lay (car got))
          (gui-lay-put lab lay)
          (gui-row-put lab (cadr got))
          ;; Each calibration owns its own invalidation: a new guide or TK
          ;; sample invalidates the TK relationship, a new station sample only
          ;; the station offset.
          (cond
            ( (= lab "Lý trình") (setq *CPDG-OFF* nil) )
            ( (= lab "Dóng TK") (setq *CPDG-OFF* nil *CPDG-TK-OFF* nil) )
            ( T (setq *CPDG-TK-OFF* nil) )
          )
          T
        )
      ) )
    ( (= lab "Bán kính")
      (initget 6)
      (setq got (vl-catch-all-apply 'getreal
                  (list "\nNhập bán kính CPDG dương. Enter giữ nguyên: ")))
      (if (or (vl-catch-all-error-p got) (not (h566-radius-p got)))
        (progn (princ "\nHủy nhập. Giữ nguyên.") nil)
        (progn (setq *CPDG-RAD* got) T)
      ) )
    ( (member lab (gui-common-keys))
      (setq sel (vl-catch-all-apply 'entsel (list (strcat "\nChọn nét cho " lab ": "))))
      (if (or (vl-catch-all-error-p sel) (null sel))
        (progn (princ "\nHủy chọn. Giữ nguyên.") nil)
        (progn
          (setq ed (h566-read (car sel) '(8)))
          (setq lay (if ed (cdr (assoc 8 ed)) nil))
          (if lay
            (if (member lab (gui-multi-keys))
              (gui-lay-add lab lay)
              (gui-lay-put lab lay)))
          (gui-row-put lab (car sel))
          T
        )
      ) )
    ( T (princ "\nDòng không hỗ trợ. Giữ nguyên.") nil )
  )
)

(defun gui-field-bind (lab)
  (if (member lab (cons "Bán kính" (gui-common-keys)))
    (gui-field-pick lab)
    (progn (princ "\nDòng không hỗ trợ. Giữ nguyên.") nil)
  )
)

;; Add is one transaction: candidates are local until Enter finishes the loop.
;; An Esc raises out of the loop, so nothing from that Add is committed.
(defun gui-lay-add-live (lab / cur sel lay done)
  (setq cur (gui-field-layers lab) done nil)
  (while (and (null done)
              (not (vl-catch-all-error-p
                     (setq sel (vl-catch-all-apply 'tb-pick
                                 (list (strcat "\nChọn một layer " lab " (Enter để xong): ")))))))
    (if (null sel)
      (setq done T)
      (progn
        (setq lay (vl-catch-all-apply 'cp-gui-lay-of (list sel)))
        (if (and (not (vl-catch-all-error-p lay)) lay (not (cp-retry-p lay))
                 (not (tb-lay-share (list lay) cur)))
          (setq cur (append cur (list lay)))
        )
      )
    )
  )
  (if done
    (progn
      (if cur
        (if (= lab "KL")
          (setq *LT-KL* cur)
          (gui-lay-put lab (cp-gui-join cur))
        )
      )
      T
    )
  )
)

;; A field clear removes that one value. The old value, its sample and the X
;; offset return if the store write fails. A multi-layer count never becomes a
;; layer name.
(defun gui-clear-field (lab / old lay rows off tko)
  (if (= lab "KL")
    (progn
      (setq old *LT-KL* *LT-KL* nil)
      (if (gui-snap-save)
        T
        (progn
          (setq *LT-KL* old)
          (princ "\nXóa trường KL thất bại: chưa ghi được cài đặt. Giữ nguyên.")
          nil
        )
      )
    )
    (progn
      (setq lay *GUI-LAY* rows *GUI-ROWS* off *CPDG-OFF* tko *CPDG-TK-OFF*)
      (setq *GUI-LAY* (vl-remove (assoc lab *GUI-LAY*) *GUI-LAY*))
      (if (member lab (gui-text-keys))
        (setq *GUI-ROWS* (vl-remove (assoc lab *GUI-ROWS*) *GUI-ROWS*))
      )
      ;; Lý trình owns the station offset; Text TK owns the TK offset; the
      ;; shared guide invalidates both.
      (cond
        ( (= lab "Lý trình") (setq *CPDG-OFF* nil) )
        ( (= lab "Dóng TK") (setq *CPDG-OFF* nil *CPDG-TK-OFF* nil) )
        ( (= lab "Text TK") (setq *CPDG-TK-OFF* nil) )
      )
      (if (gui-snap-save)
        T
        (progn
          (setq *GUI-LAY* lay *GUI-ROWS* rows
                *CPDG-OFF* off *CPDG-TK-OFF* tko)
          (princ "\nXóa trường thất bại: chưa ghi được cài đặt. Giữ nguyên.")
          nil
        )
      )
    )
  )
)