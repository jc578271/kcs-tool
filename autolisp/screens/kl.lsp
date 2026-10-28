

(defun lt-gui-actions ()
  (gui-tabs)
  (action_tile "f_kl" "(gui-request \"kl\" \"KL\" \"layers\")")
  (action_tile "run" "(gui-request \"kl\" \"\" \"run\")")
  (action_tile "op_quad_coords" "(gui-request \"kl\" \"\" \"quad\")")
)

;; The Tinh KL page stores only its own KL list. Lý trình, Dóng TK and Bán
;; kính come from the one canonical common selection. *LT-* values are derived
;; compatibility aliases for legacy callers, never a second editable source.
(defun lt-gui-seed ()
  (setq *LT-KL* (cp-gui-names *LT-KL*))
  (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
  (if (/= (length *LT-TEXT*) 1) (setq *LT-TEXT* nil))
  (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
  (if (/= (length *LT-DONG*) 1) (setq *LT-DONG* nil))
  (setq *LT-RAD* *CPDG-RAD*)
  (setq *LT-PICK* nil)
)

(defun lt-gui-rows ()
  (list "Lý trình" "Dóng TK" "Khoảng cách X" "KL" "Bán kính")
)

(defun lt-gui-stat (lab)
  (cond
    ( (= lab "Lý trình") (gui-lay-get "Lý trình") )
    ( (= lab "Dóng TK") (gui-lay-get "Dóng TK") )
    ( (= lab "Khoảng cách X") (gui-dx-text) )
    ( (= lab "KL") (gui-lay-count "KL") )
    ( (= lab "Bán kính") (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) "") )
    ( T "" )
  )
)

(defun lt-gui-fill ()
  (gui-lay-count-fill "f_kl" "KL")
)

;; Quét X/cao độ validates the same common inputs as Tính, then reads only.
;; A missing TK calibration is recovered with the station page's own sample
;; picker; a cancelled or unreadable sample still stops and writes nothing.
(defun lt-gui-quad-run (/ tlay klays tklays tkoff p1 p2 box perf total need lays rows off tko)
  (setq total (getvar "MILLISECS") perf total)
  (setq tlay (tb-lay-list (gui-lay-get "Lý trình")))
  (setq klays (cp-gui-names *LT-KL*))
  (setq tklays (tb-lay-list (gui-lay-get "Text TK")))
  (setq tkoff (cpg-tk-off))
  (setq perf (h566-perf "XH/gui-va-hieu-chuan-TextTK" perf))
  (cond
    ( (null tlay)
      (princ "\nChưa chọn layer chữ lý trình. Quét X/cao độ dừng, không ghi file.") )
    ( (null klays)
      (princ "\nChưa chọn layer KL. Quét X/cao độ dừng, không ghi file.") )
    ( (null tklays)
      (princ "\nChưa chọn layer Text TK. Quét X/cao độ dừng, không ghi file.") )
    ( T
      ;; One signed measurement needs both samples. Ask only for a missing
      ;; row; re-ask both when existing rows no longer measure. A cancelled
      ;; attempt restores both fields and offsets, not a partial sample pair.
      (if (not (numberp tkoff))
        (progn
          (setq lays *GUI-LAY* rows *GUI-ROWS* off *CPDG-OFF* tko *CPDG-TK-OFF*)
          (if (null (gui-src "Dóng TK"))
            (setq need (append need (list "Dóng TK"))))
          (if (null (gui-src "Text TK"))
            (setq need (append need (list "Text TK"))))
          (if (null need) (setq need (list "Dóng TK" "Text TK")))
          (while (and need (gui-field-pick (car need)))
            (setq need (cdr need))
          )
          (if (null need)
            (progn
              (setq tkoff (cpg-tk-off))
              ;; The pick may have selected another Text TK layer.
              (setq tklays (tb-lay-list (gui-lay-get "Text TK")))
              (if (numberp tkoff) (gui-snap-save))
            )
          )
          (if (not (numberp tkoff))
            (setq *GUI-LAY* lays *GUI-ROWS* rows
                  *CPDG-OFF* off *CPDG-TK-OFF* tko))
        )
      )
      (cond
        ( (not (numberp tkoff))
          (princ "\nChưa có hiệu chuẩn Text TK/Dóng TK. Quét X/cao độ dừng, không ghi file.") )
        ( T
          (setq p1 (vl-catch-all-apply 'getpoint
                      (list "\nGóc thứ nhất của vùng quét X/cao độ: ")))
          (cond
            ( (or (vl-catch-all-error-p p1) (null p1))
              (princ "\nChưa chọn vùng. Quét X/cao độ dừng, không ghi file.") )
            ( T
              (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
              (if (or (vl-catch-all-error-p p2) (null p2))
                (princ "\nChưa chọn góc thứ hai. Quét X/cao độ dừng, không ghi file.")
                (progn
                  (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
                  (setq box
                    (list (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
                  (h566-perf "XH/chon-vung" perf)
                  (ltq-report tlay klays tklays box tkoff *CPDG-RAD*)
                )
              )
            )
          )
        )
      )
    )
  )
  (h566-perf "XH/tong-GUI-gom-chon-vung-va-hop-file" total)
  (princ)
)

;; Tính reads the same common station layers and radius as the geometry scans
;; and binds each row to its persisted registration: no Dóng TK layer, sample
;; pair or remembered calibration is consulted.
(defun lt-gui-run (/ p1 p2 box tlay klays perf total)
  (setq total (getvar "MILLISECS") perf total)
  (setq tlay (tb-lay-list (gui-lay-get "Lý trình")))
  (setq klays (cp-gui-names *LT-KL*))
  (setq perf (h566-perf "KL/gui-chuan-bi" perf))
  (cond
    ( (null tlay)
      (princ "\nChưa chọn layer chữ lý trình. Tính dừng, không ghi file.") )
    ( (null klays)
      (princ "\nChưa chọn layer KL. Tính dừng, không ghi file.") )
    ( T
      (setq p1 (vl-catch-all-apply 'getpoint
                  (list "\nGóc thứ nhất của vùng quét: ")))
      (cond
        ( (or (vl-catch-all-error-p p1) (null p1))
          (princ "\nChưa chọn vùng. Tính dừng, không ghi file.") )
        ( T
          (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
          (if (or (vl-catch-all-error-p p2) (null p2))
            (princ "\nChưa chọn góc thứ hai. Tính dừng, không ghi file.")
            (progn
              (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
              (setq box
                (list (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                      (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
              (h566-perf "KL/chon-vung" perf)
              (cpg-export tlay klays box *CPDG-RAD*)
            )
          ) )
      ) )
  )
  (h566-perf "KL/tong-GUI-gom-chon-vung-va-hop-file" total)
  (princ)
)

