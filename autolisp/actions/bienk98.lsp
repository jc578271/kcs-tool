

(defun h566-op-bienk98 ( / olderr osmd cmdch uopen lay lays badch wc ltab f70
                     p1 p2 w1 w2 whole box cl sa
                     items it txtlay cens rrows sides pr sb
                     cnt-skip cnt-draw specs done
                     todo en mode ustate)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nmở rộng đáy k98 dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nlệnh còn bận; chưa tự hủy. Kiểm tra bản sao trước khi tiếp tục.")
      (progn
        (if (numberp mode)
          (vl-catch-all-apply 'setvar (list "TRIMEXTENDMODE" mode))
        )
        ;; Only a group this run opened, and only once the host is idle.
        (if uopen
          (progn
            (setq ustate (cp-undo-close uopen T nil) uopen (car ustate))
            (if uopen
              (princ "\nChưa xác nhận đóng nhóm hoàn tác của lệnh; kiểm tra bản sao."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (princ)
  )

  (cond

    ;; GUI and command line read the one K98 layer list.
    ( (progn
        (setq lays nil)
        (if *GUI-FROM*
          (setq lays (kb-k98-lays))
          (setq lays (tb-pick-lays "\nChọn layer K98 (Enter để xong): "))
        )
        (null lays))
      (princ "\nChưa chọn layer K98. mở rộng đáy k98 dừng.") )

    ;; a wildcard inside the layer name would make ssget match more than the
    ;; user asked for, and no escaper is written here
    ( (progn
        (setq badch nil)
        (foreach lay lays
          (foreach wc (list "|" "," "*" "?" "`")
            (if (and lay (vl-string-search wc lay))
              (setq badch wc))
          )
        )
        badch)
      (alert (strcat "Tên layer chứa ký tự đặc biệt mà ssget hiểu là wildcard."
                     "\nmở rộng đáy k98 dừng.")) )

    ;; a frozen layer cannot be edited, and neither can a locked one
    ( (progn
        (setq badch nil)
        (foreach lay lays
          (setq ltab (tblsearch "LAYER" lay))
          (if (not ltab)
            (setq badch T)
            (progn
              (setq f70 (cdr (assoc 70 ltab)))
              (if (or (not (numberp f70))
                      (/= 0 (logand 1 f70))
                      (/= 0 (logand 4 f70)))
                (setq badch T))
            )
          )
        )
        badch)
      (alert (strcat "Layer đang đóng băng, đang khóa,"
                     "\nhoặc không thấy layer trong bản vẽ."
                     "\nmở rộng đáy k98 dừng.")) )

    ;; CPDG radius and the PLD sample pair decide every candidate. No radius
    ;; means no geometry and no whole-drawing gather.
    ( (or (not (numberp *CPDG-RAD*)) (<= *CPDG-RAD* 0.0))
      (princ "\nChưa nhập bán kính CPDG. mở rộng đáy k98 dừng.") )

    ( (progn
        (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
        (null txtlay))
      (princ "\nChưa chọn chữ lý trình. mở rộng đáy k98 dừng.") )


    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (if (null txtlay)
        (princ "\nChưa chọn chữ lý trình. mở rộng đáy k98 dừng.")
        (progn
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
        (princ "\nChưa chọn góc thứ hai. mở rộng đáy k98 dừng.")
        (progn
          ;; The picked window selects station anchors in WCS, as in c:CPDG.
          ;; Source bottoms are filtered by those station circles, not the window.
          (setq whole (null p1) box nil)
          (if whole
            (progn
              (setq p1 (getvar "EXTMIN") p2 (getvar "EXTMAX"))
              (setq box (list
                          (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2))))))
            (progn
              (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
              (setq box (list
                          (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2)))
                          (list (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))))
          )
          ;; One station circle owns each bottom; the window only chose which
          ;; lý trình anchors are in play. Anchors come first so source objects
          ;; are filtered by circle (bounding box only) before any detailed work.
          (setq specs '() sides '() cnt-skip 0)
          (setq rrows (cp-reg-dongs box txtlay))
          (setq cens (if rrows (mapcar 'car rrows)))
          (if (null cens)
            (princ "\nKhông thấy lý trình khớp dóng trong cửa sổ. mở rộng đáy k98 dừng.")
            (progn
              ;; One source entity is one object: no join, no pairwise scan.
              (setq items '())
              (foreach it (bc-records lays)
                (if (cp-k98-in-circles it cens *CPDG-RAD*)
                  (setq items (cons it items))
                  (setq cnt-skip (1+ cnt-skip))
                )
              )
              (if (null items)
                (princ "\nVùng chọn không có nét đáy K98. mở rộng đáy k98 dừng.")
                (progn
                  (setq sides (kb-out-sides items cens *CPDG-RAD* rrows))
                  (if (and (null sides) *CP-K98-WHY*)
                    (princ (strcat "\nKhông phân loại được đáy K98: " *CP-K98-WHY*
                                   ". mở rộng đáy k98 dừng, chưa sửa hình học."))
                    (foreach pr sides
                      (setq cl (car pr) sb (kb-bottom cl (cadr pr)))
                      (if sb
                        (setq specs (cons (list (caddr (car cl))
                                                (list (car sb) (cadr sb))
                                                (list (cadr sb) (car sb)))
                                          specs))
                      )
                    )
                  )
                  (setq cnt-skip (- (length items) (length specs)))
                )
              )
            )
          )

          (if (null specs)
            (progn
              (princ (strcat "\nmở rộng đáy k98 đọc " (itoa (length items))
                             " đáy K98, bỏ qua " (itoa cnt-skip) " biên."))
              (princ "\nKhông có gì để vẽ. Không ghi bản vẽ ra đĩa.")
            )
                (progn
                  (setvar "OSMODE" 0)
                  (setvar "CMDECHO" 0)
                  (setq mode (vl-catch-all-apply 'getvar (list "TRIMEXTENDMODE")))
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" 0))
                  (setq cnt-draw 0 todo '() done nil)
                  ;; Both the owned group and one complete noninteractive
                  ;; EXTEND stream are required before the first entity exists.
                  (setq uopen (and (member "COMMAND-S" (atoms-family 1))
                                   (cp-undo-ready (getvar "UNDOCTL"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (cp-cmd (list "_.UNDO" "_Begin"))
                                   (= (getvar "CMDACTIVE") 0)
                                   (= 8 (logand (getvar "UNDOCTL") 8))))
                  (if (null uopen)
                    (princ "\nChưa mở được nhóm hoàn tác riêng. mở rộng đáy k98 dừng, chưa sửa hình học.")
                    (progn
                      (foreach pr specs
                        (if (entmake (tb-poly-data
                                       (tb-cur-ed (list (cons 8 (car pr))))
                                       (cadr pr) nil))
                          (progn
                            (setq en (entlast) cnt-draw (1+ cnt-draw))
                            ;; EXTEND takes one (ename pick-point) selection pair
                            ;; per object; the WCS pick becomes a UCS token here.
                            (foreach sa (cddr pr)
                              (setq todo (append todo
                                (list (list en (trans (kb-inpt (car sa) (cadr sa)) 0 1)))))
                            )
                          )
                        )
                      )
                      ;; EXTEND takes one complete stream: empty boundary
                      ;; selection, then every new entity and its pick point.
                      (setq done (if todo (cp-cmd (append (list "_.EXTEND" "") todo (list "")))))
                      (setq ustate (cp-undo-close uopen (> cnt-draw 0) nil))
                      (setq uopen (car ustate))
                      (if (and todo (not done))
                        (princ "\nExtend không xác nhận hoàn tất; kiểm tra các pline mới."))
                      (if uopen
                        (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra bản sao."))
                    )
                  )
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" mode))
                  (setq mode nil)
                  (setvar "OSMODE" osmd)
                  (setvar "CMDECHO" cmdch)
                  (setq *error* olderr)
                  (princ (strcat "\nmở rộng đáy k98 đã đè " (itoa cnt-draw)
                                 " pline lên đáy K98 và Extend các đầu biên ngoài, bỏ qua "
                                 (itoa cnt-skip)
                                 " biên. Nét mới nằm trên layer H566_ cộng layer nguồn, màu hiện hành. Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
                )
              )
            )
          )
        )
      )
      )
    )
  (setq *error* olderr)
  (princ)
)

;; c:BOCAT runs the command-line boundary command once per cross-section.
;; APPLOAD this file in a drawing you opened yourself, then run BOCAT.
;; The command never opens a drawing and never writes a drawing to disk.
;; One U reverts every new boundary. The source geometry stays.
;; Pick the interior point while zoomed in. The closed loop is detected from that point.
;; Then window the other sections. Each one is zoomed in before the same boundary.

