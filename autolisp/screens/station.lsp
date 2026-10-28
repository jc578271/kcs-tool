

;; gui-dong-dx is the picked dóng X minus the picked station-text X.
;; nil until both rows are registered.
(defun gui-dong-dx (/ den ten sg pts sdx stx)
  (setq den (gui-src "Dóng TK"))
  (setq ten (gui-src "Lý trình"))
  (setq sg (if den (tb-segs den) nil))
  (setq pts (if sg (kg-chain sg) nil))
  (setq sdx (if (and pts (cdr pts)) (kg-chain-x pts) nil))
  (setq stx (if ten (kg-text-x ten) nil))
  (if (and (numberp sdx) (numberp stx)) (- sdx stx) nil)
)

;; gui-tk-dx is the picked dóng X minus the picked Text TK alignment X. It is a
;; second, independent calibration: Text TK is not a lý trình label.
(defun gui-tk-dx (/ den ken)
  (setq den (gui-src "Dóng TK") ken (gui-src "Text TK"))
  (if (and den ken) (cpg-tk-offset ken den) nil)
)

(defun gui-tk-dx-text (/ dx)
  (setq dx (vl-catch-all-apply 'gui-tk-dx nil))
  (if (not (numberp dx)) (setq dx *CPDG-TK-OFF*))
  (if (numberp dx) (rtos dx 2 3) "")
)

(defun gui-stat (row / lab)
  (setq lab (car row))
  (cond
    ( (= lab "Khoảng cách X") (gui-dx-text) )
    ( (= lab "Bán kính") (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) "") )
    ( (= lab "KL") (gui-lay-count "KL") )
    ( (member lab (gui-multi-keys)) (gui-lay-count lab) )
    ( T (gui-lay-get lab) )
  )
)

(defun gui-stat-demo (/ old)
  (setq old *GUI-LAY* *GUI-LAY* nil)
  (gui-lay-put (tb-noi-lab) "BUN")
  (gui-lay-put "K98" "CAP")
  (if (or (/= (gui-stat (cons (tb-noi-lab) nil)) "1")
          (/= (gui-stat (cons "K98" nil)) "1")
          (/= (tb-lay nil (tb-noi-lab)) "BUN")
          (/= (tb-lay nil "K98") "CAP"))
    (princ "\ngui-stat-demo failed")
  )
  (gui-lay-put "K98" "CAP,CAP2")
  (if (/= (gui-stat (cons "K98" nil)) "2")
    (princ "\ngui-stat-demo failed")
  )
  (setq *GUI-LAY* old)
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'gui-stat-demo nil))
  (princ "\ngui-stat-demo failed")
)

(defun station-gui-actions ()
  (gui-tabs)
  (action_tile "f_lytrinh" "(gui-request \"station\" \"Lý trình\" \"pick\")")
  (action_tile "c_lytrinh" "(gui-request \"station\" \"Lý trình\" \"field-clear\")")
  (action_tile "f_dong" "(gui-request \"station\" \"Dóng TK\" \"pick\")")
  (action_tile "c_dong" "(gui-request \"station\" \"Dóng TK\" \"field-clear\")")
  (action_tile "f_texttk" "(gui-request \"station\" \"Text TK\" \"pick\")")
  (action_tile "c_texttk" "(gui-request \"station\" \"Text TK\" \"field-clear\")")
  (action_tile "f_rad" "(gui-request \"station\" \"Bán kính\" \"pick\")")
  (action_tile "op_dangky" "(gui-request \"station\" \"giuak98\" \"op\")")
)

(defun station-gui-fill ()
  (set_tile "v_lytrinh" (gui-lay-get "Lý trình"))
  (set_tile "v_dong" (gui-lay-get "Dóng TK"))
  (set_tile "v_texttk" (gui-lay-get "Text TK"))
  (set_tile "v_rad" (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) ""))
  (set_tile "v_dx" (gui-dx-text))
  (set_tile "v_dx_tk" (gui-tk-dx-text))
)

