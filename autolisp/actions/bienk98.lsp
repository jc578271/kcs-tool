

;; h566-fixed-layer ensures one dedicated output layer exists and its visible
;; colour is exactly aci. Only that layer record's colour changes; flags, state
;; and every other property stay as they are. A missing layer is created (the
;; caller owns the undo group). nil means unusable, so the caller must not
;; report success.
(defun h566-fixed-layer (layer aci / rec obj made col tc meth)
  (if (null (tblsearch "LAYER" layer))
    (cp-lay layer aci)
  )
  (if (cp-lay-bad layer)
    nil
    (progn
      (setq rec (tblobjname "LAYER" layer))
      (setq obj (if rec (vl-catch-all-apply 'vlax-ename->vla-object (list rec))))
      (if (or (null obj) (vl-catch-all-error-p obj))
        nil
        (progn
          (setq made (vl-catch-all-apply 'vla-put-Color (list obj aci)))
          (setq col (vl-catch-all-apply 'vla-get-Color (list obj)))
          (setq tc (vl-catch-all-apply 'vla-get-TrueColor (list obj)))
          (setq meth (if (or (null tc) (vl-catch-all-error-p tc))
                       nil
                       (vl-catch-all-apply 'vla-get-ColorMethod (list tc))))
          (if (or (vl-catch-all-error-p made)
                  (vl-catch-all-error-p col)
                  (/= col aci)
                  (not (equal meth 195)))
            nil
            T))))))

(defun kb-extend-run (side-mode / olderr osmd cmdch uopen lay lays badch wc ltab f70
                     p1 p2 w1 w2 whole box cl sa
                     items it txtlay cens rrows sides pr sb
                     cnt-skip cnt-draw specs done
                     todo en mode ustate opname buckets b row owners chains ch elig raw sgn sg vs
                     dest dflag src-ed prior newent owned status moved failed lbad)

  ;; install the handler before any prompt, and never bind the symbol T
  (setq opname (if (= side-mode "sides") "mở rộng biên K98" "mở rộng đáy k98")
        olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") uopen nil)
  (defun *error* (msg)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\n" opname " dừng vì lỗi: " msg))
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
      (princ (strcat "\nChưa chọn layer K98. " opname " dừng.")) )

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
                     "\n" opname " dừng.")) )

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
                     "\n" opname " dừng.")) )

    ;; CPDG radius and the PLD sample pair decide every candidate. No radius
    ;; means no geometry and no whole-drawing gather.
    ( (or (not (numberp *CPDG-RAD*)) (<= *CPDG-RAD* 0.0))
      (princ (strcat "\nChưa nhập bán kính CPDG. " opname " dừng.")) )

    ( (progn
        (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
        (null txtlay))
      (princ (strcat "\nChưa chọn chữ lý trình. " opname " dừng.")) )


    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (if (null txtlay)
        (princ (strcat "\nChưa chọn chữ lý trình. " opname " dừng."))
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
        (princ (strcat "\nChưa chọn góc thứ hai. " opname " dừng."))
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
            (princ (strcat "\nKhông thấy lý trình khớp dóng trong cửa sổ. " opname " dừng."))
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
                (princ (strcat "\nVùng chọn không có nét K98. " opname " dừng."))
                (if (= side-mode "sides")
                  (progn
                    (setq buckets (cp-k98-buckets items cens *CPDG-RAD* rrows))
                    (if (and (null buckets) (null *CP-K98-WHY*))
                      (setq *CP-K98-WHY* "khong-co-bucket-tram"))
                    (foreach b buckets
                      (setq elig nil)
                      ;; Validate sources. A real failure refuses; a floor-only
                      ;; stroke is valid but carries no side, so it is never an
                      ;; outer-object candidate and never a station error.
                      (foreach it (cddr b)
                        (if (null *CP-K98-WHY*)
                          (progn
                            (setq owners 0)
                            (foreach row rrows
                              (if (and (equal (car b) (car row) 1e-6)
                                       (cp-reg-same-space (car it)
                                         (cp-reg-tdot (cadr row))))
                                (setq owners (1+ owners))))
                            (if (/= owners 1)
                              (setq *CP-K98-WHY* "khong-xac-dinh-duoc-tram-cung-khong-gian")
                              (progn
                                (setq vs (kb-side-read it))
                                (if (and (null *CP-K98-WHY*)
                                         (kb-side-bearing (car vs)))
                                  (setq elig (append elig (list it))))
                              )
                            )
                          )
                        )
                      )
                      ;; The shared role rule names the two outer objects; only
                      ;; those two get one outward, floor-adjacent side each.
                      ;; Middle objects are not targets.
                      (if (and (null *CP-K98-WHY*) elig)
                        (foreach it (cp-k98-class elig (cadr b))
                          (if (and (null *CP-K98-WHY*)
                                   (= (car it) "566_CPDG_LDXKC"))
                            (progn
                              (setq raw (cdr it)
                                    sgn (kb-side-sign raw (cadr b)))
                              (if (null sgn)
                                (setq *CP-K98-WHY* "ldxkc-khong-huong-ra-ngoai")
                                (progn
                                  (setq vs (kb-side-read raw))
                                  (if (null *CP-K98-WHY*)
                                    (setq pr (kb-side-out vs sgn)))
                                  (if (and (null *CP-K98-WHY*) pr)
                                    (setq specs (append specs (list pr))))
                                )
                              )
                            )
                          )
                        )
                      )
                    )
                    ;; Skipped counts source objects, not copied edges.
                    (setq cnt-skip (- (length items) (length specs)))
                    (if *CP-K98-WHY*
                      (progn
                        (setq specs nil)
                        (princ (strcat "\nKhông mở rộng biên K98: " *CP-K98-WHY*
                                       ". Chưa sửa hình học.")))
                    )
                  )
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
                    ))
                    (setq cnt-skip (- (length items) (length specs)))
                )
              )
            )
          )
          )

          ;; One fixed result layer per mode. A protected destination refuses
          ;; before any owned undo group or entity; its flags are never repaired.
          (setq dest (if (= side-mode "sides") "H566_bienk98" "H566_dayk98"))
          (if (and specs (null *CP-K98-WHY*))
            (progn
              (setq ltab (tblsearch "LAYER" dest))
              (if ltab
                (progn
                  (setq dflag (cdr (assoc 70 ltab)))
                  (if (or (not (numberp dflag))
                          (/= 0 (logand 1 dflag))
                          (/= 0 (logand 4 dflag)))
                    (setq *CP-K98-WHY* "layer-dau-ra-dang-khoa-hoac-dong-bang")))
              )
              (if *CP-K98-WHY*
                (progn
                  (setq specs nil)
                  (if (= side-mode "sides")
                    (princ (strcat "\nKhông mở rộng biên K98: " *CP-K98-WHY*
                                   ". Chưa sửa hình học."))
                    (princ (strcat "\nKhông mở rộng đáy K98: " *CP-K98-WHY*
                                   ". Chưa sửa hình học.")))))))
          (if (null specs)
            (progn
              (if (= side-mode "sides")
                (princ (strcat "\n" opname " đọc " (itoa (length items))
                               " biên K98, bỏ qua " (itoa cnt-skip) " biên."))
                (princ (strcat "\nmở rộng đáy k98 đọc " (itoa (length items))
                               " đáy K98, bỏ qua " (itoa cnt-skip) " biên.")))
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
                    (princ (strcat "\nChưa mở được nhóm hoàn tác riêng. " opname " dừng, chưa sửa hình học."))
                    (progn
                      (if (= side-mode "sides")
                        (progn
                          (setq owned nil failed nil moved 0
                                lbad (not (h566-fixed-layer "H566_bienk98" 6)))
                          (if lbad (setq failed T))
                          (foreach pr specs
                            (if (not failed)
                              (progn
                                (setq prior (entlast)
                                      src-ed (list (cons 8 "H566_bienk98")
                                                   (cons 62 6)
                                                   (cons 38 (cadr (car pr))))
                                      newent (entmake (tb-poly-data src-ed (cadr pr) nil))
                                      en (entlast))
                                (if (and newent en (not (equal prior en)))
                                  (progn
                                    (setq cnt-draw (1+ cnt-draw)
                                          owned (append owned (list (list en pr))))
                                    (foreach sa (caddr pr)
                                      (setq todo (append todo
                                        (list (list en (trans (kb-inpt (car sa) (cadr sa)) 0 1)))))
                                    )
                                  )
                                  (setq failed T)
                                )
                              )
                            )
                          )
                          (if (not failed)
                            (setq done (if todo
                              (cp-cmd (append (list "_.EXTEND" "") todo (list "")))))
                          )
                          (if (not done) (setq failed T))
                          (if (not failed)
                            (foreach pr owned
                              (setq status (kb-side-copy-check (car pr) (cadr pr)))
                              (if (equal status 1)
                                (setq moved (1+ moved))
                                (setq failed T)))
                          )
                          (if failed
                            (progn
                              (foreach pr owned
                                (if (h566-live-p (car pr)) (entdel (car pr))))
                              (setq cnt-draw 0)
                              (if lbad
                                (princ "\nKhông tạo hoặc không đặt được màu layer H566_bienk98; đã dọn các pline mới của lượt này. Không sửa nguồn hoặc kết quả cũ.")
                                (princ "\nMở rộng biên K98 không xác nhận được mọi đầu trên; đã dọn các pline mới của lượt này. Không sửa nguồn hoặc kết quả cũ.")))
                          )
                        )
                        (progn
                          (setq lbad (not (h566-fixed-layer "H566_dayk98" 6)))
                          (if lbad (setq failed T))
                          (if (not failed)
                            (foreach pr specs
                              (if (entmake (tb-poly-data
                                             (list (cons 8 "H566_dayk98")
                                                   (cons 62 6))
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
                                (setq failed T)
                              )
                            )
                          )
                          ;; Preserve the existing bottom route and its EXTEND tokens.
                          (setq done (if todo (cp-cmd (append (list "_.EXTEND" "") todo (list "")))))
                          (if (and todo (not done))
                            (princ "\nExtend không xác nhận hoàn tất; kiểm tra các pline mới."))
                        )
                      )
                      (setq ustate (cp-undo-close uopen (> cnt-draw 0) nil))
                      (setq uopen (car ustate))
                      (if uopen
                        (princ "\nChưa xác nhận đóng nhóm hoàn tác; kiểm tra bản sao."))
                    )
                  )
                  (if (numberp mode) (setvar "TRIMEXTENDMODE" mode))
                  (setq mode nil)
                  (setvar "OSMODE" osmd)
                  (setvar "CMDECHO" cmdch)
                  (setq *error* olderr)
                  (if (= side-mode "sides")
                    (if (and (not failed) (= moved (length specs)))
                      (princ (strcat "\nMở rộng biên K98 đã tạo và Extend " (itoa cnt-draw)
                                     " pline theo hai cạnh K98, bỏ qua " (itoa cnt-skip)
                                     " biên. Nét mới nằm trên layer H566_bienk98, màu tím (ACI 6). Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))
                      (if (not failed)
                        (princ "\nMở rộng biên K98 không xác nhận hoàn tất; không ghi nhận thành công.")))
                    (if failed
                      (if lbad
                        (princ "\nKhông tạo hoặc không đặt được màu layer H566_dayk98; chưa ghi nhận thành công.")
                        (princ "\nmở rộng đáy k98 không tạo được pline; chưa ghi nhận thành công."))
                      (princ (strcat "\nmở rộng đáy k98 đã đè " (itoa cnt-draw)
                                     " pline lên đáy K98 và Extend các đầu biên ngoài, bỏ qua "
                                     (itoa cnt-skip)
                                     " biên. Nét mới nằm trên layer H566_dayk98, màu tím (ACI 6). Một lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa."))))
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

(defun h566-op-bienk98 () (kb-extend-run "bottom"))
(defun h566-op-morongbienk98 () (kb-extend-run "sides"))

;; c:BOCAT runs the command-line boundary command once per cross-section.
;; APPLOAD this file in a drawing you opened yourself, then run BOCAT.
;; The command never opens a drawing and never writes a drawing to disk.
;; One U reverts every new boundary. The source geometry stays.
;; Pick the interior point while zoomed in. The closed loop is detected from that point.
;; Then window the other sections. Each one is zoomed in before the same boundary.

