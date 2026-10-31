

;; c:H566DONGTK draws one LINE between each selected registered endpoint pair.
;; It reads only persisted markers: no source scan, no guide rediscovery and no
;; extension. Both dots must be selected in one drawing space. Repeating the
;; command replaces that key's owned GUIDE instead of duplicating it.
(defun h566-op-dongtk (/ olderr osmd cmdch uopen p1 p2 zone recs n done made
                        old en key ustate keys marks m ok)
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nVẽ dóng TK dừng vì lỗi: " msg)))
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nlệnh còn bận; chưa tự hủy.")
      (if uopen
        (progn
          (setq ustate (cp-undo-close uopen T nil) uopen (car ustate))
          (if uopen
            (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra nét mới.")))))
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )
  (if *GUI-FROM*
    (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
    (progn
      (setq p1 (getpoint "\nGóc thứ nhất của vùng vẽ dóng TK: "))
      (if p1 (setq p2 (getcorner p1 "\nGóc còn lại: ")))
    )
  )
  (cond
    ( (or (null p1) (null p2))
      (princ "\nChưa chọn vùng. Vẽ dóng TK dừng.") )
    ( T
      (if (not *GUI-FROM*) (setq zone (cp-window-ssget p1 p2 nil nil)))
      ;; A lone dot or tag is not a pair; diagnose instead of pairing by
      ;; proximity. Only complete V2 keys become lines. One decoded scan serves
      ;; both this diagnostic and every key's previous guide lookup below.
      (setq marks (cp-reg-marks))
      (setq recs (cp-reg-recs marks))
      (setq keys nil)
      (foreach m marks
        (if (and (cp-reg-in-zone (caddr m) zone)
                 (not (member (car m) keys)))
          (setq keys (cons (car m) keys))))
      (if (< (length recs) (length keys))
        (princ (strcat "\nBỏ qua " (itoa (- (length keys) (length recs)))
                       " marker thiếu cặp hoặc trùng vai.")))
      (cond
        ( (null recs)
          (princ "\nKhông thấy marker đăng ký hợp lệ. Vẽ dóng TK dừng.") )
        ;; A protected destination is refused before any owned undo group or
        ;; entity; its flags are not repaired and prior owned GUIDEs stay.
        ( (and (tblsearch "LAYER" "H566_dongtk") (cp-lay-bad "H566_dongtk"))
          (princ "\nLayer H566_dongtk đang khóa hoặc đóng băng. Vẽ dóng TK dừng, chưa tạo nét.") )
        ( T
          (setq made 0 done T)
          (setq uopen (and (member "COMMAND-S" (atoms-family 1))
                           (cp-undo-ready (getvar "UNDOCTL"))
                           (= (getvar "CMDACTIVE") 0)
                           (cp-cmd (list "_.UNDO" "_Begin"))
                           (= (getvar "CMDACTIVE") 0)
                           (= 8 (logand (getvar "UNDOCTL") 8))))
          (if (null uopen)
            (princ "\nChưa mở được nhóm hoàn tác riêng. Vẽ dóng TK dừng, chưa tạo nét.")
            (progn
              (cp-reg-app)
              ;; One fixed GUIDE layer, created and coloured inside this owned
              ;; group. A failed create/set/readback is never reported as success.
              (setq ok (h566-fixed-layer "H566_dongtk" 2))
              (if (not ok) (setq done nil))
              (foreach en recs
                (if (and ok
                         (cp-reg-in-zone (cp-reg-tdot en) zone)
                         (cp-reg-in-zone (cp-reg-bdot en) zone)
                         (cp-reg-space-p en))
                  (progn
                    (setq key (strcat (cp-reg-stag en) "|" (cp-reg-sguide en)))
                    (setq old (cp-reg-owned-of marks key "GUIDE"))
                    ;; Destination naming is not source provenance: the original
                    ;; source layer still rides in the GUIDE payload.
                    (if (entmake
                          (append
                            (tb-line-data (list (cons 8 "H566_dongtk")
                                                (cons 62 2))
                                          (cp-reg-top en) (cp-reg-bot en))
                            (cp-reg-xdata "GUIDE" (cp-reg-stag en)
                                          (cp-reg-sguide en) (cp-reg-olay en)
                                          (nth 9 en) (nth 12 en)
                                          (cp-reg-top en) (cp-reg-bot en)
                                          (cp-reg-axis en))))
                      (progn
                        (setq made (1+ made))
                        (foreach n old
                          (if (and (h566-live-p n) (/= n (entlast))) (entdel n)))
                      )
                      (setq done nil)
                    )
                  )
                )
              )
              (setq ustate (cp-undo-close uopen (> made 0) nil))
              (setq uopen (car ustate))
              (if (and (not done) ok)
                (princ "\nMột số cặp marker không vẽ được; kiểm tra nét còn lại."))
              (if (not ok)
                (princ "\nKhông tạo hoặc không đặt được màu layer H566_dongtk. Vẽ dóng TK không ghi nhận thành công."))
              (if uopen
                (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra nét mới."))
            )
          )
          (setvar "OSMODE" osmd)
          (setvar "CMDECHO" cmdch)
          (setq *error* olderr)
          (if ok
            (princ (strcat "\nVẽ dóng TK đã kẻ " (itoa made)
                           " nét trên layer H566_dongtk, màu vàng (ACI 2), chỉ từ marker đã Đăng ký. Không đọc lại hình nguồn, không Extend. Một lệnh U hoàn tác cả nhóm.")))
        )
      )
    )
  )
  (setq *error* olderr)
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (princ)
)