;; Use the same finite, open, straight-chain reference X as PLD.
(defun cpg-dong-x (ent / segs pts ends)
  (if (and (= (type ent) 'ENAME) (cp-source-visible-p ent) (not (tb-closed-p ent))
           (setq segs (tb-segs ent)) (setq pts (kg-chain segs)) (cdr pts))
    (progn
      (setq ends (kg-low-end pts))
      (if (> (distance (car ends) (cadr ends)) 1e-8) (kg-chain-x pts))
    )
  )
)

(defun cpg-offset (tent dent / tx dx)
  (if (and (cp-source-visible-p tent) (cp-source-visible-p dent))
    (setq tx (vl-catch-all-apply 'kg-text-x (list tent))
          dx (vl-catch-all-apply 'cpg-dong-x (list dent))))
  (if (and (not (vl-catch-all-error-p tx)) (numberp tx)
           (not (vl-catch-all-error-p dx)) (numberp dx))
    (- dx tx)
  )
)

;; cpg-tk-offset is the same signed measurement on the Text TK pair. The TK
;; label may hold any text; only its alignment X is used.
(defun cpg-tk-offset (tent dent)
  (cpg-offset tent dent)
)

;; cpg-tk-off is the independent TK calibration. A live sample pair is exact;
;; otherwise the remembered scalar is reused. The scalar is only trusted when
;; the per-section resolver finds local geometry that confirms it.
(defun cpg-tk-off (/ den ken off)
  (setq den (gui-src "Dóng TK") ken (gui-src "Text TK"))
  (if (and den ken) (setq off (cpg-tk-offset ken den)))
  (if (numberp off) off *CPDG-TK-OFF*)
)

;; cpg-off is the one signed X calibration for the scan commands. A live sample
;; pair is exact. Otherwise the remembered value is reused only when a current
;; text on the Lý trình layer and a current dóng on the Dóng TK layer still sit
;; exactly that far apart. Without a current match there is no calibration.
(defun cpg-off (/ tent dent off tlays dlays tl txs dxs tx dx it ok)
  (setq tent (gui-src "Lý trình") dent (gui-src "Dóng TK"))
  (if (and tent dent) (setq off (cpg-offset tent dent)))
  (if (numberp off)
    off
    (progn
      (setq tlays (cp-st-visible-lays (tb-lay-list (gui-lay-get "Lý trình"))))
      (setq dlays (cp-st-visible-lays (tb-lay-list (gui-lay-get "Dóng TK"))))
      (if (and (numberp *CPDG-OFF*) tlays dlays)
        (progn
          (foreach tl tlays
            (setq txs (append txs (kg-text-xs tl nil nil)))
          )
          (foreach it (bc-records dlays)
            (setq dx (vl-catch-all-apply 'cpg-dong-x (list (car it))))
            (if (and (not (vl-catch-all-error-p dx)) (numberp dx))
              (setq dxs (cons dx dxs))
            )
          )
          ;; Sorted walks avoid checking every text against every dong.
          (setq txs (vl-sort txs '<) dxs (vl-sort dxs '<))
          (while (and txs dxs (not ok))
            (setq tx (- (car dxs) (car txs) *CPDG-OFF*))
            (cond
              ( (<= (abs tx) 1e-6) (setq ok T) )
              ( (< tx 0.0) (setq dxs (cdr dxs)) )
              ( T (setq txs (cdr txs)) )
            )
          )
          (if ok *CPDG-OFF*)
        )
      )
    )
  )
)

;; Keep the sample entity, not just its layer, so the offset can be measured.
;; textp T is a lý trình label, "tk" is a Text TK label (no station parse), and
;; nil is a finite guide. The two arguments are unchanged for every CPDGX caller.
(defun cpg-pick (msg textp / sel lay en x)
  (setq sel (tb-pick msg) lay (cp-gui-lay-of sel))
  ;; A marker tap re-asks in place; only Enter or a real refusal ends the pick.
  (while (cp-retry-p lay)
    (setq sel (tb-pick msg) lay (cp-gui-lay-of sel)))
  (if lay
    (progn
      (setq en (car sel))
      (setq x (vl-catch-all-apply (if textp 'kg-text-x 'cpg-dong-x) (list en)))
      (cond
        ( (or (vl-catch-all-error-p x) (not (numberp x)))
          (princ (if textp "\nChọn chữ TEXT/MTEXT có điểm căn."
                          "\nChọn dóng TK mở gồm các đoạn thẳng, như PLD.")) nil )
        ( (and (= textp T) (null (cpg-station-m (cdr (assoc 1 (h566-read en '(1)))))))
          (princ "\nKhông đọc được lý trình từ chữ mẫu. Giữ nguyên đăng ký.") nil )
        ( T (list lay en) )
      )
    )
  )
)

;; PLD's signed offset and tolerance qualify candidates before nearest is used.
(defun cpg-dong (tx dxs off / keep)
  (if (and (numberp tx) (numberp off) dxs)
    (progn
      (setq keep (kg-keep dxs (list tx) off))
      (if keep (cpg-near (+ tx off) (vl-sort keep '<)))
    )
  )
)