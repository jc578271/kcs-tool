

;; cp-gui-join is the comma format for the layer lists shown on the dialog.
(defun cp-gui-join (lst / out s)
  (setq out "")
  (foreach s lst
    (setq out (if (= out "") s (strcat out "," s)))
  )
  out
)

;; ---------------------------------------------------------------------------
;; GUI settings persist as one data-only env string, H566_GUI_SETTINGS_V1.
;; Loading reads the text, never evaluates it, and accepts only named keys with
;; their allowed shapes. APPLOAD loads once; a dialog return or an accepted
;; registration saves. A missing or rejected snapshot leaves the session as is.
;; ---------------------------------------------------------------------------

;; gui-snap-lay normalizes one comma layer string, or nil when it is not safe.
(defun gui-snap-lay (raw / names)
  (setq names (if (= (type raw) 'STR) (cp-gui-names (tb-lay-list raw)) nil))
  (if names (cp-gui-join names))
)

;; gui-snap-lt-ok accepts nil, or one or many non-empty layer names.
(defun gui-snap-lt-ok (val one / names)
  (cond
    ( (null val) T )
    ( T
      (setq names (cp-gui-names val))
      (if names (if one (= (length names) 1) T))
    )
  )
)

;; gui-snap-save writes one canonical snapshot with explicit nil for cleared
;; fields. T only follows a successful native store write.
(defun gui-snap-save (/ out key val res)
  (gui-mig-classify)
  (if *H566-MIG*
    (progn
      (princ "\nCó lựa chọn lý trình cũ chưa giải quyết. Chưa ghi đè H566_GUI_SETTINGS_V1.")
      nil
    )
    (progn
      (setq out (list (list "h566-ver" 1)))
      (foreach key (gui-common-keys)
        (setq val (gui-snap-lay (gui-lay-get key)))
        (setq out (append out (list (list key (if val val nil)))))
      )
      (setq out (append out (list (list "cpg-rad"
        (if (h566-radius-p *CPDG-RAD*) *CPDG-RAD* nil)))))
      ;; The X calibration is a scalar, never an ENAME. A live measurement
      ;; seeds the in-session memory when no value is recorded yet, so a later
      ;; hidden or off source still shows and stores the last accepted pair.
      ;; Only an explicit pick or clear replaces that memory, with nil.
      (setq val (vl-catch-all-apply 'gui-dong-dx nil))
      (if (numberp val)
        (if (null *CPDG-OFF*) (setq *CPDG-OFF* val))
        (setq val *CPDG-OFF*))
      (setq out (append out (list (list "cpg-off" (if (numberp val) val nil)))))
      (setq val (vl-catch-all-apply 'gui-tk-dx nil))
      (if (numberp val)
        (if (null *CPDG-TK-OFF*) (setq *CPDG-TK-OFF* val))
        (setq val *CPDG-TK-OFF*))
      (setq out (append out (list (list "cpg-tk-off" (if (numberp val) val nil)))))
      (setq out (append out (list (list "lt-kl"
        (if (gui-snap-lt-ok *LT-KL* nil) *LT-KL* nil)))))
      (setq out (append out (list (list "page" *GUI-PAGE*))))
      (setq res (vl-catch-all-apply 'setenv
                  (list "H566_GUI_SETTINGS_V1" (vl-prin1-to-string out))))
      (if (or (vl-catch-all-error-p res) (null res))
        (progn
          (princ "\nKhông lưu được cài đặt GUI vào H566_GUI_SETTINGS_V1.")
          nil)
        T)
    )
  )
)

;; gui-snap-ok accepts only the named keys with their allowed shapes. nil is the
;; canonical cleared value; a present invalid value rejects the whole snapshot.
(defun gui-snap-ok (res / e key val ok seen)
  (setq ok (and (listp res) res) seen nil)
  (foreach e (if ok res nil)
    (if ok
      (if (or (not (listp e)) (null e) (not (listp (cdr e)))
              (/= (length e) 2)
              (not (= (type (car e)) 'STR)) (member (car e) seen))
        (setq ok nil)
        (progn
          (setq key (car e) val (cadr e))
          (setq seen (cons key seen))
          (cond
            ( (= key "h566-ver")
              (if (not (equal val 1)) (setq ok nil)) )
            ( (member key (gui-text-keys))
              (if (and (not (null val))
                       (not (and (= (type val) 'STR)
                                 (= (length (tb-lay-list val)) 1))))
                (setq ok nil)) )
            ( (member key (gui-common-keys))
              (if (and (not (null val)) (not (gui-snap-lay val)))
                (setq ok nil)) )
            ;; Retired role surfaces: reject a malformed legacy value, but a
            ;; well-formed one is accepted and then discarded on load.
            ( (member key (list "Lề GC" "Mặt đường"))
              (if (and (not (null val)) (not (gui-snap-lay val)))
                (setq ok nil)) )
            ( (member key (list "giuak98" "bienk98" "danhcap" "cpdg"))
              (if (not (member val (list "0" "1"))) (setq ok nil)) )
            ( (member key (list "cpg-rad" "lt-rad"))
              (if (and (not (null val))
                       (not (h566-radius-p val)))
                (setq ok nil)) )
            ( (member key (list "cpg-off" "cpg-tk-off"))
              (if (and (not (null val)) (not (numberp val))) (setq ok nil)) )
            ( (member key (list "lt-text" "lt-dong"))
              (if (not (gui-snap-lt-ok val T)) (setq ok nil)) )
            ( (= key "lt-kl")
              (if (not (gui-snap-lt-ok val nil)) (setq ok nil)) )
            ( (= key "page")
              (if (not (or (null val)
                           (member val (list "station" "pld" "kl" "lt"))))
                (setq ok nil)) )
            ( T (setq ok nil) )
          )
        )
      )
    )
  )
  ok
)

;; gui-snap-load reads the stored text as data and replaces only safe globals.
;; A canonical snapshot assigns every owned field, including nil. A legacy one
;; is classified without prompting; a conflict waits for an explicit choice.
(defun gui-snap-load (/ raw res ok e key val lay ver)
  (setq raw (vl-catch-all-apply 'getenv (list "H566_GUI_SETTINGS_V1")))
  (if (and (not (vl-catch-all-error-p raw)) (= (type raw) 'STR) (/= raw ""))
    (progn
      (setq res (vl-catch-all-apply 'read (list raw)))
      (setq ok (if (vl-catch-all-error-p res)
                 nil
                 (vl-catch-all-apply 'gui-snap-ok (list res))))
      (if (and (not (vl-catch-all-error-p ok)) ok)
        (progn
          (setq lay nil ver nil)
          (foreach e res
            (setq key (car e) val (cadr e))
            (cond
              ( (= key "h566-ver") (setq ver val) )
              ( (member key (gui-common-keys))
                (setq lay (append lay (list (cons key (gui-snap-lay val))))) )
              ( (= key "cpg-rad") (setq *CPDG-RAD* val) )
              ( (= key "cpg-off") (setq *CPDG-OFF* val) )
              ( (= key "cpg-tk-off") (setq *CPDG-TK-OFF* val) )
              ( (= key "lt-rad") (setq *LT-RAD* val) )
              ( (= key "lt-text") (setq *LT-TEXT* val) )
              ( (= key "lt-dong") (setq *LT-DONG* val) )
              ( (= key "lt-kl") (setq *LT-KL* val) )
              ( (= key "page") (setq *GUI-PAGE* val) )
            )
          )
          (setq *GUI-LAY* lay)
          (setq *GUI-ROWS* nil)
          (setq *GUI-PICK* nil *GUI-TICK* nil *LT-PICK* nil)
          (if (= ver 1)
            (progn
              ;; A valid older snapshot owns the new fields too: absent Text TK
              ;; and cpg-tk-off are cleared, never inherited from this session.
              (if (not (assoc "cpg-tk-off" res)) (setq *CPDG-TK-OFF* nil))
              (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
              (if (/= (length *LT-TEXT*) 1) (setq *LT-TEXT* nil))
              (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
              (if (/= (length *LT-DONG*) 1) (setq *LT-DONG* nil))
              (setq *LT-RAD* *CPDG-RAD*)
              (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
                (setq *GUI-PAGE* "station"))
              (setq *H566-MIG* nil)
              (setq *H566-GUI-VER* 1))
            (progn
              (if (= *GUI-PAGE* "lt") (setq *GUI-PAGE* "kl"))
              (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
                (setq *GUI-PAGE* "station"))
              (gui-mig-classify))
          )
        )
      )
    )
  )
)

;; gui-snap-once loads one snapshot per session. A later APPLOAD sees the
;; marker and keeps the values the user changed in this session.
(defun gui-snap-once ()
  (if (null *H566-GUI-LOADED*)
    (progn
      (gui-snap-load)
      (setq *H566-GUI-LOADED* T)
    )
  )
)

;; cp-role-pts keeps the box centers of one source layer, in record order.
(defun cp-role-pts (records lay / out it pt)
  (setq out nil)
  (foreach it records
    (if (and lay (= (strcase (car it)) (strcase lay))
             (setq pt (cp-u-pt it)))
      (setq out (cons pt out))
    )
  )
  (reverse out)
)

;; cp-gui-lay-of accepts or refuses one existing selection and returns its layer.
(defun cp-gui-lay-of (sel / ed lay)
  (if sel
    (progn
      (setq ed (h566-read (car sel) '(0 8)))
      (setq lay (if ed (cdr (assoc 8 ed)) nil))
      (cond
        ( (and ed (= (cdr (assoc 0 ed)) "INSERT"))
          (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. CPDG dừng.") nil )
        ( (or (null lay) (= lay ""))
          (princ "\nĐối tượng không có layer. Không đăng ký.") nil )
        ;; A marker on the H566 output layer is refused by role, and says so.
        ;; Reporting it as a hidden source sent the operator to LAYON/THAW for nothing.
        ( (cp-output-layer-p lay)
          (princ "\nDa chon layer H566_vongtron (vong tron dang ky), khong phai mau nguon. Chon lai TEXT/MTEXT ly trinh hoac dong TK.") "*CPDG-RETRY*" )
        ( (not (cp-source-visible-p (car sel)))
          (princ (strcat "\nNguon dang an (layer: " lay "). Hay LAYON/THAW truoc khi chon mau.")) nil )
        ( (cp-lay-bad lay)
          (alert (strcat "Layer " lay " đang đóng băng hoặc đang khóa. CPDG dừng.")) nil )
        ( T lay )
      )
    )
  )
)

;; cp-gui-pick-layer reads one sample and returns its layer, or nil after refusing it.
;; A marker tap re-asks in place instead of cancelling the whole pick.
(defun cp-gui-pick-layer (msg / sel lay)
  (setq sel (entsel msg) lay (cp-gui-lay-of sel))
  (while (cp-retry-p lay)
    (setq sel (entsel msg) lay (cp-gui-lay-of sel)))
  lay
)