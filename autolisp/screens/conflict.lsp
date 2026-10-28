

;; gui-mig-classify normalizes the one old store without prompting. It sets the
;; session-ready marker; a conflict keeps both complete candidate sets in
;; *H566-MIG* until the user chooses in the product.
(defun gui-mig-classify (/ t1 d1 r1 t2 d2 r2 same)
  (if (null *H566-GUI-VER*)
    (progn
      (setq t1 (tb-lay-list (gui-lay-get "Lý trình")))
      (setq d1 (tb-lay-list (gui-lay-get "Dóng TK")))
      (setq t2 (cp-gui-names *LT-TEXT*))
      (setq d2 (cp-gui-names *LT-DONG*))
      (setq r1 (if (h566-radius-p *CPDG-RAD*) *CPDG-RAD* nil))
      (setq r2 (if (h566-radius-p *LT-RAD*) *LT-RAD* nil))
      (if (/= (length t1) 1) (setq t1 nil))
      (if (/= (length d1) 1) (setq d1 nil))
      (if (/= (length t2) 1) (setq t2 nil))
      (if (/= (length d2) 1) (setq d2 nil))
      (setq same
        (and
          (or (null t1) (null t2) (= (strcase (car t1)) (strcase (car t2))))
          (or (null d1) (null d2) (= (strcase (car d1)) (strcase (car d2))))
          (or (null r1) (null r2) (equal r1 r2))))
      (if same
        (progn
          (if (null t1) (setq t1 t2))
          (if (null d1) (setq d1 d2))
          (if (null r1) (setq r1 r2))
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if t1 (gui-lay-put "Lý trình" (car t1)))
          (if d1 (gui-lay-put "Dóng TK" (car d1)))
          (setq *CPDG-RAD* r1)
          (setq *LT-TEXT* t1 *LT-DONG* d1 *LT-RAD* r1)
          (setq *H566-MIG* nil))
        (setq *H566-MIG* (list t1 d1 r1 t2 d2 r2))
      )
      (setq *H566-GUI-VER* 1))
  )
)

(defun gui-mig-text (i / m)
  (setq m *H566-MIG*)
  (if m
    (strcat "Ly trinh: " (if (nth i m) (car (nth i m)) "(trong)")
            " / Dong TK: "
            (if (nth (1+ i) m) (car (nth (1+ i) m)) "(trong)")
            " / Ban kinh: "
            (if (nth (+ i 2) m) (rtos (nth (+ i 2) m) 2 3) "(trong)"))
  )
)

;; Apply the explicit choice; the store is written by the caller on success.
(defun gui-mig-apply (side / m)
  (setq m *H566-MIG*)
  (if m
    (progn
      (if (= side "pld")
        (progn
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if (nth 0 m) (gui-lay-put "Lý trình" (car (nth 0 m))))
          (if (nth 1 m) (gui-lay-put "Dóng TK" (car (nth 1 m))))
          (setq *CPDG-RAD* (nth 2 m)))
        (progn
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if (nth 3 m) (gui-lay-put "Lý trình" (car (nth 3 m))))
          (if (nth 4 m) (gui-lay-put "Dóng TK" (car (nth 4 m))))
          (setq *CPDG-RAD* (nth 5 m))
          ;; A remembered offset belongs only to the pair it was measured on.
          (if (or (not (equal (nth 3 m) (nth 0 m)))
                  (not (equal (nth 4 m) (nth 1 m))))
            (setq *CPDG-OFF* nil))))
      ;; A legacy station set cannot invent a TK calibration, and its rows were
      ;; measured on a guide that may just have been superseded.
      (setq *GUI-ROWS* (vl-remove (assoc "Text TK" *GUI-ROWS*) *GUI-ROWS*))
      (setq *CPDG-TK-OFF* nil)
      (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
      (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
      (setq *LT-RAD* *CPDG-RAD*)
      (setq *H566-MIG* nil)
      (setq *H566-GUI-VER* 1)
      T)
  )
)

(defun gui-conflict-show (/ path id rc)
  (setq path (gui-path))
  (if (null path)
    0
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        0
        (progn
          (if (not (new_dialog "common_conflict" id))
            (progn (unload_dialog id) 0)
            (progn
              (set_tile "c_pld" (strcat "PLD: " (gui-mig-text 0)))
              (set_tile "c_lt" (strcat "Ly trinh cu: " (gui-mig-text 3)))
              (action_tile "use_pld" "(done_dialog 1)")
              (action_tile "use_lt" "(done_dialog 2)")
              (action_tile "cancel" "(done_dialog 0)")
              (setq rc (start_dialog))
              (unload_dialog id)
              rc))))
    )
  )
)