

(defun gui-common-keys ()
  (list "Đường tự nhiên" (tb-noi-lab) "K98" "Taluy" "Đáy đắp" "Bo K95" "Dóng TK" "Lý trình" "Text TK")
)

;; Text TK is the independently picked label beside the centreline guide. It is
;; a single-layer field like Lý trình and does not replace the station sample.
(defun gui-text-keys ()
  (list "Lý trình" "Dóng TK" "Text TK")
)

(defun gui-multi-keys ()
  (list (tb-noi-lab) "K98" "Taluy" "Đáy đắp" "Bo K95")
)

;; gui-seed folds the two old row names onto the canonical keys and drops unsafe
;; payloads. It never creates a display row and never arms an operation.
(defun gui-seed (/ keep old)
  (setq keep nil)
  (foreach pair *GUI-LAY*
    (if (and (listp pair) (= (type (car pair)) 'STR)
             (or (null (cdr pair)) (= (type (cdr pair)) 'STR)))
      (setq keep (cons pair keep))
    )
  )
  (setq *GUI-LAY* (reverse keep))
  (foreach old (list "Vết bùn" "Nối" "Đánh cấp" "Nối đánh cấp (nét bị cắt trước)"
                     "Nối đánh cấp (nét bị cắt - nét chính - các nét nối)")
    (if (assoc old *GUI-LAY*)
      (progn
        (gui-lay-add (tb-noi-lab) (gui-lay-get old))
        (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
      )
    )
  )
  ;; The two old K98 role lists fold onto the one K98 list, LDXKC first.
  (foreach old (list "K98 LDXKC" "K98 TC")
    (if (assoc old *GUI-LAY*)
      (progn
        (gui-lay-add "K98" (gui-lay-get old))
        (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
      )
    )
  )
  ;; The two retired role surfaces never come back into a live session.
  (foreach old (list "Lề GC" "Mặt đường")
    (if (assoc old *GUI-LAY*)
      (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
    )
  )
)

(defun gui-row-put (lab en / old)
  (setq old (assoc lab *GUI-ROWS*))
  (setq *GUI-ROWS*
    (if old
      (subst (cons lab en) old *GUI-ROWS*)
      (append *GUI-ROWS* (list (cons lab en)))
    )
  )
  en
)

(defun gui-field-layers (lab)
  (if (= lab "KL")
    (cp-gui-names *LT-KL*)
    (tb-lay-list (gui-lay-get lab))
  )
)

;; A count is display only. The stored value stays the layer-name list.
(defun gui-lay-count (lab)
  (itoa (length (gui-field-layers lab)))
)

;; The count is the single clickable item in its value list. Rebuilding the
;; list unselected is what lets a later single click fire the f_* action again.
(defun gui-lay-count-fill (key lab)
  (start_list key)
  (add_list (gui-lay-count lab))
  (end_list)
  (set_tile key "")
)

(defun gui-dx-text (/ dx)
  (setq dx (vl-catch-all-apply 'gui-dong-dx nil))
  (if (not (numberp dx)) (setq dx *CPDG-OFF*))
  (if (numberp dx) (rtos dx 2 3) "")
)

(defun gui-lay-get (lab / pair)
  (setq pair (assoc lab *GUI-LAY*))
  (if (and pair (= (type (cdr pair)) 'STR) (/= (cdr pair) "")) (cdr pair) "")
)

(defun cp-gui-names (lst / ok s)
  (if (listp lst)
    (progn
      (setq ok T)
      (foreach s lst
        (if (not (and (= (type s) 'STR) (/= s "")))
          (setq ok nil)
        )
      )
      (if ok lst nil)
    )
  )
)