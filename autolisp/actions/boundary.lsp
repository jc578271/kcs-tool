

;; UNDOCTL: bit 1 on, bit 2 single-step off, bit 8 no existing group.
(defun cp-undo-ready (ctl)
  (and (= 1 (logand ctl 3)) (= 0 (logand ctl 8)))
)

;; ponytail: all three exit paths share the same owned-group guard.
;; A true second result means U was sent, not that restoration was verified.
(defun cp-undo-close (owned changed discard / sent)
  (setq sent nil)
  (if (and owned (= (getvar "CMDACTIVE") 0)
           (= 8 (logand (getvar "UNDOCTL") 8))
           (cp-cmd (list "_.UNDO" "_End"))
           (= (getvar "CMDACTIVE") 0)
           (= 0 (logand (getvar "UNDOCTL") 8)))
    (progn
      (setq owned nil)
      (if (and changed discard)
        (setq sent (and (cp-cmd (list "_.U")) (= (getvar "CMDACTIVE") 0))))
    )
  )
  (list owned sent)
)

;; cp-bo-run shares the guarded output lifecycle for all material buttons.
;; kind is explicit: "CPDG" keeps the centre seeds and CPDG result layers;
;; "K98" uses the actual floor midpoint and the two K98 result layers; "DAP"
;; traces the ordered Bo K95 source layers clockwise without a seed or BOUNDARY,
;; creating only validated new rings on the green 566_LOPDAP layer.
(defun cp-bo-run (kind / *cp-quiet* olderr osmd cmdch uopen hang cap
                  outlay outlays lays bottomlays txtlay cens rrows notim cwin
                  p1 p2 box i lay
                  gather inrecs recs cells old-out jobs job it obuck
                  nmiss nleft nmade njob njobs
                  seed cov cell cbox pick pkt grp far bset nnew zoomed oldgap caught
                  vget vtry vneed daplast dapfail dapbox dapnoview
                  chg newlays bad ustate rolled clay keep ltab f70
                  dapt dapph dapview tres)

  (setq *cp-quiet* (equal kind "DAP") olderr *error*)
  (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO") clay (getvar "CLAYER"))
  (setq outlays (cond
                  ( (equal kind "K98") (list "566_K98_LDXKC" "566_K98_TC") )
                  ( (equal kind "DAP") (list "566_LOPDAP") )
                  ( T (list "566_CPDG_LDXKC" "566_CPDG_TC"))))
  (setq uopen nil hang nil cap nil vget nil vtry nil vneed nil *cp-in-err* nil)
  (defun *error* (msg)
    (setq *cp-in-err* T)
    (setq *GUI-FROM* nil *GUI-WIN* nil *GUI-ZONE* nil *CPDG-FROM* nil)
    (setq *error* olderr)
    (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
      (princ (strcat "\nCPDG dừng vì lỗi: " msg))
    )
    ;; A busy host is reported, not cancelled from an error handler: no
    ;; command, entity, view or undo work runs until the host is idle.
    (if (/= (getvar "CMDACTIVE") 0)
      (princ "\nCPDG còn bận; chưa tự hủy. Kiểm tra bản sao trước khi tiếp tục.")
      (progn
        (if (numberp oldgap)
          (vl-catch-all-apply 'setvar (list "HPGAPTOL" oldgap))
        )
        (if vneed
          (progn
            (setq vneed nil)
            (if (not (if vget (cp-view-put vget) (cp-zoom-back)))
              (princ "\nChưa xác nhận khôi phục khung nhìn ban đầu; kiểm tra bản vẽ."))
          )
        )
        ;; Only this run's own group is closed, through the guarded owned
        ;; contract; another open group is never touched.
        (if uopen
          (progn
            (setq chg (or chg (and nmade (> nmade 0))
                          (vl-some '(lambda (name) (tblsearch "LAYER" name)) newlays)))
            (setq ustate (cp-undo-close uopen chg T) uopen (car ustate))
            (if (or uopen (not (cadr ustate)))
              (princ "\nChưa xác nhận hoàn tác nhóm CPDG; kiểm tra bản sao trước khi tiếp tục."))
          )
        )
      )
    )
    (if (numberp osmd) (setvar "OSMODE" osmd))
    (if (numberp cmdch) (setvar "CMDECHO" cmdch))
    (if (and clay (= (type clay) 'STR)) (setvar "CLAYER" clay))
    (setq *cp-in-err* nil)
    (princ)
  )

  ;; An already-open undo group may belong to another command. CPDG never closes
  ;; it; cp-undo-ready below refuses this run instead.


  (cond
    ( (not (member kind '("CPDG" "K98" "DAP")))
      (princ "\nThao tác bo không hợp lệ. Không chạy lệnh.") )
    ( (not (cp-undo-ready (getvar "UNDOCTL")))
      (princ "\nCPDG cần UNDO All và không có nhóm UNDO đang mở. CPDG dừng, chưa sửa hình học.") )
    ( T
      (if *GUI-FROM*
        (setq lays (if (equal kind "DAP")
                     (tb-lay-list (gui-lay-get "Bo K95"))
                     (kb-k98-lays)))
        (setq lays (tb-pick-lays
                     (if (equal kind "DAP")
                       "\nChọn layer Bo K95 (Enter để xong): "
                       "\nChọn layer K98 (Enter để xong): ")))
      )
      (cond
        ( (null lays)
          (princ "\nChưa có layer nào. CPDG dừng.") )
        ( (progn
            (setq bad nil)
            (foreach lay outlays
              (setq ltab (tblsearch "LAYER" lay))
              (setq f70 (if ltab (cdr (assoc 70 ltab)) nil))
              (if (and ltab (or (not (numberp f70))
                                (/= 0 (logand 1 f70))
                                (/= 0 (logand 4 f70))))
                (setq bad T)))
            bad)
          (alert "Layer kết quả đang đóng băng hoặc đang khóa. CPDG dừng.") )
        ( (or (not (numberp *CPDG-RAD*)) (<= *CPDG-RAD* 0.0))
          (princ "\nChưa nhập bán kính CPDG. CPDG dừng.") )
        ( (progn
            (setq txtlay (tb-lay-list (gui-lay-get "Lý trình")))
            (null txtlay))
          (princ "\nChưa chọn chữ lý trình. CPDG dừng.") )
        ( T
            (progn
          (if *GUI-FROM*
            (setq p1 (car *GUI-WIN*) p2 (cadr *GUI-WIN*))
            (setq p1 (getpoint "\nGóc thứ nhất, hoặc Enter để lấy cả bản vẽ: ") p2 nil)
          )
          (setq box nil)
          (if (null p1)
            (progn
              (setq p1 (getvar "EXTMIN") p2 (getvar "EXTMAX"))
              (setq box (list
                          (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                          (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
            )
            (progn
              (if (null p2)
                (setq p2 (getcorner p1 "\nGóc còn lại: "))
              )
              (if (null p2)
                (princ "\nChưa chọn góc thứ hai. CPDG dừng.")
                (progn
                  (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
                  (setq box (list
                              (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                              (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
                )
              )
            )
          )
          (if box
            (progn
              ;; DAP-only clocks. The total starts after the last user input
              ;; (layer lists and window corners), so prompt waiting is omitted.
              ;; Each phase prints the interval since the previous boundary.
              ;; DAP/BOUNDARY is nested inside DAP/bo and DAP/tong: it is never
              ;; added to a phase or counted twice.
              (setq dapt (if (equal kind "DAP") (getvar "MILLISECS") nil)
                    dapph dapt)
              (cp-stage "đọc nét mặt cắt")
              (setq rrows (cp-reg-dongs box txtlay))
              (setq cens (if rrows (mapcar 'car rrows)))
              (if dapt (setq dapph (h566-perf "DAP/doc-ly-trinh" dapph)))
              (if (null cens)
                (setq notim T)
                (progn
                  ;; The union of the selected circles only gathers walls for
                  ;; BOUNDARY. The circles, not this rectangle, own the U lists.
                  (setq cwin (cp-cens-box cens *CPDG-RAD*))
                  (setq gather (bc-gather cwin nil))
                  (if dapt (setq dapph (h566-perf "DAP/gom-net" dapph)))
                  ;; cadr keeps a line as wide as the window. car drops it as a frame,
                  ;; then no cell covers the U and every seed is skipped.
                  ;; Both the window and the station circle must admit a source
                  ;; record before it can become a wall, cell or old result.
                  (setq inrecs (cp-k98-only-in-circles
                                 (cadr gather) cens *CPDG-RAD*))
                  (if dapt (setq dapph (h566-perf "DAP/loc-vong-tron" dapph)))
                  (setq recs (if (equal kind "DAP") inrecs (cp-wall-drop inrecs nil)))
                  (if (and dapt (not (equal kind "DAP")))
                    (setq dapph (h566-perf "DAP/loc-tuong-bo" dapph)))
                  (setq cells (if (equal kind "DAP") nil (bc-cells recs)))
                  (if dapt (setq dapph (h566-perf "DAP/chia-o" dapph)))
                  ;; K98 needs the pre-run CPDG floors as well as the prior K98
                  ;; exclusions. No generated contour becomes a floor or wall.
                  (setq old-out (cp-out-recs inrecs
                                  (if (equal kind "K98")
                                    (append outlays (list "566_CPDG_LDXKC" "566_CPDG_TC"))
                                    outlays)))
                  (if dapt (setq dapph (h566-perf "DAP/doc-ket-qua-cu" dapph)))
                  (if (equal kind "K98")
                    (setq obuck (cp-out-buckets old-out cens *CPDG-RAD* rrows)))
                  (cp-stage "đọc U")
                  (setq jobs (cond
                               ( (equal kind "K98")
                                 (if (null *CP-K98-WHY*)
                                   (cp-k98-bot-jobs (cp-role-items nil lays inrecs)
                                                    cens *CPDG-RAD* rrows obuck)) )
                               ( (equal kind "DAP")
                                 (cp-dap-trace-jobs inrecs lays cens *CPDG-RAD* rrows) )
                               ( T
                                 (cp-k98-jobs (cp-role-items nil lays inrecs)
                                              cens *CPDG-RAD* rrows))))
                  (if dapt (setq dapph (h566-perf "DAP/doc-U" dapph)))
                  ;; One nearest-circle ownership pass for the pre-run results.
                  ;; Ambiguous ownership refuses before any boundary.
                  (if (and (equal kind "DAP") jobs)
                    (progn
                      (setq obuck (cp-out-buckets old-out cens *CPDG-RAD* rrows))
                      (if *CP-K98-WHY* (setq jobs nil))))
                  (if dapt (setq dapph (h566-perf "DAP/quyen-ket-qua-cu" dapph)))
                )
              )
              (if (> (length jobs) 2000)
                (progn
                  (setq cap T keep nil i 0)
                  (foreach job jobs
                    (if (< i 2000)
                      (progn
                        (setq keep (cons job keep))
                        (setq i (1+ i))
                      )
                    )
                  )
                  (setq jobs (reverse keep))
                )
              )
              (cond
                ( notim
                  (princ "\nKhông thấy lý trình khớp dóng trong cửa sổ. CPDG dừng.") )
                ( (and (null cells) (not (equal kind "DAP")))
                  (princ "\nKhông thấy nét mặt cắt trong cửa sổ. CPDG dừng.") )
                ( (null jobs)
                  (if *CP-K98-WHY*
                    (princ (strcat "\nKhông "
                                   (if (equal kind "DAP")
                                     "đọc được đáy Taluy: "
                                     "phân loại được object U: ")
                                   *CP-K98-WHY* ". CPDG dừng, chưa sửa hình học."))
                    (princ (cond
                             ((equal kind "DAP") "\nKhông có vòng K95 kín hợp lệ. Kiểm tra các layer Bo K95 và nét khép trong vùng chọn.")
                             ((equal kind "K98") "\nKhông có K98 đủ điều kiện bo trong cửa sổ. CPDG dừng.")
                             (T "\nKhông thấy object U trong cửa sổ. CPDG dừng.")))) )
                ( T
                  (progn
                    (setq nmiss 0 nleft 0 nmade 0)
                    ;; ponytail: a missing layer is not a change until creation succeeds.
                    (setq chg nil newlays nil
                          keep outlays)
                    (foreach lay keep
                      (if (null (tblsearch "LAYER" lay)) (setq newlays (cons lay newlays))))
                    (setq uopen (and (cp-undo-ready (getvar "UNDOCTL"))
                                     (= (getvar "CMDACTIVE") 0)
                                     (cp-cmd (list "_.UNDO" "_Begin"))
                                     (= (getvar "CMDACTIVE") 0)
                                     (= 8 (logand (getvar "UNDOCTL") 8))))
                    (setq bad (or (not uopen)
                                  (vl-some '(lambda (lay)
                                              (not (cp-lay lay (cp-mat-aci lay))))
                                           keep)))
                    (setq chg (vl-some '(lambda (name) (tblsearch "LAYER" name)) newlays))
                    (setvar "OSMODE" 0)
                    (setvar "CMDECHO" 0)
                    (vl-catch-all-apply 'setvar (list "CLAYER" "0"))
                    (if dapt (setq dapph (h566-perf "DAP/chuan-bi-Undo-va-lop" dapph)))
                    (if bad
                      (progn
                        (if uopen
                          (princ "\nKhông tạo được layer kết quả. CPDG dừng.")
                          (princ "\nChưa xác nhận mở được nhóm UNDO riêng. CPDG không tiếp tục sửa hình học."))
                        (setq ustate (cp-undo-close uopen chg T) uopen (car ustate))
                        (if (cadr ustate)
                          (princ "\nĐã gửi lệnh U cho nhóm CPDG; kiểm tra lại bản sao.")
                          (if (or uopen chg)
                            (princ "\nChưa xác nhận hoàn tác nhóm CPDG; kiểm tra lại bản sao.")))
                      )
                      (progn
                        (setq njob 0 njobs (length jobs))
                        (if (equal kind "DAP")
                          (foreach job jobs
                            (if (not hang)
                              (progn
                                (setq njob (1+ njob))
                                (cp-stage (strcat "mặt cắt " (itoa njob) "/" (itoa njobs)))
                                (if (cp-dap-trace-taken job obuck)
                                  (setq nleft (1+ nleft))
                                  (progn
                                    (setq tres (cp-dap-trace-make job))
                                    (cond
                                      ((= tres 1) (setq nmade (1+ nmade) chg T))
                                      ((= tres 0)
                                        (setq nmiss (1+ nmiss))
                                        (princ "\nDAP không tạo được vòng đã kiểm chứng."))
                                      (T
                                        (setq nmiss (1+ nmiss) chg T dapfail T hang T)
                                        (princ "\nDAP không xác nhận được quyền sở hữu/dọn nét mới; dừng lượt.")))))))))
                        (if (not (equal kind "DAP"))
                          (foreach job jobs
                          (if (not hang)
                            (progn
                              (setq njob (1+ njob))
                              (cp-stage (strcat "điểm " (itoa njob) "/" (itoa njobs)))
                              (setq outlay (car job) seed (cadr job) it (caddr job))
                                  (setq cov (if seed (bc-cover seed cells) nil))
                                  (if (and (null cov) it)
                                    (progn
                                      (setq cell (cp-u-near it recs))
                                      (if cell (setq cov (cons cell (bc-union cell))))
                                    )
                                  )
                                  (cond
                                    ( (null seed)
                                      (setq nmiss (1+ nmiss)) )
                                    ( (null cov)
                                      (setq nmiss (1+ nmiss))
                                      (princ (strcat "\nBỏ qua tâm U X=" (rtos (car seed) 2 3)
                                                     " Y=" (rtos (cadr seed) 2 3)
                                                     ", không có vùng mặt cắt.")) )
                                    ( T
                                      (setq cell (car cov) cbox (bc-union cell))
                                      (cond
                                        ( (not (bc-in seed (bc-grow cbox 1.0)))
                                          (setq nmiss (1+ nmiss))
                                          (princ (strcat "\nBỏ qua tâm U X=" (rtos (car seed) 2 3)
                                                         " Y=" (rtos (cadr seed) 2 3)
                                                         ", ngoài vùng mặt cắt.")) )
                                        ( (cond
                                            ( (equal kind "K98")
                                              (cp-k98-taken obuck seed job it) )
                                            ( (equal kind "DAP")
                                              (cp-dap-taken obuck seed job it) )
                                            ( T (cp-out-here old-out seed)) )
                                          (setq nleft (1+ nleft)) )
                                        ( T
                                          (setq pick seed)
                                          (if dapt (setq dapph (h566-perf "DAP/chon-vung" dapph)))
                                          (cp-stage "tìm bao")
                                          (setq pkt (if (equal kind "DAP")
                                                      (cp-dap-pt cell pick recs
                                                                 (list it (nth 4 job)))
                                                      (cp-pocket cell pick)))
                                          (setq grp (if pkt (car pkt) nil))
                                          (setq far (if pkt (cadr pkt) nil))
                                          (if dapt (setq dapph (h566-perf "DAP/tim-bao" dapph)))
                                          (if (null grp)
                                            (setq nmiss (1+ nmiss))
                                            (progn
                                              (setq zoomed nil nnew 0 oldgap nil)
                                              ;; Snapshot once, before the first local zoom, so a
                                              ;; later bo view can never become the "original".
                                              (if (not vtry)
                                                (progn
                                                  (setq vtry T)
                                                  (setq vget (cp-view-get))))
                                              (setq bset (cp-bo-set grp))
                                              (cp-stage "zoom")
                                              ;; A snapshot can restore even a partial zoom + Esc.
                                              (setq vneed (if vget T nil))
                                              (setq zoomed
                                                (if (equal kind "DAP")
                                                  (if (setq dapbox (cp-dap-view-box job grp))
                                                    (cp-zoom-box dapbox))
                                                  (cp-zoom-pt pick far cbox grp)))
                                              (setq dapnoview (and (equal kind "DAP") (not zoomed)))
                                              (if dapnoview
                                                (princ "\nDAP không khớp/đổi được khung nhìn cục bộ; không gửi BOUNDARY."))
                                              (if (and (null vget) zoomed) (setq vneed T))
                                              (setq oldgap (vl-catch-all-apply 'getvar (list "HPGAPTOL")))
                                              (if dapt (setq dapph (h566-perf "DAP/zoom" dapph)))
                                              (cp-stage "bo")
                                              ;; DAP ownership starts at a live tail marker before this request.
                                              (setq daplast (if (and (equal kind "DAP") (not dapnoview)) (entlast)) dapfail nil)
                                              (cond
                                                ((and (equal kind "DAP") (or dapnoview (not (h566-live-p daplast))))
                                                  (setq nnew nil))
                                                ((numberp oldgap)
                                                  (setq caught (vl-catch-all-apply 'setvar (list "HPGAPTOL" 0.0)))
                                                  (if (vl-catch-all-error-p caught)
                                                    (princ "\nKhông đặt được dung sai bo. Không tự nối khe.")
                                                    (setq nnew (cp-bo-one pick bset outlay))))
                                                (T (setq nnew (cp-bo-one pick bset outlay))))
                                              (if (/= (getvar "CMDACTIVE") 0) (cp-esc))
                                              ;; Request-time view/scale snapshot, taken before
                                              ;; HPGAPTOL and the view are restored. It only feeds
                                              ;; the failure-only A/B capture; no decision reads it.
                                              (if (equal kind "DAP")
                                                (progn
                                                  (setq dapview (vl-catch-all-apply
                                                    '(lambda ()
                                                       (list (getvar "VIEWCTR") (getvar "VIEWSIZE")
                                                             (getvar "SCREENSIZE") (getvar "VIEWMODE")
                                                             (getvar "TILEMODE") (getvar "CVPORT")
                                                             (getvar "VIEWDIR") (getvar "VIEWTWIST")
                                                             (getvar "UCSORG") (getvar "UCSXDIR")
                                                             (getvar "UCSYDIR") (getvar "HPGAPTOL")
                                                             *CPDG-RAD* (cp-xy (nth 3 job)))) nil))
                                                  (if (vl-catch-all-error-p dapview)
                                                    (progn (setq dapview nil)
                                                      (princ "\nDAP không đọc được khung nhìn chẩn đoán; không đổi kiểm tra đường bo.")))))
                                              (if (numberp oldgap)
                                                (vl-catch-all-apply 'setvar (list "HPGAPTOL" oldgap)))
                                              (setq oldgap nil)
                                              ;; Includes the native request printed as DAP/BOUNDARY.
                                              (if dapt (setq dapph (h566-perf "DAP/bo" dapph)))
                                              (if (/= (getvar "CMDACTIVE") 0)
                                                (setq hang T)
                                                (progn
                                                  (if (equal kind "DAP")
                                                    (progn
                                                      ;; No request means no owned tail to inspect or erase.
                                                      (if (and (not dapnoview) (h566-live-p daplast))
                                                        (setq nnew (cp-dap-accept daplast job nnew)))
                                                      ;; One capture only for a rejected OWNED NEW
                                                      ;; coverage result. It never decides, changes
                                                      ;; counts/cleanup, or keeps the rejected entity.
                                                      (if (and (equal kind "DAP") dapview
                                                               *CP-DAP-GEOM*
                                                               (numberp nnew) (<= nnew 0))
                                                        (vl-catch-all-apply 'cp-dap-set-print
                                                          (list job bset dapview)))
                                                      (if (or (not (numberp nnew)) (< nnew 0))
                                                        (setq dapfail T chg T))))
                                                (if (and (numberp nnew) (> nnew 0))
                                                  (setq nmade (+ nmade nnew))
                                                  (progn
                                                    (setq nmiss (1+ nmiss))
                                                    ;; A cancelled bo may have appended objects;
                                                    ;; keep the owned-group rollback available.
                                                    (if (and (numberp nnew) (< nnew 0))
                                                      (progn
                                                        (setq chg T)
                                                        (princ (strcat (if (equal kind "DAP")
                                                                         "\nDAP chưa chấp nhận; còn " "\nBo đã hủy; còn ")
                                                                       (itoa (- 0 nnew))
                                                                       " bản ghi mới. Kiểm tra/hoàn tác nhóm trước khi dùng số liệu."))))
                                                    (princ (strcat "\nCPDG chưa bo vùng X=" (rtos (car pick) 2 3)
                                                                   " Y=" (rtos (cadr pick) 2 3)
                                                                   ", nét=" (itoa (length grp)) "."))
                                                  )
                                                )
                                                (if dapfail
                                                  (progn
                                                    (setq hang T)
                                                    (princ "\nDAP chưa xác nhận được quyền sở hữu/dọn nét mới; dừng, giữ nhóm UNDO để kiểm tra.")))
                                                (if dapt (setq dapph (h566-perf "DAP/kiem-tra-ket-qua" dapph)))
                                                )
                                              )
                                              ;; Legacy path only: one previous-view return after
                                              ;; bo. A snapshot keeps the loop in the bo windows.
                                              (if (and (null vget) zoomed)
                                                (progn
                                                  (cp-stage "trả khung nhìn")
                                                  (setq vneed nil)
                                                  (if (not (cp-zoom-back))
                                                    (princ "\nChưa xác nhận trả khung nhìn sau bo; kiểm tra bản vẽ."))
                                                )
                                              )
                                            )
                                          )
                                        )
                                      )
                                    )
                                  )
                                )
                              )
                            )
                          )
                        (if (and uopen (/= (getvar "CMDACTIVE") 0))
                          (cp-esc)
                        )
                        ;; One restore, still inside the owned group, so one U keeps undoing CPDG.
                        (if vneed
                          (progn
                            (setq vneed nil)
                            (if (not (if vget (cp-view-put vget) (cp-zoom-back)))
                              (princ "\nChưa xác nhận khôi phục khung nhìn ban đầu; kiểm tra bản vẽ."))
                          )
                        )
                        (if dapt (setq dapph (h566-perf "DAP/tra-khung-nhin" dapph)))
                        (if (and (numberp nmade) (> nmade 0)) (setq chg T))
                        ;; Keep DAP owned cleanup inspectable; removing dots must not auto-undo it.
                        (setq ustate (cp-undo-close uopen chg (and (= nmade 0) (not (equal kind "DAP")))))
                        (setq uopen (car ustate) rolled (cadr ustate))
                        (if dapt (setq dapph (h566-perf "DAP/dong-nhom-Undo" dapph)))
                        (if (= nmade 0)
                          (progn
                            (cond
                              ( rolled
                                (princ (strcat "\nCPDG không tạo được đường bo nào. Đã gửi lệnh hoàn tác nhóm của lần chạy này;"
                                               " chưa xác nhận khôi phục (bỏ qua " (itoa nmiss) ").")) )
                              ( uopen
                                (princ "\nCPDG không tạo được đường bo nào. Chưa xác nhận đóng nhóm CPDG; chưa tự hoàn tác.") )
                              ( (not chg)
                                (princ "\nCPDG không tạo được đường bo nào. Không ghi nhận thay đổi cần hoàn tác; không tự gửi U.") )
                              ( T
                                (princ "\nCPDG không tạo được đường bo nào. Chưa xác nhận hoàn tác; kiểm tra lịch sử trên bản sao trước khi tiếp tục.") )
                            )
                            (princ "\nKiểm tra lại bản vẽ trước khi dùng số liệu.")
                          )
                          (progn
                            (if (not *cp-quiet*)
                              (princ (strcat "\n" kind " đã bo " (itoa nmade)
                                             " đường trên " (cp-gui-join outlays)
                                             ", bỏ qua " (itoa nmiss)
                                             ", để nguyên " (itoa nleft) ".")))
                            (if uopen
                              (princ "\nChưa xác nhận đóng nhóm CPDG; kiểm tra bản sao trước khi tiếp tục.")
                              (if (not *cp-quiet*)
                                (princ "\nMột lệnh U hoàn tác cả nhóm. Không ghi bản vẽ ra đĩa.")))
                          )
                        )
                        (if cap (princ "\nĐã dừng ở 2000 mặt cắt."))
                        (if (and hang (not dapfail)) (princ "\nLệnh bo còn treo. CPDG dừng phần còn lại."))
                      )
                    )
                  )
                )
              )
            )
          )
          )
        )
      )
    )
  )
  ;; Restore on every normal exit, including a failed output-layer creation.
  (if (numberp osmd) (setvar "OSMODE" osmd))
  (if (numberp cmdch) (setvar "CMDECHO" cmdch))
  (if (and clay (= (type clay) 'STR)) (setvar "CLAYER" clay))
  ;; The total ends after acceptance and every restore above. It contains all
  ;; DAP phases, including the nested DAP/BOUNDARY interval, exactly once.
  (if dapt (h566-perf "DAP/tong" dapt))
  (setq *error* olderr)
  (setq *CPDG-FROM* nil)
  (princ)
)

;; One shared lifecycle; each public command names its material explicitly.
(defun h566-op-cpdg () (cp-bo-run "CPDG"))
(defun h566-op-bok98 () (cp-bo-run "K98"))
(defun h566-op-bolopdap () (cp-bo-run "DAP"))

;; ---- CPDGX: read-only CSV export of 566_CPDG_LDXKC and 566_CPDG_TC with stations. ----

;; cpg-ati is the 1-based index of the first ch in s, or nil.
