

(defun gui-actions ()
  (gui-tabs)
  (action_tile "f_noinet" "(gui-request \"pld\" \"Nối nét thấp\" \"layers\")")
  (action_tile "f_k98" "(gui-request \"pld\" \"K98\" \"layers\")")
  (action_tile "f_taluy" "(gui-request \"pld\" \"Taluy\" \"layers\")")
  (action_tile "f_daydap" "(gui-request \"pld\" \"Đáy đắp\" \"layers\")")
  (action_tile "f_bok95" "(gui-request \"pld\" \"Bo K95\" \"layers\")")
  (action_tile "op_bienk98" "(gui-request \"pld\" \"bienk98\" \"op\")")
  (action_tile "op_morongbienk98" "(gui-request \"pld\" \"morongbienk98\" \"op\")")
  (action_tile "op_danhcap" "(gui-request \"pld\" \"danhcap\" \"op\")")
  (action_tile "op_bok98" "(gui-request \"pld\" \"bok98\" \"op\")")
  (action_tile "op_bolopdap" "(gui-request \"pld\" \"bolopdap\" \"op\")")
  (action_tile "op_cpdg" "(gui-request \"pld\" \"cpdg\" \"op\")")
  (action_tile "op_dongtk" "(gui-request \"pld\" \"dongtk\" \"op\")")
)

(defun gui-fill ()
  (gui-lay-count-fill "f_noinet" (tb-noi-lab))
  (gui-lay-count-fill "f_k98" "K98")
  (gui-lay-count-fill "f_taluy" "Taluy")
  (gui-lay-count-fill "f_daydap" "Đáy đắp")
  (gui-lay-count-fill "f_bok95" "Bo K95")
)

;; One button, one operation. The window is complete before the flags are set,
;; so a cancelled pick cannot start a command on a half-built window. Only the
;; window prompts are guarded; the native command owns its own *error* cleanup,
;; so a native failure propagates instead of being claimed as success here.
(defun gui-op (key / p1 p2 zone *GUI-ZONE*)
  (if (not (member key (list "giuak98" "bienk98" "morongbienk98" "danhcap"
                             "cpdg" "dongtk" "bok98" "bolopdap")))
    (princ "\nThao tác không hợp lệ. Không chạy lệnh.")
    (progn
      (setq p1 (vl-catch-all-apply 'getpoint
                  (list "\nGóc thứ nhất của vùng quét: ")))
      (if (or (vl-catch-all-error-p p1) (null p1))
        (princ "\nChưa chọn vùng. Không kẻ.")
        (progn
          (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
          (if (or (vl-catch-all-error-p p2) (null p2))
            (princ "\nChưa chọn góc thứ hai. Không kẻ.")
            (progn
              ;; Capture the native crossing selection once, with the window in
              ;; view. This exact set, not a later global ssget, is the
              ;; authoritative source scope.
              (setq zone (gui-capture p1 p2 nil))
              (if (or (vl-catch-all-error-p zone) (null zone)
                      (= 0 (sslength zone)))
                (princ "\nVùng chọn rỗng hoặc không đưa được vào màn hình. Không kẻ.")
                (progn
                  (setq *GUI-FROM* T)
                  (setq *GUI-WIN* (list p1 p2))
                  (setq *GUI-ZONE* zone)
                  (cond
                    ( (= key "giuak98") (h566-op-giuak98) )
                    ( (= key "bienk98") (h566-op-bienk98) )
                    ( (= key "morongbienk98") (h566-op-morongbienk98) )
                    ( (= key "danhcap") (h566-op-danhcap) )
                    ( (= key "dongtk") (h566-op-dongtk) )
                    ( (= key "bok98") (h566-op-bok98) )
                    ( (= key "bolopdap") (h566-op-bolopdap) )
                    ( T (h566-op-cpdg) )
                  )
                  (setq *GUI-ZONE* nil)
                  (setq *GUI-FROM* nil)
                  (setq *GUI-WIN* nil)
                )
              )
            )
          )
        )
      )
    )
  )
  (princ)
)